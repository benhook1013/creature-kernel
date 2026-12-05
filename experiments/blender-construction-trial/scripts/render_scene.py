"""Reusable neutral scene setup and matched preview views for the trial."""

from mathutils import Vector


def configure_scene(scene=None, width=360, height=480):
    """Configure a modest, neutral CPU render while preserving trial meshes."""
    import bpy

    scene = scene or bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 12
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "Medium High Contrast" if "Medium High Contrast" in [i.identifier for i in scene.view_settings.bl_rna.properties["look"].enum_items] else "None"
    scene.render.resolution_percentage = 100
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2

    world = scene.world or bpy.data.worlds.new("CKTrial_World")
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.72, 0.74, 0.78, 1.0)
    background.inputs["Strength"].default_value = 0.25

    clay = bpy.data.materials.get("CKTrial_NeutralClay") or bpy.data.materials.new(
        "CKTrial_NeutralClay"
    )
    clay.diffuse_color = (0.48, 0.50, 0.53, 1.0)
    clay.use_nodes = True
    principled = clay.node_tree.nodes.get("Principled BSDF")
    principled.inputs["Base Color"].default_value = (0.48, 0.50, 0.53, 1.0)
    principled.inputs["Roughness"].default_value = 0.82

    floor_material = bpy.data.materials.get("CKTrial_Floor") or bpy.data.materials.new(
        "CKTrial_Floor"
    )
    floor_material.diffuse_color = (0.68, 0.69, 0.71, 1.0)
    floor_material.use_nodes = True
    floor_bsdf = floor_material.node_tree.nodes.get("Principled BSDF")
    floor_bsdf.inputs["Base Color"].default_value = (0.68, 0.69, 0.71, 1.0)
    floor_bsdf.inputs["Roughness"].default_value = 0.9

    for obj in scene.objects:
        if obj.type == "MESH" and obj.name != "CKTrial_Ground":
            obj.data.materials.clear()
            obj.data.materials.append(clay)

    ground = bpy.data.objects.get("CKTrial_Ground")
    if ground is None:
        bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
        ground = bpy.context.object
        ground.name = "CKTrial_Ground"
    ground.data.materials.clear()
    ground.data.materials.append(floor_material)

    for name in ("CKTrial_Key", "CKTrial_Fill"):
        old = bpy.data.objects.get(name)
        if old is not None:
            bpy.data.objects.remove(old, do_unlink=True)

    def area_light(name, location, energy, size):
        data = bpy.data.lights.new(name, type="AREA")
        data.energy = energy
        data.shape = "DISK"
        data.size = size
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = location
        obj.rotation_euler = (Vector((0, 0, 0.95)) - obj.location).to_track_quat(
            "-Z", "Y"
        ).to_euler()

    area_light("CKTrial_Key", (-3.5, -4.0, 5.0), 400, 2.5)
    area_light("CKTrial_Fill", (3.0, 1.5, 3.2), 90, 3.0)
    return scene


def _add_bone_overlay(scene):
    """Add temporary thin orange curves for armature bones in the render."""
    import bpy

    material = bpy.data.materials.get("CKTrial_BoneOverlay") or bpy.data.materials.new(
        "CKTrial_BoneOverlay"
    )
    material.diffuse_color = (0.95, 0.25, 0.04, 1.0)
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.95, 0.25, 0.04, 1.0)
    bsdf.inputs["Emission Color"].default_value = (0.95, 0.12, 0.02, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.25

    created = []
    for armature in (obj for obj in scene.objects if obj.type == "ARMATURE"):
        for bone in armature.pose.bones:
            curve = bpy.data.curves.new("CKTrial_BoneGuide", type="CURVE")
            curve.dimensions = "3D"
            curve.bevel_depth = 0.007
            curve.bevel_resolution = 1
            spline = curve.splines.new("POLY")
            spline.points.add(1)
            head = armature.matrix_world @ bone.head
            tail = armature.matrix_world @ bone.tail
            spline.points[0].co = (*head, 1)
            spline.points[1].co = (*tail, 1)
            obj = bpy.data.objects.new("CKTrial_BoneGuide", curve)
            scene.collection.objects.link(obj)
            curve.materials.append(material)
            created.append(obj)
    return created


def render_view(output_path, view, overlay=False, width=360, height=480, scene=None):
    """Render a matched orthographic front, side, rear, or three-quarter view."""
    import bpy

    scene = scene or bpy.context.scene
    directions = {
        "front": Vector((0, -1, 0)),
        "side": Vector((1, 0, 0)),
        "rear": Vector((0, 1, 0)),
        "threequarter": Vector((1, -1, 0)),
        "three-quarter": Vector((1, -1, 0)),
    }
    if view not in directions:
        raise ValueError(f"Unsupported view {view!r}; choose from {', '.join(directions)}")

    target = Vector((0, 0, 0.95))
    direction = directions[view].normalized()
    camera_data = bpy.data.cameras.new("CKTrial_Camera")
    camera = bpy.data.objects.new("CKTrial_Camera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = target + direction * 4.5
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 2.3
    scene.camera = camera
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.filepath = str(output_path)

    overlay_objects = _add_bone_overlay(scene) if overlay else []
    try:
        bpy.ops.render.render(write_still=True, scene=scene.name)
    finally:
        for obj in overlay_objects:
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.curves.remove(obj.data)
        if camera.name in bpy.data.objects:
            bpy.data.objects.remove(camera, do_unlink=True)
        bpy.data.cameras.remove(camera_data)
    return str(output_path)
