"""Build geometry diagnostics and matched captures for one semantic-rest case.

This module receives reviewed Blender/helper/renderer objects from the runner.
It performs no source discovery, imports, or process management of its own.
"""

import hashlib
import json
import math
import struct
from collections import Counter
from pathlib import Path


VIEWS = ("front", "side", "rear", "threequarter")
EXPECTED_SAMPLE_COUNT = 80


def _sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _json_write(path, value):
    Path(path).write_text(json.dumps(value, sort_keys=True, indent=2,
                                     allow_nan=False) + "\n")


def _float32(points):
    return [[struct.unpack("3f", struct.pack("3f", *point))[axis]
             for axis in range(3)] for point in points]


def _mesh_readback(bpy, name, points, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.update()
    expected_points = _float32(points)
    actual_points = [[float(value) for value in vertex.co] for vertex in mesh.vertices]
    actual_faces = [list(polygon.vertices) for polygon in mesh.polygons]
    if actual_points != expected_points:
        raise ValueError(f"float32 coordinate readback changed for {name}")
    if actual_faces != [list(face) for face in faces]:
        raise ValueError(f"polygon topology readback changed for {name}")
    return mesh, actual_points, actual_faces


def _evaluated_mesh(bpy, mesh, name):
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    modifier = obj.modifiers.new("Display_Subdivision_Level_1", "SUBSURF")
    modifier.subdivision_type = "CATMULL_CLARK"
    modifier.levels = 1
    modifier.render_levels = 1
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    evaluated_mesh = evaluated.to_mesh()
    try:
        points = [[float(value) for value in vertex.co]
                  for vertex in evaluated_mesh.vertices]
        faces = [list(polygon.vertices) for polygon in evaluated_mesh.polygons]
    finally:
        evaluated.to_mesh_clear()
    return obj, points, faces


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0]]


def _sub(a, b):
    return [a[i] - b[i] for i in range(3)]


def _dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def _length(a):
    return math.sqrt(_dot(a, a))


def _polygon_normal_area(points, face):
    normal = [0.0, 0.0, 0.0]
    for i, index in enumerate(face):
        term = _cross(points[index], points[face[(i + 1) % len(face)]])
        normal = [normal[axis] + term[axis] for axis in range(3)]
    return normal, 0.5 * _length(normal)


def _fan(faces, face_ids):
    triangles, triangle_ids = [], []
    for face_index, face in enumerate(faces):
        if len(face) < 3:
            raise ValueError(f"face {face_index} has fewer than three corners")
        rotated = list(face[1:]) + list(face[:1])
        for offset in range(1, len(rotated) - 1):
            triangles.append([rotated[0], rotated[offset], rotated[offset + 1]])
            triangle_ids.append(f"{face_ids[face_index]}:fan:{offset - 1}")
    return triangles, triangle_ids


def _triangle_normal_area(points, triangle):
    a, b, c = (points[index] for index in triangle)
    normal = _cross(_sub(b, a), _sub(c, a))
    return normal, 0.5 * _length(normal)


def _fold_rows(reference_points, current_points, faces, ids, polygon=True):
    rows = []
    for index, face in enumerate(faces):
        normal_area = _polygon_normal_area if polygon else _triangle_normal_area
        ref_normal, ref_area = normal_area(reference_points, face)
        cur_normal, cur_area = normal_area(current_points, face)
        collapsed = cur_area <= 1e-12
        reversed_normal = (not collapsed and _dot(ref_normal, cur_normal) < 0.0)
        if collapsed or reversed_normal:
            rows.append({"id": ids[index], "collapsed": collapsed,
                         "reversed": reversed_normal,
                         "reference_normal": ref_normal,
                         "current_normal": cur_normal,
                         "reference_area_m2": ref_area,
                         "current_area_m2": cur_area})
    return {"collapsed_count": sum(row["collapsed"] for row in rows),
            "reversed_count": sum(row["reversed"] for row in rows),
            "affected": rows,
            "scope": "orientation and collapse diagnostic against the corresponding raw or identically evaluated reference; not collision or tissue proof"}


