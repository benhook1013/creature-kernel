"""Read back, diagnose, and render the frozen whole-body envelope trial.

Blender and reviewed helpers are injected by the captured runner. Importing
this module does not create geometry or inspect the host filesystem.
"""

import hashlib
import json
import math
import struct
from pathlib import Path


PREPARATION_VIEWS = ("front", "side", "rear", "threequarter")
BASELINE_VIEWS = PREPARATION_VIEWS
CASE_VIEWS = ("side", "rear")
RENDER_WIDTH = 720
RENDER_HEIGHT = 960


def _write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")


def _sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _png_dimensions(path):
    with Path(path).open("rb") as stream:
        header = stream.read(24)
    if (len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n"
            or header[12:16] != b"IHDR"):
        raise ValueError(f"renderer did not write a valid PNG: {path}")
    return struct.unpack(">II", header[16:24])


def _image_record(path, *, group, artifact_kind, view):
    width, height = _png_dimensions(path)
    return {"group": group, "artifact_kind": artifact_kind, "view": view,
            "path": str(path), "sha256": _sha256(path),
            "bytes": Path(path).stat().st_size, "width": width, "height": height}


def _mesh_object(bpy, name, vertices, faces, subdivision_level=0):
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if subdivision_level:
        modifier = obj.modifiers.new("Inspection_Subdivision", "SUBSURF")
        modifier.subdivision_type = "CATMULL_CLARK"
        modifier.levels = subdivision_level
        modifier.render_levels = subdivision_level
    return obj


def _mesh_snapshot(mesh):
    return {"vertices": [[float(v) for v in vertex.co] for vertex in mesh.vertices],
            "faces": [list(poly.vertices) for poly in mesh.polygons]}


