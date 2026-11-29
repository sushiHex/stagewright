"""Native OpenUSD primitives for the courtyard."""
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdShade

from .site_assets import COLORS


def stage_at(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise FileExistsError(f"Preserved output already exists: {path}")
    stage = Usd.Stage.CreateNew(str(path))
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdPhysics.SetStageKilogramsPerUnit(stage, 1.0)
    world = UsdGeom.Xform.Define(stage, "/World")
    stage.SetDefaultPrim(world.GetPrim())
    stage.GetRootLayer().documentation = "COURTYARD / NORTH LIFT. Procedural geometry. Metres, Z up."
    return stage


def preview_material(stage, scope, name, palette, *, emission=0, glazing=False):
    path = scope + "/" + name
    mat = UsdShade.Material.Get(stage, path)
    if mat:
        return mat
    color, roughness, metallic = palette[name]
    mat = UsdShade.Material.Define(stage, path)
    shader = UsdShade.Shader.Define(stage, path + "/Surface")
    shader.CreateIdAttr("UsdPreviewSurface")
    shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(roughness)
    shader.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(metallic)
    if glazing:
        shader.CreateInput("opacity", Sdf.ValueTypeNames.Float).Set(.28)
        shader.CreateInput("ior", Sdf.ValueTypeNames.Float).Set(1.45)
    if emission:
        shader.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color) * emission)
    mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    return mat


def material(stage, name):
    return preview_material(stage, "/World/Looks", name, COLORS,
                            emission=2 if name in ("lamp", "amber") else 0)


def finish(stage, prim, mat):
    UsdShade.MaterialBindingAPI.Apply(prim).Bind(material(stage, mat))
    UsdGeom.Gprim(prim).CreateDisplayColorAttr([Gf.Vec3f(*COLORS[mat][0])])
    return prim


def xform(stage, path, pos=(0, 0, 0), rotation=None):
    x = UsdGeom.Xform.Define(stage, path)
    x.AddTranslateOp().Set(Gf.Vec3d(*pos))
    if rotation is not None:
        x.AddOrientOp().Set(Gf.Quatf(rotation.GetQuat()))
    return x.GetPrim()


def box(stage, path, pos, size, mat, rotation=None, collision=False):
    g = UsdGeom.Cube.Define(stage, path)
    g.CreateSizeAttr(1.0)
    g.AddTranslateOp().Set(Gf.Vec3d(*pos))
    if rotation is not None:
        g.AddOrientOp().Set(Gf.Quatf(rotation.GetQuat()))
    g.AddScaleOp().Set(Gf.Vec3f(*size))
    if collision:
        UsdPhysics.CollisionAPI.Apply(g.GetPrim())
    return finish(stage, g.GetPrim(), mat)


def cylinder(stage, path, pos, radius, length, mat, axis="Z", collision=False):
    g = UsdGeom.Cylinder.Define(stage, path)
    g.CreateAxisAttr(axis)
    g.CreateRadiusAttr(radius)
    g.CreateHeightAttr(length)
    g.AddTranslateOp().Set(Gf.Vec3d(*pos))
    if collision:
        UsdPhysics.CollisionAPI.Apply(g.GetPrim())
    return finish(stage, g.GetPrim(), mat)


def sphere(stage, path, pos, scale, mat):
    g = UsdGeom.Sphere.Define(stage, path)
    g.CreateRadiusAttr(1)
    g.AddTranslateOp().Set(Gf.Vec3d(*pos))
    g.AddScaleOp().Set(Gf.Vec3f(*scale))
    return finish(stage, g.GetPrim(), mat)


def segment_frame(a, b):
    """Midpoint, length and rotation of a local Z axis between two endpoints."""
    a, b = Gf.Vec3d(*a), Gf.Vec3d(*b)
    delta = b - a
    return (a + b) * .5, delta.GetLength(), Gf.Rotation(Gf.Vec3d.ZAxis(), delta.GetNormalized())


def beam(stage, path, a, b, width, depth, mat):
    center, length, rotation = segment_frame(a, b)
    return box(stage, path, center, (width, depth, length), mat, rotation)


def tube(stage, path, a, b, radius, mat):
    center, length, rotation = segment_frame(a, b)
    g = UsdGeom.Cylinder.Define(stage, path)
    g.CreateRadiusAttr(radius)
    g.CreateHeightAttr(length)
    g.AddTranslateOp().Set(center)
    g.AddOrientOp().Set(Gf.Quatf(rotation.GetQuat()))
    return finish(stage, g.GetPrim(), mat)


def define_mesh(stage, path, points, faces):
    g = UsdGeom.Mesh.Define(stage, path)
    g.CreatePointsAttr(points)
    g.CreateExtentAttr(UsdGeom.PointBased.ComputeExtent(g.GetPointsAttr().Get()))
    g.CreateFaceVertexCountsAttr([len(f) for f in faces])
    g.CreateFaceVertexIndicesAttr([i for face in faces for i in face])
    g.CreateSubdivisionSchemeAttr("none")
    g.CreateDoubleSidedAttr(True)
    return g.GetPrim()


def mesh(stage, path, points, faces, mat):
    return finish(stage, define_mesh(stage, path, points, faces), mat)
