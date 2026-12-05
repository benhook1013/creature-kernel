"""Materialize and capture one frozen coupled-cover case in Blender."""
import argparse
import copy
import hashlib
import importlib.util
import json
import math
import sys
import time
from pathlib import Path


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RENDER_HELPER = REPO / "experiments/blender-construction-trial/scripts"
FRAME_BACKEND = REPO / "experiments/blender-authored-body-trial/scripts/integrate_body.py"
ANATOMY_BACKEND = REPO / "experiments/blender-anatomical-mass-trial/scripts/anatomical_body.py"
MATCHED_CASES = ("baseline", "hip35_pose", "heldout_pose")
VIEWS = {
    "baseline": ("front", "side", "rear", "threequarter"),
    "support_iliac": ("front", "side"),
    "glute_fullness": ("front", "side"),
    "midpoint_pose": ("front", "side"),
    "hip35_pose": ("front", "side", "rear", "threequarter"),
    "heldout_pose": ("front", "side", "rear", "threequarter"),
}


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True,
                                    allow_nan=False) + "\n")


def load_module(name, path):
    if not path.is_file():
        raise FileNotFoundError(f"captured dependency is missing: {path}")
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load captured dependency from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def mesh_report(points, faces):
    """Return finite, connected, closed and nondegenerate mesh diagnostics."""
    edge_uses = {}
    adjacency = [[] for _ in points]
    areas = []
    invalid_indices = []
    for face_index, face in enumerate(faces):
        if len(face) < 3 or len(set(face)) != len(face) or any(
                not isinstance(index, int) or index < 0 or index >= len(points)
                for index in face):
            invalid_indices.append(face_index)
            continue
        origin = points[face[0]]
        area2 = 0.0
        for offset in range(1, len(face) - 1):
            left, right = points[face[offset]], points[face[offset + 1]]
            a = (left[1] - origin[1], left[2] - origin[2], left[0] - origin[0])
            b = (right[1] - origin[1], right[2] - origin[2], right[0] - origin[0])
            cross = (a[1] * b[2] - a[2] * b[1],
                     a[2] * b[0] - a[0] * b[2],
                     a[0] * b[1] - a[1] * b[0])
            area2 += math.sqrt(sum(component * component for component in cross))
        areas.append(area2 * 0.5)
        for offset, first in enumerate(face):
            second = face[(offset + 1) % len(face)]
            key = (min(first, second), max(first, second))
            edge_uses[key] = edge_uses.get(key, 0) + 1
            adjacency[first].append(second)
            adjacency[second].append(first)
    unseen = set(range(len(points)))
    components = 0
    while unseen:
        components += 1
        stack = [unseen.pop()]
        while stack:
            current = stack.pop()
            for neighbor in adjacency[current]:
                if neighbor in unseen:
                    unseen.remove(neighbor)
                    stack.append(neighbor)
    return {
        "vertex_count": len(points), "face_count": len(faces),
        "connected_components": components,
        "boundary_edge_count": sum(count == 1 for count in edge_uses.values()),
        "nonmanifold_edge_count": sum(count > 2 for count in edge_uses.values()),
        "degenerate_face_count": sum(not math.isfinite(area) or area <= 1e-12 for area in areas),
        "invalid_face_ids": invalid_indices[:20],
        "finite_coordinates": all(math.isfinite(float(value)) for point in points for value in point),
    }


def add_mesh(collection, name, points, faces, attributes=None):
    import bpy

    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(points, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    for attribute_name, values in (attributes or {}).items():
        if len(values) == len(mesh.vertices):
            domain = "POINT"
        elif len(values) == len(mesh.polygons):
            domain = "FACE"
        else:
            continue
        attribute = mesh.attributes.new(attribute_name, "INT", domain)
        for item, value in zip(attribute.data, values):
            item.value = int(value)
    return obj


def set_material(obj, name, color, alpha=1.0):
    import bpy

    material = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    material.diffuse_color = (*color, alpha)
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, alpha)
    bsdf.inputs["Roughness"].default_value = 0.82
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if alpha < 1.0:
        material.surface_render_method = "DITHERED"
    obj.data.materials.clear()
    obj.data.materials.append(material)


