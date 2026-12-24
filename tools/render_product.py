"""Author the common RTX path-tracing product with its color output, and a plain preview material."""
import math

from pxr import Gf, Sdf, UsdRender, UsdShade


def color_product(stage, path, camera_path, resolution, spp=None, batch=None):
    """spp=None leaves the renderer's default sample count unauthored.

    batch pins device 0 and accumulates gcd(spp, batch) samples per iteration.
    """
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
    if batch is not None:
        prim.CreateAttribute("deviceIds", Sdf.ValueTypeNames.UIntArray).Set([0])
        prim.CreateAttribute("omni:rtx:pt:samplesPerIteration", Sdf.ValueTypeNames.Int).Set(math.gcd(spp, batch))
    return product, color


def preview_material(stage, name, color, roughness=None):
    """A UsdPreviewSurface under /World/Looks; color=None reads the displayColor primvar."""
    material = UsdShade.Material.Define(stage, f"/World/Looks/{name}")
    shader = UsdShade.Shader.Define(stage, f"{material.GetPath()}/Surface")
    shader.CreateIdAttr("UsdPreviewSurface")
    diffuse = shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f)
    if roughness is not None:
        shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(roughness)
    if color is None:
        reader = UsdShade.Shader.Define(stage, f"{material.GetPath()}/Color")
        reader.CreateIdAttr("UsdPrimvarReader_float3")
        reader.CreateInput("varname", Sdf.ValueTypeNames.Token).Set("displayColor")
        reader.CreateOutput("result", Sdf.ValueTypeNames.Float3)
        diffuse.ConnectToSource(reader.ConnectableAPI(), "result")
    else:
        diffuse.Set(Gf.Vec3f(*color))
    material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    return material
