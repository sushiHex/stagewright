"""Replace the courtyard wall with a modular fan service bay in the working copy."""
import math
from pathlib import Path
import bpy
from blender_authoring import block, move_to_collection, publish_collection
from mathutils import Vector

out = Path(bpy.data.filepath).parent / 'service-bay'
out.mkdir(exist_ok=False)
wall = bpy.data.objects['SouthWall']
for part in [wall, *wall.children_recursive]:
    part.hide_render = True
    part.hide_set(True)

collection = bpy.data.collections.new('Service Bay')
bpy.context.scene.collection.children.link(collection)
def material(name, color, metal=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    shader = m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = m.diffuse_color
    shader.inputs['Metallic'].default_value = metal
    shader.inputs['Roughness'].default_value = .32
    return m
steel = material('Graphite steel', (.11,.16,.20), .45)
blue = material('Marine enamel', (.035,.22,.40), .35)
alloy = material('Machined aluminum', (.56,.66,.69), .65)
ochre = material('Service yellow', (.94,.39,.035), .20)
dark = material('Recess lining', (.028,.043,.052))
white = material('Ceramic white', (.84,.89,.85))
def finish(o, name, mat):
    o.name=name
    move_to_collection(o, collection)
    o.data.materials.append(mat)
    return o
def ring(name,x,y,z,r,t,mat):
    bpy.ops.mesh.primitive_torus_add(location=(x,y,z),rotation=(math.pi/2,0,0),major_radius=r,minor_radius=t,major_segments=72,minor_segments=10)
    return finish(bpy.context.object,name,mat)
def cylinder(name,x,y,z,r,length,mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=r,depth=length,location=(x,y,z),rotation=(math.pi/2,0,0))
    return finish(bpy.context.object,name,mat)
def label(name,txt,x,y,z,size,mat):
    curve=bpy.data.curves.new(name,'FONT');curve.body=txt;curve.size=size;curve.extrude=.006
    o=bpy.data.objects.new(name,curve);collection.objects.link(o);o.location=(x,y,z);o.rotation_euler.x=math.pi/2;curve.materials.append(mat)
def beam(name,a,b,width,mat):
    delta=Vector(b)-Vector(a)
    o=block(collection, name,(Vector(a)+Vector(b))/2,(width,width,delta.length),mat)
    o.rotation_euler=delta.to_track_quat('Z','Y').to_euler()


for x in (-13,-4.3,4.3,13):
    block(collection, 'Portal column',(x,-9.3,4.4),(.42,.85,8.8),blue)
    block(collection, 'Column shoe',(x,-9.3,.35),(.78,1.1,.7),steel)
for z in (.55,7.85):
    block(collection, 'Transverse beam',(0,-9.3,z),(26.4,1.0,.64),blue)
block(collection, 'Maintenance header',(0,-9.4,8.53),(26.5,1,.91),steel)
label('Bay legend','NORTH LIFT    /    AIR HANDLING',-12,-9.92,8.32,.55,white)
for i,x in enumerate((-8.65,0,8.65),1):
    block(collection, 'Duct shadow',(x,-8.65,4.0),(7.9,.20,6.4),dark)
    ring('Fixed flange',x,-9.25,4.1,3.03,.19,alloy)
    for j in range(16):
        a=j*math.tau/16
        cylinder('Flange lug',x+3.04*math.cos(a),-9.47,4.1+3.04*math.sin(a),.10,.11,steel)
    label('Module number',f'0{i}',x-3.9,-9.87,6.96,.51,white)
publish_collection(collection, collection.objects[0], out / "publications")

def impeller(x,y,tag):
    z=4.1
    ring(tag+' shroud',x,y,z,2.79,.17,blue)
    cylinder(tag+' hub',x,y-.12,z,.64,.65,alloy)
    cylinder(tag+' cap',x,y-.5,z,.35,.16,ochre)
    for j in range(9):
        # Twisted blade with distinct leading and trailing edges.
        pts=[]
        for radius,lead,trail,sweep in ((.52,-.20,.18,.0),(1.55,-.23,.19,.18),(2.63,-.15,.18,.40)):
            for edge,depth in ((lead,-.16),(trail,.16)):
                a=j*math.tau/9+sweep+edge
                pts.append((x+radius*math.cos(a),y+depth,z+radius*math.sin(a)))
        mesh=bpy.data.meshes.new(tag+' blade');mesh.from_pydata(pts,[],[(0,1,3,2),(2,3,5,4)]);mesh.update()
        o=bpy.data.objects.new(tag+' swept blade',mesh);collection.objects.link(o);mesh.materials.append(alloy)
        o.modifiers.new('Plate thickness','SOLIDIFY').thickness=.055
for idx,x in enumerate((-8.65,0)): impeller(x,-9.75,f'Rotor {idx+1}')
publish_collection(collection, collection.objects[0], out / "publications")
# The third cassette rolls onto the service apron under an overhead gantry.
x=8.65
for side in (-1,1):
    xx=x+side*3.3
    block(collection, 'Runner',(xx,-12.8,.43),(.26,7.5,.22),alloy)
    for y in (-10.3,-15.9):
        block(collection, 'Runner foot',(xx,y,.2),(.62,.7,.4),steel)
for xx in (x-3.55,x+3.55):
    block(collection, 'Gantry leg',(xx,-16.4,4.0),(.34,.46,7.9),ochre)
    beam('Gantry knee',(xx,-16.4,6.5),(xx+(.95 if xx<x else -.95),-16.4,7.7),.21,ochre)
block(collection, 'Hoist girder',(x,-16.4,7.9),(7.65,.6,.53),ochre)
block(collection, 'Trolley',(x,-16.4,7.59),(1.0,.9,.45),steel)
for side in (-1,1):
    block(collection, 'Cassette guide',(x+side*2.92,-15.3,3.71),(.25,.6,6.4),blue)
    beam('Lift sling',(x,-16.4,7.39),(x+side*2.9,-15.3,6.9),.075,steel)
for z in (.65,6.92):block(collection, 'Cassette crossmember',(x,-15.3,z),(6.12,.64,.26),blue)
impeller(x,-15.45,'Extracted rotor')
label('Service marking','03   /   SERVICE',x-2.9,-16.72,7.78,.34,dark)
publish_collection(collection, collection.objects[0], out / "publications")
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Service Bay.blend'))
