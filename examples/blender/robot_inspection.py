"""Add a two-link inspection arm to the saved maintenance cycle."""
import math
from pathlib import Path

import bpy
from blender_authoring import ease, move_to_collection, publish_collection
from mathutils import Vector


bay = bpy.data.collections["Service Bay"]
scene = bpy.context.scene
out = Path(bpy.data.filepath).parent / "inspection"
steel = bpy.data.materials["Graphite steel"]
silver = bpy.data.materials["Machined aluminum"]


def finish(name, color, metallic, emission=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    for prop, value in (("Base Color", color), ("Metallic", metallic),
                        ("Roughness", .32), ("Emission Color", color),
                        ("Emission Strength", emission)):
        shader.inputs[prop].default_value = value
    mat.diffuse_color = color
    return mat


enamel = finish("Inspection vermilion", (.76, .073, .018, 1), .38)
cyan = finish("Inspection optical path", (.015, .92, .81, 1), .12, 2)


def pivot(name):
    obj = bpy.data.objects.new(name, None)
    bay.objects.link(obj)
    return obj


def cylinder(name, parent, center, r1, r2, length, mat, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=r1, radius2=r2, depth=length)
    obj = bpy.context.object
    obj.name = name
    move_to_collection(obj, bay)
    obj.parent = parent
    obj.location = center
    obj.rotation_euler = rotation
    obj.data.materials.append(mat)
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4
    return obj


shoulder = Vector((13, -19.7, 1.85))
base = pivot("Inspection pedestal")
base.location = shoulder
for height, lower, upper, depth, mat in (
    (-1.69, 1.30, 1.30, .28, steel), (-1.10, .98, .70, .94, enamel),
    (-.49, .72, .72, .26, silver), (-.21, .65, .59, .32, steel)
):
    cylinder("Pedestal casting", base, (0, 0, height), lower, upper, depth, mat)
links = []
lengths = (3.8, 3.65)
for name, length, radius in zip(("Shoulder arm", "Forearm"), lengths, (.42, .31)):
    joint = pivot(name)
    links.append(joint)
    cylinder("Tapered arm housing", joint, (0, 0, length/2), radius, radius*.62, length, enamel)
    for side in (-1, 1):
        cylinder("External tie rod", joint, (side*radius, 0, length*.51), .065, .065, length*.76, silver)
    for width, depth, mat in ((radius*1.45, radius*2.6, steel), (radius*.88, radius*2.8, silver)):
        cylinder("Joint cover", joint, (0, 0, 0), width, width, depth, mat, (0, math.pi/2, 0))

head = pivot("Inspection head")
forward = (-math.pi/2, 0, 0)
for y, r1, r2, depth, mat in ((-.42, .33, .33, .54, steel), (-.18, .35, .23, .22, enamel),
                                (-.065, .20, .16, .13, cyan)):
    cylinder("Optical head", head, (0, y, 0), r1, r2, depth, mat, forward)
beam = cylinder("Range ray", None, (0, 0, 0), .039, .039, 1, cyan, forward)
spot = cylinder("Range return", None, (0, 0, 0), .145, .145, .05, cyan, forward)
ring = bpy.data.objects["Extracted rotor shroud"]
park = Vector((14.15, -20.6, 4.0))


for frame in range(scene.frame_start, scene.frame_end+1):
    scene.frame_set(frame)
    sweep = ease(frame, 42, 60)
    angle = math.radians(15 + 66*sweep)
    center = ring.matrix_world.translation
    station = Vector((center.x+2.79*math.cos(angle), -17.5, center.z+2.79*math.sin(angle)))
    tip = park.lerp(station, ease(frame, 24, 42)-ease(frame, 60, 76))
    wrist = tip + Vector((0, -.65, 0))
    axis = (wrist-shoulder).normalized()
    distance = (wrist-shoulder).length
    a, b = lengths
    assert abs(a-b) < distance < a+b
    along = (a*a-b*b+distance*distance)/(2*distance)
    pole = Vector((.4, -.7, 1))
    bend = (pole-axis*pole.dot(axis)).normalized()
    elbow = shoulder + along*axis + math.sqrt(a*a-along*along)*bend
    for link, start, end in zip(links, (shoulder, elbow), (elbow, wrist)):
        link.location = start
        link.rotation_euler = (end-start).to_track_quat("Z", "Y").to_euler("XYZ", link.rotation_euler)
        link.keyframe_insert(data_path="location", frame=frame)
        link.keyframe_insert(data_path="rotation_euler", frame=frame)
    head.location = tip
    head.keyframe_insert(data_path="location", frame=frame)
    scanning = 42 <= frame <= 60
    contact = tip.copy()
    if scanning:
        inv = ring.matrix_world.inverted()
        hit, local, _, _ = ring.ray_cast(inv @ tip, inv.to_3x3() @ Vector((0, 1, 0)))
        assert hit, f"Missed the rotor shroud at frame {frame}"
        contact = ring.matrix_world @ local
    beam.location = (tip+contact)/2
    beam.scale = (1, 1, (contact-tip).length) if scanning else (0, 0, 0)
    spot.location = contact
    spot.scale = (1, 1, 1) if scanning else (0, 0, 0)
    for obj in (beam, spot):
        for prop in ("location", "scale"):
            obj.keyframe_insert(data_path=prop, frame=frame)

scene.frame_set(0)
out.mkdir(exist_ok=False)
publish_collection(bay, head, out / "publications", animation=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out / "Robot Inspection.blend"))
