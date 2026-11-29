"""Rework a rotor rim and mark the profile measured by the existing robot."""
import math
from pathlib import Path

import bpy
from blender_authoring import move_to_collection, publish_collection
from mathutils import Vector


scene = bpy.context.scene
bay = bpy.data.collections["Service Bay"]
rim = bpy.data.objects["Extracted rotor shroud"]
head = bpy.data.objects["Inspection head"]
spot = bpy.data.objects["Range return"]
ray = bpy.data.objects["Range ray"]
out = Path(bpy.data.filepath).parent / "profile"
scene.frame_set(42)
reference = {}
direction = Vector((0, 1, 0))


def surface(frame):
    scene.frame_set(frame)
    inverse = rim.matrix_world.inverted()
    origin = head.matrix_world.translation
    hit, local, _, _ = rim.ray_cast(inverse @ origin, inverse.to_3x3() @ direction)
    if not hit:
        raise ValueError(f"Probe missed the rim at frame {frame}")
    return rim.matrix_world @ local


for frame in range(42, 61):
    reference[frame] = surface(frame)

# Press a smooth pocket into the forward edge. Keep the factory part editable.
for vertex in rim.data.vertices:
    x, y, _ = vertex.co
    offset = (math.atan2(y, x) - math.radians(48)) / math.radians(19)
    if abs(offset) < 1:
        vertex.co.z -= .30 * math.cos(offset * math.pi/2)**2
rim.data.update()
bpy.context.view_layer.update()

amber = bpy.data.materials.new("Profile deviation amber")
amber.diffuse_color = (1, .28, .012, 1)
amber.use_nodes = True
shader = amber.node_tree.nodes.get("Principled BSDF")
for key in ("Base Color", "Emission Color"):
    shader.inputs[key].default_value = amber.diffuse_color
shader.inputs["Emission Strength"].default_value = 1.5

# Build an accumulating trace on the part. Each segment follows a pair of measured hits.
last = None
for frame in range(42, 61):
    contact = surface(frame)
    origin = head.matrix_world.translation
    spot.location = contact
    ray.location = (origin + contact)/2
    ray.scale = (1, 1, (contact-origin).length)
    for obj, prop in ((spot, "location"), (ray, "location"), (ray, "scale")):
        obj.keyframe_insert(data_path=prop, frame=frame)
    if last is not None:
        span = contact-last
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.070, depth=span.length+.015)
        segment = bpy.context.object
        segment.name = f"Profile sample {frame}"
        move_to_collection(segment, bay)
        segment.parent = rim
        segment.matrix_parent_inverse = rim.matrix_world.inverted()
        segment.location = (last+contact)/2 - direction*.07
        segment.rotation_euler = span.to_track_quat("Z", "Y").to_euler()
        error = (contact-reference[frame]).dot(direction)
        segment.data.materials.append(amber if error > .05 else bpy.data.materials["Inspection optical path"])
        for time, visible in ((0,0), (frame-1,0), (frame,1), (68,1), (69,0), (96,0)):
            segment.scale = (visible,)*3
            segment.keyframe_insert(data_path="scale", frame=time)
    last = contact.copy()

scene.frame_set(0)
out.mkdir(exist_ok=False)
publish_collection(bay, head, out / "publications", animation=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out / "Rim Profile.blend"))
