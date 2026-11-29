"""Exchange a shroud sector on a twin-carrier rail, then repeat the optical scan."""
import math
from pathlib import Path

import bpy
from blender_authoring import block, ease, publish_collection
from mathutils import Vector


scene = bpy.context.scene
bay = bpy.data.collections["Service Bay"]
objects = bpy.data.objects
rim = objects["Extracted rotor shroud"]
nominal = objects["Rotor 2 shroud"]
head, ray, spot = (objects[n] for n in ("Inspection head", "Range ray", "Range return"))
out = Path(bpy.data.filepath).parent / "repair"
steel = bpy.data.materials["Graphite steel"]
silver = bpy.data.materials["Machined aluminum"]
yellow = bpy.data.materials["Service yellow"]
forward = Vector((0, -1, 0))

# Keep the loaded cassette on station. Capture the earlier arm trajectory for both passes.
arm = [objects[n] for n in ("Shoulder arm", "Forearm", "Inspection head")]
poses = {}
for frame in range(24, 77):
    scene.frame_set(frame)
    poses[frame] = [(obj.location.copy(), obj.rotation_euler.copy()) for obj in arm]
scene.frame_set(42)
for obj in list(bay.objects):
    if obj.name.startswith("Profile sample"):
        bpy.data.objects.remove(obj, do_unlink=True)
    elif obj.animation_data:
        obj.animation_data_clear()
bpy.context.view_layer.update()
seat = rim.matrix_world.copy()

# Use the same angular cut on the damaged part and on the installed reference fan.
def in_sector(face):
    return 10 < math.degrees(math.atan2(face.center.y, face.center.x)) < 85


def section(source, inside, name, material):
    faces = [tuple(p.vertices) for p in source.data.polygons if in_sector(p) == inside]
    indices = sorted({i for face in faces for i in face})
    remap = {i: n for n, i in enumerate(indices)}
    mesh = bpy.data.meshes.new(name)
    verts = [source.data.vertices[i].co.copy() for i in indices]
    # Close both cut ends with flat caps, using the opposite perimeter winding.
    edges = {}
    for face in faces:
        for a, b in zip(face, face[1:]+face[:1]):
            if (b, a) in edges:
                del edges[b, a]
            else:
                edges[a, b] = True
    boundary = {b:a for a,b in edges}
    while boundary:
        start = next(iter(boundary))
        loop = [start]
        n = boundary.pop(start)
        while n != start:
            loop.append(n)
            n = boundary.pop(n)
        faces.append(tuple(loop))
    mesh.from_pydata(verts, [], [[remap[i] for i in face] for face in faces])
    mesh.materials.append(material)
    mesh.update()
    for face in mesh.polygons:
        face.use_smooth = len(face.vertices) == 4
    obj = bpy.data.objects.new(name, mesh)
    bay.objects.link(obj)
    obj.matrix_world = seat
    return obj


fixed = section(rim, False, "Retained rim", rim.data.materials[0])
old = section(rim, True, "Removed sector", rim.data.materials[0])
new = section(nominal, True, "Replacement sector", silver)
bpy.data.objects.remove(rim, do_unlink=True)


def mount(name, center):
    obj = bpy.data.objects.new(name, None)
    bay.objects.link(obj)
    obj.location = center
    return obj


center = seat.translation
rail_y, rail_z = center.y-2.35, center.z+4.82
pitch = 4.2
grip_x = center.x + 2.79*math.cos(math.radians(60))
grip_z = center.z + 2.79*math.sin(math.radians(60))
for z, width, height in ((rail_z,.32,.36),(rail_z+.22,.56,.09),(rail_z-.22,.56,.09)):
    block(bay, "Exchange rail", (grip_x, rail_y, z), (12,width,height), steel)
for side in (-1,1):
    x = grip_x+side*5.75
    block(bay, "Rail stanchion",(x,rail_y,rail_z/2),(.21,.23,rail_z),steel)
    block(bay, "Anchored foot",(x,rail_y,.10),(.65,.67,.20),silver)
carriage = mount("Sector changer", (0,0,0))
block(bay, "Carrier crosshead",(grip_x-pitch/2,rail_y,rail_z-.41),(pitch+.85,.46,.31),yellow,carriage)
slides = []
for i, sector in enumerate((old, new)):
    x = grip_x-i*pitch
    block(bay, "Trolley shoe",(x,rail_y,rail_z-.23),(.65,.65,.32),silver,carriage)
    block(bay, "Pendant",(x,rail_y,(rail_z+grip_z+.53)/2),(.17,.19,rail_z-grip_z-.53),steel,carriage)
    block(bay, "Ram sleeve",(x,rail_y,grip_z+.53),(.39,.64,.34),yellow,carriage)
    ram = block(bay, "Axial ram",(x,rail_y,grip_z+.53),(.15,1,.16),silver,carriage)
    jaw = block(bay, "Rim saddle",(x,rail_y,grip_z+.32),(.38,.27,.50),steel,carriage)
    slides.append((sector,ram,jaw))


scene.frame_start, scene.frame_end = 0, 156
for frame in range(157):
    # Two identical probe sweeps bracket the exchange. The arm parks during transfer.
    source = max(24,min(76, frame+24 if frame<53 else frame-78))
    if 53 <= frame < 102:
        source = 76
    for obj,(loc,rot) in zip(arm,poses[source]):
        obj.location, obj.rotation_euler = loc,rot
        for prop in ("location","rotation_euler"):
            obj.keyframe_insert(data_path=prop,frame=frame)
    shift = pitch*ease(frame,66,84)
    carriage.location.x = shift
    carriage.keyframe_insert(data_path="location",frame=frame)
    for i,(sector,ram,jaw) in enumerate(slides):
        extension = 2.35*((1-ease(frame,53,65)) if i==0 else ease(frame,85,98))
        sector.location = center+Vector((shift-i*pitch,extension-2.35,0))
        ram.scale.y = max(.04,extension)
        ram.location.y = rail_y+extension/2
        jaw.location.y = rail_y+extension+.10
        for obj,prop in ((sector,"location"),(ram,"location"),(ram,"scale"),(jaw,"location")):
            obj.keyframe_insert(data_path=prop,frame=frame)
    bpy.context.view_layer.update()
    active = 42 <= source <= 60
    contact = head.location.copy()
    if active:
        # All probe samples lie within the removable sector.
        target = old if frame < 53 else new
        inverse = target.matrix_world.inverted()
        hit,point,_,_ = target.ray_cast(inverse @ head.location,inverse.to_3x3() @ -forward)
        if not hit:
            raise ValueError(f"Missing return at frame {frame}")
        contact = target.matrix_world @ point
    ray.location = (head.location+contact)/2
    ray.scale = (1,1,(head.location-contact).length) if active else (0,0,0)
    spot.location = contact
    spot.scale = (1,1,1) if active else (0,0,0)
    for obj in (ray,spot):
        for prop in ("location","scale"):
            obj.keyframe_insert(data_path=prop,frame=frame)

scene.frame_set(0)
out.mkdir(exist_ok=False)
publish_collection(bay, head, out / "publications", animation=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/"Sector Exchange.blend"))
