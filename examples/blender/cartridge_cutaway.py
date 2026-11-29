"""Build an exploded cutaway from the repaired fan at its final inspection pose."""

import math
from pathlib import Path

import bpy
from blender_authoring import move_to_collection, publish_collection
import bmesh
from mathutils import Matrix, Vector

scene = bpy.context.scene
scene.frame_set(scene.frame_end)
original = bpy.data.collections["Service Bay"]
collection = bpy.data.collections.new("Fan cartridge cutaway")
scene.collection.children.link(collection)
origin = bpy.data.objects["Retained rim"].matrix_world.translation.copy()
out = Path(bpy.data.filepath).parent / "cutaway"
blue, metal, dark, gold = [
    bpy.data.materials[n]
    for n in ("Marine enamel", "Machined aluminum", "Graphite steel", "Service yellow")
]


def group(name):
    obj = bpy.data.objects.new(name, None)
    collection.objects.link(obj)
    return obj


rim, rotor, spindle, bearing, housing = [
    group(n)
    for n in ("Shroud", "Impeller", "Spindle", "Front bearing", "Bearing carrier")
]


def mesh_part(name, vertices, faces, mat, parent):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.materials.append(mat)
    data.update()
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.parent = parent
    return obj


def turn(name, profile, mat, parent, sweep=360):
    # Revolve a closed axial section about Y; cap the two radial cuts.
    count = round(96 * sweep / 360)
    closed = sweep == 360
    width = len(profile)
    vertices, faces = [], []
    for i in range(count + int(not closed)):
        a = math.radians(130 + sweep * i / count)
        vertices.extend((r * math.cos(a), y, r * math.sin(a)) for y, r in profile)
    for i in range(count):
        j = (i + 1) % (len(vertices) // width)
        for k in range(width):
            h = (k + 1) % width
            faces.append((i * width + k, i * width + h, j * width + h, j * width + k))
    if not closed:
        faces.extend(
            [
                tuple(reversed(range(width))),
                tuple(count * width + k for k in range(width)),
            ]
        )
    obj = mesh_part(name, vertices, faces, mat, parent)
    # Recalculate normals across the bore and both radial caps.
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    for poly in obj.data.polygons:
        poly.use_smooth = len(poly.vertices) == 4 and abs(poly.normal.y) < 0.9
    return obj


# Bake the actual repaired shroud and the evaluated solid blades in cartridge coordinates.
graph = bpy.context.evaluated_depsgraph_get()
for source in original.objects:
    blade = source.name.startswith("Extracted rotor swept blade")
    if not blade and source.name not in ("Retained rim", "Replacement sector"):
        continue
    evaluated = source.evaluated_get(graph)
    mesh = bpy.data.meshes.new_from_object(evaluated, depsgraph=graph)
    mesh.transform(Matrix.Translation(-origin) @ evaluated.matrix_world)
    obj = bpy.data.objects.new(source.name + " detail", mesh)
    collection.objects.link(obj)
    obj.parent = rotor if blade else rim

turn(
    "Bored impeller boss",
    [
        (-0.48, 0.24),
        (-0.48, 0.57),
        (-0.36, 0.67),
        (0.19, 0.67),
        (0.25, 0.57),
        (0.25, 0.24),
    ],
    blue,
    rotor,
)
turn(
    "Machined boss face",
    [(-0.51, 0.245), (-0.51, 0.45), (-0.48, 0.45), (-0.48, 0.245)],
    metal,
    rotor,
)
turn(
    "Stepped drive shaft",
    [
        (-0.52, 0.055),
        (-0.52, 0.22),
        (-0.47, 0.24),
        (0.26, 0.24),
        (0.26, 0.30),
        (0.53, 0.30),
        (0.53, 0.21),
        (1.47, 0.21),
        (1.51, 0.17),
        (1.51, 0.055),
    ],
    metal,
    spindle,
)
turn(
    "Shaft shoulder band",
    [(0.31, 0.298), (0.31, 0.322), (0.45, 0.322), (0.45, 0.298)],
    gold,
    spindle,
)

# The cut in the outer race exposes the rolling elements and the shaft seat.
turn(
    "Inner race",
    [
        (0.55, 0.212),
        (0.55, 0.36),
        (0.60, 0.36),
        (0.72, 0.31),
        (0.85, 0.36),
        (0.90, 0.36),
        (0.90, 0.212),
    ],
    metal,
    bearing,
)
turn(
    "Outer race",
    [
        (0.55, 0.56),
        (0.55, 0.70),
        (0.90, 0.70),
        (0.90, 0.56),
        (0.84, 0.56),
        (0.72, 0.61),
        (0.61, 0.56),
    ],
    dark,
    bearing,
    252,
)
for i in range(10):
    a = math.tau * i / 10
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.138)
    ball = bpy.context.object
    move_to_collection(ball, collection)
    ball.parent = bearing
    ball.name = "Rolling element"
    ball.location = (0.46 * math.cos(a), 0.725, 0.46 * math.sin(a))
    ball.data.materials.append(metal)
    for p in ball.data.polygons:
        p.use_smooth = True

turn(
    "Sectioned cartridge",
    [
        (0.49, 0.702),
        (0.49, 0.91),
        (0.60, 1.00),
        (1.50, 1.00),
        (1.50, 1.13),
        (1.68, 1.13),
        (1.68, 0.702),
    ],
    blue,
    housing,
    252,
)
for j in range(5):
    y = 0.67 + 0.15 * j
    turn(
        "Cooling fin",
        [(y, 0.995), (y, 1.11), (y + 0.045, 1.11), (y + 0.045, 0.995)],
        blue,
        housing,
        252,
    )
for angle in (150, 195, 240, 285, 330, 370):
    a = math.radians(angle)
    nut = turn(
        "Flange stud",
        [(1.46, 0.018), (1.46, 0.058), (1.70, 0.058), (1.70, 0.018)],
        gold,
        housing,
    )
    nut.location = (1.04 * math.cos(a), 0, 1.04 * math.sin(a))

# Isolate this publication in the editable file as well as in the USD selection.
for child in scene.collection.children:
    if child != collection:
        child.hide_render = True
        child.hide_viewport = True
for obj in scene.collection.objects:
    obj.hide_render = True
    obj.hide_set(True)
scene.frame_start, scene.frame_end = 0, 128
scene.render.fps = 16
for obj, travel in zip(
    (rim, rotor, spindle, bearing, housing), (-3.55, -1.43, 0.28, 1.67, 3.25)
):
    for frame, spread in ((0, 0), (8, 0), (51, 1), (78, 1), (119, 0), (128, 0)):
        obj.location.y = spread * travel
        obj.keyframe_insert(data_path="location", frame=frame)
scene.frame_set(0)
out.mkdir(exist_ok=False)
publish_collection(collection, rotor, out / "publications", animation=True)
scene.frame_set(60)
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        view = area.spaces.active.region_3d
        view.view_location = (0, 0, 0)
        view.view_rotation = Vector((-16, 10, -6)).to_track_quat("-Z", "Y")
        view.view_distance = 14
        area.spaces.active.shading.color_type = "MATERIAL"
bpy.ops.wm.save_as_mainfile(filepath=str(out / "Fan Cartridge.blend"))
