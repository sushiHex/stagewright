# Live USD observer

The observer displays complete saved USD revisions through NVIDIA RTX and WebRTC.
The browser displays video and controls. It does not render geometry.

Install the optional transport and its pinned browser runtime:

```powershell
uv pip install --python .venv/Scripts/python.exe -r requirements-viewer.txt
.venv/Scripts/python.exe tools/setup_viewer.py
```

Check and reserve GPU capacity through vram-mcp before starting the observer or physics worker.
Publish a completed scene, then start the observer with a new session directory:

```powershell
.venv/Scripts/python.exe tools/publish.py scene.usda build/run/publications
.venv/Scripts/python.exe tools/observe.py build/run/publications --session build/run/viewer
```

Open `http://127.0.0.1:8765`. Use the revision control to inspect an earlier save.
Use the separate play control and timeline to inspect its recorded motion. Latest returns to
the newest publication and follows subsequent saves. A failed update retains the last good view.

The publisher creates an immutable USDZ containing the root and its dependencies before it
advances `current.json`. One constructor owns publication. The observer owns stage changes and
rendering. It keeps viewer cameras and render products in separate wrapper layers.

An optional `run.json` beside the publications directory, or the explicit `--run` path, supplies the exact construction prompt
and returned model fields. Requested settings and served settings remain separate; null is unknown.
Keep the complete construction evidence outside published inputs.

The runtime uses `ovstream==0.5.7` and `@nvidia/ov-web-rtc==6.8.2`. Their NVIDIA terms remain
separate from this repository's MIT license. The browser runtime stays in ignored build dependencies.
Final video exports still require converged captures; live preview frames can be progressive.

On Windows, run the observer in a logged-on user session. WebRTC needs the desktop video adapter.
The empty waiting view keeps the connection active before the first saved revision; it is not a
construction revision. Transport drops do not replace the last good scene.

`tools/engine.py` runs a candidate through the isolated physics worker and exports the actual
recorded replay. Use its `--physics-python` argument to select the pinned worker environment.
It reports measured body translation and rotation, not an automatic engineering-adequacy verdict.
The worker gets a scratch directory inside its result directory through process-local temporary
directory variables. The caller environment stays unchanged.

`tools/field_view.py` is a narrow private cached-reference adapter. It keeps source hashes and the
geometry-provenance gap explicit. The adapter alone does not verify a matched result. For the
approved reference pair, separate source-history evidence establishes the provider bundle mapping.
Keep that evidence with a new immutable publication. This is a cached reference, not fresh inference
or aerodynamic validation of a generated environment.

## Publish from Blender

From the Stagewright checkout, start Blender with the panel loaded for this session:

```powershell
blender --python tools/blender_publish.py
```

Use the Blender executable's full path if it is outside PATH. The panel uses the
checkout's base Python environment. Set `STAGEWRIGHT_PYTHON` to its absolute
executable path before launch if the environment is elsewhere.

In Object Mode, select the parts to hand off. Open the 3D Viewport sidebar
(`N`), select **Stagewright**, choose a publication folder and click
**Publish Selection**. Edit a part and publish again. Each save adds an immutable
USDZ revision. The observer can follow the same folder or inspect an older save.

Publish Selection saves the current frame. Publish Animation saves the selected objects across the scene frame range. Use a separate
folder from the original generator or physics run. Blender's USD exporter controls
which object types and materials transfer. Use the original Stagewright stage for
physics recording and replay.

### Edit a scene through MCP

The optional local stdio adapter runs trusted project scripts in background Blender.
Use a Python environment with the MCP SDK (tested with `mcp==1.26.0`) as the server command.
Pass `tools/blender_mcp.py WORKSPACE --blender BLENDER_EXECUTABLE` as its arguments, using
absolute paths in the client's configuration. Supply `STAGEWRIGHT_PYTHON` in the server
environment if the checkout uses a separate base environment. On Windows, preserve the
normal Blender environment, including SystemRoot, APPDATA, LOCALAPPDATA and TEMP.

To reproduce the fan-bay edit, import the generated COURTYARD `scene.usda` into an
empty Blender scene and save it in the workspace. Copy
[`service_bay.py`](../examples/blender/service_bay.py) into the same folder.
Call `edit_scene` with the saved blend filename and the script filename. The script
writes three USDZ revisions and a new blend file under `service-bay/`. Use a fresh
output folder for another run. The adapter accepts local scripts for inspection as
well as editing. They run with the Blender user's file permissions.

For the maintenance cycle, copy [maintenance_cycle.py](../examples/blender/maintenance_cycle.py) into the workspace. Run it with the saved `service-bay/Service Bay.blend` as input. It rigs the cassette, publishes the animation, and saves a new blend file in `service-bay/maintenance/`. To add the inspection robot, run [robot_inspection.py](../examples/blender/robot_inspection.py) on that saved file through the same adapter. It solves the arm reach, intersects the probe ray with the rotor shroud, and publishes the scan under `inspection/`. Run [rim_profile.py](../examples/blender/rim_profile.py) on the saved inspection scene to press a pocket into the rim and repeat the scan. The trace turns amber where the measured axial offset exceeds 50 mm. This threshold belongs to the example. Run [sector_exchange.py](../examples/blender/sector_exchange.py) on the saved rim profile scene to cut out the damaged sector, fit a matching sector from a reference fan, and repeat the probe sweep. Run [cartridge_cutaway.py](../examples/blender/cartridge_cutaway.py) on the saved sector exchange scene to isolate the repaired fan, build its drive components, and publish an exploded assembly.
