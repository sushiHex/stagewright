"""Static procedural workshop additions. Metres, Z up."""
from pathlib import Path
import math

from pxr import Gf, Usd, UsdGeom, UsdShade

from .geometry import define_mesh, preview_material, segment_frame
from .site_assets import COLORS as SITE_COLORS, label_geometry

COLORS = dict(SITE_COLORS)
COLORS["glazing"] = ((0.22, 0.34, 0.39), 0.20, 0.12)
CFG = {
    "west_hall": {"x_bounds": [-36.5, -28.5], "y_bounds": [-9.0, 18.0], "eave_z": 7.15},
    "east_hall": {"x_bounds": [28.5, 36.5], "y_bounds": [-9.0, 18.0], "eave_z": 6.8},
    "north_gallery": {"deck_z": 5.72, "y_bounds": [23.05, 25.45], "x_bounds": [-33.2, 33.2]},
    "saves": {"5": "05_fabrication.usda", "6": "06_metrology.usda",
              "7": "07_control_gallery.usda", "8": "08_logistics.usda"},
}
EXT = "/World/Expansion"


def fresh(path, default="World"):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise FileExistsError(f"Complete outputs are preserved: {path}")
    stage = Usd.Stage.CreateNew(str(path))
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    if default:
        prim = stage.OverridePrim("/" + default)
        stage.SetDefaultPrim(prim)
    return stage


class Builder:
    def __init__(self, stage, materials=EXT + "/Looks"):
        self.stage = stage
        self.materials = materials

    def mat(self, name):
        return preview_material(self.stage, self.materials, name, COLORS,
                                emission=.6 if name == "lamp" else 0, glazing=name == "glazing")

    def finish(self, prim, mat):
        UsdShade.MaterialBindingAPI.Apply(prim).Bind(self.mat(mat))
        UsdGeom.Gprim(prim).CreateDisplayColorAttr([Gf.Vec3f(*COLORS[mat][0])])
        return prim

    def group(self, path, pos=None, angle=None):
        xf = UsdGeom.Xform.Define(self.stage, path)
        if pos is not None:
            xf.AddTranslateOp().Set(Gf.Vec3d(*pos))
        if angle is not None:
            xf.AddRotateZOp().Set(float(angle))
        return xf.GetPrim()

    def box(self, path, pos, size, mat="steel", rotation=None):
        assert min(size) > 0, (path, size)
        g = UsdGeom.Cube.Define(self.stage, path)
        g.CreateSizeAttr(1)
        g.CreateExtentAttr([Gf.Vec3f(-.5), Gf.Vec3f(.5)])
        g.AddTranslateOp().Set(Gf.Vec3d(*pos))
        if rotation is not None:
            g.AddOrientOp().Set(Gf.Quatf(rotation.GetQuat()))
        g.AddScaleOp().Set(Gf.Vec3f(*size))
        return self.finish(g.GetPrim(), mat)

    def cylinder(self, path, pos, radius, height, mat="silver", axis="Z", rotation=None):
        g = UsdGeom.Cylinder.Define(self.stage, path)
        g.CreateAxisAttr(axis)
        g.CreateRadiusAttr(radius)
        g.CreateHeightAttr(height)
        v = [radius] * 3
        v["XYZ".index(axis)] = height * .5
        g.CreateExtentAttr([Gf.Vec3f(*[-x for x in v]), Gf.Vec3f(*v)])
        g.AddTranslateOp().Set(Gf.Vec3d(*pos))
        if rotation is not None:
            g.AddOrientOp().Set(Gf.Quatf(rotation.GetQuat()))
        return self.finish(g.GetPrim(), mat)

    def mesh(self, path, points, faces, mat="steel"):
        assert points and faces, path
        return self.finish(define_mesh(self.stage, path, points, faces), mat)

    def beam(self, path, a, b, width=.12, depth=.16, mat="steel"):
        center, length, rotation = segment_frame(a, b)
        return self.box(path, center, (width, depth, length), mat, rotation)

    def tube(self, path, a, b, radius=.028, mat="silver"):
        center, length, rotation = segment_frame(a, b)
        return self.cylinder(path, center, radius, length, mat, rotation=rotation)

    def rail(self, path, a, b, height=1.1):
        a, b = Gf.Vec3d(*a), Gf.Vec3d(*b)
        n = max(1, math.ceil((b-a).GetLength()/1.5))
        for i in range(n+1):
            q = a + (b-a)*i/n
            self.tube(path+f"/P{i:02}", q, q+Gf.Vec3d(0, 0, height), .03)
        for i, h in enumerate((.53, height)):
            d = Gf.Vec3d(0, 0, h)
            self.tube(path+f"/R{i}", a+d, b+d, .028)
        self.beam(path+"/Toe", a+Gf.Vec3d(0,0,.09), b+Gf.Vec3d(0,0,.09), .08, .12, "graphite")

    def label(self, path, text, origin, height=.3, mat="white", plane="XZ"):
        points, faces = label_geometry(text, origin, height, plane)
        p = self.mesh(path, points, faces, mat)
        p.SetCustomDataByKey("text", text)
        return p

    def instance(self, path, component, pos, angle=0):
        p = self.group(path, pos, angle)
        p.GetReferences().AddReference("../assets/workshop_kit.usda", "/Kit/"+component)
        p.SetInstanceable(True)
        return p

    def role(self, prim, role):
        prim.SetCustomDataByKey("staticRole", role)
        prim.SetCustomDataByKey("simulation", "Static architectural equipment only; no new physical evaluation.")


def begin(output, number, slug, title, program):
    stage = fresh(output / f"layers/{number:02}_{slug}.usda")
    b = Builder(stage)
    b.group(EXT)
    root = EXT + f"/Pass{number:02}"
    prim = b.group(root)
    prim.SetCustomDataByKey("constructionPass", number)
    prim.SetCustomDataByKey("program", program)
    prim.SetCustomDataByKey("staticSceneEvolution", True)
    stage.GetRootLayer().documentation = title
    return stage, b, root


def save_pass(stage, number, title, change):
    """Save the additive layer and compose the complete static state."""
    stage.GetRootLayer().Save()
    previous = "04_workshop.usda" if number == 5 else CFG["saves"][str(number-1)]
    filename = CFG["saves"][str(number)]
    layer_path = Path(stage.GetRootLayer().realPath)
    composed = fresh(layer_path.parent.parent / "saves" / filename)
    composed.GetRootLayer().subLayerPaths = [f"../layers/{layer_path.name}", "./"+previous]
    composed.GetRootLayer().documentation = "COURTYARD / NORTH LIFT. Static additions. " + title
    composed.GetRootLayer().customLayerData = {
        "constructionPass": number,
        "constructionChange": change,
        "preferredCamera": "/World/Cameras/Wide",
        "motion": "Accepted mechanism unchanged. No new time samples or physics.",
    }
    composed.GetRootLayer().Save()
    print("Saved saves/" + filename)
