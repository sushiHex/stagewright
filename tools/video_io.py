"""Encode packed RGB frames with NVENC and mux MP4 through PyNvVideoCodec; read frames back for checks."""
import ctypes
from pathlib import Path
from tempfile import TemporaryFile

import numpy as np

from gpu_work import GpuPacer
from output_files import replacement


def encode_mp4(paths, destination, fps, *, keyframe_interval=None):
    """Encode a sequence; interval 1 makes repeated endpoint images independent keyframes."""
    GpuPacer()
    from image_io import ImageCodec
    with ImageCodec() as codec:
        return _encode_mp4(paths, destination, fps, codec, keyframe_interval=keyframe_interval)


def _read_frames(paths, first, codec):
    gpu = GpuPacer()
    import warp as wp
    yield paths[0], first
    for start in range(1, len(paths), 8):
        batch = paths[start:start + 8]
        # Decode on the consumer stream; DLPack retains the native image buffer.
        with gpu.batch():
            images = codec.read_images(batch, cuda_stream=wp.get_stream("cuda:0").cuda_stream)
            wp.synchronize_device("cuda:0")
        yield from zip(batch, images)


def _packets(paths, first, codec, encoder, gpu):
    from video_pixels import to_nv12

    for path, rgb in _read_frames(paths, first, codec):
        if rgb.shape != (*first.shape[:2], 3):
            raise ValueError(f"Frame dimensions differ: {path}")
        with gpu.batch():
            packets = encoder.Encode(to_nv12(rgb))
        for packet in packets:
            yield packet["data"], packet["picture_type"]
    with gpu.batch():
        packets = encoder.EndEncode()
    for packet in packets:
        yield packet["data"], packet["picture_type"]


def _repeat_keyframes(paths, unique_paths, packets):
    """Spool one independent packet per image, then emit them in playback order."""
    with TemporaryFile() as store:
        locations = {}
        for path, (data, kind) in zip(unique_paths, packets, strict=True):
            if kind != 3:
                raise RuntimeError("Expected an IDR packet for each independent frame")
            locations[path] = store.tell(), len(data)
            store.write(data)
        for path in paths:
            offset, size = locations[path]
            store.seek(offset)
            data = store.read(size)
            if len(data) != size:
                raise RuntimeError("Incomplete temporary packet read")
            yield data, 3


def _encode_mp4(paths, destination, fps, codec, *, keyframe_interval=None):
    gpu = GpuPacer()
    import PyNvVideoCodec as nvc
    paths = list(paths)
    if not paths:
        raise ValueError("No frames to encode")
    if fps <= 0 or 90000 % fps:
        raise ValueError("Frame rate must divide the 90 kHz MP4 clock")
    if keyframe_interval is not None and keyframe_interval < 1:
        raise ValueError("Keyframe interval must be positive")
    with gpu.batch():
        first = codec.read_rgb(paths[0])
    h, w = first.shape[:2]
    if w % 2 or h % 2:
        raise ValueError("H.264 4:2:0 needs even frame dimensions")
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Convert explicitly: packed RGB input to the package encoder produces full-range
    # YUV without range metadata in this pinned version. NV12 preserves intended levels.
    keyframes = {} if keyframe_interval is None else {
        "gop": keyframe_interval, "idrperiod": keyframe_interval}
    encoder = nvc.CreateEncoder(w, h, "NV12", True, codec="h264", preset="P7",
                                fps=fps, rc="constqp", constqp=18, bf=0, **keyframes)
    ticks = 90000 // fps
    with replacement(destination, suffix=".mp4") as temporary:
        muxer = nvc.FFmpegMuxer(str(temporary), nvc.MEDIA_FORMAT.MP4, "h264", w, h,
                                fps, 1, 1, 90000, encoder.GetSequenceParams())
        try:
            unique_paths = list(dict.fromkeys(paths)) if keyframe_interval == 1 else paths
            packets = _packets(unique_paths, first, codec, encoder, gpu)
            if len(unique_paths) < len(paths):
                packets = _repeat_keyframes(paths, unique_paths, packets)
            for index, (data, kind) in zip(range(len(paths)), packets, strict=True):
                # B-frames are disabled, so presentation and decode order coincide.
                if kind == 1:
                    raise RuntimeError("Unexpected B-frame in sequential MP4 encoder")
                stamp = index * ticks
                if not muxer.Mux(data, stamp, stamp, ticks, 0, int(kind in (2, 3))):
                    raise RuntimeError("MP4 mux failed")
            muxer.Finalize()
        finally:
            # The native muxer releases its file in its destructor.
            del muxer
    return destination


def decode_rgb(path, indices, count, fps):
    """Host copies of the selected frames, from a movie that must hold `count` frames at `fps`."""
    gpu = GpuPacer()
    import PyNvVideoCodec as nvc
    # The copies below read a CPU pointer. Request host frames explicitly.
    decoder = nvc.CreateSimpleDecoder(encSource=str(path), useDeviceMemory=False, outputColorType=nvc.OutputColorType.RGB)
    metadata = decoder.get_stream_metadata()
    if (metadata.num_frames, metadata.average_fps) != (count, fps):
        raise RuntimeError("Decoded frame count or rate differs")
    with gpu.batch():
        frames = decoder.get_batch_frames_by_index(indices)
    if len(frames) != len(indices):
        raise RuntimeError("Could not decode every selected frame")
    images = []
    for frame in frames:
        memory = (ctypes.c_uint8 * frame.framesize()).from_address(frame.GetPtrToPlane(0))
        images.append(np.ndarray(frame.shape, dtype=np.uint8, buffer=memory, strides=frame.strides).copy())
    return images