def _nearest(tree, point, Vector):
    nearest = tree.find_nearest(Vector(point)) if tree is not None else None
    if nearest is None or nearest[0] is None:
        return {"nearest_point": None, "nearest_normal": None,
                "unsigned_distance_m": None,
                "normal_direction_projection_m": None,
                "nearest_polygon_index": None}
    location, normal, polygon_index, distance = nearest
    location_values = [float(value) for value in location]
    normal_values = [float(value) for value in normal.normalized()]
    offset = _sub(point, location_values)
    return {"nearest_point": location_values, "nearest_normal": normal_values,
            "unsigned_distance_m": float(distance),
            "normal_direction_projection_m": _dot(offset, normal_values),
            "nearest_polygon_index": int(polygon_index),
            "projection_scope": "nearest-normal directional projection only; not a true signed distance on a nonconvex surface"}


def _support_guides(bpy, sites, edges, material):
    objects = []
    for index, edge in enumerate(edges):
        if len(edge) != 2 or any(site_id not in sites for site_id in edge):
            raise ValueError(f"support edge {index} references unknown site")
        curve = bpy.data.curves.new(f"SemanticRestSupport{index:03d}", type="CURVE")
        curve.dimensions = "3D"
        curve.resolution_u = 1
        curve.bevel_depth = 0.0035
        curve.bevel_resolution = 1
        spline = curve.splines.new("POLY")
        spline.points.add(1)
        for target, site_id in zip(spline.points, edge):
            target.co = (*sites[site_id], 1.0)
        curve.materials.append(material)
        obj = bpy.data.objects.new(f"SemanticRestSupport{index:03d}", curve)
        bpy.context.scene.collection.objects.link(obj)
        objects.append(obj)
    return objects


def _material(bpy, name, color):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Roughness"].default_value = 0.82
    return material


def _add_render_mesh(bpy, name, points, faces, material):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(material)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    return obj


def _render_set(render_scene, output_dir, stem, active, all_objects, scene):
    for obj in all_objects:
        obj.hide_render = obj not in active
    records = {}
    for view in VIEWS:
        path = output_dir / f"{stem}-{view}.png"
        render_scene.render_view(str(path), view, overlay=False, width=720,
                                 height=960, scene=scene)
        records[view] = {"path": str(path), "sha256": _sha256(path),
                         "bytes": path.stat().st_size}
    return records


