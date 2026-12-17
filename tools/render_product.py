"""Author the common RTX path-tracing product and its color output."""
from pxr import Gf, Sdf, UsdRender


def color_product(stage, path, camera_path, resolution, spp=None):
    """spp=None leaves the renderer's default sample count unauthored."""
    product = UsdRender.Product.Define(stage, path)
    product.CreateCameraRel().SetTargets([camera_path])
    product.CreateResolutionAttr(Gf.Vec2i(*resolution))
    prim = product.GetPrim()
    prim.CreateAttribute("omni:rtx:rendermode", Sdf.ValueTypeNames.Token).Set("PathTracing")
    if spp is not None:
        prim.CreateAttribute("omni:rtx:pt:samplesPerPixel", Sdf.ValueTypeNames.UInt).Set(spp)
    color = UsdRender.Var.Define(stage, product.GetPath().AppendChild("Color"))
    color.CreateSourceNameAttr("LdrColor")
    product.CreateOrderedVarsRel().SetTargets([color.GetPath()])
    return product, color