def evaluate_object(obj, diagnostics=False):
    import bpy

    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        points = [list(vertex.co) for vertex in mesh.vertices]
        faces = [list(poly.vertices) for poly in mesh.polygons]
        return {"mesh": mesh_report(points, faces) if diagnostics else None,
                "points": points, "faces": faces}
    finally:
        evaluated.to_mesh_clear()


def render_views(render_scene, output_dir, stem, views, width=540, height=720):
    records = {}
    for view in views:
        path = output_dir / f"{stem}-{view}.png"
        render_scene.render_view(str(path), view, width=width, height=height)
        records[path.name] = sha256(path)
    return records


def pelvis_camera(frame_recipe, width=540, height=720):
    anchors = frame_recipe.get("rest_anchors")
    if not isinstance(anchors, dict):
        raise ValueError("frame recipe must include rest_anchors for fixed close framing")

    def point_value(value):
        if isinstance(value, dict):
            for key in ("position", "position_m", "point", "xyz", "coordinates"):
                if key in value:
                    try:
                        return point_value(value[key])
                    except (TypeError, ValueError):
                        pass
            if all(axis in value for axis in ("x", "y", "z")):
                result = [value["x"], value["y"], value["z"]]
                if all(isinstance(item, (int, float)) for item in result):
                    return [float(item) for item in result]
            for child in value.values():
                try:
                    return point_value(child)
                except (TypeError, ValueError):
                    pass
        elif isinstance(value, (list, tuple)):
            if len(value) == 3 and all(isinstance(item, (int, float)) for item in value):
                return [float(item) for item in value]
            for child in value:
                try:
                    return point_value(child)
                except (TypeError, ValueError):
                    pass
        raise ValueError("rest anchor does not contain an xyz point")

    normalized = {str(key).lower().replace("_", ".").replace(":", "."): value
                  for key, value in anchors.items()}

    def get_anchor(name):
        aliases = {
            "hip.l": ("hip.l", "hip.left", "hip.left.center"),
            "hip.r": ("hip.r", "hip.right", "hip.right.center"),
            "knee.l": ("knee.l", "knee.left"),
            "knee.r": ("knee.r", "knee.right"),
            "pelvis": ("pelvis", "pelvis.center", "pelvis.origin"),
        }[name]
        for alias in aliases:
            if alias in normalized:
                return point_value(normalized[alias])
        raise ValueError(f"frame recipe rest_anchors lacks required {name} anchor")

    pelvis = get_anchor("pelvis")
    hip_left, hip_right = get_anchor("hip.l"), get_anchor("hip.r")
    knee_left, knee_right = get_anchor("knee.l"), get_anchor("knee.r")
    mean_hip_y = (hip_left[1] + hip_right[1]) * 0.5
    mean_knee_z = (knee_left[2] + knee_right[2]) * 0.5
    target_z = (pelvis[2] + mean_knee_z) * 0.5 + 0.09
    vertical_span_m = pelvis[2] - mean_knee_z + 0.4
    portrait_aspect = float(width) / float(height)
    ortho_scale = max(0.9, vertical_span_m * portrait_aspect)
    return {"target": [0.0, mean_hip_y, target_z],
            "ortho_scale": ortho_scale,
            "source_anchor_names": ["pelvis", "hip.L", "hip.R", "knee.L", "knee.R"],
            "source_anchor_points_m": {"pelvis": pelvis, "hip.L": hip_left,
                                       "hip.R": hip_right, "knee.L": knee_left,
                                       "knee.R": knee_right},
            "mean_knee_z_m": mean_knee_z,
            "portrait_aspect_width_over_height": portrait_aspect,
            "vertical_span_m": vertical_span_m}


