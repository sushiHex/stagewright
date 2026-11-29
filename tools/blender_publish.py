"""Publish Blender selections with the Stagewright publisher. Load with blender --python."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import bpy


ROOT = Path(__file__).resolve().parents[1]


class STAGEWRIGHT_OT_publish(bpy.types.Operator):
    bl_idname = "stagewright.publish_selection"
    bl_label = "Publish Selection"
    bl_description = "Publish the selected objects as a new USD revision"

    animation: bpy.props.BoolProperty(name="Include animation", default=False)

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and bool(context.selected_objects)

    def execute(self, context):
        directory = context.window_manager.stagewright_publications.strip()
        if not directory or (directory.startswith("//") and not bpy.data.is_saved):
            self.report({"ERROR"}, "Choose a publication folder. Save the blend file before using a relative path.")
            return {"CANCELLED"}
        python = Path(os.environ.get("STAGEWRIGHT_PYTHON") or
                      ROOT / (".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python"))
        if not python.is_file():
            self.report({"ERROR"}, "Set STAGEWRIGHT_PYTHON to the Stagewright Python executable and restart Blender.")
            return {"CANCELLED"}
        try:
            with tempfile.TemporaryDirectory(prefix="stagewright-") as temporary:
                scene = Path(temporary) / "selection.usdc"
                exported = bpy.ops.wm.usd_export(filepath=str(scene), selected_objects_only=True,
                                                  export_animation=self.animation)
                if "FINISHED" not in exported or not scene.is_file():
                    raise RuntimeError("Blender could not export the selection.")
                result = subprocess.run([str(python), str(ROOT / "tools/publish.py"), str(scene),
                                         bpy.path.abspath(directory)], capture_output=True, text=True,
                                        encoding="utf-8", errors="replace",
                                        env={**os.environ, "PYTHONIOENCODING": "utf-8"})
                if result.returncode:
                    raise RuntimeError(result.stderr.strip().splitlines()[-1] if result.stderr.strip()
                                       else "Stagewright could not publish the selection.")
        except (OSError, RuntimeError) as error:
            self.report({"ERROR"}, str(error))
            return {"CANCELLED"}
        self.report({"INFO"}, result.stdout.strip().splitlines()[-1])
        return {"FINISHED"}


class STAGEWRIGHT_PT_publish(bpy.types.Panel):
    bl_label = "Stagewright"
    bl_idname = "STAGEWRIGHT_PT_publish"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Stagewright"

    def draw(self, context):
        self.layout.prop(context.window_manager, "stagewright_publications")
        self.layout.operator("stagewright.publish_selection")
        self.layout.operator("stagewright.publish_selection", text="Publish Animation").animation = True


def register():
    bpy.types.WindowManager.stagewright_publications = bpy.props.StringProperty(
        name="Publications", subtype="DIR_PATH",
        default=str(ROOT / "build" / "blender" / "publications"))
    bpy.utils.register_class(STAGEWRIGHT_OT_publish)
    bpy.utils.register_class(STAGEWRIGHT_PT_publish)


if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parent))
    register()
