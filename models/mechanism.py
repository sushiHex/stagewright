"""Physics settings shared by the courtyard and inspection hall linkages."""
from pxr import Gf, Sdf, UsdPhysics


def physics_scene(stage, gravity, fps):
    scene = UsdPhysics.Scene.Define(stage, "/World/PhysicsScene")
    scene.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1))
    scene.CreateGravityMagnitudeAttr(gravity)
    prim = scene.GetPrim()
    prim.AddAppliedSchema("PhysxSceneAPI")
    prim.CreateAttribute("physxScene:solverType", Sdf.ValueTypeNames.Token, custom=False).Set("TGS")
    prim.CreateAttribute("physxScene:enableGPUDynamics", Sdf.ValueTypeNames.Bool, custom=False).Set(True)
    prim.CreateAttribute("physxScene:timeStepsPerSecond", Sdf.ValueTypeNames.UInt, custom=False).Set(fps)


def configure_body(prim, mass, dimensions, com):
    body = UsdPhysics.RigidBodyAPI.Apply(prim)
    body.CreateRigidBodyEnabledAttr(True)
    body.CreateKinematicEnabledAttr(False)
    mass_api = UsdPhysics.MassAPI.Apply(prim)
    mass_api.CreateMassAttr(mass)
    mass_api.CreateCenterOfMassAttr(Gf.Vec3f(*com))
    x, y, z = dimensions
    inertia = (mass * (y*y + z*z) / 12, mass * (x*x + z*z) / 12, mass * (x*x + y*y) / 12)
    mass_api.CreateDiagonalInertiaAttr(Gf.Vec3f(*inertia))
    mass_api.CreatePrincipalAxesAttr(Gf.Quatf(1))
    prim.AddAppliedSchema("PhysxRigidBodyAPI")
    for attribute, value, value_type in [
        ("solverPositionIterationCount", 64, Sdf.ValueTypeNames.Int),
        ("solverVelocityIterationCount", 8, Sdf.ValueTypeNames.Int),
        ("linearDamping", .03, Sdf.ValueTypeNames.Float),
        ("angularDamping", .03, Sdf.ValueTypeNames.Float),
        ("sleepThreshold", 0.0, Sdf.ValueTypeNames.Float),
    ]:
        prim.CreateAttribute("physxRigidBody:" + attribute, value_type, custom=False).Set(value)


def angular_drive(joint, settings):
    drive = UsdPhysics.DriveAPI.Apply(joint.GetPrim(), "angular")
    drive.CreateTypeAttr("force")
    drive.CreateTargetPositionAttr(settings["target_angle_deg"])
    drive.CreateTargetVelocityAttr(0.0)
    drive.CreateStiffnessAttr(settings["drive_stiffness"])
    drive.CreateDampingAttr(settings["drive_damping"])
    drive.CreateMaxForceAttr(settings["drive_max_force"])


def disable_drive(stage, joint_path):
    prim = stage.OverridePrim(joint_path)
    for name in ("stiffness", "damping", "maxForce"):
        prim.CreateAttribute("drive:angular:physics:" + name, Sdf.ValueTypeNames.Float, custom=False).Set(0.0)