def render_close_view(render_scene, output_dir, stem, view, camera_spec,
                      width=540, height=720):
    import bpy
    from mathutils import Vector

    directions = {
        "front": Vector((0.0, -1.0, 0.0)),
        "side": Vector((1.0, 0.0, 0.0)),
        "rear": Vector((0.0, 1.0, 0.0)),
        "threequarter": Vector((1.0, -1.0, 0.0)).normalized(),
    }
    target = Vector(camera_spec["target"])
    data = bpy.data.cameras.new("CKAnatomyCloseCamera")
    camera = bpy.data.objects.new("CKAnatomyCloseCamera", data)
    bpy.context.scene.collection.objects.link(camera)
    camera.location = target + directions[view] * 4.5
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    data.type = "ORTHO"
    data.ortho_scale = camera_spec["ortho_scale"]
    scene = bpy.context.scene
    scene.camera = camera
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    output = output_dir / f"{stem}-{view}.png"
    scene.render.filepath = str(output)
    try:
        bpy.ops.render.render(write_still=True, scene=scene.name)
    finally:
        if camera.name in bpy.data.objects:
            bpy.data.objects.remove(camera, do_unlink=True)
        bpy.data.cameras.remove(data)
    return {output.name: sha256(output)}


def mass_skin_parity(masses, mass_objects, evaluated_skin):
    """Sample each mass's fixed material grid against evaluated skin by ray parity."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    directions = [Vector((1.0, 0.317, 0.173)).normalized(),
                  Vector((0.239, 1.0, 0.413)).normalized(),
                  Vector((0.421, 0.271, 1.0)).normalized()]
    direction_records = [list(direction) for direction in directions]
    tree = BVHTree.FromPolygons(
        [Vector(point) for point in evaluated_skin["points"]],
        evaluated_skin["faces"], all_triangles=False, epsilon=0.0,
    )
    max_intersections = 256
    max_distance_m = 10.0
    advance_m = 2e-6
    tied_hit_tolerance_m = 4e-6
    near_surface_tolerance_m = 1e-5
    grazing_normal_dot_tolerance = 1e-4
    samples = []
    for mass, obj in zip(masses, mass_objects):
        material_coordinates = mass["material_coordinates"]
        grid_points = []
        for station in (0.25, 0.5, 0.75):
            for theta_index in range(8):
                target_theta = 2.0 * math.pi * theta_index / 8.0
                nearest = min(
                    range(len(material_coordinates)),
                    key=lambda index: (
                        abs(float(material_coordinates[index][0]) - station),
                        abs((float(material_coordinates[index][1]) - target_theta + math.pi)
                            % (2.0 * math.pi) - math.pi),
                        index,
                    ),
                )
                actual = material_coordinates[nearest]
                point = [float(value) for value in mass["vertices"][nearest]]
                grid_points.append({
                    "station_target": station, "theta_target": target_theta,
                    "material_coordinates": [float(actual[0]), float(actual[1])],
                    "source_vertex_index": nearest,
                    "source_vertex_id": f"{mass['id']}:v{nearest:05d}",
                    "source_mass_point": point,
                })
        for sample_index, sample in enumerate(grid_points):
            ray_records = []
            parities = []
            sample_ambiguous = False
            bounded_out = False
            for direction, direction_record in zip(directions, direction_records):
                origin = Vector(sample["source_mass_point"])
                travelled = 0.0
                hits = []
                tied_hits = []
                ray_ambiguous = False
                missed = False
                for hit_index in range(max_intersections):
                    location, normal, polygon_index, distance = tree.ray_cast(
                        origin, direction, max_distance_m,
                    )
                    if location is None:
                        missed = True
                        break
                    distance = float(distance)
                    if not math.isfinite(distance) or distance < 0.0:
                        ray_ambiguous = True
                        break
                    absolute_distance = travelled + distance
                    normal_dot = abs(float(Vector(normal).dot(direction)))
                    if hits and absolute_distance - hits[-1]["distance_from_sample_m"] <= tied_hit_tolerance_m:
                        ray_ambiguous = True
                        tied_hits.append({
                            "previous_distance_m": hits[-1]["distance_from_sample_m"],
                            "distance_m": absolute_distance,
                        })
                    if absolute_distance <= near_surface_tolerance_m:
                        ray_ambiguous = True
                    if normal_dot <= grazing_normal_dot_tolerance:
                        ray_ambiguous = True
                    hits.append({
                        "distance_from_sample_m": absolute_distance,
                        "normal_dot_direction_abs": normal_dot,
                        "evaluated_skin_polygon": int(polygon_index),
                    })
                    step = distance + advance_m
                    travelled += step
                    if travelled >= max_distance_m:
                        missed = True
                        break
                    origin = Vector(location) + direction * advance_m
                if len(hits) >= max_intersections and not missed:
                    bounded_out = True
                    ray_ambiguous = True
                parity = len(hits) % 2
                state = "ambiguous" if ray_ambiguous else ("inside" if parity else "outside")
                parities.append(parity if not ray_ambiguous else None)
                sample_ambiguous = sample_ambiguous or ray_ambiguous
                ray_records.append({
                    "direction": direction_record, "hit_count": len(hits),
                    "parity": parity, "state": state, "hits": hits,
                    "tied_hits": tied_hits,
                    "missed_before_bound": missed,
                })
            if len(set(parity for parity in parities if parity is not None)) > 1:
                sample_ambiguous = True
            valid_parities = [parity for parity in parities if parity is not None]
            if bounded_out:
                sample_state = "bounded_out"
            elif sample_ambiguous or len(valid_parities) != len(directions):
                sample_state = "ambiguous"
            elif valid_parities and all(parity == 1 for parity in valid_parities):
                sample_state = "inside"
            elif valid_parities and all(parity == 0 for parity in valid_parities):
                sample_state = "outside"
            else:
                sample_state = "ambiguous"
            samples.append({"mass_id": mass["id"], "sample_index": sample_index,
                            **sample, "rays": ray_records, "state": sample_state})
    totals = {state: sum(sample["state"] == state for sample in samples)
              for state in ("inside", "outside", "ambiguous", "bounded_out")}
    return {
        "method": "fixed material-coordinate vertices; three-ray odd/even BVH parity",
        "scope": "sampled source mass vertices against actual evaluated skin; not containment or collision proof",
        "stations": [0.25, 0.5, 0.75], "theta_samples_per_station": 8,
        "directions": direction_records,
        "tolerances": {"near_surface_m": near_surface_tolerance_m,
                       "grazing_normal_dot": grazing_normal_dot_tolerance,
                       "advance_m": advance_m,
                       "tied_hit_m": tied_hit_tolerance_m,
                       "max_intersections_per_ray": max_intersections,
                       "max_distance_m": max_distance_m},
        "totals": totals,
        "sample_count": len(samples), "samples": samples,
    }


def run(args):
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sys.path.insert(0, str(HERE))
    sys.path.insert(0, str(RENDER_HELPER))
    import coupled_body
    import render_scene
    anatomy_backend = load_module("ck_captured_anatomy_backend", ANATOMY_BACKEND)
    integrate_body = load_module("ck_frozen_frame_backend", FRAME_BACKEND)

    output = args.output
    output.mkdir(parents=True, exist_ok=False)
    frame_recipe = json.loads(args.frame_recipe.read_text())
    cover_recipe = json.loads(args.cover_recipe.read_text())
    inputs = json.loads(args.inputs.read_text())
    started = time.monotonic()
    render_scene.configure_scene(width=540, height=720)
    camera_spec = pelvis_camera(frame_recipe)
    result = coupled_body.generate_cover(
        copy.deepcopy(frame_recipe), copy.deepcopy(cover_recipe),
        copy.deepcopy(inputs), integrate_body, anatomy_backend,
    )
    skin_data = result["skin"]
    skin_collection = bpy.data.collections.new("AnatomicalSkin")
    bpy.context.scene.collection.children.link(skin_collection)
    support_collection = bpy.data.collections.new("PelvicSupport")
    bpy.context.scene.collection.children.link(support_collection)
    masses_collection = bpy.data.collections.new("VisibleAnatomicalMasses")
    bpy.context.scene.collection.children.link(masses_collection)

    skin = add_mesh(skin_collection, f"AnatomicalSkin_{args.context}_{args.case}",
                    skin_data["vertices"], skin_data["faces"],
                    skin_data["source_attributes"])
    for polygon in skin.data.polygons:
        polygon.use_smooth = True
    set_material(skin, "CKTrial_NeutralClay", (0.48, 0.50, 0.53))
    skin.modifiers.new("Skin subdivision", "SUBSURF").levels = 2
    skin.modifiers[-1].render_levels = 2

    masses = []
    palette = ((0.63, 0.28, 0.19), (0.78, 0.48, 0.22),
               (0.54, 0.31, 0.48), (0.35, 0.45, 0.67))
    for index, mass in enumerate(result["masses"]):
        obj = add_mesh(masses_collection, mass["id"], mass["vertices"], mass["faces"])
        set_material(obj, "CKMass_" + mass["kind"], palette[index % len(palette)])
        masses.append(obj)

    site_ids = sorted(result["support"]["posed_sites"])
    site_index = {site_id: index for index, site_id in enumerate(site_ids)}
    support_points = [result["support"]["posed_sites"][site_id] for site_id in site_ids]
    support_faces = [[site_index[site_id] for site_id in face]
                     for face in result["support"].get("faces", [])]
    support_edges = [[site_index[site_id] for site_id in edge]
                     for edge in result["support"].get("edges", [])]
    support = add_mesh(support_collection, "PelvicSupportSites",
                       support_points, support_faces)
    support["support_edges"] = json.dumps(support_edges, separators=(",", ":"))
    set_material(support, "CKSupport_Reference", (0.18, 0.22, 0.28))
    support.display_type = "WIRE"
    support.show_in_front = True
    support.hide_render = True

    # Build the frozen frame-envelope comparator from the same frame inputs.
    frame_result = integrate_body.generate_envelope(
        copy.deepcopy(frame_recipe), copy.deepcopy(inputs["frame"])
    )
    frame_skin = integrate_body.build_skin(frame_result)
    if frame_skin is None or frame_skin.type != "MESH":
        raise TypeError("frozen frame backend did not return one mesh object")
    set_material(frame_skin, "CKTrial_NeutralClay", (0.48, 0.50, 0.53))
    frame_collection = bpy.data.collections.new("FrozenFrameComparator")
    bpy.context.scene.collection.children.link(frame_collection)
    frame_skin.name = f"FrameComparator_{args.context}_{args.case}"
    for collection in list(frame_skin.users_collection):
        collection.objects.unlink(frame_skin)
    frame_collection.objects.link(frame_skin)

    for polygon in frame_skin.data.polygons:
        polygon.use_smooth = True
    frame_source = evaluate_object(frame_skin, diagnostics=True)
    frame_skin.hide_render = True
    images = {"anatomical": {}, "frame_comparator": {}, "visible_masses": {}}
    views = VIEWS[args.case]
    for view in views:
        if args.case in MATCHED_CASES:
            frame_skin.hide_render = False
            skin.hide_render = True
            support.hide_render = True
            for obj in masses:
                obj.hide_render = True
            images["frame_comparator"].update(
                render_close_view(render_scene, output, f"frame-{args.case}",
                                  view, camera_spec))
        frame_skin.hide_render = True
        skin.hide_render = False
        support.hide_render = True
        for obj in masses:
            obj.hide_render = True
        images["anatomical"].update(
            render_close_view(render_scene, output, f"anatomy-{args.case}",
                              view, camera_spec))
        if args.case in ("baseline", "hip35_pose") and view in ("side", "rear"):
            skin.hide_render = True
            support.hide_render = False
            for obj in masses:
                obj.hide_render = False
            images["visible_masses"].update(
                render_close_view(render_scene, output, f"masses-{args.case}",
                                  view, camera_spec))
            for obj in masses:
                obj.hide_render = True
            skin.hide_render = False
            support.hide_render = False
            if args.case == "baseline" and view in ("side", "rear"):
                for obj in masses:
                    obj.hide_render = False
                set_material(skin, "CKTrial_TransparentSkin", (0.48, 0.50, 0.53), 0.24)
                images["visible_masses"].update(
                    render_close_view(render_scene, output,
                                      f"mass-through-skin-{args.case}",
                                      view, camera_spec))
                set_material(skin, "CKTrial_NeutralClay", (0.48, 0.50, 0.53))
                for obj in masses:
                    obj.hide_render = True
            support.hide_render = True

    # Retain inexpensive whole-body three-quarter context only for baseline and hip pose.
    if args.case in ("baseline", "hip35_pose"):
        frame_skin.hide_render = False
        skin.hide_render = True
        support.hide_render = True
        for obj in masses:
            obj.hide_render = True
        images["frame_comparator"].update(
            render_views(render_scene, output, f"wholebody-frame-{args.case}",
                         ("threequarter",)))
        frame_skin.hide_render = True
        skin.hide_render = False
        images["anatomical"].update(
            render_views(render_scene, output, f"wholebody-anatomy-{args.case}",
                         ("threequarter",)))

    evaluated_skin = evaluate_object(skin, diagnostics=True)
    mass_records = []
    for mass, obj in zip(result["masses"], masses):
        evaluated = evaluate_object(obj, diagnostics=True)
        mass_records.append({"id": mass["id"], "kind": mass["kind"],
                             "side": mass["side"], "rest_vertices": mass["rest_vertices"],
                             "vertices": mass["vertices"], "faces": mass["faces"],
                             "material_coordinates": mass["material_coordinates"],
                             "attachments": mass["attachments"],
                             "dimensions": mass["dimensions"],
                             "source_mesh": mesh_report(mass["vertices"], mass["faces"]),
                             "evaluated_mesh": evaluated["mesh"],
                             "evaluated_vertices": evaluated["points"],
                             "evaluated_faces": evaluated["faces"]})
    mass_parity = mass_skin_parity(result["masses"], masses, evaluated_skin)

    anatomy_points = [list(vertex.co) for vertex in skin.data.vertices]
    anatomy_faces = [list(poly.vertices) for poly in skin.data.polygons]
    metrics = {
        "context": args.context, "case": args.case,
        "scope": "exploratory coupled-cover case; no complete containment or biological claim",
        "inputs_sha256": sha256(args.inputs),
        "frame_recipe_sha256": sha256(args.frame_recipe),
        "cover_recipe_sha256": sha256(args.cover_recipe),
        "pelvis_camera": camera_spec,
        "elapsed_seconds": time.monotonic() - started,
        "blender_version": bpy.app.version_string,
        "skin": {"source_mesh": mesh_report(anatomy_points, anatomy_faces),
                 "source_vertices": anatomy_points, "source_faces": anatomy_faces,
                 "evaluated_mesh": evaluated_skin["mesh"],
                 "evaluated_vertices": evaluated_skin["points"],
                 "evaluated_faces": evaluated_skin["faces"],
                 "source_attributes": skin_data["source_attributes"],
                 "vertex_ids": skin_data["vertex_ids"],
                 "face_ids": skin_data["face_ids"],
                 "face_regions": skin_data["face_regions"]},
        "support": result["support"], "masses": mass_records,
        "mass_surface_skin_parity": mass_parity,
        "node_evidence": result["node_evidence"],
        "binding": result["binding"],
        "frame_comparator": {"source_mesh": mesh_report(
            [list(vertex.co) for vertex in frame_skin.data.vertices],
            [list(poly.vertices) for poly in frame_skin.data.polygons]),
            "source_vertices": [list(vertex.co) for vertex in frame_skin.data.vertices],
            "source_faces": [list(poly.vertices) for poly in frame_skin.data.polygons],
            "evaluated_mesh": frame_source["mesh"],
            "evaluated_vertices": frame_source["points"],
            "evaluated_faces": frame_source["faces"],
            "frame_result": frame_result},
        "images": images,
        "image_sha256": {name: value for group in images.values() for name, value in group.items()},
        "limitations": result["limitations"],
    }
    write_json(output / "result.json", result)
    write_json(output / "metrics.json", metrics)
    write_json(output / "inputs.json", inputs)
    blend_path = output / "case.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    metrics["blend"] = {"path": blend_path.name, "sha256": sha256(blend_path)}
    write_json(output / "metrics.json", metrics)
    print("ANATOMICAL_MASS_CASE " + json.dumps({
        "context": args.context, "case": args.case,
        "skin": metrics["skin"]["source_mesh"],
        "mass_count": len(mass_records), "images": images,
    }, separators=(",", ":")), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--context", choices=("human", "anthro"), required=True)
    parser.add_argument("--case", choices=tuple(VIEWS), required=True)
    parser.add_argument("--frame-recipe", type=Path, required=True)
    parser.add_argument("--cover-recipe", type=Path, required=True)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    run(args)


if __name__ == "__main__":
    main()
