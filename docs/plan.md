# Design plan

The design rules behind the models, the limits on what they may claim, and options that are not
scheduled. `docs/handoff.md` holds the current state, and
[GitHub Issues](https://github.com/sushiHex/stagewright/issues) hold the open work.

**SIMPLIFICATION IS PROGRESS.** Keep the harness light and direct. Fix concrete failures with small
local changes, and use only the checks needed to prove them. Render manifests, validation orchestration
and broad support matrices are not planned. See `CLAUDE.md`.

## Mechanism studies

COURTYARD and the inspection hall follow one pattern: a building whose moving parts change the space
people can use.

- One driven input moves the architecture. Everything else follows through simulated constraints.
- The change must read in a wide view and alter usable access, clearance or enclosure. A cosmetic
  change, or an incidental prop that moves, does not count.
- State the operating condition before the run, in terms that a recording can be measured against.
- Run a matched control with the motor disabled. The powered run must meet the condition and the
  control must not. Hinges alone do not prove coordinated motion.
- Recorded solver motion is the evidence. Camera moves and assembly reveals are presentation; label
  them as such, and never present them as construction history.
- Rigid-body motion shows how the mechanism moves. It does not show structural strength, contact safety
  or environmental performance.

## Presentation

- In a film, go from an establishing wide view, to a close view of the drive and what depends on it, then
  back to the changed space. To compare saved stages or runs, keep one fixed view.
- Put text directly over the video, without panels, in high contrast and clear of the moving parts.
- Keep the structure neutral, the drive and its linkage orange, and the panels they move blue or teal.
- Take measured values from the recording. Label commanded and derived values as such, and say whether
  the view is a replay or live.
- Draw part outlines from the scene camera and the recorded poses, and composite them into the video
  frames. Outlines drawn by the browser can drift from the video. Gauges and text stay an HTML and SVG
  overlay.
- A replay that plays backwards is a display choice, not a second simulated operation.
- Write page text in ASD-STE100 style, with one name for each part.
- Keep new media under `build/` until it is accepted, and leave published media alone until then.

## Harness

- **Author and publish.** The generator writes USD. A publication is a complete, immutable revision
  with its dependencies; one pointer names the latest. The builder decides when to publish.
- **Execute.** One separate physics worker runs the simulation and records poses. Previews and exported
  replays use those same samples. A missing export is a partial result, not a reason to simulate again.
- **Observe.** One process owns the stage and the renderer, and streams to a small browser client. The
  viewer keeps its cameras and display state out of the source USD. It keeps the last good revision
  after a failed update. It is not an editor or a chat backend.
- Preview frames can be progressive. Final captures must converge.
- No second streaming backend, publication manager, orchestrator, scene taxonomy or asset catalog.

## Wind tunnel

A conceptual presentation environment for the environment slot of NVIDIA's real-time wind tunnel
blueprint: an open-jet, three-quarter test section in a plenum hall. One override layer composes it into
the blueprint's stage. It has not been run inside the blueprint application. `CLAUDE.md` records the
stage contract, `CFG` in `tools/build_env.py` holds every dimension, and the
[technical guide](../models/wind_tunnel/docs/guide.md) covers the toolchain and what was verified.

- The flow domain sits fully inside the jet. The jet is open: the only walls and ceiling are those of
  the hall around it.
- The payload root is `/Environment`, with an identity transform. All environment geometry and lights
  live under it.
- The Ahmed body, the QC spheres and the cameras belong to the presentation root, never to the payload.
- The nozzle exit is at Y +775, not the nominal +700, so that every authored sample of two blueprint
  camera paths stays clear of the lip.
- The turntable is centred on the blueprint car's mid-wheelbase. The four wheel-drive belts are fixed at
  that car's track and wheelbase.
- The look is neutral greys plus one accent, never green, with chamfered edges, panel seams and flanges.
- The blueprint's car, meshes and cached fields stay out of public media. Its flow-domain box and a copy
  of its main camera's pose and lens may appear, labelled as such.

### Aerodynamic results

This repository publishes none. If one is ever shown with a scene:

- Do not present a changed environment as a new aerodynamic prediction.
- Show a cached field only with the geometry it was computed for. If the model does not support a
  geometry, show no analysis.
- Describe animated tracers as a visualization of a steady field, not a transient solve or a new
  inference.
- Name the source of the result and say whether it is cached or fresh. Label an older result as older.

## Options, not planned work

None of these is scheduled. Each needs a demonstrated use first.

- **Blueprint application.** Loading the override in the Kit application and running its inference are
  untested.
- **SimReady materials** (OpenPBR and MaterialX), from NVIDIA's `nvidia/PhysicalAI-SimReady-Materials`
  dataset on Hugging Face. Access is gated: read the terms before a download. One `usdex` MDL helper
  material rendered in the pinned renderer; OpenPBR and wider MDL graphs are untested. Test the actual
  material before porting anything.
- **Render settings.** Compare matched images before changing the default sample batch or render mode.
- **STEP import** is not implemented. Geometry is parametric Python.
- **Gaussian splat backdrop.** ovrtx 0.6 renders `UsdVol.ParticleField3DGaussianSplat`. Scene meshes
  cast shadows onto splats, but scene lights do not light them, and they are display-referred, so meshes
  and splats grade differently. `usd-convert-gsplat` needs Python 3.12 or older, in its own environment.
  No suitably licensed capture of an industrial interior was found, so this needs an original capture,
  trained with [3DGUT](https://github.com/nv-tlabs/3dgrut) and placed beyond the hall walls.

## References

- [NVIDIA viewer guidance](https://github.com/NVIDIA/skills/blob/main/skills/omniverse-realtime-viewer/SKILL.md)
  and the [Web SDK sample](https://docs.omniverse.nvidia.com/ov-web-sdk/latest/web-sample/overview.html),
  which targets Kit
- [USD Content Agents](https://github.com/NVIDIA-Omniverse/usd-content-agents), for the reasoning, tool
  and feedback pattern
- [Blueprint developer guide](https://github.com/NVIDIA-Omniverse-blueprints/digital-twins-for-fluid-simulation/blob/main/docs/developer-guide.md)
  and the [article on the CAE blueprint](https://developer.nvidia.com/blog/rapidly-create-real-time-physics-digital-twins-with-nvidia-omniverse-blueprints/)
- [Asset structure principles](https://docs.omniverse.nvidia.com/usd/latest/learn-openusd/independent/asset-structure-principles.html)
- [ovphysx](https://github.com/NVIDIA-Omniverse/PhysX/tree/main/ovphysx) and
  [Warp SimData](https://github.com/NVIDIA/warp-simdata). Both have open-source implementations; the
  prebuilt ovphysx wheels, ovrtx and ovstream keep NVIDIA's runtime terms
- [PyNvVideoCodec encoding guide](https://docs.nvidia.com/video-technologies/pynvvideocodec/pynvc-api-prog-guide/using_pynvvideocodec_apis.html)
