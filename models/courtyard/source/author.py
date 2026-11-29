"""Direct, procedural OpenUSD authoring. Run successive construction steps once.

All units are metres, Z is up. Each finished layer and composed save is immutable.
No authored time samples. Only tools/engine.py may produce mechanism motion.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from pxr import Gf, Sdf, UsdGeom, UsdPhysics

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from models.mechanism import angular_drive, configure_body, disable_drive, physics_scene
from models.courtyard.source import geometry
from models.courtyard.source.geometry import beam, box, cylinder, mesh, sphere, tube, xform
from models.courtyard.source.site_assets import SiteAssets

P = json.loads(Path(__file__).with_name("parameters.json").read_text(encoding="utf-8"))


def rigid_body(stage, name, position, dimensions, com):
    path = "/World/Mechanism/" + name
    prim = xform(stage, path, position)
    configure_body(prim, P["body_masses_kg"][name], dimensions, com)
    prim.SetCustomDataByKey("motionRole", "only powered body" if name == "DriveYoke" else "passive constrained body")
    return path


def hinge(stage, name, body0, body1, p0, p1, limits=None):
    joint = UsdPhysics.RevoluteJoint.Define(stage, "/World/Joints/"+name)
    if body0:
        joint.CreateBody0Rel().SetTargets([Sdf.Path(body0)])
    joint.CreateBody1Rel().SetTargets([Sdf.Path(body1)])
    joint.CreateAxisAttr("X")
    joint.CreateLocalPos0Attr(Gf.Vec3f(*p0))
    joint.CreateLocalPos1Attr(Gf.Vec3f(*p1))
    joint.CreateLocalRot0Attr(Gf.Quatf(1))
    joint.CreateLocalRot1Attr(Gf.Quatf(1))
    joint.CreateCollisionEnabledAttr(False)
    joint.CreateJointEnabledAttr(True)
    if limits:
        joint.CreateLowerLimitAttr(limits[0])
        joint.CreateUpperLimitAttr(limits[1])
    else:
        joint.CreateLowerLimitAttr(-float("inf"))
        joint.CreateUpperLimitAttr(float("inf"))
    return joint


def spine(assets):
    assets.localize_kit()
    stage = assets.new_stage("layers/02_spine.usda")
    for side in [-1,1]:
        for i in range(8):
            prim = stage.OverridePrim(f"/World/Site/Bollards/B{side+1}_{i}")
            prim.GetReferences().ClearReferences()
            prim.GetReferences().AddReference("../assets/kit_v2.usda", "/World/Bollard")
    root = "/World/Spine"
    box(stage, root+"/ServiceBase", (0,12.8,.12), (27,6.6,.24), "lightConcrete")
    box(stage, root+"/ServiceVolume", (0,13.4,2.7), (25,5.6,5.4), "concrete")
    box(stage, root+"/Coping", (0,13.4,5.48), (25.6,6.1,.20), "silver")
    for i in range(13):
        x = -12+i*2
        box(stage, root+f"/Facade/Fins{i}", (x,10.53,3.3), (.065,.18,4.1), "steel")
        box(stage, root+f"/Clerestory/P{i}", (x,10.51,4.5), (1.88,.06,1.15), "glass")
    for bay, x in enumerate([-8,0,8]):
        box(stage, root+f"/Bay{bay}/Frame", (x,10.46,1.8), (5.5,.18,3.6), "graphite")
        for i in range(18):
            box(stage, root+f"/Bay{bay}/Shutter{i}", (x,10.33,.2+i*.18), (5.1,.08,.16), "steel")
        box(stage, root+f"/Bay{bay}/Header", (x,10.29,3.62), (5.6,.2,.25), "graphite")
        assets.label(stage, root+f"/Bay{bay}/Sign", ["01 / MACHINE", "02 / SERVICE", "03 / CONTROL"][bay], (x-2.35,10.17,3.49), .23)
    box(stage, root+"/Canopy", (0,9.87,5.18), (25.6,1.5,.14), "steel")
    for side in [-1,1]:
        p = root+f"/BearingTower{side+1}"
        x = side*13.3
        box(stage,p+"/Footing",(x,9.65,.3),(3.3,4.2,.6),"lightConcrete")
        box(stage,p+"/Pedestal",(x,9.7,4.45),(1.25,2.15,8.3),"concrete")
        for a in [-.72,.72]:
            box(stage,p+f"/Column{int((a+1)*10)}",(x+a,9.1,4.7),(.24,1.05,8.8),"steel")
        box(stage,p+"/Crown",(x,9.15,9.15),(2.4,2.0,.36),"silver")
        beam(stage,p+"/Buttress",(x,9.7,7.5),(x+side*2.4,13.5,.5),.8,.8,"lightConcrete")
        for z in [P["lower_pivot_z_m"], P["lower_pivot_z_m"]+P["pivot_spacing_m"]]:
            k = int(z*10)
            box(stage,p+f"/BearingBlock{k}",(x,9,z),(.6,1.25,1.25),"graphite")
            cylinder(stage,p+f"/BearingRim{k}",(x-side*.4,9,z),.58,.18,"silver","X")
            cylinder(stage,p+f"/BearingBore{k}",(x-side*.52,9,z),.30,.20,"graphite","X")
            for i in range(8):
                a = i*math.pi/4
                cylinder(stage,p+f"/CapScrew{k}_{i}",(x-side*.51,9+.46*math.sin(a),z+.46*math.cos(a)),.047,.09,"steel","X")
        assets.label(stage,p+"/TowerID",f"N{side+2}",(x-.4,8.58,6.3),.7,"graphite")
    # Catwalk stays north of the moving roof, with a complete stair flight.
    box(stage,root+"/Catwalk",(0,14.8,5.64),(25.7,1.6,.16),"graphite")
    assets.railing(stage,root+"/NorthRail",(-12.8,15.55,5.72),(12.8,15.55,5.72))
    for i in range(54):
        box(stage,root+f"/WalkGrating/G{i}",(-12.45+i*.47,14.8,5.74),(.035,1.5,.03),"silver")
    x0, y0, steps = -17.8, 7.8, 32
    for i in range(steps):
        y = y0+i*.27
        z = (i+1)*.175
        box(stage,root+f"/Stair/Tread{i}",(x0,y,z),(1.45,.29,.08),"silver")
    for x in [x0-.66,x0+.66]:
        beam(stage,root+f"/Stair/Stringer{str(x).replace('.','_').replace('-','m')}",(x,y0-.2,.1),(x,y0+8.5,5.6),.10,.24,"graphite")
        assets.railing(stage,root+f"/Stair/Rail{str(x).replace('.','_').replace('-','m')}",(x,y0,.18),(x,y0+8.37,5.6))
    box(stage,root+"/Stair/Landing",(-15.5,16.0,5.6),(6.0,1.4,.18),"graphite")
    assets.railing(stage,root+"/Stair/LandingRail",(-18.5,16.65,5.7),(-12.5,16.65,5.7))
    # Service wings and human-height fitout remain outside Court C01.
    for side in [-1,1]:
        p = root+f"/ServiceWing{side+1}"
        x = side*17.0
        box(stage,p+"/Plinth",(x,2.3,.22),(4.5,9.8,.44),"lightConcrete")
        box(stage,p+"/BackWall",(x+side*1.8,2.3,1.65),(.28,9.8,2.5),"concrete")
        for i in range(4):
            assets.reference(stage,p+f"/Cabinet{i}","Cabinet",(x, -.7+i*2.0,.44),rotate=-side*90)
        box(stage,p+"/Worktop",(x,-3.1,1.0),(3.6,.8,.12),"silver")
        for xx in [-1.4,1.4]:
            box(stage,p+f"/Leg{int((xx+2)*10)}",(x+xx,-3.1,.65),(.08,.6,.7),"graphite")
    for i in range(6):
        assets.reference(stage,root+f"/Benches/B{i}","Bench",(-18+i*7.2,20,0),rotate=180)
    # Tall ventilation stacks, conduits and roof equipment establish scale.
    for i,x in enumerate([-9,-5,5,9]):
        cylinder(stage,root+f"/Stack{i}",(x,13.5,6.75),.29,2.5,"silver")
        cylinder(stage,root+f"/StackCap{i}",(x,13.5,8.0),.43,.16,"graphite")
        box(stage,root+f"/AirUnit{i}",(x,12,5.98),(2.2,1.2,.8),"steel")
        for j in range(10):
            box(stage,root+f"/AirUnitGrille{i}_{j}",(x-.9+j*.2,11.39,5.98),(.06,.03,.65),"graphite")
    assets.label(stage,root+"/MainSign","NORTH LIFT",(-5.35,10.29,6.1),1.05,"white")
    box(stage,root+"/SignSupport",(0,10.4,6.75),(15,.18,2.0),"graphite")
    assets.label(stage,root+"/SubSign","COURTYARD / 01",(-4.1,10.28,5.97),.3,"blueLight")
    stage.GetRootLayer().Save()
    assets.compose("saves/02_spine.usda",["01_site.usda","02_spine.usda"],"02 | Bearing towers, north service spine and access")


def mechanism(assets):
    stage = assets.new_stage("layers/03_mechanism.usda")
    physics_scene(stage, P["gravity_m_s2"], P["fps"])
    rear, low, span, high = P["rear_y_m"], P["lower_pivot_z_m"], P["link_length_m"], P["lower_pivot_z_m"]+P["pivot_spacing_m"]
    yoke = rigid_body(stage,"DriveYoke",(0,rear,low),(26,span,.9),(0,-8,0))
    roof = rigid_body(stage,"Roof",(0,rear,high),(24.8,span,1.2),(0,-span/2,.1))
    wall = rigid_body(stage,"SouthWall",(0,rear-span,low),(24.8,.5,8),(0,0,4))
    # The orange lower link is a single U-shaped rigid yoke with two side trusses.
    cylinder(stage,yoke+"/TorqueShaft",(0,0,0),.24,27.5,"orange","X",collision=True)
    for side in [-1,1]:
        x = side*12.8
        p=yoke+f"/Arm{side+1}"
        box(stage,p+"/CollisionChord",(x,-span/2,0),(.3,span,.32),"orange",collision=True)
        for i,z in enumerate([-.30,.30]):
            beam(stage,p+f"/Chord{i}",(x,0,z),(x,-span,z),.22,.20,"orange")
        for i in range(12):
            y=-i*span/12
            y1=-(i+1)*span/12
            beam(stage,p+f"/Diagonal{i}",(x,y,(-1)**i*.30),(x,y1,-(-1)**i*.30),.10,.13,"orange")
            box(stage,p+f"/Web{i}",(x,y,0),(.31,.16,.64),"orange")
            for j,z in enumerate([-.22,.22]):
                cylinder(stage,p+f"/Rivet{i}_{j}",(x+side*.17,y,z),.038,.025,"silver","X")
        for i,y in enumerate([0,-span]):
            assets.pin(stage,p+f"/Pin{i}",(x,y,0),.26,.9)
    # One exposed driven reduction disc and one stationary motor housing.
    cylinder(stage,yoke+"/DriveDisc",(14.05,0,0),.64,.24,"orange","X")
    cylinder(stage,yoke+"/DiscHub",(14.23,0,0),.24,.2,"silver","X")
    for i in range(24):
        a=2*math.pi*i/24
        box(stage,yoke+f"/GearTeeth/T{i}",(14.05,.65*math.sin(a),.65*math.cos(a)),(.24,.13,.13),"orange",Gf.Rotation(Gf.Vec3d(1,0,0),-math.degrees(a)))
    for i in range(8):
        a=i*math.pi/4
        cylinder(stage,yoke+f"/DiscBolt{i}",(14.19,.43*math.sin(a),.43*math.cos(a)),.045,.035,"graphite","X")
    static="/World/DriveStation"
    box(stage,static+"/Plinth",(15.5,rear,.2),(2.1,2.5,.4),"lightConcrete")
    cylinder(stage,static+"/Stator",(15.5,rear,low),.49,1.6,"graphite","X")
    for i in range(12):
        cylinder(stage,static+f"/CoolingRing{i}",(14.85+i*.12,rear,low),.52,.035,"steel","X")
    cylinder(stage,static+"/EndBell",(16.35,rear,low),.43,.2,"silver","X")
    box(stage,static+"/ElectricalBox",(16.5,rear+1.3,1.1),(1.1,.6,1.8),"graphite")
    assets.label(stage,static+"/ID","M01",(16.05,rear+.98,1.1),.32,"orange")
    # Roof has longitudinal edge girders and seven transverse Warren trusses.
    box(stage,roof+"/WeatherDeck",(0,-span/2,.28),(24.7,span,.12),"steel",collision=True)
    for side in [-1,1]:
        x=side*12.25
        box(stage,roof+f"/EdgeGirder{side+1}",(x,-span/2,0),(.30,span,1.05),"blue")
        for i,y in enumerate([0,-span]):
            assets.pin(stage,roof+f"/Bearing{side+1}_{i}",(side*12.8,y,0),.28,1.1)
    for j in range(7):
        y=-j*span/6
        p=roof+f"/RoofTrusses/T{j}"
        for i,z in enumerate([-.50,.12]):
            beam(stage,p+f"/Chord{i}",(-12,y,z),(12,y,z),.16,.16,"silver")
        for i in range(12):
            x=-12+i*2
            beam(stage,p+f"/Web{i}",(x,y,-.50 if i%2==0 else .12),(x+2,y,.12 if i%2==0 else -.50),.09,.09,"steel")
        for i in range(4):
            box(stage,p+f"/Light{i}",(-9+i*6,y,-.61),(3.5,.10,.065),"lamp")
    for i in range(8):
        x=-10.5+i*3
        for j in range(6):
            y=-1.5-j*3
            box(stage,roof+f"/RoofPanels/P{i}_{j}",(x,y,.39),(2.94,2.94,.08),"silver" if i%3 else "lightConcrete")
            # Raised folded roof lights read as a repeated sawtooth rhythm.
            if i in [1,3,5,7]:
                p=roof+f"/RoofLights/L{i}_{j}"
                points=[(x-.75,y-1.2,.46),(x+.75,y-1.2,.46),(x+.75,y+1.2,.46),(x-.75,y+1.2,.46),(x-.75,y+1.2,.91),(x+.75,y+1.2,.91)]
                mesh(stage,p+"/Glazing",points,[[0,1,5,4]],"glass")
                mesh(stage,p+"/Cheeks",points,[[0,4,3],[1,2,5],[2,3,4,5]],"steel")
                beam(stage,p+"/Top",points[4],points[5],.045,.045,"silver")
    cylinder(stage,roof+"/RearHingeShaft",(0,0,0),.22,27.5,"blue","X")
    cylinder(stage,roof+"/FrontHingeShaft",(0,-span,0),.20,26.8,"blue","X")
    # South wall is the upright passive coupler, with a steel and blue facade.
    box(stage,wall+"/WallCore",(0,0,3.7),(24.5,.18,8.0),"graphite",collision=True)
    for i in range(9):
        x=-12+i*3
        box(stage,wall+f"/Mullion{i}",(x,0,3.7),(.14,.45,8.0),"blue")
    for j,z in enumerate([-.3,1.2,3.4,5.7,8]):
        box(stage,wall+f"/Rail{j}",(0,0,z),(24.8,.4,.15),"blue")
    for i in range(8):
        x=-10.5+i*3
        for j in range(3):
            z=1.7+j*2.2
            box(stage,wall+f"/Infill/P{i}_{j}",(x,-.14,z),(2.82,.1,2.02),"glass" if j==1 else "steel")
        for j in range(8):
            box(stage,wall+f"/Vent{i}_{j}",(x,-.26,.1+j*.14),(2.78,.12,.055),"blueLight")
        beam(stage,wall+f"/Brace{i}",(x-1.38,-.24,1.2),(x+1.38,-.24,7.8),.075,.09,"blue")
    for side in [-1,1]:
        for i,z in enumerate([0,8]):
            assets.pin(stage,wall+f"/CouplerPins/P{side+1}_{i}",(side*12.8,0,z),.28,1.0,"blue")
        box(stage,wall+f"/CouplerPost{side+1}",(side*12.8,0,4),(.34,.46,8.2),"blue")
    box(stage,wall+"/SignBand",(0,-.29,6.9),(23.6,.08,1.45),"blue")
    assets.label(stage,wall+"/Title","COURTYARD",(-7.15,-.34,6.62),.97,"white")
    assets.label(stage,wall+"/SubTitle","NORTH LIFT / 01",(-4.25,-.34,6.28),.32,"blueLight")
    assets.label(stage,wall+"/Number","01",(9.1,-.35,6.54),.95,"white")
    # Closed loop. Ground is the fourth link. Only this first hinge has a drive.
    drive_hinge=hinge(stage,"M01_GroundToYoke",None,yoke,(0,rear,low),(0,0,0),(-80,0))
    hinge(stage,"J02_GroundToRoof",None,roof,(0,rear,high),(0,0,0),(-85,5))
    hinge(stage,"J03_YokeToWall",yoke,wall,(0,-span,0),(0,0,0))
    hinge(stage,"J04_RoofToWall",roof,wall,(0,-span,0),(0,0,8))
    angular_drive(drive_hinge, P)
    stage.GetRootLayer().Save()
    layers=["01_site.usda","02_spine.usda","03_mechanism.usda"]
    assets.compose("saves/03_four_bar.usda",layers,"03 | Complete four-bar roof and south enclosure")
    assets.compose("candidates/candidate_001.usda",layers,"Initial authored and evaluated mechanism candidate")


def make_figure(assets):
    stage=assets.new_stage("assets/technician.usda")
    root="/World"
    stage.GetDefaultPrim().SetCustomDataByKey("height_m",1.80)
    for side in [-1,1]:
        x=side*.105
        box(stage,root+f"/Boot{side+1}",(x,.045,.09),(.14,.29,.18),"graphite")
        tube(stage,root+f"/Shin{side+1}",(x,0,.16),(x,-.03,.52),.073,"steel")
        tube(stage,root+f"/Thigh{side+1}",(x,-.03,.52),(side*.09,0,.91),.095,"steel")
    sphere(stage,root+"/Hip",(0,0,.94),(.21,.13,.17),"graphite")
    sphere(stage,root+"/Jacket",(0,0,1.2),(.25,.155,.32),"steel")
    box(stage,root+"/ReflectiveBand",(0,-.151,1.18),(.40,.025,.055),"white")
    for side in [-1,1]:
        shoulder=(side*.23,0,1.4)
        elbow=(side*.32,-.08,1.15)
        hand=(side*.25,-.28,1.12)
        tube(stage,root+f"/UpperArm{side+1}",shoulder,elbow,.073,"steel")
        tube(stage,root+f"/Forearm{side+1}",elbow,hand,.061,"steel")
        sphere(stage,root+f"/Glove{side+1}",hand,(.065,.055,.055),"graphite")
    cylinder(stage,root+"/Neck",(0,0,1.50),.065,.13,"graphite")
    sphere(stage,root+"/Head",(0,0,1.64),(.105,.10,.13),"lightConcrete")
    sphere(stage,root+"/Helmet",(0,0,1.73),(.135,.13,.07),"orange")
    cylinder(stage,root+"/HelmetRim",(0,0,1.71),.15,.025,"orange")
    box(stage,root+"/Tablet",(0,-.30,1.10),(.33,.04,.22),"graphite",Gf.Rotation(Gf.Vec3d(1,0,0),-15))
    stage.GetRootLayer().Save()


def detail(assets):
    assets.make_vehicle()
    make_figure(assets)
    stage=assets.new_stage("layers/04_detail.usda")
    for name,asset,pos,angle in [
        ("ProvingMule","proving_mule.usda",(-6.4,-14.3,0),-16),
        ("Technician","technician.usda",(-9.2,-11.7,0),-25),
        ("Observer","technician.usda",(16.7,-4.6,.44),130),
    ]:
        prim=xform(stage,"/World/Scale/"+name,pos,Gf.Rotation(Gf.Vec3d(0,0,1),angle))
        prim.GetReferences().AddReference("../assets/"+asset,"/World")
        prim.SetInstanceable(True)
    root="/World/Details"
    # Covered service benches, folded neutral canopies and slender columns.
    for side in [-1,1]:
        p=root+f"/WingCanopy{side+1}"
        x=side*17.0
        box(stage,p+"/Roof",(x,2,3.7),(4.5,10.4,.14),"steel")
        for i,y in enumerate([-3,2,7]):
            for j,xx in enumerate([x-1.9,x+1.9]):
                box(stage,p+f"/Post{i}_{j}",(xx,y,2.04),(.10,.14,3.35),"graphite")
            box(stage,p+f"/UndersideLight{i}",(x,y,3.58),(2.8,.1,.06),"lamp")
        assets.label(stage,p+"/BayName","FABRICATION" if side<0 else "INSTRUMENTS",(x-1.9,-3.23,3.42),.30,"graphite")
        for i in range(4):
            cylinder(stage,p+f"/AirBottle{i}",(x-1.0+i*.65,6.4,1.15),.20,1.4,"steel")
            sphere(stage,p+f"/BottleTop{i}",(x-1.0+i*.65,6.4,1.85),(.20,.20,.18),"steel")
            cylinder(stage,p+f"/Valve{i}",(x-1.0+i*.65,6.4,2.05),.06,.15,"blue")
        for i in range(5):
            box(stage,p+f"/PartsBin{i}",(x-1.3+i*.62,-3.1,1.23),(.5,.5,.35),"blue" if i%2 else "steel")
    for i,(x,y) in enumerate([(-23,-17),(23,-17),(-23,15),(23,15)]):
        p=root+f"/LightMast{i}"
        box(stage,p+"/Base",(x,y,.12),(.75,.75,.24),"lightConcrete")
        cylinder(stage,p+"/Pole",(x,y,4.1),.09,8.0,"graphite")
        box(stage,p+"/Crossarm",(x,y,8.15),(2.1,.14,.14),"silver")
        for j in [-1,1]:
            box(stage,p+f"/Head{j+1}",(x+j*.75,y,8.1),(.65,.5,.2),"graphite")
            box(stage,p+f"/Lens{j+1}",(x+j*.75,y,7.99),(.58,.43,.02),"lamp")
    # Native mesh leaves, stones and planted perimeter beds.
    rng=np.random.default_rng(41)
    for i,x in enumerate([-23.8,23.8]):
        box(stage,root+f"/Planter{i}/Curb",(x,0,.22),(1.8,24,.44),"lightConcrete")
        box(stage,root+f"/Planter{i}/Soil",(x,0,.45),(1.55,23.7,.04),"soil")
        for j in range(28):
            cx=x+rng.uniform(-.5,.5)
            cy=-11.2+j*.82
            pts=[]
            fs=[]
            for k in range(8):
                a=k*math.pi/4+rng.uniform(-.2,.2)
                h=rng.uniform(.3,.7)
                n=len(pts)
                pts.extend([(cx-.035*math.sin(a),cy+.035*math.cos(a),.47),(cx+.035*math.sin(a),cy-.035*math.cos(a),.47),(cx+.32*math.cos(a),cy+.32*math.sin(a),.47+h)])
                fs.append([n,n+1,n+2])
            mesh(stage,root+f"/Planter{i}/Tuft{j}",pts,fs,"plant")
    # Four-bar diagram is a static etched plate at human reading height.
    p=root+"/MechanismPlate"
    box(stage,p+"/Stand",(15.8,-12,1.1),(4.9,.18,2.2),"graphite")
    for i,x in enumerate([13.6,18.0]):
        box(stage,p+f"/Leg{i}",(x,-12,.6),(.10,.18,1.2),"silver")
    assets.label(stage,p+"/Title","NORTH LIFT",(13.65,-12.10,1.82),.35)
    assets.label(stage,p+"/Input","M01 INPUT",(15.8,-12.105,1.37),.20,"orange")
    assets.label(stage,p+"/Roof","J02 ROOF",(15.8,-12.105,1.06),.20,"blueLight")
    assets.label(stage,p+"/Wall","J03 WALL",(15.8,-12.105,.75),.20,"blueLight")
    assets.label(stage,p+"/Court","C01 COURT",(15.8,-12.105,.44),.20,"white")
    for i,(a,b,mat) in enumerate([
        ((13.9,-12.13,.55),(15.25,-12.13,.55),"orange"),
        ((13.9,-12.13,1.4),(15.25,-12.13,1.4),"blue"),
        ((13.9,-12.13,.55),(13.9,-12.13,1.4),"blue"),
        ((15.25,-12.13,.55),(15.25,-12.13,1.4),"steel"),
    ]):
        tube(stage,p+f"/Diagram/Link{i}",a,b,.025,mat)
    for i,(x,z) in enumerate([(13.9,.55),(15.25,.55),(13.9,1.4),(15.25,1.4)]):
        cylinder(stage,p+f"/Diagram/Pin{i}",(x,-12.15,z),.06,.04,"silver","Y")
    # Numeric motion marks are fixed at the drive bearing, no animation.
    for i,angle in enumerate(range(0,81,10)):
        a=math.radians(angle)
        y=9-1.1*math.cos(a)
        z=.7+1.1*math.sin(a)
        cylinder(stage,root+f"/DriveIndex/Mark{i}",(14.32,y,z),.025,.02,"white","X")
    for side in [-1,1]:
        for i in range(14):
            box(stage,root+f"/SweepMarks/S{side+1}_{i}",(side*12.0,-8.5+i*1.2,.027),(.40,.16,.012),"orange")
    assets.label(stage,root+"/WestWalk","SERVICE WALK",(-20.0,-10.5,.035),.5,"white",plane="XY")
    assets.label(stage,root+"/CourtSize","20 X 12 M",(3.2,3.1,.035),.43,"white",plane="XY")
    # Roof details remain children of the recorded rigid frame.
    for side in [-1,1]:
        path=f"/World/Mechanism/Roof/EdgePlaque{side+1}"
        box(stage,path+"/Plate",(side*10.5,-18.08,-.06),(2.9,.07,.55),"graphite")
        assets.label(stage,path+"/ID","J02 / ROOF",(side*10.5-1.3,-18.12,-.19),.28,"blueLight")
    stage.GetRootLayer().Save()
    layers=["01_site.usda","02_spine.usda","03_mechanism.usda","04_detail.usda"]
    assets.compose("saves/04_workshop.usda",layers,"04 | Proving mule, technicians, workshop fitout and site detail")
    assets.compose("candidates/candidate_002.usda",layers,"Complete detailed workshop candidate")
    control=assets.new_stage("candidates/candidate_002_motor_disabled.usda")
    control.GetRootLayer().subLayerPaths=["./candidate_002.usda"]
    disable_drive(control, "/World/Joints/M01_GroundToYoke")
    control.GetRootLayer().documentation="Otherwise identical control. Only M01 stiffness, damping and maxForce are zero."
    control.GetRootLayer().Save()


STEPS = {"site": SiteAssets.site, "spine": spine, "mechanism": mechanism, "detail": detail}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=STEPS)
    parser.add_argument("--out", type=Path, required=True, help="generated scene directory")
    args = parser.parse_args()
    assets = SiteAssets(args.out.resolve(), geometry)
    STEPS[args.step](assets)


if __name__ == "__main__":
    main()
