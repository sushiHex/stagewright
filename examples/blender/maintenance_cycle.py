"""Rig the published fan cassette for an authored extraction and inspection cycle."""
import math
from pathlib import Path

import bpy
from blender_authoring import block, ease, publish_collection
from mathutils import Vector


scene = bpy.context.scene
bay = bpy.data.collections['Service Bay']
out = Path(bpy.data.filepath).parent / 'maintenance'
out.mkdir(exist_ok=False)
parts = list(bay.objects)
yellow = bpy.data.materials['Service yellow']
steel = bpy.data.materials['Graphite steel']
alloy = bpy.data.materials['Machined aluminum']


def mount(name, origin):
    pivot = bpy.data.objects.new(name, None)
    bay.objects.link(pivot)
    pivot.location = origin
    bpy.context.view_layer.update()
    return pivot


def attach(obj, parent):
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_world = world


# Put the bridge on fixed runways above the dock and inspection station.
x = 8.65
travel = mount('BridgeTravel', (x, -16.4, 8.6))
load = mount('SuspendedCassette', (x, -15.3, 4.1))
hub = mount('RotorIndex', (x, -15.45, 4.1))
attach(load, travel)
attach(hub, load)
for obj in parts:
    if obj.name.startswith(('Hoist girder', 'Trolley', 'Service marking')):
        obj.location.z += 1.05
        bpy.context.view_layer.update()
        attach(obj, travel)
    elif obj.name.startswith(('Cassette guide', 'Cassette crossmember', 'Lift sling', 'Extracted rotor shroud')):
        attach(obj, load)
    elif obj.name.startswith('Extracted rotor'):
        attach(obj, hub)

for side in (-1, 1):
    xx = x + side * 3.55
    block(bay, 'Dock upright', (xx, -10.7, 4.24), (.34, .46, 8.48), yellow)
    block(bay, 'Front bearing pedestal', (xx, -16.4, 8.15), (.35, .46, .72), yellow)
    block(bay, 'Runway web', (xx, -13.35, 8.41), (.20, 6.9, .4), steel)
    for z in (8.19, 8.63):
        block(bay, 'Runway flange', (xx, -13.35, z), (.50, 6.9, .10), yellow)
    shoe = block(bay, 'Travelling end truck', (xx, -16.4, 8.73), (.48, .88, .16), steel)
    attach(shoe, travel)
    for yy in (-16.65,-10.05):
        block(bay, 'End stop', (xx, yy, 8.78), (.44,.15,.22), alloy)

# The rope pays out between the trolley and the lifting bridle.
top = 8.4
bottom = 7.39
rope = block(bay, 'Hoist rope', (x,-16.4,(top+bottom)/2), (.095,.095,1), steel)
attach(rope, travel)
hook = block(bay, 'Hook block', (x,-16.4,bottom), (.46,.28,.28), yellow)
attach(hook, load)
marker = block(bay, 'Index witness', (x,-15.69,6.48), (.16,.12,.38), yellow)
attach(marker, hub)

travel_rest = travel.location.copy()
load_rest = load.location.copy()
rope_rest = rope.location.copy()
cycle = 96
scene.frame_start, scene.frame_end = 0, cycle
scene.render.fps = 16


for frame in range(cycle + 1):
    extracted = ease(frame, 3, 31) - ease(frame, 70, 93)
    lifted = ease(frame, 32, 42) - ease(frame, 60, 69)
    indexed = ease(frame, 42, 52) - ease(frame, 53, 60)
    lift = .64 * lifted
    travel.location = travel_rest + Vector((0, 5.35*(1-extracted), 0))
    load.location = load_rest + Vector((0, 0, lift))
    hub.rotation_euler.y = math.radians(26) * indexed
    rope.location = rope_rest + Vector((0, 0, lift/2))
    rope.scale.z = top - bottom - lift
    for obj, prop in ((travel,'location'),(load,'location'),(hub,'rotation_euler'),
                      (rope,'location'),(rope,'scale')):
        obj.keyframe_insert(data_path=prop, frame=frame)

scene.frame_set(0)
publish_collection(bay, travel, out / "publications", animation=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Maintenance Cycle.blend'))