def _evaluated_snapshot(bpy, obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        return _mesh_snapshot(mesh)
    finally:
        evaluated.to_mesh_clear()


def _clear_factory_objects(bpy):
    """Remove factory Cube, Light, and Camera before building each scene."""
    for name in ("Cube", "Light", "Camera"):
        obj = bpy.data.objects.get(name)
        if obj is None:
            continue
        data, kind = obj.data, obj.type
        if kind == "CAMERA" and bpy.context.scene.camera == obj:
            bpy.context.scene.camera = None
        bpy.data.objects.remove(obj, do_unlink=True)
        if data is not None and data.users == 0:
            if kind == "MESH":
                bpy.data.meshes.remove(data)
            elif kind == "LIGHT":
                bpy.data.lights.remove(data)
            elif kind == "CAMERA":
                bpy.data.cameras.remove(data)


def _remove_objects(bpy, objects):
    for obj in objects:
        if obj is None or obj.name not in bpy.data.objects:
            continue
        data, kind = obj.data, obj.type
        bpy.data.objects.remove(obj, do_unlink=True)
        if data is not None and data.users == 0:
            if kind == "MESH":
                bpy.data.meshes.remove(data)
            elif kind == "CURVE":
                bpy.data.curves.remove(data)
            elif kind == "LIGHT":
                bpy.data.lights.remove(data)
            elif kind == "CAMERA":
                bpy.data.cameras.remove(data)


def _material(bpy, name, color):
    material = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Roughness"].default_value = 0.7
    if "Emission Color" in shader.inputs:
        shader.inputs["Emission Color"].default_value = (*color, 1.0)
        shader.inputs["Emission Strength"].default_value = 0.18
    return material


def _ghost_surface(material, transparent_fraction=0.28):
    """Make only the chart-appraisal source mesh translucent in Cycles."""
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    shader = nodes.get("Principled BSDF")
    output = next((node for node in nodes if node.type == "OUTPUT_MATERIAL"), None)
    if shader is None or output is None:
        raise ValueError("neutral clay material lacks its expected Principled/output nodes")
    for link in list(output.inputs["Surface"].links):
        links.remove(link)
    transparent = nodes.new("ShaderNodeBsdfTransparent")
    mix = nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = transparent_fraction
    links.new(shader.outputs["BSDF"], mix.inputs[1])
    links.new(transparent.outputs["BSDF"], mix.inputs[2])
    links.new(mix.outputs["Shader"], output.inputs["Surface"])
    if hasattr(material, "surface_render_method"):
        try:
            material.surface_render_method = "DITHERED"
        except (TypeError, ValueError):
            pass
    material["chart_appraisal_transparent_fraction"] = transparent_fraction


def _curve(bpy, name, paths, material, radius):
    paths = [path for path in paths if len(path) >= 2]
    if not paths:
        return None
    data = bpy.data.curves.new(name + "Curve", type="CURVE")
    data.dimensions = "3D"
    data.resolution_u = 1
    data.bevel_depth = radius
    data.bevel_resolution = 1
    for points in paths:
        spline = data.splines.new("POLY")
        spline.points.add(len(points) - 1)
        for point, xyz in zip(spline.points, points):
            point.co = (*[float(value) for value in xyz], 1.0)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    data.materials.append(material)
    return obj


def _marker(bpy, name, point, radius, material):
    x, y, z = point
    vertices = [[x + radius, y, z], [x - radius, y, z],
                [x, y + radius, z], [x, y - radius, z],
                [x, y, z + radius], [x, y, z - radius]]
    faces = [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4],
             [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]
    obj = _mesh_object(bpy, name, vertices, faces)
    obj.data.materials.append(material)
    return obj


def _mask_indices(chart, name):
    value = chart["masks"][name]
    return value["indices"] if isinstance(value, dict) else value


def _section_path(section):
    points = [list(point) for point in section["points"]]
    if points and points[0] != points[-1]:
        points.append(list(points[0]))
    return points


def _collar_edge_paths(chart, cage):
    paths = []
    counts = {}
    for name in ("left-shoulder-collar", "right-shoulder-collar",
                 "left-elbow-collar", "right-elbow-collar"):
        members = set(_mask_indices(chart, name))
        edges = set()
        for face in cage["faces"]:
            for a, b in zip(face, face[1:] + face[:1]):
                if a in members or b in members:
                    edges.add(tuple(sorted((a, b))))
        counts[name] = len(edges)
        paths.extend([[cage["vertices"][a], cage["vertices"][b]]
                      for a, b in sorted(edges)])
    return paths, counts


def inspect_preparation(*, bpy, render_scene, baseline, compiled_reference,
                        upper_chart, output_dir):
    """Render the exact frozen reference chart and collar selections."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=False)
    _clear_factory_objects(bpy)
    source_vertices = baseline["reference_vertices"]
    source_faces = baseline["reference_faces"]
    cage = compiled_reference["cage"]
    source_obj = _mesh_object(bpy, "FrozenExternalReference", source_vertices, source_faces)
    created = [source_obj]
    render_scene.configure_scene(scene=bpy.context.scene, width=RENDER_WIDTH,
                                 height=RENDER_HEIGHT)
    # Preparation-only ghosting exposes the interior chart while retaining the
    # borrowed source outline. Matrix body materials remain the captured clay.
    _ghost_surface(source_obj.data.materials[0])
    source_material = _material(bpy, "CKUpperChart_SourceSections", (0.95, 0.58, 0.08))
    cage_material = _material(bpy, "CKUpperChart_CageSections", (0.08, 0.56, 0.95))
    guide_material = _material(bpy, "CKUpperChart_SegmentGuides", (0.98, 0.18, 0.06))
    collar_material = _material(bpy, "CKUpperChart_CollarEdges", (0.78, 0.13, 0.74))
    marker_material = _material(bpy, "CKUpperChart_Anchors", (0.1, 0.92, 0.28))
    landmark_material = _material(bpy, "CKUpperChart_SourceLandmarks", (0.96, 0.9, 0.12))
    source_paths = [_section_path(row) for row in upper_chart["sections"].values()]
    cage_paths = [_section_path(row) for row in upper_chart["cage_sections"].values()]
    obj = _curve(bpy, "UpperChart_SourceSections", source_paths, source_material, 0.0025)
    if obj:
        created.append(obj)
    obj = _curve(bpy, "UpperChart_CageSections", cage_paths, cage_material, 0.0020)
    if obj:
        created.append(obj)
    guide_paths = [[upper_chart["anchors"][a], upper_chart["anchors"][b]]
                   for a, b in upper_chart["guide_edges"]]
    obj = _curve(bpy, "UpperChart_SegmentGuides", guide_paths, guide_material, 0.0035)
    if obj:
        created.append(obj)
    collar_paths, collar_counts = _collar_edge_paths(upper_chart, cage)
    obj = _curve(bpy, "UpperChart_CollarEdges", collar_paths, collar_material, 0.0012)
    if obj:
        created.append(obj)
    for name, point in upper_chart["anchors"].items():
        created.append(_marker(bpy, "UpperChart_Anchor_" + name.replace(".", "_"),
                               point, 0.007, marker_material))
    for name, row in upper_chart["landmarks"].items():
        created.append(_marker(bpy, "UpperChart_Landmark_" + name.replace(".", "_"),
                               row["position"], 0.0045, landmark_material))
    bpy.context.view_layer.update()
    images = []
    try:
        for view in PREPARATION_VIEWS:
            path = output_dir / f"upper-chart-{view}.png"
            render_scene.render_view(str(path), view, overlay=False,
                                     width=RENDER_WIDTH, height=RENDER_HEIGHT,
                                     scene=bpy.context.scene)
            images.append(_image_record(path, group="preparation",
                                        artifact_kind="chart-collar-guide", view=view))
        receipt = {
            "status": "prepared-chart-guides-rendered",
            "scope": "frozen external source chart, source/cage sections, cage collar edges, declared guides and selected source landmarks; geometric hypotheses only",
            "source_population": {"vertices": len(source_vertices), "faces": len(source_faces)},
            "cage_population": {"vertices": len(cage["vertices"]), "faces": len(cage["faces"])},
            "source_sections": list(upper_chart["sections"]),
            "cage_sections": list(upper_chart["cage_sections"]),
            "guide_edges": upper_chart["guide_edges"],
            "landmarks": upper_chart["landmarks"],
            "frames": upper_chart["frames"],
            "masks": {name: len(_mask_indices(upper_chart, name))
                      for name in upper_chart["masks"]},
            "collar_edge_counts": collar_counts,
            "body_measurement_populations": upper_chart["body_measurement_populations"],
            "render_configuration": {"engine": "CYCLES CPU", "samples": 12,
                                     "threads": 2, "width": RENDER_WIDTH,
                                     "height": RENDER_HEIGHT,
                                     "views": list(PREPARATION_VIEWS),
                                     "surface": "frozen external reference, smooth shading, prep-only ghost shader with 0.28 transparent mix; no geometry or coordinate changes",
                                     "guides": "source sections gold; cage sections blue; chart lines red-orange; collar incident cage edges purple"},
            "images": images, "image_count": len(images),
        }
        _write_json(output_dir / "preparation-inspection.json", receipt)
        return receipt
    finally:
        _remove_objects(bpy, created)


def _max_distance(first, second):
    if len(first) != len(second) or not first:
        raise ValueError("point arrays have incompatible or empty populations")
    return max(math.sqrt(sum((float(a) - float(b)) ** 2 for a, b in zip(p, q)))
               for p, q in zip(first, second))


def _distribution(values):
    if not values:
        raise ValueError("frozen body measurement population is empty")
    ordered = sorted(float(value) for value in values)
    return {"count": len(ordered), "p95_m": ordered[math.ceil(.95*(len(ordered)-1))],
            "maximum_m": ordered[-1]}


def _movement(first, second, indices):
    return _distribution([math.sqrt(sum((first[index][axis] - second[index][axis]) ** 2
                                        for axis in range(3))) for index in indices])


def _topology_ids(case_id, count, kind):
    return [f"{case_id}:{kind}:v{index:06d}" for index in range(count)]


def _face_ids(case_id, count, kind):
    return [f"{case_id}:{kind}:f{index:06d}" for index in range(count)]


def _gates_for_quality(quality, label):
    volume = quality["signed_volume_m3"]
    return {f"{label}_finite_coordinates": quality["finite_coordinates"],
            f"{label}_connected_closed_manifold": quality["closed_valid"],
            f"{label}_no_degenerate_faces": quality["degenerate_face_count"] == 0,
            f"{label}_positive_finite_volume": math.isfinite(volume) and volume > 0.0}


def _max_component_error(requested, readback):
    if len(requested) != len(readback):
        return None
    return max((abs(float(a) - float(b)) for p, q in zip(requested, readback)
                for a, b in zip(p, q)), default=0.0)


def inspect_case(*, bpy, builder, body, render_scene, compiled, upper_chart, case_map,
                 case, evaluated, baseline_evaluated, baseline_skin,
                 response, output_dir, views):
    """Measure Blender float32 readbacks and render the same raw cage/skin."""
    case = dict(case)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=False)
    _clear_factory_objects(bpy)
    expected_views = BASELINE_VIEWS if case["kind"] == "baseline" else CASE_VIEWS
    views = tuple(views)
    if views != expected_views:
        raise ValueError(f"{case['id']} has views {views!r}; expected {expected_views!r}")

    cage_faces = [list(face) for face in evaluated["faces"]]
    skin_faces = [list(face) for face in compiled["binding"]["skin_faces"]]
    off_cage_faces = [list(face) for face in evaluated["faces"]]
    base_cage_faces = [list(face) for face in baseline_evaluated["faces"]]
    objects = []
    try:
        cage_obj = _mesh_object(bpy, f"Body_{case['id']}_Cage", evaluated["vertices"], cage_faces)
        skin_obj = _mesh_object(bpy, f"Body_{case['id']}_Skin", evaluated["skin_vertices"],
                                skin_faces, subdivision_level=1)
        off_cage_obj = _mesh_object(bpy, f"Body_{case['id']}_PoseOffCage",
                                    evaluated["upper_pose_off_vertices"], off_cage_faces)
        off_skin_obj = _mesh_object(bpy, f"Body_{case['id']}_PoseOffSkin",
                                    evaluated["upper_pose_off_skin_vertices"], skin_faces)
        base_cage_obj = _mesh_object(bpy, f"Body_{case['id']}_ContextBaselineCage",
                                     baseline_evaluated["vertices"], base_cage_faces)
        base_skin_obj = _mesh_object(bpy, f"Body_{case['id']}_ContextBaselineSkin",
                                     baseline_skin, skin_faces, subdivision_level=1)
        # Re-decode the float32 context-baseline cage to verify the same-binding
        # identity intervention against the actual baseline skin readback.
        render_scene.configure_scene(scene=bpy.context.scene, width=RENDER_WIDTH,
                                     height=RENDER_HEIGHT)
        bpy.context.view_layer.update()
        objects.extend((cage_obj, skin_obj, off_cage_obj, off_skin_obj,
                        base_cage_obj, base_skin_obj))
        cage_readback = _mesh_snapshot(cage_obj.data)
        skin_readback = _mesh_snapshot(skin_obj.data)
        off_cage_readback = _mesh_snapshot(off_cage_obj.data)
        off_skin_readback = _mesh_snapshot(off_skin_obj.data)
        base_cage_readback = _mesh_snapshot(base_cage_obj.data)
        base_skin_readback = _mesh_snapshot(base_skin_obj.data)
        evaluated_skin_readback = _evaluated_snapshot(bpy, skin_obj)
        base_evaluated_skin_readback = _evaluated_snapshot(bpy, base_skin_obj)
        decoded_base = builder.decode_skin(
            {"vertices": base_cage_readback["vertices"], "faces": base_cage_readback["faces"]},
            compiled["binding"])
        intervention_obj = _mesh_object(bpy, f"Body_{case['id']}_InterventionSkin",
                                        decoded_base, skin_faces)
        objects.append(intervention_obj)
        bpy.context.view_layer.update()
        intervention_readback = _mesh_snapshot(intervention_obj.data)

        faces_match = (cage_readback["faces"] == cage_faces
                       and skin_readback["faces"] == skin_faces
                       and off_cage_readback["faces"] == off_cage_faces
                       and off_skin_readback["faces"] == skin_faces
                       and base_cage_readback["faces"] == base_cage_faces
                       and base_skin_readback["faces"] == skin_faces
                       and intervention_readback["faces"] == skin_faces)
        cage_quality = builder.mesh_quality(cage_readback["vertices"], cage_readback["faces"])
        skin_quality = builder.mesh_quality(skin_readback["vertices"], skin_readback["faces"])
        evaluated_skin_quality = builder.mesh_quality(evaluated_skin_readback["vertices"],
                                                      evaluated_skin_readback["faces"])
        off_cage_quality = builder.mesh_quality(off_cage_readback["vertices"], off_cage_readback["faces"])
        off_skin_quality = builder.mesh_quality(off_skin_readback["vertices"], off_skin_readback["faces"])
        baseline_cage_quality = builder.mesh_quality(base_cage_readback["vertices"],
                                                     base_cage_readback["faces"])
        baseline_skin_quality = builder.mesh_quality(base_skin_readback["vertices"],
                                                     base_skin_readback["faces"])
        baseline_evaluated_skin_quality = builder.mesh_quality(
            base_evaluated_skin_readback["vertices"], base_evaluated_skin_readback["faces"])
        material = body.material_diagnostics(case_map, cage_readback["vertices"],
                                             cage_readback["faces"])
        populations = upper_chart["body_measurement_populations"]
        actual_girth_response = {}
        for side, population in populations["upper_arm_girth"].items():
            actual_girth_response[side] = {
                "cage": _movement(cage_readback["vertices"], base_cage_readback["vertices"],
                                  population["cage_indices"]),
                "skin": _movement(skin_readback["vertices"], base_skin_readback["vertices"],
                                  population["skin_indices"])}
        actual_isolation = {}
        for name, population in populations["isolation_populations"].items():
            actual_isolation[name] = {
                "cage_max_delta_m": max(math.sqrt(sum((cage_readback["vertices"][i][axis]
                                                        - off_cage_readback["vertices"][i][axis]) ** 2
                                                       for axis in range(3)))
                                         for i in population["cage_indices"]),
                "skin_max_delta_m": max(math.sqrt(sum((skin_readback["vertices"][i][axis]
                                                        - off_skin_readback["vertices"][i][axis]) ** 2
                                                       for axis in range(3)))
                                         for i in population["skin_indices"]),
                "cage_count": population["cage_count"], "skin_count": population["skin_count"],
                "cage_vertex_ids": population["cage_vertex_ids"],
                "skin_vertex_ids": population["skin_vertex_ids"]}

        material_gates = {f"cage_material_{name}": passed
                          for name, passed in material["gates"].items()}
        gates = {
            "raw_topology_matches_frozen_cage_and_binding": faces_match,
            **_gates_for_quality(cage_quality, "raw_cage"),
            **_gates_for_quality(skin_quality, "raw_decoded_skin"),
            **_gates_for_quality(evaluated_skin_quality, "evaluated_skin_subd1"),
            **_gates_for_quality(off_cage_quality, "pose_off_cage"),
            **_gates_for_quality(off_skin_quality, "pose_off_skin"),
            **_gates_for_quality(baseline_cage_quality, "context_baseline_cage"),
            **_gates_for_quality(baseline_skin_quality, "context_baseline_skin"),
            **_gates_for_quality(baseline_evaluated_skin_quality, "context_baseline_skin_subd1"),
            "same_binding_baseline_intervention_readback": _max_distance(
                intervention_readback["vertices"], base_skin_readback["vertices"]) <= 1e-6,
            "cage_material_sample_count_4020": material["sample_count"] == 4020,
            **material_gates,
        }
        for name, measure in actual_isolation.items():
            gates[f"pose_off_isolation_{name}_cage"] = measure["cage_max_delta_m"] <= 1e-6
            gates[f"pose_off_isolation_{name}_skin"] = measure["skin_max_delta_m"] <= 1e-6
        if float(case.get("upper_arm_girth_control", 0.0)) > 0.0:
            for side, measure in actual_girth_response.items():
                gates[f"profile_{side}_cage_p95_response_at_least_1mm"] = measure["cage"]["p95_m"] >= 0.001
                gates[f"profile_{side}_skin_p95_response_at_least_1mm"] = measure["skin"]["p95_m"] >= 0.001
        for name, passed in response.get("gates", {}).items():
            gates[f"requested_{name}"] = bool(passed)

        cage_ids = compiled["cage"]["vertex_ids"]
        cage_face_ids = compiled["cage"]["face_ids"]
        skin_ids = compiled["binding"]["skin_vertex_ids"]
        skin_face_ids = compiled["binding"]["skin_face_ids"]
        diagnostics = {
            "case_id": case["id"], "context": case["context"], "kind": case["kind"],
            "scope": "reference-derived body-envelope construction over frozen cage and binding; no anatomy, tissue, collision, physical, native-generation, or product claim",
            "coordinate_precision": {
                "requested": "Python float arrays from frozen body evaluator and unchanged detail decoder",
                "raw_readback": "Blender mesh coordinates after from_pydata, stored as float32",
                "evaluated_skin": "Blender level-one Catmull-Clark evaluated mesh readback",
                "rendered_cage": "same float32 raw cage readback, smooth shading, no subdivision",
                "rendered_skin": "same Blender level-one evaluated skin readback",
                "response_metrics": "builder response is retained for requested arrays; local map diagnostics, topology/quality, profile response, isolation and intervention use Blender float32 readbacks"},
            "topology": {"frozen_cage_vertex_ids": cage_ids,
                         "frozen_cage_face_ids": cage_face_ids,
                         "frozen_binding_skin_vertex_ids": skin_ids,
                         "frozen_binding_skin_face_ids": skin_face_ids,
                         "evaluated_skin_vertex_ids": _topology_ids(case["id"], len(evaluated_skin_readback["vertices"]), "subd1"),
                         "evaluated_skin_face_ids": _face_ids(case["id"], len(evaluated_skin_readback["faces"]), "subd1"),
                         "evaluated_skin_ids_scope": "ordinal evaluated-mesh order; not semantic external source correspondence"},
            "requested_arrays": {"cage_vertices": evaluated["vertices"], "faces": cage_faces,
                                 "decoded_skin_vertices": evaluated["skin_vertices"],
                                 "skin_faces": skin_faces,
                                 "pose_off_cage_vertices": evaluated["upper_pose_off_vertices"],
                                 "pose_off_skin_vertices": evaluated["upper_pose_off_skin_vertices"]},
            "raw_readback": {"cage": cage_readback, "decoded_skin": skin_readback,
                             "pose_off_cage": off_cage_readback, "pose_off_skin": off_skin_readback,
                             "context_baseline_cage": base_cage_readback,
                             "context_baseline_skin": base_skin_readback,
                             "baseline_intervention_skin": intervention_readback},
            "evaluated_skin_subd1": evaluated_skin_readback,
            "context_baseline_evaluated_skin_subd1": base_evaluated_skin_readback,
            "readback_precision": {
                "cage_max_absolute_component_error_m": _max_component_error(evaluated["vertices"], cage_readback["vertices"]),
                "skin_max_absolute_component_error_m": _max_component_error(evaluated["skin_vertices"], skin_readback["vertices"]),
                "pose_off_cage_max_absolute_component_error_m": _max_component_error(evaluated["upper_pose_off_vertices"], off_cage_readback["vertices"]),
                "pose_off_skin_max_absolute_component_error_m": _max_component_error(evaluated["upper_pose_off_skin_vertices"], off_skin_readback["vertices"]),
                "baseline_decoder_intervention_max_delta_m": _max_distance(intervention_readback["vertices"], base_skin_readback["vertices"])},
            "quality": {"raw_cage": cage_quality, "raw_decoded_skin": skin_quality,
                        "evaluated_skin_subd1": evaluated_skin_quality,
                        "pose_off_cage": off_cage_quality, "pose_off_skin": off_skin_quality,
                        "context_baseline_cage": baseline_cage_quality,
                        "context_baseline_skin": baseline_skin_quality,
                        "context_baseline_evaluated_skin_subd1": baseline_evaluated_skin_quality},
            "rotation_invariant_cage_material_diagnostics": material,
            "frozen_body_measurement_populations": populations,
            "actual_float32_girth_response": actual_girth_response,
            "actual_float32_pose_off_isolation": actual_isolation,
            "requested_pose_isolation": evaluated["isolation"],
            "builder_response": response,
            "gates": gates,
        }
        diagnostics_path = output_dir / "mesh-diagnostics.json"
        _write_json(diagnostics_path, diagnostics)

        # Hide all controls and context comparison objects; visible cage and
        # level-one skin are exactly the readback meshes diagnosed above.
        for obj in (off_cage_obj, off_skin_obj, base_cage_obj, base_skin_obj, intervention_obj):
            obj.hide_render = True
        images = []
        for kind, visible, hidden in (("cage", cage_obj, skin_obj),
                                      ("decoded-skin", skin_obj, cage_obj)):
            visible.hide_render = False
            hidden.hide_render = True
            for view in views:
                path = output_dir / f"{case['id']}-{kind}-{view}.png"
                render_scene.render_view(str(path), view, overlay=False,
                                         width=RENDER_WIDTH, height=RENDER_HEIGHT,
                                         scene=bpy.context.scene)
                images.append(_image_record(path, group=case["id"],
                                            artifact_kind=kind, view=view))
        expected_count = 8 if case["kind"] == "baseline" else 4
        if len(images) != expected_count:
            raise RuntimeError(f"case {case['id']} rendered {len(images)} images; expected {expected_count}")
        receipt = {"case_id": case["id"], "context": case["context"],
                   "kind": case["kind"], "case": case, "scope": diagnostics["scope"],
                   "mesh_diagnostics_path": str(diagnostics_path),
                   "mesh_diagnostics_sha256": _sha256(diagnostics_path),
                   "quality": diagnostics["quality"], "gates": gates,
                   "material_gate_summary": material["gates"],
                   "material_failed_triangle_ids": material["failed_triangle_ids"],
                   "actual_float32_girth_response": actual_girth_response,
                   "actual_float32_pose_off_isolation": {
                       name: {key: value for key, value in row.items()
                              if key not in ("cage_vertex_ids", "skin_vertex_ids")}
                       for name, row in actual_isolation.items()},
                   "response": response, "images": images, "image_count": len(images),
                   "render_configuration": {"engine": "CYCLES CPU", "samples": 12,
                                            "threads": 2, "width": RENDER_WIDTH,
                                            "height": RENDER_HEIGHT, "views": list(views),
                                            "cage": "Blender float32 readback, smooth shading, no subdivision",
                                            "decoded_skin": "Blender float32 readback, smooth shading, level-one Catmull-Clark",
                                            "camera": "captured renderer fixed orthographic cameras and crop"}}
        _write_json(output_dir / "inspection.json", receipt)
        return receipt
    finally:
        _remove_objects(bpy, objects)
