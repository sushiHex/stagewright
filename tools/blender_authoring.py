"""Small authoring operations shared by Stagewright's Blender scripts."""
import bpy


def move_to_collection(obj, collection):
    for owner in list(obj.users_collection):
        owner.objects.unlink(obj)
    collection.objects.link(obj)


def block(collection, name, center, size, material, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.name = name
    move_to_collection(obj, collection)
    obj.parent = parent
    obj.location = center
    for vertex in obj.data.vertices:
        for axis, extent in enumerate(size):
            vertex.co[axis] *= extent
    obj.data.materials.append(material)
    return obj


def ease(frame, start, end):
    t = max(0, min(1, (frame - start) / (end - start)))
    return t * t * (3 - 2 * t)


def publish_collection(collection, active, directory, *, animation=False):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in collection.objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = active
    bpy.context.window_manager.stagewright_publications = str(directory)
    if "FINISHED" not in bpy.ops.stagewright.publish_selection(animation=animation):
        raise RuntimeError(f"Could not publish {collection.name}")
