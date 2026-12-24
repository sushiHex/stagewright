<div align="center">

# stagewright

**Describe an environment. A coding agent writes the Python that builds it in OpenUSD (Open Universal Scene Description). PhysX moves it and RTX renders it.**

[![License: MIT](https://img.shields.io/badge/license-MIT-3b4752?style=flat-square)](LICENSE)
[![Python 3.13](https://img.shields.io/badge/python-3.13-3b4752?style=flat-square)](https://www.python.org/)
[![Scenes: OpenUSD Exchange SDK](https://img.shields.io/badge/scenes-OpenUSD_Exchange_SDK-76b900?style=flat-square)](https://docs.omniverse.nvidia.com/usd/code-docs/usd-exchange-sdk/latest/index.html)
[![Physics: PhysX](https://img.shields.io/badge/physics-PhysX-76b900?style=flat-square)](https://github.com/NVIDIA-Omniverse/PhysX)
[![Render: ovrtx](https://img.shields.io/badge/render-ovrtx-76b900?style=flat-square)](https://github.com/NVIDIA-Omniverse/ovrtx)

[Models](#models) · [Blender](#edit-in-blender-publish-to-usd) · [Factory study](#current-study-mecha-assembly) · [Pipeline](#pipeline) · [Quickstart](#quickstart) · [**Demo gallery**](https://sushihex.github.io/stagewright/demos/)

</div>

> [!NOTE]
> **This repository holds the Python generators and the tools that run them.** Bring your own coding
> agent to write or edit a generator. Separate commands then build, simulate, measure and render the
> result. The companion project, [**acceptance-lab**](https://github.com/sushiHex/acceptance-lab),
> grades an agent's changes to OpenUSD scenes against a written contract.

## From a brief to a moving building

> *"Create a procedural workshop that opens into a vehicle proving court under gravity. One powered
> input must move the roof and wall through mechanical constraints."*

![COURTYARD in eight saved construction stages, then its roof and wall lifting to open the court](docs/assets/courtyard-story.gif)

That brief produced **COURTYARD**. The first four saved stages show the original build. The next
four extend the site and were added later. Then the recorded PhysX motion plays: one motor
turns the orange yoke, and the roof and wall follow through their joints. The added site is static
and was not part of the simulation.

The [demo gallery](https://sushihex.github.io/stagewright/demos/) has the full-quality movies, with
gauges that follow the recorded motion.

## Models

| Model | What it does | What was checked |
|:--|:--|:--|
| [**COURTYARD**](models/courtyard/README.md) | One motor lifts the roof and wall to open a proving court. | At least 95% of the court is clear overhead throughout the last two seconds of the recording. |
| [**Inspection hall**](models/inspection_hall/README.md) | One motor opens the roof and deploys an elevated deck through passive joints. | Openings, deck height and level, headroom, gallery access and a steady hold. |
| [**Wind tunnel**](models/wind_tunnel/docs/guide.md) | An open-jet test section, made for the environment slot of NVIDIA's [real-time wind tunnel blueprint](https://github.com/NVIDIA-Omniverse-blueprints/digital-twins-for-fluid-simulation). | It composes in the blueprint stage. Of its geometry, only floor inserts enter the flow region. All eight blueprint cameras clear it at their authored samples. |

**Each mechanism is tested against a control.** You simulate it twice: once powered, and once with
the motor disabled. A measurement script then checks each recording against the conditions stored
with the model. The powered run must meet them, and the disabled run must not.

The inspection hall needed that test. The agent's first design failed, so it revised the design
from the recorded result. The second one met the same conditions.

## Edit in Blender, publish to USD

![The courtyard wall becomes a three-duct service bay. Two fans are installed and the third sits on service rails.](docs/assets/blender-service-bay.gif)

A local MCP (Model Context Protocol) adapter runs authoring scripts in background Blender. Here a
script replaces the COURTYARD wall with three fan ducts. It publishes the new parts as three USDZ
revisions, shown above in RTX renders. Later scripts build on that scene:

- [**Service cycle:**](https://sushihex.github.io/stagewright/demos/service-bay/) a gantry pulls out a fan, and a robot arm scans its rim by casting rays at the geometry and marks a dent.
- [**Rim repair:**](https://sushihex.github.io/stagewright/demos/service-bay/repair.html) the damaged section is replaced and scanned again.
- [**Fan cutaway:**](https://sushihex.github.io/stagewright/demos/service-bay/cartridge.html) the repaired fan, separated into its five component groups.

[![Exploded fan cartridge with repaired shroud, impeller, shaft, open bearing and finned housing.](docs/demos/service-bay/cartridge.png)](https://sushihex.github.io/stagewright/demos/service-bay/cartridge.html)

This motion is keyframed in Blender, not simulated. See the
[Blender workflow](docs/live-viewer.md#edit-a-scene-through-mcp) and the
[first script](examples/blender/service_bay.py).

## Current study: mecha assembly

![Giant mechas in a procedural factory, with a suspended upper-body assembly, matching legs and foreground service equipment](docs/assets/mecha-assembly.png)

A traveling bridge carries a mecha's upper body to its legs. A driven joint moves the bridge, and
the load swings from a passive hinge under gravity, as recorded by PhysX. The latest film lowers the
torso onto the legs and releases the lifting hooks.

The scenes and films are not public yet.
[Issue #51](https://github.com/sushiHex/stagewright/issues/51) tracks the study.

## Pipeline

![A prompt guides a coding agent to write Python generators. OpenUSD Exchange SDK and Warp build the scene. ovphysx simulates it and the NVIDIA USD validator checks it. ovrtx and ovstage render it. nvImageCodec and PyNvVideoCodec write the images and video.](docs/assets/nvidia-pipeline.svg)

Each step is a separate command, and the steps exchange files. PhysX records where every body is.
That recording becomes a USD replay layer over the scene, and RTX renders the replay.

**The core scene pipeline is 100% NVIDIA:** authoring APIs, computation, simulation, validation,
rendering, and PNG, JPEG and MP4 output. Python, uv, NumPy and the coding agent support it. Blender
and FFmpeg (for GIF export) are optional and outside that claim.

An optional [live viewer](docs/live-viewer.md) streams each published scene revision to a browser
through RTX and WebRTC (Web Real-Time Communication).

## Quickstart

You need Windows, Python 3.13, [uv](https://github.com/astral-sh/uv) and an NVIDIA RTX GPU.

```powershell
git clone https://github.com/sushiHex/stagewright.git
cd stagewright
uv venv --python 3.13 .venv
uv pip install --python .venv/Scripts/python.exe -r requirements.txt

.venv/Scripts/python.exe models/courtyard/build.py --out build/courtyard
```

Open `build/courtyard/scene.usda` in an OpenUSD viewer, or render it. Use a new `--out` folder each
time you rebuild.

Before any GPU work, check and reserve GPU memory. This project uses
[vram-mcp](https://github.com/sushiHex/vram-mcp). Run one GPU job at a time.

```powershell
.venv/Scripts/python.exe tools/render.py --scene build/courtyard/scene.usda --products Review --res scene --spp 0 --out build/courtyard-still
```

The image is `build/courtyard-still/scene_review.png`. The first render compiles shaders, so it
takes longer than later ones.

To simulate the lift, measure it and render its motion, follow the
[COURTYARD guide](models/courtyard/README.md#record-the-mechanism). Physics uses its own Python
environment.

> [!IMPORTANT]
> **These are conceptual environments.** The recorded motion is rigid-body simulation. It does not
> show structural strength, contact safety or aerodynamic performance. The wind tunnel has not been
> run inside the blueprint application, and no blueprint content is included here. Each model guide
> lists what was checked and which USD validator findings remain.

<details>
<summary><b>Wind tunnel: 360 tour and more views</b></summary>

https://github.com/user-attachments/assets/0b15bd6a-337f-420c-85f7-7ece8ffa1266

| | |
|---|---|
| ![Blueprint camera view with the flow domain outlined](models/wind_tunnel/media/main.jpg) | ![Nozzle flange and supports](models/wind_tunnel/media/detail.jpg) |
| The blueprint's main camera position and lens. The box outlines its CFD (computational fluid dynamics) region. | Nozzle flange, seams and A-frame supports |
| ![Wake-side view toward the collector](models/wind_tunnel/media/wake.jpg) | ![Lighting QC spheres beside the model](models/wind_tunnel/media/qc_main.jpg) |
| Beside the model, looking downstream at the collector | Lighting QC (quality control) spheres: 18% grey, chrome and clear-coated paint |

[Technical guide](models/wind_tunnel/docs/guide.md) ·
[Fit report](models/wind_tunnel/docs/fit-check.md) ·
[Asset sources](models/wind_tunnel/docs/assets.md)

</details>

---

<sub>**SIMPLIFICATION IS PROGRESS.** [MIT](LICENSE) for the original code and generated content. NVIDIA libraries and other dependencies keep their own licenses.</sub>
