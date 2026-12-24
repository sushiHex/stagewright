"""Verify the canonical loop's container, decoded seam and repeated-pose images."""
import json

import numpy as np

from file_digest import file_sha256
from gpu_work import GpuPacer
from output_files import frame_access, replacement
from project_paths import LOOP_RECORD, MOTION_SETTINGS, MOVIES, SCENE, frame_directory

PRODUCT = "Orbit360"
FRAMES = frame_directory(PRODUCT)
VIDEO = MOVIES / f"{PRODUCT.lower()}.mp4"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def difference(a, b):
    return float(np.abs(a.astype(np.int16) - b.astype(np.int16)).mean())


def repeated_pose(first, repeat):
    require(first.shape == repeat.shape, "Loop repeat image dimensions differ")
    delta = np.abs(first.astype(np.int16) - repeat.astype(np.int16))
    # Fixed image-acceptance tolerances allow stochastic path tracing, while rejecting
    # startup streaming/exposure changes. They do not require identical random samples.
    require(float(delta.mean()) <= 1.0 and float(np.percentile(delta, 99)) <= 8.0,
            "Repeated loop pose changes visibly after the cycle")
    require(abs(float(first.mean()) - float(repeat.mean())) <= 0.5,
            "Loop startup and closure brightness differ")


def seam_step(images, count):
    before = difference(images[count - 2], images[count - 1])
    after = difference(images[0], images[1])
    closing = difference(images[count - 1], images[0])
    require(closing <= 1.5 * max(before, after) + 1.0,
            "Loop boundary is a visual outlier compared with its adjacent motion steps")
    require(not np.array_equal(images[count - 1], images[0]),
            "Loop contains an encoded duplicate endpoint")


def check():
    """Check the frames and movie; the caller holds frame_access(FRAMES)."""
    gpu = GpuPacer()
    import PyNvVideoCodec as nvc
    from image_io import ImageCodec
    from video_io import decode_rgb

    LOOP_RECORD.unlink(missing_ok=True)
    settings = MOTION_SETTINGS[PRODUCT]
    count, fps = settings["frames"], settings["fps"]
    require(settings["loop"], "The selected motion is not periodic")
    paths = [FRAMES / f"{i:04d}.png" for i in range(count)]
    require(all(path.is_file() for path in paths), "The numeric loop frame sequence is incomplete")
    indices = sorted({0, 1, 2, count // 4, count // 2, 3 * count // 4, count - 2, count - 1})
    source = {}
    with ImageCodec() as codec:
        for i in indices:
            with gpu.batch():
                source[i] = codec.read_rgb(paths[i])
        height, width = source[0].shape[:2]
        require(width * 9 == height * 16, "Loop output must match the camera's 16:9 aspect ratio")
        for i in (0, 1):
            with gpu.batch():
                repeat = codec.read_rgb(FRAMES / f"_loop_{i:04d}.png")
            repeated_pose(source[i], repeat)
    seam_step(source, count)
    require(all(not np.array_equal(source[0], source[i]) for i in (count // 4, count // 2, 3 * count // 4)),
            "Quarter-cycle views do not show actual camera motion")

    demux = nvc.CreateDemuxer(str(VIDEO))
    require((demux.Width(), demux.Height()) == (width, height), "Container dimensions differ from the source")
    require(demux.AvgFrameRateNum() == fps * demux.AvgFrameRateDen(), "Container frame rate differs")
    time_num, time_den = demux.GetTimebaseNum(), demux.GetTimebaseDen()
    packets = [(int(packet.pts), int(packet.dts), int(packet.duration))
               for packet in demux if packet.is_video and packet.bsl > 0]
    require(len(packets) == count, "Container has missing frames or an extra closure frame")
    for i, (pts, dts, duration) in enumerate(packets):
        require(pts == dts, "Unexpected reordered loop packet")
        require(pts * time_num * fps == i * time_den, "Loop timestamps skip or repeat")
        require(duration * time_num * fps == time_den, "Loop packet duration is not uniform")

    decoded = dict(zip(indices, decode_rgb(VIDEO, indices, count, fps)))
    for i, pixels in decoded.items():
        require(pixels.shape == source[i].shape and difference(pixels, source[i]) < 6.0,
                f"Decoded loop frame {i} differs from its source")
    seam_step(decoded, count)
    record = {"product": PRODUCT, "frames": count, "fps": fps, "width": width, "height": height,
              "video_sha256": file_sha256(VIDEO), "scene_sha256": file_sha256(SCENE),
              "repeated_poses": "pass", "source_and_decoded_seam": "pass",
              "container_timestamps": "pass"}
    LOOP_RECORD.parent.mkdir(parents=True, exist_ok=True)
    with replacement(LOOP_RECORD) as temporary:
        temporary.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("PASS: unique loop frames, repeat-pose stability, source/decoded seam and uniform container timing")


if __name__ == "__main__":
    # Keep the checked frames and movie fixed until their receipt is published.
    with frame_access(FRAMES):
        check()
