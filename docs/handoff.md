# Handoff

State of the repository as of 2026-12-23. Read `CLAUDE.md` first, then `docs/plan.md`, then this file.

## Where things stand

- `main` holds three models: the wind tunnel (`models/wind_tunnel/`), COURTYARD (`models/courtyard/`)
  and the inspection hall (`models/inspection_hall/`). Each has a guide with its build, simulation and
  capture commands.
- The [demo gallery](https://sushihex.github.io/stagewright/demos/) holds the recorded demonstrations.
  `docs/demos/README.md` describes how they were made.
- Scenes can also be edited in Blender and published to USD. See `docs/live-viewer.md`.
- [acceptance-lab](https://github.com/sushiHex/acceptance-lab) holds one written contract per model, so
  the judge stays independent of the generators. Rerun its `audit.py` after a change to a generator's
  stage metadata, layer paths, prim names or outer geometry.
- Open work is in [GitHub Issues](https://github.com/sushiHex/stagewright/issues).

## Rebuild from scratch

```
.venv/Scripts/python.exe tools/build_env.py
.venv/Scripts/python.exe tools/build_present.py
.venv/Scripts/nvidia_usd_validate.exe models/wind_tunnel/assets/test_section.usda
.venv/Scripts/python.exe tools/check_presentation.py
.venv/Scripts/python.exe tools/fit_check.py --strict
.venv/Scripts/python.exe tools/render.py --res 1920x1080 --spp 256 --prefix final_
.venv/Scripts/python.exe tools/render.py --products Main --qc --res 1920x1080 --spp 256 --prefix final_qc_
.venv/Scripts/python.exe tools/render_motion.py --res 1280x720 --spp 64 --supersample 2 --encode
.venv/Scripts/python.exe tools/render_motion.py --product Orbit360 --res 1280x720 --spp 64 --supersample 2 --encode
.venv/Scripts/python.exe tools/check_loop.py
.venv/Scripts/python.exe tools/build_media.py
.venv/Scripts/python.exe tools/build_share.py
.venv/Scripts/python.exe tools/check_compute.py
```

`fit_check.py` and the blueprint render need `external/blueprint` (clone instructions in
`models/wind_tunnel/docs/guide.md`, pinned commit `62610544f41a338a8abbbe32e2e902d4107c506d`, LFS
skipped, CarHero fetched separately).

## Outputs

| Path | What |
|---|---|
| `build/stills/final_{hero,detail,main,wake,qc_main}.png` | final stills, 1920x1080, 256 spp |
| `build/out/orbit360.mp4` | loopable dolly/crane tour, with repeat-pose guards kept outside the video |
| `build/out/dolly.mp4` | 216-frame dolly, 1280x720, 64 spp; GIF is optional with `--gif` |
| `models/wind_tunnel/media/` | fixed presentation copies for the README |
| `build/share/stagewright-{review,source}.zip` | review and source archives, with offline player and checksums |

Everything under `build/` is ignored by git. `CLAUDE.md` says what must stay there.

## Implementation notes

- `.gitattributes` keeps ASCII USD files at LF so verified scene hashes survive Windows checkouts.
- `tools/check_compute.py` checks the Warp spectral implementation against a Fourier reference,
  analytic mesh cases, lossless PNG, JPEG and MP4 color/frame ordering. Fixtures stay in `build/`.
- Only complete canonical motion sequences can write their built-in `build/out/` videos; custom
  and preview videos stay with their explicit frame directories, away from fixed public media sources.
- `tools/build_share.py` uses explicit first-party paths and rejects protected roots and stale loop
  verification. Archives exclude private renders, the external blueprint, dependencies and build logs.
- PyNvVideoCodec's packed RGB path produced full-range YUV without range metadata in this pinned
  build. `tools/video_pixels.py` computes limited-range BT.601 NV12 explicitly in Warp.
- `tools/video_io.py` drains encoder packets, uses a 90 kHz clock and disables B-frames for direct
  monotonic timestamps. Its muxer is libav-based. No ffmpeg executable is needed for MP4.
- The shared renderer rejects unconverged captures before readback.
- Warp's seeded noise generator changes the noise patterns while preserving periodic spectra.

## Known weaknesses (presentation)

- The Ahmed body reads as a box at some angles.
- Fine patterns such as the honeycomb can shimmer in motion. Motion has a Warp triangle-filtered
  supersampling option, with native sampling retained. Do not claim every view is shimmer-free.
- Collector geometry is simplified; its bolted bulkhead adds mounting detail.
