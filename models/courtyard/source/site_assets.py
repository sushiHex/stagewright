"""Procedural site assets shared by the courtyard and inspection hall."""
import math

import numpy as np
from pxr import Gf, Sdf, Usd, UsdGeom, UsdLux

COLORS = {
    "concrete": ((0.43, 0.48, 0.52), 0.9, 0.0),
    "lightConcrete": ((0.66, 0.70, 0.72), 0.85, 0.0),
    "darkConcrete": ((0.20, 0.25, 0.29), 0.92, 0.0),
    "steel": ((0.49, 0.58, 0.64), 0.38, 0.7),
    "silver": ((0.73, 0.80, 0.83), 0.28, 0.8),
    "graphite": ((0.065, 0.09, 0.12), 0.52, 0.45),
    "orange": ((0.95, 0.22, 0.035), 0.32, 0.45),
    "blue": ((0.035, 0.25, 0.70), 0.32, 0.45),
    "blueLight": ((0.14, 0.52, 0.88), 0.32, 0.4),
    "white": ((0.86, 0.90, 0.88), 0.6, 0.1),
    "rubber": ((0.018, 0.026, 0.035), 0.84, 0.0),
    "glass": ((0.10, 0.26, 0.33), 0.12, 0.65),
    "lamp": ((0.80, 0.90, 1.0), 0.25, 0.2),
    "amber": ((1.0, 0.41, 0.06), 0.35, 0.1),
    "soil": ((0.16, 0.19, 0.18), 1.0, 0.0),
    "plant": ((0.23, 0.31, 0.26), 0.95, 0.0),
}


# Original compact technical lettering, no font assets.
FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "10000", "11110", "00001", "00001", "11110"],
    "6": ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "/": ["00001", "00001", "00010", "00100", "01000", "10000", "10000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "00110", "00110"],
}


# Retain row-major order so the authored face and vertex indices stay stable.
GLYPH_CELLS = {
    char: [(col, 6 - row) for row, line in enumerate(rows)
           for col, pixel in enumerate(line) if pixel == "1"]
    for char, rows in FONT.items()
}


def label_geometry(text, origin, height, plane):
    cell = height / 7
    ink = .88 * cell
    ox, oy, oz = origin
    points, faces = [], []
    for i, char in enumerate(text.upper()):
        for col, row in GLYPH_CELLS.get(char, ()):
            x = ox + (i * 6 + col) * cell
            k = len(points)
            if plane == "XY":
                y = oy + row * cell
                points.extend(((x, y, oz), (x + ink, y, oz),
                               (x + ink, y + ink, oz), (x, y + ink, oz)))
            else:
                z = oz + row * cell
                points.extend(((x, oy, z), (x + ink, oy, z),
                               (x + ink, oy, z + ink), (x, oy, z + ink)))
            faces.append([k, k+1, k+2, k+3])
    return points, faces


def cameras(stage):
    for name, eye, target, focal in [
        ("Wide", (52, -65, 40), (0, 0, 10), 43),
        ("South", (0, -66, 22), (0, 1, 12), 43),
        ("Linkage", (56, -4, 21), (0, 0, 11), 44),
        ("Human", (-24, -28, 5.5), (-3, 2, 5), 30),
    ]:
        cam = UsdGeom.Camera.Define(stage, "/World/Cameras/" + name)
        matrix = Gf.Matrix4d().SetLookAt(Gf.Vec3d(*eye), Gf.Vec3d(*target), Gf.Vec3d(0, 0, 1)).GetInverse()
        cam.AddTransformOp().Set(matrix)
        cam.CreateFocalLengthAttr(focal)
        cam.CreateHorizontalApertureAttr(36)
        cam.CreateVerticalApertureAttr(24)
        cam.CreateClippingRangeAttr(Gf.Vec2f(.1, 1000))
    light = UsdLux.DistantLight.Define(stage, "/World/Lighting/Sun")
    light.CreateIntensityAttr(2300)
    light.CreateAngleAttr(1.5)
    light.AddRotateXYZOp().Set(Gf.Vec3f(30, -26, -32))
    dome = UsdLux.DomeLight.Define(stage, "/World/Lighting/Fill")
    dome.CreateIntensityAttr(450)
    dome.CreateColorAttr(Gf.Vec3f(.73, .84, 1.0))