def inspect_case(*, bpy, Vector, BVHTree, helper, render_scene, case_id,
                 output_dir, reference_vertices, reference_faces, raw_vertices,
                 raw_faces, vertex_ids, face_ids, proxy_meshes, support_sites,
                 support_edges, samples):
    """Inspect one raw skin/proxy case and write its diagnostics and captures."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=False)
    if len(vertex_ids) != len(raw_vertices) or len(face_ids) != len(raw_faces):
        raise ValueError("source ID counts do not match skin arrays")
    if list(raw_faces) != list(reference_faces):
        raise ValueError("candidate polygon loops differ from fixed reference topology")
    if len(reference_vertices) != len(raw_vertices):
        raise ValueError("candidate/reference vertex counts differ")
    sample_variants = [sample.get("sample_variant") for sample in samples]
    if len(samples) == EXPECTED_SAMPLE_COUNT:
        if any(variant is not None for variant in sample_variants):
            raise ValueError("single-layer cases must omit sample_variant")
    elif len(samples) == 2 * EXPECTED_SAMPLE_COUNT:
        variant_counts = Counter(sample_variants)
        if variant_counts != {"original": EXPECTED_SAMPLE_COUNT,
                              "reconciled": EXPECTED_SAMPLE_COUNT}:
            raise ValueError("neutral compatibility requires exactly 80 original and 80 reconciled samples")
    else:
        raise ValueError("expected 80 samples or 80 each for original/reconciled layers")

    scene = bpy.context.scene
    for obj in list(scene.objects):
        if obj.type != "CAMERA" and obj.name != "CKTrial_Ground":
            bpy.data.objects.remove(obj, do_unlink=True)
    scene = render_scene.configure_scene(scene=scene, width=720, height=960)

    raw_mesh, raw_points, raw_loops = _mesh_readback(
        bpy, f"SemanticRest_{case_id}_RawSkin", raw_vertices, raw_faces)
    reference_mesh, reference_points, reference_loops = _mesh_readback(
        bpy, f"SemanticRest_{case_id}_ReferenceRaw", reference_vertices,
        reference_faces)
    clay = bpy.data.materials.get("CKTrial_NeutralClay")
    if clay is None:
        raise RuntimeError("captured renderer did not configure its neutral clay material")
    raw_mesh.materials.append(clay)
    reference_mesh.materials.append(clay)
    if raw_loops != reference_loops:
        raise ValueError("materialized candidate/reference raw topology differs")
    raw_quality = helper.mesh_report(raw_points, raw_loops)
    reference_raw_quality = helper.mesh_report(reference_points, reference_loops)

    raw_obj, eval_points, eval_faces = _evaluated_mesh(bpy, raw_mesh,
                                                       f"SemanticRest_{case_id}_Skin")
    reference_obj, reference_eval_points, reference_eval_faces = _evaluated_mesh(
        bpy, reference_mesh, f"SemanticRest_{case_id}_Reference")
    if eval_faces != reference_eval_faces:
        raise ValueError("identical level-one evaluation produced different connectivity")
    eval_vertex_ids = [f"{case_id}:evaluated:v{index:07d}"
                       for index in range(len(eval_points))]
    eval_face_ids = [f"{case_id}:evaluated:f{index:07d}"
                     for index in range(len(eval_faces))]
    eval_quality = helper.mesh_report(eval_points, eval_faces)
    reference_eval_quality = helper.mesh_report(reference_eval_points,
                                                reference_eval_faces)

    raw_triangles, raw_triangle_ids = _fan(raw_loops, face_ids)
    reference_raw_triangles, _ = _fan(reference_loops, face_ids)
    eval_triangles, eval_triangle_ids = _fan(eval_faces, eval_face_ids)
    reference_eval_triangles, _ = _fan(reference_eval_faces, eval_face_ids)
    folds = {
        "raw_polygon": _fold_rows(reference_points, raw_points, raw_loops,
                                  face_ids, polygon=True),
        "raw_fan_triangle": _fold_rows(reference_points, raw_points,
                                        reference_raw_triangles,
                                        raw_triangle_ids, polygon=False),
        "evaluated_polygon": _fold_rows(reference_eval_points, eval_points,
                                        eval_faces, eval_face_ids, polygon=True),
        "evaluated_fan_triangle": _fold_rows(
            reference_eval_points, eval_points, reference_eval_triangles,
            eval_triangle_ids, polygon=False),
    }
    if len(raw_triangles) != len(reference_raw_triangles) or len(eval_triangles) != len(reference_eval_triangles):
        raise ValueError("deterministic fan triangulation mismatch")

    tree = BVHTree.FromPolygons([Vector(point) for point in eval_points],
                                eval_faces, all_triangles=False)
    parity = []
    for sample in samples:
        point = [float(value) for value in sample["point"]]
        classification = helper.classify_enclosure(
            point, tree, eval_quality, Vector, eval_points, eval_faces)
        parity.append({**sample, "point": point, "classification": classification,
                       "nearest": _nearest(tree, point, Vector)})
    counts = {state: sum(row["classification"]["state"] == state
                         for row in parity)
              for state in ("inside", "outside", "ambiguous")}
    counts_by_variant = {
        variant: {state: sum(row.get("sample_variant") == variant
                             and row["classification"]["state"] == state
                             for row in parity)
                  for state in ("inside", "outside", "ambiguous")}
        for variant in ("original", "reconciled") if variant in sample_variants}

    data = {"case_id": case_id,
            "raw_skin": {"vertices": raw_points, "faces": raw_loops,
                         "vertex_ids": list(vertex_ids), "face_ids": list(face_ids),
                         "quality": raw_quality,
                         "reference_quality": reference_raw_quality,
                         "folds_vs_reference_raw": folds["raw_polygon"],
                         "fan_triangles": raw_triangles,
                         "fan_triangle_ids": raw_triangle_ids,
                         "fan_folds_vs_reference_raw": folds["raw_fan_triangle"]},
            "evaluated_skin": {"vertices": eval_points, "faces": eval_faces,
                               "vertex_ids": eval_vertex_ids,
                               "face_ids": eval_face_ids,
                               "quality": eval_quality,
                               "reference_quality": reference_eval_quality,
                               "folds_vs_identically_evaluated_reference": folds["evaluated_polygon"],
                               "fan_triangles": eval_triangles,
                               "fan_triangle_ids": eval_triangle_ids,
                               "fan_folds_vs_identically_evaluated_reference": folds["evaluated_fan_triangle"]},
            "parity": {"sample_count": len(parity), "counts": counts,
                       "counts_by_sample_variant": counts_by_variant,
                       "samples": parity,
                       "limitation": "fixed sampled three-ray parity is not collision proof; ambiguity is distinct from outside"}}

    proxy_records = {}
    for proxy_id, proxy in sorted(proxy_meshes.items()):
        points = [[float(value) for value in point] for point in proxy["vertices"]]
        rest_points = [[float(value) for value in point]
                       for point in proxy["rest_vertices"]]
        faces = [list(face) for face in proxy["faces"]]
        if len(points) != len(rest_points):
            raise ValueError(f"proxy {proxy_id} rest/current vertex count differs")
        proxy_mesh, points, faces = _mesh_readback(
            bpy, f"SemanticRest_{case_id}_{proxy_id}_RawProxy", points, faces)
        quality = helper.mesh_report(points, faces)
        volume = 0.0
        for face in faces:
            origin = points[face[0]]
            for corner in range(1, len(face) - 1):
                volume += _dot(origin, _cross(points[face[corner]],
                                              points[face[corner + 1]])) / 6.0
        proxy_records[proxy_id] = {
            "vertices": points, "rest_vertices": rest_points, "faces": faces,
            "material_coordinates": proxy["material_coordinates"],
            "mesh_quality": quality,
            "actual_measured_volume_m3": abs(volume),
            "mesh_sha256": hashlib.sha256(json.dumps(
                {"vertices": points, "faces": faces}, sort_keys=True,
                separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest(),
            "nominal_dimensions": proxy.get("dimensions"),
            "nominal_dimensions_note": ("provided by caller"
                                        if proxy.get("dimensions") is not None
                                        else "not supplied by caller")}
    data["proxies"] = proxy_records
    data["support"] = {"sites": support_sites, "edges": support_edges}
    data["source_arrays_rendered_and_measured"] = "raw/evaluated arrays serialized above; smooth level-one display uses the same raw mesh object"
    mesh_data_path = output_dir / "mesh-diagnostics.json"
    _json_write(mesh_data_path, data)

    all_objects = [raw_obj, reference_obj]
    surface_images = _render_set(render_scene, output_dir, f"{case_id}-surface",
                                 [raw_obj], all_objects, scene)

    proxy_material = _material(bpy, "SemanticRestProxyClay", (0.68, 0.30, 0.22))
    guide_material = _material(bpy, "SemanticRestSupportGuide", (0.08, 0.17, 0.30))
    proxy_objects = []
    for proxy_id, proxy in sorted(proxy_meshes.items()):
        saved_proxy = proxy_records[proxy_id]
        proxy_objects.append(_add_render_mesh(
            bpy, f"SemanticRestProxy_{proxy_id}", saved_proxy["vertices"],
            saved_proxy["faces"], proxy_material))
    guides = _support_guides(bpy, support_sites, support_edges, guide_material)
    all_objects.extend(proxy_objects + guides)
    # The guide view intentionally omits opaque skin to expose internal layers.
    overlay_images = _render_set(render_scene, output_dir,
                                 f"{case_id}-support-proxy-overlay",
                                 proxy_objects + guides, all_objects, scene)

    image_records = {"surface": surface_images, "support_proxy_overlay": overlay_images}
    receipt = {"case_id": case_id,
               "raw_mesh_sha256": hashlib.sha256(json.dumps(
                   {"vertices": raw_points, "faces": raw_loops}, sort_keys=True,
                   separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest(),
               "evaluated_mesh_sha256": hashlib.sha256(json.dumps(
                   {"vertices": eval_points, "faces": eval_faces}, sort_keys=True,
                   separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest(),
               "mesh_diagnostics_path": str(mesh_data_path),
               "mesh_diagnostics_sha256": _sha256(mesh_data_path),
               "raw_quality": raw_quality, "evaluated_quality": eval_quality,
               "folds": folds, "parity_counts": counts,
               "parity_counts_by_sample_variant": counts_by_variant,
               "images": image_records,
               "image_count": sum(len(group) for group in image_records.values()),
               "render_configuration": {"resolution": [720, 960],
                                        "surface_shading": "smooth polygons + Catmull-Clark subdivision level 1",
                                        "overlay_proxy_shading": "smooth raw proxy polygons without subdivision, matching serialized proxy geometry",
                                        "overlay_contents": "support edges and proxy meshes; skin omitted to expose interior guides"},
               "scope_limitations": ["raw folds compare only to fixed reference raw coordinates",
                                     "evaluated folds compare only to identically evaluated fixed reference",
                                     "parity is a fixed sampled diagnostic, not collision proof",
                                     "nearest normal projection is not true signed distance on nonconvex surfaces",
                                     "external human skin does not establish anatomy or native generation"]}
    return receipt