class SiteAssets:
    def __init__(self, root, geometry):
        self.root = root
        self.geometry = geometry

    def new_stage(self, path):
        return self.geometry.stage_at(self.root / path)

    def ribbon(self, stage, path, points, width, mat):
        vertices, faces = [], []
        for a, b in zip(points[:-1], points[1:]):
            a, b = np.array(a, float), np.array(b, float)
            v = b - a
            n = np.array([-v[1], v[0], 0.0])
            n *= width / (2 * np.linalg.norm(n))
            k = len(vertices)
            vertices.extend([a + n, a - n, b - n, b + n])
            faces.append([k, k+1, k+2, k+3])
        return self.geometry.mesh(stage, path, [tuple(v) for v in vertices], faces, mat)

    def label(self, stage, path, text, origin, height, mat="white", plane="XZ"):
        points, faces = label_geometry(text, origin, height, plane)
        prim = self.geometry.mesh(stage, path, points, faces, mat)
        prim.SetCustomDataByKey("text", text)
        return prim

    def reference(self, stage, path, asset, pos=(0, 0, 0), rotate=0, scale=None):
        prim = self.geometry.xform(stage, path, pos, Gf.Rotation(Gf.Vec3d(0, 0, 1), rotate))
        kit = "kit_v2.usda" if (self.root / "assets/kit_v2.usda").exists() else "kit.usda"
        prim.GetReferences().AddReference("../assets/" + kit, "/World/" + asset)
        if scale is not None:
            UsdGeom.Xformable(prim).AddScaleOp().Set(Gf.Vec3f(*scale))
        prim.SetInstanceable(True)
        return prim

    def make_kit(self):
        stage = self.new_stage("assets/kit.usda")
        for key in COLORS:
            self.geometry.material(stage, key)
        # Assets bind materials through the shared world palette when referenced.
        root = "/World/Bollard"
        self.geometry.xform(stage, root)
        self.geometry.cylinder(stage, root+"/Foot", (0, 0, .035), .24, .07, "graphite")
        self.geometry.cylinder(stage, root+"/Post", (0, 0, .52), .10, .96, "steel")
        self.geometry.cylinder(stage, root+"/Band", (0, 0, .83), .105, .13, "white")
        self.geometry.cylinder(stage, root+"/Cap", (0, 0, 1.02), .11, .045, "orange")
        root = "/World/Bolt"
        self.geometry.xform(stage, root)
        self.geometry.cylinder(stage, root+"/Washer", (0, 0, 0), .06, .016, "silver")
        self.geometry.cylinder(stage, root+"/Head", (0, 0, .024), .04, .036, "graphite")
        root = "/World/Bench"
        self.geometry.xform(stage, root)
        for i in range(5):
            self.geometry.box(stage, root+f"/Slat{i}", (0, -.23+i*.115, .48), (2.0, .09, .07), "silver")
        for i, x in enumerate([-.72, .72]):
            self.geometry.box(stage, root+f"/Leg{i}", (x, 0, .23), (.09, .46, .46), "graphite")
        root = "/World/Cabinet"
        self.geometry.xform(stage, root)
        self.geometry.box(stage, root+"/Case", (0, 0, .95), (1.1, .55, 1.9), "steel")
        self.geometry.box(stage, root+"/Door", (0, -.285, 1.0), (1.0, .035, 1.7), "graphite")
        self.geometry.box(stage, root+"/Stripe", (0, -.31, 1.72), (1.0, .014, .08), "blue")
        self.geometry.box(stage, root+"/Handle", (.36, -.34, .95), (.028, .04, .22), "silver")
        for i in range(6):
            self.geometry.box(stage, root+f"/Vent{i}", (0, -.313, .3+i*.055), (.75, .012, .012), "silver")
        stage.GetRootLayer().Save()

    def site(self):
        self.make_kit()
        stage = self.new_stage("layers/01_site.usda")
        for key in COLORS:
            self.geometry.material(stage, key)
        root = "/World/Site"
        self.geometry.box(stage, root+"/Terrain", (0, 0, -.75), (76, 66, 1), "darkConcrete")
        self.geometry.box(stage, root+"/Plinth", (0, 0, -.31), (53, 46, .6), "lightConcrete", collision=True)
        self.geometry.box(stage, root+"/CourtBed", (0, 0, -.10), (27, 20, .2), "darkConcrete")
        # Deliberately broad paved joints, distinct from painted court outlines.
        for i in range(9):
            for j in range(7):
                x, y = -24+i*6, -20+j*6
                self.geometry.box(stage, root+f"/Paving/P{i}_{j}", (x, y, -.033), (5.97, 5.97, .06),
                    "concrete" if (i+j)%4 else "lightConcrete")
        self.geometry.box(stage, root+"/CourtFinish", (0, -.5, -.013), (25.6, 19, .026), "darkConcrete")
        for s in [-1, 1]:
            self.geometry.box(stage, root+f"/Drain{s+1}", (s*13.35, -1, .01), (.25, 24, .02), "graphite")
            for n in range(96):
                self.geometry.box(stage, root+f"/Grates{s+1}/G{n}", (s*13.35, -12.8+n*.25, .026), (.23, .025, .024), "silver")
        mark = "/World/Markings"
        self.ribbon(stage, mark+"/CourtC01", [(-10,-8,.023),(10,-8,.023),(10,4,.023),(-10,4,.023),(-10,-8,.023)], .10, "white")
        for x in [-4,4]:
            self.ribbon(stage, mark+f"/Entry{x+4}", [(x,-22,.025),(x,-8,.025)], .14, "white")
        for i in range(7):
            self.geometry.box(stage, mark+f"/CenterDash{i}", (0, -21+i*1.8, .027), (.09, .75, .012), "white")
        for i in range(12):
            self.geometry.box(stage, mark+f"/Station{i}", (-10.45, -7.5+i, .027), (.35, .035, .012), "blueLight")
        for i, radius in enumerate([3, 5.5, 8]):
            points = [(radius*math.cos(t), -2+radius*math.sin(t), .024) for t in np.linspace(0,2*math.pi,129)]
            self.ribbon(stage, mark+f"/TurningCircle{i}", points, .045, "concrete")
        self.label(stage, mark+"/C01", "C01", (-8.7, -7, .035), .9, plane="XY")
        self.label(stage, mark+"/Approach", "PROVING COURT", (-7, -20.5, .035), .95, plane="XY")
        self.label(stage, mark+"/Entry", "01 / NORTH", (5.7, -14, .035), .52, plane="XY")
        for side in [-1, 1]:
            for i in range(8):
                self.reference(stage, root+f"/Bollards/B{side+1}_{i}", "Bollard", (side*21, -19+i*4.5, 0))
            for i in range(3):
                self.geometry.box(stage, root+f"/Terrace{side+1}_{i}", (side*(26.8+i*.38), 2, -.13-i*.14), (.75, 39, .22), "lightConcrete")
        for i in range(8):
            self.geometry.box(stage, root+f"/ApronJoints{i}", (0,-22-i*1.3,-.23), (16,.025,.04), "graphite")
        cameras(stage)
        stage.GetRootLayer().Save()
        self.compose("saves/01_ground.usda", ["01_site.usda"], "01 | Court foundations and proving marks")

    def compose(self, path, layers, description):
        stage = self.new_stage(path)
        stage.GetRootLayer().subLayerPaths = ["../layers/"+layer for layer in reversed(layers)]
        stage.GetRootLayer().customLayerData = {"constructionStep": description, "preferredCamera": "/World/Cameras/Wide"}
        stage.GetRootLayer().Save()

    def localize_kit(self):
        """Keep material targets inside each referenced asset's namespace."""
        dest = self.root / "assets/kit_v2.usda"
        if dest.exists():
            raise FileExistsError(dest)
        original = Sdf.Layer.FindOrOpen(str(self.root / "assets/kit.usda"))
        layer = Sdf.Layer.CreateNew(str(dest))
        layer.TransferContent(original)
        stage = Usd.Stage.Open(layer)
        for component in ["Bollard", "Bolt", "Bench", "Cabinet"]:
            root = "/World/" + component
            Sdf.CopySpec(layer, Sdf.Path("/World/Looks"), layer, Sdf.Path(root + "/Looks"))
            for prim in list(Usd.PrimRange(stage.GetPrimAtPath(root))):
                rel = prim.GetRelationship("material:binding")
                if rel and rel.GetTargets():
                    name = rel.GetTargets()[0].name
                    rel.SetTargets([Sdf.Path(root + "/Looks/" + name)])
        layer.Save()

    def use_local_kit(self, stage):
        """Over the site save, point each bollard at the localized kit."""
        for side in (-1, 1):
            for i in range(8):
                prim = stage.OverridePrim(f"/World/Site/Bollards/B{side+1}_{i}")
                prim.GetReferences().AddReference("../assets/kit_v2.usda", "/World/Bollard")

    def railing(self, stage, path, a, b, height=1.1):
        a, b = np.array(a, float), np.array(b, float)
        count = max(1, math.ceil(np.linalg.norm(b-a)/1.5))
        for i, t in enumerate(np.linspace(0,1,count+1)):
            p = a*(1-t)+b*t
            self.geometry.tube(stage, path+f"/Post{i}", p, p+[0,0,height], .025, "silver")
        for i, h in enumerate([.5,height]):
            self.geometry.tube(stage, path+f"/Rail{i}", a+[0,0,h], b+[0,0,h], .025, "silver")
        self.geometry.beam(stage, path+"/Toe", a+[0,0,.1], b+[0,0,.1], .04, .15, "graphite")

    def pin(self, stage, path, pos, radius=.25, length=1.0, mat="silver"):
        self.geometry.cylinder(stage,path+"/Axle",pos,radius,length,mat,"X")
        for i,s in enumerate([-1,1]):
            x,y,z=pos
            self.geometry.cylinder(stage,path+f"/Cap{i}",(x+s*length*.5,y,z),radius*1.65,.08,"graphite","X")
            self.geometry.cylinder(stage,path+f"/Center{i}",(x+s*(length*.5+.05),y,z),radius*.6,.05,"silver","X")
            for n in range(6):
                a=n*math.pi/3
                self.geometry.cylinder(stage,path+f"/Fastener{i}_{n}",(x+s*(length*.5+.05),y+radius*1.24*math.sin(a),z+radius*1.24*math.cos(a)),.034,.05,"silver","X")

    def make_vehicle(self):
        stage=self.new_stage("assets/proving_mule.usda")
        root="/World"
        stage.GetDefaultPrim().SetCustomDataByKey("design", "Original procedural electric proving mule. 5.1 m long, 2.6 m wide, 1.85 m high.")
        # The faceted body is authored as sections, without imported mesh data.
        sections=[(-2.5,.78,.48,.73),(-1.9,1.04,.43,.92),(-.8,1.02,.46,1.03),(1.0,1.01,.45,.97),(2.25,.92,.45,.78),(2.55,.62,.52,.65)]
        points=[]
        for y,w,b,t in sections:
            points.extend([(-w,y,b),(w,y,b),(w,y,t),(-w,y,t)])
        faces=[[3,2,1,0]]
        for i in range(len(sections)-1):
            for j in range(4):
                faces.append([4*i+j,4*i+(j+1)%4,4*(i+1)+(j+1)%4,4*(i+1)+j])
        faces.append([20,21,22,23])
        self.geometry.mesh(stage,root+"/Body",points,faces,"silver")
        self.geometry.box(stage,root+"/BatteryTray",(0,0,.48),(1.70,3.8,.22),"graphite")
        self.geometry.box(stage,root+"/NoseStripe",(0,1.72,.85),(.30,1.04,.025),"graphite")
        # Wedge canopy, clear silhouettes and recessed glass.
        glass=[(-.76,-1.05,1.0),(.76,-1.05,1.0),(.68,-.65,1.70),(-.68,-.65,1.70),(-.66,.55,1.70),(.66,.55,1.70),(.80,1.20,1.0),(-.80,1.20,1.0)]
        self.geometry.mesh(stage,root+"/Canopy",glass,[[0,1,2,3],[3,2,5,4],[4,5,6,7],[0,3,4,7],[1,6,5,2]],"glass")
        for i,(a,b) in enumerate([(glass[0],glass[3]),(glass[1],glass[2]),(glass[4],glass[7]),(glass[5],glass[6]),(glass[3],glass[4]),(glass[2],glass[5])]):
            self.geometry.tube(stage,root+f"/RollStructure/R{i}",a,b,.045,"graphite")
        self.geometry.box(stage,root+"/Roof",(0,-.05,1.72),(1.40,1.25,.055),"silver")
        self.geometry.cylinder(stage,root+"/Sensor",(0,-.3,1.82),.13,.14,"graphite")
        self.geometry.cylinder(stage,root+"/SensorBand",(0,-.3,1.85),.135,.045,"blueLight")
        for side in [-1,1]:
            self.geometry.box(stage,root+f"/Sill{side+1}",(side*1.03,0,.55),(.12,2.3,.20),"graphite")
            self.geometry.box(stage,root+f"/DoorHandle{side+1}",(side*.99,-.48,1.02),(.04,.23,.035),"graphite")
            self.geometry.tube(stage,root+f"/MirrorArm{side+1}",(side*.78,.75,1.22),(side*1.17,.72,1.25),.025,"graphite")
            self.geometry.box(stage,root+f"/Mirror{side+1}",(side*1.2,.72,1.27),(.17,.24,.12),"silver")
            for front,y in enumerate([-1.62,1.62]):
                p=root+f"/Wheels/W{side+1}_{front}"
                x=side*1.13
                # Tire with an actual hollow radial profile.
                pts=[]
                profile=[(-.18,.30),(-.18,.41),(-.12,.48),(.12,.48),(.18,.41),(.18,.30)]
                for dx,r in profile:
                    for i in range(48):
                        a=i*math.pi/24
                        pts.append((x+dx,y+r*math.cos(a),.49+r*math.sin(a)))
                faces=[]
                for j in range(len(profile)):
                    for i in range(48):
                        faces.append([j*48+i,j*48+(i+1)%48,((j+1)%len(profile))*48+(i+1)%48,((j+1)%len(profile))*48+i])
                self.geometry.mesh(stage,p+"/Tire",pts,faces,"rubber")
                self.geometry.cylinder(stage,p+"/Wheel",(x,y,.49),.30,.27,"graphite","X")
                self.geometry.cylinder(stage,p+"/Brake",(x+side*.14,y,.49),.235,.025,"steel","X")
                self.geometry.cylinder(stage,p+"/Hub",(x+side*.19,y,.49),.095,.065,"orange","X")
                for i in range(6):
                    a=i*math.pi/3
                    self.geometry.tube(stage,p+f"/Spoke{i}",(x+side*.18,y+.085*math.cos(a),.49+.085*math.sin(a)),(x+side*.18,y+.285*math.cos(a+.15),.49+.285*math.sin(a+.15)),.026,"silver")
                for i in range(36):
                    a=i*math.pi/18
                    self.geometry.box(stage,p+f"/Tread{i}",(x,y+.48*math.sin(a),.49+.48*math.cos(a)),(.24,.035,.028),"rubber",Gf.Rotation(Gf.Vec3d(1,0,0),-math.degrees(a)))
                self.geometry.tube(stage,p+"/UpperWishbone",(side*.60,y-.28,.70),(x,y,.55),.035,"steel")
                self.geometry.tube(stage,p+"/LowerWishbone",(side*.55,y+.25,.42),(x,y,.49),.040,"steel")
                # Thin over-wheel fender leaves the tire and suspension legible.
                pts=[]
                for xx in [x-.22,x+.22]:
                    for a in np.linspace(.15,math.pi-.15,25):
                        pts.append((xx,y+.57*math.cos(a),.49+.57*math.sin(a)))
                self.geometry.mesh(stage,p+"/Fender",pts,[[i,i+1,i+26,i+25] for i in range(24)],"silver")
        for side in [-1,1]:
            self.geometry.box(stage,root+f"/Headlight{side+1}",(side*.63,2.31,.70),(.43,.06,.08),"lamp")
            self.geometry.box(stage,root+f"/TailLamp{side+1}",(side*.60,-2.47,.65),(.38,.04,.06),"amber")
            self.geometry.box(stage,root+f"/TowPoint{side+1}",(side*.52,2.42,.52),(.08,.25,.10),"orange")
        self.geometry.box(stage,root+"/FrontSplitter",(0,2.25,.43),(1.95,.50,.06),"graphite")
        self.geometry.box(stage,root+"/RearDeck",(0,-1.72,1.00),(1.65,.7,.055),"graphite")
        for i in range(9):
            self.geometry.box(stage,root+f"/DeckVent{i}",(-.68+i*.17,-1.72,1.04),(.06,.6,.022),"silver")
        self.label(stage,root+"/Number","01",(-.35,1.35,.985),.43,"graphite",plane="XY")
        self.label(stage,root+"/Plate","MULE 01",(-.46,-2.515,.54),.14,"white")
        stage.GetRootLayer().Save()
