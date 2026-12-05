"""Build one baseline or forward reference-driver control phase in Blender."""

import argparse
import copy
import hashlib
import importlib.util
import json
import math
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path


VIEWS = ("front", "side", "rear", "threequarter")
REGIONS = ("abdomen", "pelvis", "thorax", "neck", "head_placeholder",
           "shoulder.L", "shoulder.R", "upper_arm.L", "upper_arm.R",
           "forearm.L", "forearm.R", "hand_placeholder.L", "hand_placeholder.R",
           "hip.L", "hip.R", "thigh.L", "thigh.R", "knee.L", "knee.R",
           "calf.L", "calf.R", "ankle.L", "ankle.R",
           "foot_placeholder.L", "foot_placeholder.R")
RAY_DIRECTIONS = ((1.0, 0.317, 0.173), (0.239, 1.0, 0.413),
                  (0.421, 0.271, 1.0))
RAY_ADVANCE_M = 2e-6
RAY_NEAR_SURFACE_M = 1e-5
RAY_GRAZING_DOT = 1e-5
RAY_MAX_HITS = 256
RAY_MAX_DISTANCE_M = 10.0
GLUTE_STATIONS = (0.12, 0.25, 0.5, 0.75, 0.9)
GLUTE_ANGLES_DEGREES = (0, 45, 90, 135, 180, 225, 270, 315)
DISPLAY_SUBDIVISION = 1


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_digest(value):
    payload = {key: item for key, item in value.items() if key != "recipe_sha256"}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode("utf-8")).hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True,
                                    allow_nan=False) + "\n")


def load_module(name, path):
    if not path.is_file():
        raise FileNotFoundError(f"captured dependency is missing: {path}")
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load captured dependency: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def add(a, b):
    return [a[index] + b[index] for index in range(3)]


def sub(a, b):
    return [a[index] - b[index] for index in range(3)]


def dot(a, b):
    return sum(a[index] * b[index] for index in range(3))


def cross(a, b):
    return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2],
            a[0]*b[1]-a[1]*b[0]]


def norm(a):
    return math.sqrt(dot(a, a))


def bounds(points):
    if not points:
        return {"min": None, "max": None, "extent": None}
    low = [min(float(point[axis]) for point in points) for axis in range(3)]
    high = [max(float(point[axis]) for point in points) for axis in range(3)]
    return {"min": low, "max": high,
            "extent": [high[axis] - low[axis] for axis in range(3)]}


def mesh_report(points, faces):
    edge_uses = Counter()
    adjacency = [[] for _ in points]
    degenerate = 0
    invalid = []
    finite = all(math.isfinite(float(value)) for point in points for value in point)
    for face_index, face in enumerate(faces):
        if (len(face) < 3 or len(set(face)) != len(face)
                or any(not isinstance(index, int) or index < 0 or index >= len(points)
                       for index in face)):
            invalid.append(face_index)
            continue
        area = 0.0
        origin = points[face[0]]
        for corner in range(1, len(face) - 1):
            first = sub(points[face[corner]], origin)
            second = sub(points[face[corner + 1]], origin)
            area += norm(cross(first, second)) * 0.5
        if not math.isfinite(area) or area <= 1e-12:
            degenerate += 1
        for offset, first in enumerate(face):
            second = face[(offset + 1) % len(face)]
            edge_uses[tuple(sorted((first, second)))] += 1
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
    boundary = sum(count == 1 for count in edge_uses.values())
    nonmanifold = sum(count > 2 for count in edge_uses.values())
    return {"vertex_count": len(points), "face_count": len(faces),
            "connected_components": components, "boundary_edge_count": boundary,
            "nonmanifold_edge_count": nonmanifold,
            "degenerate_face_count": degenerate, "invalid_face_indices": invalid[:32],
            "finite_coordinates": finite,
            "valid_for_enclosure_parity": (finite and not invalid and not degenerate
                                             and components == 1 and boundary == 0
                                             and nonmanifold == 0)}


def fan_triangles(faces, face_ids, face_regions):
    triangles, triangle_ids, triangle_regions = [], [], []
    for face_index, face in enumerate(faces):
        if len(face) < 3:
            raise ValueError(f"driver face {face_index} has fewer than three corners")
        # Some stitched loops begin endpoint-midpoint-endpoint, making the
        # original first fan triangle collinear. One fixed cyclic shift
        # avoids that triangle while retaining all vertices and face winding.
        rotated = face[1:] + face[:1]
        for offset in range(1, len(rotated) - 1):
            triangles.append([rotated[0], rotated[offset], rotated[offset + 1]])
            triangle_ids.append(f"{face_ids[face_index]}:fan:{offset - 1}")
            triangle_regions.append(face_regions[face_index])
    return triangles, triangle_ids, triangle_regions


def nearest_on_segment(point, start, end):
    vector = sub(end, start)
    length_sq = dot(vector, vector)
    if length_sq <= 0.0:
        nearest = list(start)
        return norm(sub(point, nearest)), nearest
    amount = min(1.0, max(0.0, dot(sub(point, start), vector) / length_sq))
    nearest = [start[axis] + amount * vector[axis] for axis in range(3)]
    return norm(sub(point, nearest)), nearest


def allowed_segment_for_side(segment_id, side, midline):
    if midline:
        return segment_id in ("trunk_lower", "trunk_upper", "head") or segment_id.startswith("pelvic.")
    suffix = ".L" if side == "L" else ".R"
    if segment_id.endswith((".L", ".R")):
        return segment_id.endswith(suffix)
    return True


def region_mask_for_segment(segment_id, allowed_by_segment, midline):
    if segment_id.startswith("pelvic.") and midline:
        keys = ("pelvic.L", "pelvic.R")
    else:
        keys = (segment_id,)
    output = set()
    for key in keys:
        mask = allowed_by_segment.get(key)
        if mask is None:
            template = next((name for name in allowed_by_segment
                             if "{side}" in name and key.startswith(name.split(".")[0])), None)
            if template is not None:
                mask = allowed_by_segment[template]
                side = "L" if key.endswith(".L") else "R"
                output.update(value.replace("{side}", side) for value in mask)
                continue
            raise ValueError(f"ownership definition lacks segment mask {key}")
        output.update(mask)
    return sorted(output)


def classify_ownership(reference_points, frame_recipe, definition, transform_point):
    anchors = {name: transform_point(point)
               for name, point in frame_recipe["rest_anchors"].items()}
    allowed_by_segment = definition["correspondence"]["ownership"]["allowed_regions_by_segment"]
    segments = frame_recipe["segments"]
    rows = []
    for vertex_index, point in enumerate(reference_points):
        midline = abs(point[0]) <= 1e-6
        side = "midline" if midline else "L" if point[0] > 0 else "R"
        candidates = []
        for segment in segments:
            segment_id = segment["id"]
            if not allowed_segment_for_side(segment_id, side, midline):
                continue
            start = anchors[segment["start"]]
            end = anchors[segment["end"]]
            distance, nearest = nearest_on_segment(point, start, end)
            candidates.append((distance, segment_id, nearest))
        if not candidates:
            raise ValueError(f"no allowed scaffold segments for reference vertex {vertex_index}")
        distance, segment_id, nearest = min(candidates, key=lambda item: (item[0], item[1]))
        regions = region_mask_for_segment(segment_id, allowed_by_segment, midline)
        rows.append({"reference_vertex_index": vertex_index,
                     "side_class": side, "segment_id": segment_id,
                     "allowed_regions": regions, "mapping_distance_m": distance,
                     "scaffold_closest_point_m": nearest})
    return rows


def build_region_bvhs(vertices, triangles, triangle_regions, BVHTree, Vector):
    by_region = defaultdict(list)
    for triangle_index, region in enumerate(triangle_regions):
        by_region[region].append(triangle_index)
    result = {}
    for region, global_indices in by_region.items():
        polygons = [triangles[index] for index in global_indices]
        tree = BVHTree.FromPolygons([Vector(point) for point in vertices], polygons,
                                    all_triangles=True)
        if tree is not None:
            result[region] = {"tree": tree, "global_triangle_indices": global_indices}
    return result


def nearest_allowed_query(point, allowed_regions, region_bvhs, triangle_regions,
                          Vector, tie_epsilon_m=1e-6):
    vector = Vector(point)
    nearest = []
    for region in allowed_regions:
        item = region_bvhs.get(region)
        if item is None:
            continue
        hit = item["tree"].find_nearest(vector)
        if hit is None or hit[0] is None:
            continue
        local_index = int(hit[2])
        if local_index < 0 or local_index >= len(item["global_triangle_indices"]):
            raise ValueError(f"regional BVH returned invalid local triangle index for {region}")
        global_index = item["global_triangle_indices"][local_index]
        nearest.append((float(hit[3]), global_index, hit[0], region))
    if not nearest:
        raise ValueError("nearest search found no triangles in the frozen allowed regions")
    best_distance = min(item[0] for item in nearest)
    candidates = []
    radius = best_distance + tie_epsilon_m
    for region in allowed_regions:
        item = region_bvhs.get(region)
        if item is None:
            continue
        for hit in item["tree"].find_nearest_range(vector, radius):
            local_index = int(hit[2])
            if local_index < 0 or local_index >= len(item["global_triangle_indices"]):
                raise ValueError(f"regional BVH range returned invalid local index for {region}")
            global_index = item["global_triangle_indices"][local_index]
            distance = float(hit[3])
            if distance <= radius:
                candidates.append((global_index, distance, hit[0], region))
    if not candidates:
        chosen = min(nearest, key=lambda item: (item[0], item[1]))
        global_index, closest, region = chosen[1], chosen[2], chosen[3]
    else:
        global_index, _, closest, region = min(candidates, key=lambda item: item[0])
    if triangle_regions[global_index] not in allowed_regions:
        raise ValueError("regional BVH returned a triangle outside the allowed face mask")
    return global_index, [float(value) for value in closest], region


def validate_topology(result, frozen):
    skin = result["skin"]
    for field in ("faces", "vertex_ids", "face_ids", "face_regions", "region_names"):
        if skin.get(field) != frozen.get("driver_" + field):
            raise ValueError(f"generated driver {field} differ from baseline-frozen semantics")
    return True


def case_inputs(coupled, definition, case, baseline_shoulder_span):
    inputs = copy.deepcopy(coupled.default_inputs())
    if case == "shoulder_span":
        inputs["frame"]["structure"]["shoulder_spread"] = 0.05 * baseline_shoulder_span
    elif case == "glute_volume":
        inputs["mass"]["glute_main_fullness"] = math.sqrt(1.2)
    elif case == "hip_flexion":
        inputs["frame"]["pose"].update({"side": "L", "hip_flexion": 20.0,
                                         "knee_flexion": 0.0})
    elif case == "heldout_anthro":
        pass
    elif case != "neutral":
        raise ValueError(f"unknown frozen case {case!r}")
    return inputs


def apply_driver_calibration(cover_recipe, definition):
    calibration = definition["baseline_driver_calibration"]
    radius_multiplier = float(calibration["proxy_radius_multiplier"])
    if not math.isfinite(radius_multiplier) or radius_multiplier <= 0.0:
        raise ValueError("proxy radius calibration must be positive and finite")
    for mass in cover_recipe["anatomy_definition"]["masses"].values():
        mass["semiwidth"] *= radius_multiplier
        mass["semidepth"] *= radius_multiplier
    cover_recipe["recipe_sha256"] = canonical_digest(cover_recipe)
    return cover_recipe


def calibration_functions(definition):
    from mathutils import Euler, Vector

    calibration = definition["baseline_driver_calibration"]
    rotation = Euler(tuple(math.radians(value)
                           for value in calibration["rotation_degrees_xyz"]), "XYZ").to_matrix()
    scale = float(calibration["uniform_scale"])
    translation = Vector(calibration["translation_m"])
    if not math.isfinite(scale) or scale <= 0.0:
        raise ValueError("baseline uniform calibration must be positive and finite")

    def transform(point):
        value = rotation @ Vector(point)
        value = value * scale + translation
        return [float(value[index]) for index in range(3)]

    return transform, rotation, scale, translation


def calibrated_result(result, transform):
    skin = result["skin"]
    for key in ("vertices", "rest_vertices"):
        skin[key] = [transform(point) for point in skin[key]]
    for mass in result["masses"]:
        mass["vertices"] = [transform(point) for point in mass["vertices"]]
        mass["rest_vertices"] = [transform(point) for point in mass["rest_vertices"]]
    support = result["support"]
    for key in ("rest_sites", "posed_sites"):
        support[key] = {site: transform(point) for site, point in support[key].items()}
    return result


def reference_normalization(definition):
    from mathutils import Euler, Vector

    config = definition["reference"]
    rotation = Euler(tuple(math.radians(value)
                           for value in config["rotation_degrees_xyz"]), "XYZ").to_matrix()
    scale = float(config["uniform_scale"])
    translation = Vector(config["translation_m"])
    if not math.isfinite(scale) or scale <= 0.0:
        raise ValueError("reference uniform normalization must be positive and finite")

    def transform(point):
        value = rotation @ Vector(point)
        value = value * scale + translation
        return [float(value[index]) for index in range(3)]

    return transform


def load_reference(bpy, definition, reference_inspection, bundle, transform):
    source_object_name = definition["reference"]["object"]
    with bpy.data.libraries.load(str(bundle), link=False) as (data_from, data_to):
        available = list(data_from.objects)
        if source_object_name not in available:
            raise ValueError(f"reference bundle lacks selected object {source_object_name}")
        data_to.objects = [source_object_name]
    loaded = list(data_to.objects)
    if len(loaded) != 1 or loaded[0] is None or loaded[0].type != "MESH":
        raise TypeError("reference loader did not return exactly the selected mesh object")
    obj = loaded[0]
    mesh = obj.data
    raw_vertices = [[float(axis) for axis in vertex.co] for vertex in mesh.vertices]
    faces = [list(poly.vertices) for poly in mesh.polygons]
    source_metadata = json.loads(reference_inspection.read_text())["source_meshes"][0]
    if obj.name != source_object_name or mesh.name != source_metadata["mesh_name"]:
        raise ValueError("loaded raw reference identity differs from the inspected selection")
    if len(raw_vertices) != source_metadata["raw_mesh_counts"]["vertices"]:
        raise ValueError("loaded raw reference vertex count differs from inspection")
    if len(faces) != source_metadata["raw_mesh_counts"]["polygons"]:
        raise ValueError("loaded raw reference face count differs from inspection")
    config = definition["reference"]
    if len(raw_vertices) != config["basis_vertices"] or len(faces) != config["polygons"]:
        raise ValueError("loaded raw reference counts differ from frozen driver definition")
    normalized = [transform(point) for point in raw_vertices]
    metadata = {
        "object_name": obj.name, "mesh_name": mesh.name,
        "raw_vertex_count": len(raw_vertices), "raw_polygon_count": len(faces),
        "raw_bounds_local_m": bounds(raw_vertices),
        "source_object_transform_ignored": {
            "location": [float(value) for value in obj.location],
            "rotation_euler_radians": [float(value) for value in obj.rotation_euler],
            "scale": [float(value) for value in obj.scale],
            "parent": obj.parent.name if obj.parent else None},
        "source_modifiers_reported_unevaluated": [
            {"name": modifier.name, "type": modifier.type,
             "source_show_viewport": bool(modifier.show_viewport),
             "source_show_render": bool(modifier.show_render),
             "levels": int(modifier.levels) if hasattr(modifier, "levels") else None,
             "render_levels": int(modifier.render_levels) if hasattr(modifier, "render_levels") else None}
            for modifier in obj.modifiers],
        "shape_keys_reported_not_evaluated": [] if mesh.shape_keys is None else
            [key.name for key in mesh.shape_keys.key_blocks],
        "raw_mesh_only": True,
        "normalization": {
            "rotation_degrees_xyz": config["rotation_degrees_xyz"],
            "uniform_scale": config["uniform_scale"],
            "translation_m": config["translation_m"],
            "source_object_and_parent_transforms_applied": False,
            "separate_from_driver_calibration": True,
            "source_modifiers_evaluated": False,
            "shape_keys_evaluated": False},
    }
    return normalized, faces, metadata


def case_specs(phase):
    if phase == "baseline":
        return (("human", "neutral"),)
    return (("human", "shoulder_span"), ("human", "glute_volume"),
            ("human", "hip_flexion"), ("anthro", "heldout_anthro"))


def fan_face_regions(skin):
    return fan_triangles(skin["faces"], skin["face_ids"], skin["face_regions"])


def vertex_region_labels(faces, face_regions, vertex_count):
    labels = [Counter() for _ in range(vertex_count)]
    for face, region in zip(faces, face_regions):
        for vertex in face:
            labels[vertex][region] += 1
    return [min(counter, key=lambda key: (-counter[key], key)) if counter else "unassigned"
            for counter in labels]


def distribution(values):
    if not values:
        return {"count": 0, "mean": None, "p50": None, "p90": None,
                "p95": None, "p99": None, "max": None}
    ordered = sorted(float(value) for value in values)

    def percentile(fraction):
        return ordered[min(len(ordered) - 1,
                           int(math.ceil(fraction * len(ordered))) - 1)]

    return {"count": len(ordered), "mean": sum(ordered) / len(ordered),
            "p50": percentile(.5), "p90": percentile(.9),
            "p95": percentile(.95), "p99": percentile(.99), "max": ordered[-1]}


def residual_components(binding, ownership):
    groups = defaultdict(lambda: {"magnitude": [], "tangent": [], "normal": []})
    for row, owner in zip(binding["correspondence"], ownership):
        components = row["residual_local_m"]
        tangent = math.hypot(components[0], components[1])
        normal = abs(components[2])
        magnitude = math.sqrt(tangent*tangent + normal*normal)
        for key, value in (("magnitude", magnitude), ("tangent", tangent), ("normal", normal)):
            groups[owner["segment_id"]][key].append(value)
    return {region: {key + "_m": distribution(values)
                     for key, values in measures.items()}
            for region, measures in sorted(groups.items())}


def local_bbox_thickness(reference_points, ownership, driver_points,
                         triangles, triangle_regions):
    output = {}
    groups = sorted({row["segment_id"] for row in ownership})
    for group in groups:
        ref_indices = [index for index, row in enumerate(ownership)
                       if row["segment_id"] == group]
        allowed = {region for row in ownership if row["segment_id"] == group
                   for region in row["allowed_regions"]}
        driver_indices = {index for tri, region in zip(triangles, triangle_regions)
                          if region in allowed for index in tri}
        ref_extent = bounds([reference_points[index] for index in ref_indices])["extent"]
        drv_extent = bounds([driver_points[index] for index in sorted(driver_indices)])["extent"]
        output[group] = {"reference_bbox_extent_xyz_m": ref_extent,
                         "driver_bbox_extent_xyz_m": drv_extent,
                         "axis_aligned_Y_thickness_ratio":
                             (ref_extent[1] / drv_extent[1] if drv_extent and drv_extent[1] > 0 else None),
                         "scope": "coarse axis-aligned bbox ratio; not anatomical thickness"}
    return output


def build_skin_bvhs(vertices, faces, BVHTree, Vector):
    return BVHTree.FromPolygons([Vector(point) for point in vertices], faces,
                                all_triangles=False)


RAY_EDGE_TOLERANCE_M = 1e-5


def point_segment_distance(point, start, end):
    segment = sub(end, start)
    length_sq = dot(segment, segment)
    if length_sq <= 0.0:
        return norm(sub(point, start))
    amount = min(1.0, max(0.0, dot(sub(point, start), segment) / length_sq))
    closest = [start[axis] + amount * segment[axis] for axis in range(3)]
    return norm(sub(point, closest))


def ray_parity(tree, point, direction, Vector, vertices, faces):
    origin = Vector(point)
    unit_direction = Vector(direction).normalized()
    nearest = tree.find_nearest(origin)
    if nearest is None or nearest[0] is None:
        return {"state": "ambiguous", "reason": "no_nearest_surface", "hits": None}
    if float(nearest[3]) <= RAY_NEAR_SURFACE_M:
        return {"state": "ambiguous", "reason": "sample_near_surface",
                "distance_m": float(nearest[3]), "hits": None}
    hits = 0
    for _ in range(RAY_MAX_HITS):
        hit = tree.ray_cast(origin, unit_direction, RAY_MAX_DISTANCE_M)
        if hit is None or hit[0] is None:
            return {"state": "inside" if hits % 2 else "outside", "hits": hits}
        location, normal, polygon_index, distance = hit
        distance = float(distance)
        normal_alignment = abs(float(normal.normalized().dot(unit_direction)))
        if distance <= RAY_NEAR_SURFACE_M:
            return {"state": "ambiguous", "reason": "near_or_coincident_hit",
                    "hits": hits, "hit_distance_m": distance}
        if normal_alignment <= RAY_GRAZING_DOT:
            return {"state": "ambiguous", "reason": "grazing_hit", "hits": hits,
                    "normal_direction_dot": normal_alignment}
        polygon = faces[polygon_index]
        boundary_distance = min(
            point_segment_distance(location, Vector(vertices[first]),
                                   Vector(vertices[polygon[(corner + 1) % len(polygon)]]))
            for corner, first in enumerate(polygon))
        if boundary_distance <= RAY_EDGE_TOLERANCE_M:
            return {"state": "ambiguous", "reason": "edge_coincident_hit",
                    "hits": hits, "edge_distance_m": boundary_distance,
                    "edge_tolerance_m": RAY_EDGE_TOLERANCE_M}
        hits += 1
        origin = location + unit_direction * RAY_ADVANCE_M
    return {"state": "ambiguous", "reason": "ray_hit_bound_reached",
            "hits": hits, "max_hits": RAY_MAX_HITS}


def classify_enclosure(sample, tree, skin_quality, Vector, vertices, faces):
    if not skin_quality["valid_for_enclosure_parity"] or tree is None:
        return {"state": "ambiguous", "reason": "evaluated_skin_not_closed_manifold",
                "mesh_quality": skin_quality, "rays": []}
    rays = [ray_parity(tree, sample, direction, Vector, vertices, faces)
            for direction in RAY_DIRECTIONS]
    states = {record["state"] for record in rays}
    if "ambiguous" in states or len(states) != 1:
        state = "ambiguous"
        reason = "ray_disagreement_or_ambiguous_hit"
    else:
        state = next(iter(states))
        reason = None
    return {"state": state, "reason": reason, "rays": rays}


def make_material(bpy, name, color, vertex_attribute=None):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    principled = nodes.get("Principled BSDF")
    principled.inputs["Base Color"].default_value = (*color, 1.0)
    principled.inputs["Roughness"].default_value = 0.82
    if vertex_attribute:
        attribute = nodes.new("ShaderNodeAttribute")
        attribute.attribute_name = vertex_attribute
        material.node_tree.links.new(attribute.outputs["Color"],
                                     principled.inputs["Base Color"])
    return material


def add_mesh(bpy, name, vertices, faces, material, subdivision=DISPLAY_SUBDIVISION,
             vertex_colors=None):
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    if [list(face.vertices) for face in mesh.polygons] != faces:
        raise RuntimeError(f"Blender changed frozen polygon topology for {name}")
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(material)
    if vertex_colors is not None:
        attribute = mesh.color_attributes.new(name="ownership_color",
                                              type="FLOAT_COLOR", domain="POINT")
        for item, color in zip(attribute.data, vertex_colors):
            item.color = (*color, 1.0)
    if subdivision:
        modifier = obj.modifiers.new("Reference control display subdivision", "SUBSURF")
        modifier.subdivision_type = "CATMULL_CLARK"
        modifier.levels = modifier.render_levels = subdivision
    return obj


def support_guides(bpy, sites, edges, material):
    objects = []
    for index, edge in enumerate(edges):
        if len(edge) != 2 or any(site not in sites for site in edge):
            raise ValueError(f"support guide edge {index} references unknown sites")
        data = bpy.data.curves.new(f"SupportGuideCurve{index:03d}", type="CURVE")
        data.dimensions = "3D"
        data.resolution_u = 1
        data.bevel_depth = 0.0035
        data.bevel_resolution = 1
        spline = data.splines.new("POLY")
        spline.points.add(1)
        for target, site_id in zip(spline.points, edge):
            target.co = (*sites[site_id], 1.0)
        data.materials.append(material)
        obj = bpy.data.objects.new(f"SupportGuide{index:03d}", data)
        bpy.context.scene.collection.objects.link(obj)
        objects.append(obj)
    return objects


def evaluate_mesh(obj, bpy):
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        vertices = [[float(value) for value in vertex.co] for vertex in mesh.vertices]
        faces = [list(polygon.vertices) for polygon in mesh.polygons]
        return vertices, faces, mesh_report(vertices, faces)
    finally:
        evaluated.to_mesh_clear()


def render_objects(render_scene, output_dir, stem, active_objects, render_objects,
                   views=VIEWS):
    for obj in render_objects:
        obj.hide_render = obj not in active_objects
    records = {}
    for view in views:
        path = output_dir / f"{stem}-{view}.png"
        render_scene.render_view(str(path), view, width=720, height=960)
        records[view] = {"path": str(path), "sha256": sha256(path),
                         "bytes": path.stat().st_size}
    return records


def proxy_volume(vertices, faces):
    total = 0.0
    for face in faces:
        origin = vertices[face[0]]
        for corner in range(1, len(face) - 1):
            total += dot(origin, cross(vertices[face[corner]], vertices[face[corner + 1]])) / 6.0
    return abs(total)


def mass_material_samples(result, coupled_backend, anatomy_backend, transform):
    samples = []
    states = result["binding"]["mass_state"]
    for side in ("left", "right"):
        mass_id = side + "_glute_main"
        state = states[mass_id]
        for station in GLUTE_STATIONS:
            for angle in GLUTE_ANGLES_DEGREES:
                theta = math.radians(angle)
                point = coupled_backend._mass_material(
                    state, anatomy_backend, station, theta, True)[0]
                samples.append({"mass_id": mass_id, "station": station,
                                "angle_degrees": angle, "point": transform(point)})
    return samples


def build_case_result(coupled, anatomy, frame_backend, recipe, cover_recipe,
                      inputs, transform):
    result = coupled.generate_cover(copy.deepcopy(recipe), copy.deepcopy(cover_recipe),
                                    copy.deepcopy(inputs), frame_backend, anatomy)
    return calibrated_result(result, transform)


def materialize_recipe(coupled, anatomy, frame_recipe, definition):
    recipe = coupled.compile_cover(copy.deepcopy(frame_recipe), anatomy)
    recipe = apply_driver_calibration(recipe, definition)
    return recipe


def load_capture(args):
    control_root = args.control_root.resolve()
    inputs_root = args.inputs_root.resolve()
    definition_path = control_root / "inputs/driver-definition.json"
    definition = json.loads(definition_path.read_text())
    paths = {
        "coupled": inputs_root / "driver/coupled_body.py",
        "anatomy": inputs_root / "driver/anatomical_body.py",
        "frame": inputs_root / "driver/integrate_body.py",
        "render_scene": inputs_root / "renderer/render_scene.py",
        "binder": control_root / "scripts/residual_binding.py",
    }
    return control_root, inputs_root, definition, definition_path, paths


def recipe_record(frame_recipe, frame_file):
    return {"path": str(frame_file), "file_sha256": sha256(frame_file),
            "embedded_recipe_sha256": frame_recipe.get("recipe_sha256"),
            "canonical_digest_valid": canonical_digest(frame_recipe) == frame_recipe.get("recipe_sha256")}


def generate_case(coupled, anatomy, frame_backend, definition, context,
                  case, recipes, baseline_shoulder_span, transform):
    frame_recipe, cover_recipe = recipes[context]
    inputs = case_inputs(coupled, definition, case, baseline_shoulder_span)
    result = build_case_result(coupled, anatomy, frame_backend,
                               frame_recipe, cover_recipe, inputs, transform)
    return inputs, result


def generate_topology(result):
    skin = result["skin"]
    triangles, triangle_ids, triangle_regions = fan_triangles(
        skin["faces"], skin["face_ids"], skin["face_regions"])
    return triangles, triangle_ids, triangle_regions


def rest_anchors_span(frame_recipe):
    anchors = frame_recipe["rest_anchors"]
    return norm(sub(anchors["shoulder.L"], anchors["shoulder.R"]))


def create_scene(bpy, render_scene):
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    render_scene.configure_scene(scene=scene, width=720, height=960)
    return scene


def query_binding(binding_module, reference_vertices, driver_vertices, triangles,
                  triangle_regions, ownership, Vector, BVHTree, tie_epsilon):
    region_bvhs = build_region_bvhs(driver_vertices, triangles, triangle_regions,
                                    BVHTree, Vector)
    selected_records = []

    def query(point, vertex_index):
        owner = ownership[vertex_index]
        triangle_index, closest, region = nearest_allowed_query(
            point, owner["allowed_regions"], region_bvhs,
            triangle_regions, Vector, tie_epsilon)
        if region != triangle_regions[triangle_index]:
            raise ValueError("local-to-global BVH triangle mapping changed face region")
        if region not in owner["allowed_regions"]:
            raise ValueError("selected nearest triangle violates frozen ownership mask")
        selected_records.append({"reference_vertex_index": vertex_index,
                                 "triangle_index": triangle_index,
                                 "triangle_region": region,
                                 "owner_segment_id": owner["segment_id"]})
        return triangle_index, closest

    binding = binding_module.bind_reference(
        reference_vertices, driver_vertices, triangles, query,
        "within 1e-6m of nearest eligible triangle, choose smallest frozen global fan-triangle index",
        [row["segment_id"] for row in ownership])
    if len(selected_records) != len(reference_vertices):
        raise ValueError("nearest correspondence did not record every reference ownership query")
    for vertex_index, row in enumerate(binding["correspondence"]):
        region = triangle_regions[row["triangle_index"]]
        if region not in ownership[vertex_index]["allowed_regions"]:
            raise ValueError(f"frozen binding escaped owner mask at reference vertex {vertex_index}")
    return binding, selected_records


def colors_for_owners(ownership):
    names = sorted({row["segment_id"] for row in ownership})
    colors = {}
    for index, name in enumerate(names):
        hue = ((index * 0.6180339887498949) % 1.0)
        sector = hue * 6.0
        value = 0.76
        chroma = 0.62
        x = chroma * (1.0 - abs((sector % 2.0) - 1.0))
        base = ((chroma, x, 0.0), (x, chroma, 0.0), (0.0, chroma, x),
                (0.0, x, chroma), (x, 0.0, chroma), (chroma, 0.0, x))[int(sector)]
        offset = value - chroma
        colors[name] = tuple(channel + offset for channel in base)
    return [colors[row["segment_id"]] for row in ownership], colors


def transform_result_mass_samples(result, coupled, anatomy, transform):
    return mass_material_samples(result, coupled, anatomy, transform)


def evaluate_reference_variant(bpy, name, points, faces, clay, all_render_objects,
                               subdivision=DISPLAY_SUBDIVISION):
    obj = add_mesh(bpy, name, points, faces, clay, subdivision)
    all_render_objects.append(obj)
    evaluated_vertices, evaluated_faces, quality = evaluate_mesh(obj, bpy)
    return obj, evaluated_vertices, evaluated_faces, quality


def capture_geometry(result):
    skin = result["skin"]
    return {"driver_vertices": copy.deepcopy(skin["vertices"]),
            "driver_rest_vertices": copy.deepcopy(skin["rest_vertices"]),
            "driver_faces": copy.deepcopy(skin["faces"]),
            "driver_vertex_ids": copy.deepcopy(skin["vertex_ids"]),
            "driver_face_ids": copy.deepcopy(skin["face_ids"]),
            "driver_face_regions": copy.deepcopy(skin["face_regions"]),
            "driver_region_names": copy.deepcopy(skin["region_names"])}


def reference_ids(vertex_count, face_count):
    return ([f"human_base:GEO-body_male_realistic:v{index:05d}"
             for index in range(vertex_count)],
            [f"human_base:GEO-body_male_realistic:f{index:05d}"
             for index in range(face_count)])


def frame_folds(baseline_vertices, current_vertices, triangles):
    reversed_count = 0
    collapsed_count = 0
    for triangle in triangles:
        first, second, third = (baseline_vertices[index] for index in triangle)
        base_normal = cross(sub(second, first), sub(third, first))
        first, second, third = (current_vertices[index] for index in triangle)
        current_normal = cross(sub(second, first), sub(third, first))
        if norm(current_normal) <= 1e-12:
            collapsed_count += 1
        elif dot(base_normal, current_normal) < 0.0:
            reversed_count += 1
    return {"reversed_triangle_count": reversed_count,
            "collapsed_triangle_count": collapsed_count,
            "scope": "diagnostic normal comparison; not collision or tissue proof"}


def grouped_displacement(current, baseline, labels):
    groups = defaultdict(list)
    for index, (point, before) in enumerate(zip(current, baseline)):
        groups[labels[index]].append(norm(sub(point, before)))
    return {name: {"displacement_m": distribution(values)}
            for name, values in sorted(groups.items())}


def support_delta(current, baseline):
    before = baseline.get("posed_sites", {})
    after = current.get("posed_sites", {})
    if set(before) != set(after):
        return {"topology_match": False, "changed_site_count": None,
                "max_displacement_m": None}
    distances = {site: norm(sub(after[site], before[site])) for site in before}
    return {"topology_match": True,
            "changed_site_count": sum(distance > 1e-12 for distance in distances.values()),
            "max_displacement_m": max(distances.values(), default=0.0),
            "by_site_m": distances}


def structure_delta(current_binding, baseline_binding):
    before = baseline_binding["structure"]["rest_anchors"]
    after = current_binding["structure"]["rest_anchors"]
    if set(before) != set(after):
        return {"anchor_names_match": False, "max_rest_anchor_displacement_m": None}
    delta = {name: norm(sub(after[name], before[name])) for name in before}
    return {"anchor_names_match": True,
            "max_rest_anchor_displacement_m": max(delta.values(), default=0.0),
            "by_anchor_m": delta}


def proxy_metrics(result):
    output = {}
    for mass in result["masses"]:
        if mass["kind"] != "glute_main":
            continue
        output[mass["id"]] = {
            "nominal_fullness": mass["dimensions"]["fullness"],
            "nominal_radius_multiplier_from_baseline": mass["dimensions"]["fullness"],
            "measured_closed_mesh_volume_m3": proxy_volume(mass["vertices"], mass["faces"]),
            "mesh_quality": mesh_report(mass["vertices"], mass["faces"]),
            "dimensions": mass["dimensions"],
        }
    return output


def render_mass_guides(bpy, result, anatomy, transform, render_scene,
                       output_dir, all_render_objects):
    clay = make_material(bpy, "ReferenceControl_GluteClay", (0.65, 0.31, 0.24))
    guide_material = make_material(bpy, "ReferenceControl_SupportGuide", (0.10, 0.16, 0.24))
    active = []
    for mass in result["masses"]:
        if mass["kind"] == "glute_main":
            active.append(add_mesh(bpy, "Proxy_" + mass["id"], mass["vertices"],
                                   mass["faces"], clay, DISPLAY_SUBDIVISION))
    all_render_objects.extend(active)
    sites = result["support"]["posed_sites"]
    edges = result["support"].get("edges", [])
    guides = support_guides(bpy, sites, edges, guide_material)
    all_render_objects.extend(guides)
    return render_objects(render_scene, output_dir, "glute-proxies-support-guides",
                          active + guides, all_render_objects)


def case_bvhs_and_parity(bpy, BVHTree, Vector, obj, result, coupled, anatomy,
                         transform, output_path):
    points, faces, quality = evaluate_mesh(obj, bpy)
    tree = build_skin_bvhs(points, faces, BVHTree, Vector)
    samples = transform_result_mass_samples(result, coupled, anatomy, transform)
    records = []
    for sample in samples:
        state = classify_enclosure(sample["point"], tree, quality, Vector,
                                   points, faces)
        records.append({**sample, **state})
    counts = {key: sum(record["state"] == key for record in records)
              for key in ("inside", "outside", "ambiguous")}
    report = {
        "sample_count": len(records), "counts": counts,
        "samples": records,
        "sample_law": "captured coupled backend _mass_material(binding.mass_state, anatomy, station, theta, posed=True), then fixed driver calibration",
        "stations": list(GLUTE_STATIONS),
        "angles_degrees": list(GLUTE_ANGLES_DEGREES),
        "expected_samples": 80,
        "parity_valid_skin_quality": quality["valid_for_enclosure_parity"],
        "evaluated_skin_quality": quality,
        "ray_tolerances": {"directions": [list(item) for item in RAY_DIRECTIONS],
                           "advance_m": RAY_ADVANCE_M,
                           "near_surface_m": RAY_NEAR_SURFACE_M,
                           "grazing_abs_normal_dot": RAY_GRAZING_DOT,
                           "edge_distance_m": RAY_EDGE_TOLERANCE_M,
                           "max_hits_per_ray": RAY_MAX_HITS,
                           "max_distance_m": RAY_MAX_DISTANCE_M},
        "limitation": "fixed sampled parity is not collision proof; open/nonmanifold evaluated skin and ray disagreement are ambiguous, never inside-success",
    }
    write_json(output_path, report)
    return report, points, faces, quality


def compile_recipes(coupled, anatomy, frame_backend, inputs_root,
                    definition, contexts):
    recipes = {}
    hashes = {}
    for context in contexts:
        recipe_path = inputs_root / "recipes" / context / "reference-recipe.json"
        frame_recipe = json.loads(recipe_path.read_text())
        embedded = frame_recipe.get("recipe_sha256")
        canonical_valid = frame_backend.recipe_digest(frame_recipe) == embedded
        expected = definition["recipes"][context]["recipe_sha256"]
        if embedded != expected or not canonical_valid:
            raise ValueError(f"{context} recipe file/embedded digest does not match frozen definition")
        cover_recipe = materialize_recipe(coupled, anatomy, frame_recipe, definition)
        recipes[context] = (frame_recipe, cover_recipe)
        hashes[context] = {"file_path": str(recipe_path),
                           "file_sha256": sha256(recipe_path),
                           "embedded_recipe_sha256": embedded,
                           "canonical_digest_valid": canonical_valid,
                           "cover_recipe_sha256": cover_recipe["recipe_sha256"]}
    return recipes, hashes


def baseline_phase(args, bpy, Vector, BVHTree, coupled, anatomy,
                   frame_backend, render_scene, binding_module, definition,
                   control_root, inputs_root):
    output = args.output
    output.mkdir(parents=True, exist_ok=False)
    human_frame_file = inputs_root / "recipes/human/reference-recipe.json"
    frame_recipe = json.loads(human_frame_file.read_text())
    if frame_backend.recipe_digest(frame_recipe) != frame_recipe.get("recipe_sha256"):
        raise ValueError("human frame recipe embedded canonical digest mismatch")
    cover_recipe = materialize_recipe(coupled, anatomy, frame_recipe, definition)
    recipes = {"human": (frame_recipe, cover_recipe)}
    inputs = case_inputs(coupled, definition, "neutral", rest_anchors_span(frame_recipe))
    transform, _rotation, _scale, _translation = calibration_functions(definition)
    reference_transform = reference_normalization(definition)
    ref_vertices, ref_faces, ref_metadata = load_reference(
        bpy, definition, inputs_root / "reference/inspection.json",
        inputs_root / "reference/human_base_meshes_bundle.blend", reference_transform)
    ref_vertex_ids, ref_face_ids = reference_ids(len(ref_vertices), len(ref_faces))
    result = build_case_result(coupled, anatomy, frame_backend, frame_recipe,
                               cover_recipe, inputs, transform)
    topology = capture_geometry(result)
    triangles, triangle_ids, triangle_regions = generate_topology(result)
    ownership = classify_ownership(ref_vertices, frame_recipe, definition, transform)
    binding, selection_records = query_binding(
        binding_module, ref_vertices, topology["driver_vertices"], triangles,
        triangle_regions, ownership, Vector, BVHTree, 1e-6)
    variant_points = {
        str(alpha): binding_module.transport(binding, topology["driver_vertices"],
                                             triangles, alpha)
        for alpha in (0.0, 0.5, 1.0)}
    identity_error = max(norm(sub(a, b)) for a, b in zip(ref_vertices, variant_points["1.0"]))
    context_surface = {"vertices": ref_vertices, "faces": ref_faces}
    source_quality = mesh_report(ref_vertices, ref_faces)
    report_dir = output / "baseline-images"
    report_dir.mkdir()
    scene = create_scene(bpy, render_scene)
    clay = make_material(bpy, "ReferenceControl_NeutralClay", (0.48, 0.50, 0.53))
    ownership_colors, palette = colors_for_owners(ownership)
    ownership_material = make_material(bpy, "ReferenceControl_OwnershipColors",
                                       (0.5, 0.5, 0.5), "ownership_color")
    driver_obj = add_mesh(bpy, "IndependentDriverEnvelope",
                          topology["driver_vertices"], topology["driver_faces"], clay,
                          DISPLAY_SUBDIVISION)
    all_render_objects = [driver_obj]
    images = {"driver": render_objects(render_scene, report_dir, "driver-cage",
                                       [driver_obj], all_render_objects)}
    owner_obj = add_mesh(bpy, "ReferenceOwnership", ref_vertices, ref_faces,
                         ownership_material, DISPLAY_SUBDIVISION, ownership_colors)
    all_render_objects.append(owner_obj)
    images["ownership"] = render_objects(render_scene, report_dir, "ownership",
                                         [owner_obj], all_render_objects)
    variant_objects = {}
    for alpha in (0.0, 0.5, 1.0):
        obj, _points, _faces, _quality = evaluate_reference_variant(
            bpy, f"ReferenceResidualAlpha{alpha:.1f}", variant_points[str(alpha)],
            ref_faces, clay, all_render_objects)
        variant_objects[alpha] = obj
        images[f"residual_alpha_{alpha:.1f}"] = render_objects(
            render_scene, report_dir, f"reference-alpha-{alpha:.1f}", [obj],
            all_render_objects)
    enclosure, evaluated_full_points, evaluated_full_faces, evaluated_quality = \
        case_bvhs_and_parity(bpy, BVHTree, Vector, variant_objects[1.0], result,
                             coupled, anatomy, transform, output / "baseline-enclosure.json")
    guide_images = render_mass_guides(bpy, result, anatomy, transform,
                                      render_scene, report_dir, all_render_objects)
    images["glute_proxies_support_guides"] = guide_images

    support = result["support"]
    state = {
        "version": "reference-driver-control-baseline-01",
        **topology,
        "driver_triangles": triangles,
        "driver_triangle_ids": triangle_ids,
        "driver_triangle_regions": triangle_regions,
        "reference_vertices": ref_vertices,
        "reference_faces": ref_faces,
        "reference_vertex_ids": ref_vertex_ids,
        "reference_face_ids": ref_face_ids,
        "reference_metadata": ref_metadata,
        "reference_quality": source_quality,
        "ownership": ownership,
        "ownership_colors": palette,
        "binding": binding,
        "baseline_structure": copy.deepcopy(result["binding"]["structure"]),
        "baseline_variant_points": variant_points,
        "support_sites": support,
        "human_frame_recipe_sha256": frame_recipe["recipe_sha256"],
        "human_cover_recipe_sha256": cover_recipe["recipe_sha256"],
        "driver_topology_sha256": binding["driver_triangles_sha256"],
    }
    write_json(output / "baseline-binding.json", binding)
    write_json(output / "baseline-state.json", state)
    write_json(output / "human-frame-recipe.json", frame_recipe)
    write_json(output / "human-cover-recipe.json", cover_recipe)
    write_json(output / "neutral-inputs.json", inputs)
    driver_bounds = bounds(topology["driver_vertices"])
    reference_bounds = bounds(ref_vertices)
    ratio = [reference_bounds["extent"][axis] / driver_bounds["extent"][axis]
             if driver_bounds["extent"][axis] > 0 else None for axis in range(3)]
    metrics = {
        "phase": "baseline", "context": "human", "case": "neutral",
        "driver_calibration": definition["baseline_driver_calibration"],
        "mass_measurement_scope": "glute_main_proxy dimensions and fullness remain recipe-space values; measured closed-mesh volumes use calibrated world-space vertices",
        "reference": ref_metadata,
        "driver": {"bounds_m": driver_bounds,
                   "mesh_quality": mesh_report(topology["driver_vertices"], topology["driver_faces"]),
                   "vertex_count": len(topology["driver_vertices"]),
                   "face_count": len(topology["driver_faces"]),
                   "triangle_count": len(triangles),
                   "triangles_sha256": binding["driver_triangles_sha256"]},
        "reference_bounds_m": reference_bounds,
        "proportion_mismatch": {"reference_extent_over_driver_extent_xyz": ratio,
                                "scope": "coarse axis-aligned proportion comparison"},
        "ownership": {"rows": ownership,
                      "class_counts": dict(Counter(row["segment_id"] for row in ownership)),
                      "mapping_distance_m": distribution([row["mapping_distance_m"] for row in ownership]),
                      "selected_triangle_region_allowed": all(
                          triangle_regions[row["triangle_index"]] in ownership[index]["allowed_regions"]
                          for index, row in enumerate(binding["correspondence"]))},
        "binding_identity": {**binding["rest_diagnostics"],
                             "measured_full_residual_max_error_m": identity_error,
                             "identity_is_arithmetic_only": True},
        "residual_components_by_ownership": residual_components(binding, ownership),
        "coarse_local_bbox_thickness": local_bbox_thickness(
            ref_vertices, ownership, topology["driver_vertices"], triangles,
            triangle_regions),
        "glute_main_proxy": proxy_metrics(result),
        "glute_enclosure": {"counts": enclosure["counts"],
                            "sample_count": enclosure["sample_count"],
                            "skin_quality": enclosure["evaluated_skin_quality"],
                            "limitation": enclosure["limitation"]},
        "baseline_display": {"subdivision_level": DISPLAY_SUBDIVISION,
                             "raw_binding_before_subdivision": True,
                             "images": images},
        "support_site_count": len(support["posed_sites"]),
        "frame_backend_recipe": recipe_record(frame_recipe, human_frame_file),
        "cover_definition_recipe_sha256": cover_recipe["recipe_sha256"],
        "limitations": ["Borrowed reference shape is a temporary control surface, not anatomy or production adoption.",
                        "Alpha-zero uses mapped driver points with reference connectivity, not the driver mesh.",
                        "Full-residual identity checks reconstruction arithmetic only.",
                        "Coarse ownership is a driver-region mapping aid, not anatomical segmentation.",
                        "Finite three-ray proxy samples are not collision proof."],
    }
    write_json(output / "baseline-metrics.json", metrics)
    print(json.dumps({"phase": "baseline", "identity_max_error_m": identity_error,
                      "enclosure_counts": enclosure["counts"],
                      "ownership_vertices": len(ownership),
                      "images": images}, sort_keys=True), flush=True)


def forward_phase(args, bpy, Vector, BVHTree, coupled, anatomy,
                  frame_backend, render_scene, binding_module, definition,
                  control_root, inputs_root):
    output = args.output
    output.mkdir(parents=True, exist_ok=False)
    baseline_root = args.baseline_root.resolve()
    baseline_output = baseline_root / "blender-output"
    baseline_run = json.loads((baseline_root / "run.json").read_text())
    state_path = baseline_output / "baseline-state.json"
    binding_path = baseline_output / "baseline-binding.json"
    if baseline_run.get("phase") != "baseline" or baseline_run.get("exit_code") != 0:
        raise ValueError("forward phase requires a successful baseline receipt")
    state = json.loads(state_path.read_text())
    binding = json.loads(binding_path.read_text())
    if binding != state.get("binding"):
        raise ValueError("baseline binding artifact differs from baseline state copy")
    if sha256(state_path) != baseline_run["artifacts"]["blender-output/baseline-state.json"]["sha256"]:
        raise ValueError("baseline state hash differs from successful receipt")
    if sha256(binding_path) != baseline_run["artifacts"]["blender-output/baseline-binding.json"]["sha256"]:
        raise ValueError("baseline binding hash differs from successful receipt")
    transform, _rotation, _scale, _translation = calibration_functions(definition)
    baseline_ref_vertices = state["reference_vertices"]
    baseline_ref_faces = state["reference_faces"]
    baseline_triangles = state["driver_triangles"]
    baseline_triangle_regions = state["driver_triangle_regions"]
    baseline_driver_vertices = state["driver_vertices"]
    baseline_variant = state["baseline_variant_points"]
    ownership = state["ownership"]
    baseline_vertex_regions = vertex_region_labels(
        state["driver_faces"], state["driver_face_regions"], len(baseline_driver_vertices))
    human_frame_path = inputs_root / "recipes/human/reference-recipe.json"
    human_recipe = json.loads(human_frame_path.read_text())
    baseline_shoulder_span = rest_anchors_span(human_recipe)
    contexts = ("human", "anthro")
    recipes, recipe_hashes = compile_recipes(coupled, anatomy, frame_backend,
                                             inputs_root, definition, contexts)
    create_scene(bpy, render_scene)
    clay = make_material(bpy, "ReferenceControl_NeutralClay", (0.48, 0.50, 0.53))
    summaries = {}
    for context, case in case_specs("forward"):
        case_dir = output / context / case
        case_dir.mkdir(parents=True)
        all_render_objects = []
        preexisting_object_pointers = {obj.as_pointer() for obj in bpy.data.objects}
        try:
            inputs, result = generate_case(coupled, anatomy, frame_backend,
                                           definition, context, case, recipes,
                                           baseline_shoulder_span, transform)
            current_topology = capture_geometry(result)
            validate_topology(result, state)
            triangles, triangle_ids, triangle_regions = generate_topology(result)
            if triangles != baseline_triangles:
                raise ValueError("fan-triangulated driver topology differs from baseline")
            if triangle_ids != state["driver_triangle_ids"]:
                raise ValueError("semantic driver triangle IDs differ from baseline")
            if triangle_regions != baseline_triangle_regions:
                raise ValueError("driver triangle regions differ from baseline")
            if current_topology["driver_vertex_ids"] != state["driver_vertex_ids"]:
                raise ValueError("driver semantic vertex IDs differ from baseline")
            variant_points = {str(alpha): binding_module.transport(
                binding, current_topology["driver_vertices"], triangles, alpha)
                for alpha in (0.0, 0.5, 1.0)}
            scene = bpy.context.scene
            case_images = {"driver": {}, "residual_alpha_0.0": {},
                           "residual_alpha_0.5": {}, "residual_alpha_1.0": {}}
            driver_obj = add_mesh(bpy, f"Driver_{context}_{case}",
                                  current_topology["driver_vertices"],
                                  current_topology["driver_faces"], clay,
                                  DISPLAY_SUBDIVISION)
            all_render_objects.append(driver_obj)
            case_images["driver"] = render_objects(
                render_scene, case_dir, f"driver-{context}-{case}",
                [driver_obj], all_render_objects)
            variant_objects = {}
            evaluated_full = None
            evaluated_full_quality = None
            for alpha in (0.0, 0.5, 1.0):
                obj, eval_points, eval_faces, quality = evaluate_reference_variant(
                    bpy, f"Reference_{context}_{case}_a{alpha:.1f}",
                    variant_points[str(alpha)], baseline_ref_faces, clay,
                    all_render_objects)
                variant_objects[alpha] = obj
                case_images[f"residual_alpha_{alpha:.1f}"] = render_objects(
                    render_scene, case_dir, f"reference-{context}-{case}-a{alpha:.1f}",
                    [obj], all_render_objects)
                if alpha == 1.0:
                    evaluated_full = (eval_points, eval_faces)
                    evaluated_full_quality = quality
            case_images["glute_proxies_support_guides"] = render_mass_guides(
                bpy, result, anatomy, transform, render_scene, case_dir,
                all_render_objects)
            enclosure, _eval_points, _eval_faces, _quality = case_bvhs_and_parity(
                bpy, BVHTree, Vector, variant_objects[1.0], result, coupled, anatomy,
                transform, case_dir / "glute-enclosure.json")
            driver_quality = mesh_report(current_topology["driver_vertices"],
                                         current_topology["driver_faces"])
            current_driver_bounds = bounds(current_topology["driver_vertices"])
            base_structure = state.get("baseline_structure")
            if base_structure is not None:
                structural = structure_delta(result["binding"], {"structure": base_structure})
            else:
                structural = {"available": False,
                              "reason": "baseline result structure was not embedded"}
            displacement_by_owner = {}
            for alpha in (0.0, 0.5, 1.0):
                displacement_by_owner[str(alpha)] = grouped_displacement(
                    variant_points[str(alpha)], baseline_variant[str(alpha)],
                    [row["segment_id"] for row in ownership])
            driver_displacement = grouped_displacement(
                current_topology["driver_vertices"], baseline_driver_vertices,
                baseline_vertex_regions)
            mass_stats = proxy_metrics(result)
            support_stats = support_delta(result["support"], state["support_sites"])
            folds = {str(alpha): frame_folds(baseline_ref_vertices,
                                             variant_points[str(alpha)],
                                             fan_triangles(baseline_ref_faces,
                                                           state["reference_face_ids"],
                                                           ["reference"] * len(baseline_ref_faces))[0])
                     for alpha in (0.0, 0.5, 1.0)}
            metrics = {
                "context": context, "case": case,
                "driver_calibration": definition["baseline_driver_calibration"],
                "mass_measurement_scope": "glute_main_proxy dimensions and fullness remain recipe-space values; measured closed-mesh volumes use calibrated world-space vertices",
                "inputs": inputs,
                "inputs_sha256": hashlib.sha256(json.dumps(inputs, sort_keys=True,
                    separators=(",", ":"), allow_nan=False).encode()).hexdigest(),
                "frame_recipe": recipe_hashes[context],
                "cover_recipe_sha256": recipes[context][1]["recipe_sha256"],
                "topology_match": True,
                "driver": {"mesh_quality": driver_quality,
                           "bounds_m": current_driver_bounds,
                           "semantic_ids_match": True,
                           "triangles_sha256": binding["driver_triangles_sha256"]},
                "reference_residual_variants": {
                    "residual_fraction": [0.0, 0.5, 1.0],
                    "displacement_by_frozen_owner_vs_same_baseline_variant_m": displacement_by_owner,
                    "driver_vertex_displacement_by_region_vs_baseline_m": driver_displacement,
                    "normal_reversal_and_collapse": folds},
                "support_change": support_stats,
                "structure_anchor_change": structural,
                "glute_main_proxy": mass_stats,
                "glute_main_enclosure": {"counts": enclosure["counts"],
                                          "sample_count": enclosure["sample_count"],
                                          "skin_quality": enclosure["evaluated_skin_quality"],
                                          "limitation": enclosure["limitation"]},
                "images": case_images,
                "limitations": ["frozen reference correspondences are reused; no nearest refit",
                                "residual transfer is a control diagnostic, not native-generator proof",
                                "static sampled containment is not collision proof"],
            }
            write_json(case_dir / "inputs.json", inputs)
            write_json(case_dir / "metrics.json", metrics)
            write_json(case_dir / "driver-result.json", result)
            summaries[f"{context}/{case}"] = {"status": "completed",
                                              "metrics": "metrics.json"}
        except Exception as error:
            summaries[f"{context}/{case}"] = {"status": "failed",
                                              "error_type": type(error).__name__,
                                              "error": str(error)}
            write_json(case_dir / "case-failure.json", summaries[f"{context}/{case}"])
        finally:
            for obj in list(bpy.data.objects):
                if obj.as_pointer() not in preexisting_object_pointers:
                    if obj.type == "MESH":
                        data = obj.data
                        bpy.data.objects.remove(obj, do_unlink=True)
                        if data.users == 0:
                            bpy.data.meshes.remove(data)
                    elif obj.type == "CURVE":
                        data = obj.data
                        bpy.data.objects.remove(obj, do_unlink=True)
                        if data.users == 0:
                            bpy.data.curves.remove(data)
    write_json(output / "forward-summary.json", {
        "cases": summaries,
        "recipe_hashes": recipe_hashes,
        "all_cases_completed": all(record["status"] == "completed"
                                    for record in summaries.values()),
        "baseline_binding_reused_without_refit": True,
    })
    print(json.dumps({"phase": "forward", "cases": summaries}, sort_keys=True),
          flush=True)
    if any(record["status"] != "completed" for record in summaries.values()):
        raise SystemExit(2)


def main():
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=("baseline", "forward"), required=True)
    parser.add_argument("--control-root", type=Path, required=True)
    parser.add_argument("--inputs-root", type=Path, required=True)
    parser.add_argument("--baseline-root", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    if "--" not in sys.argv:
        parser.error("expected Blender script arguments after the '--' separator")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    bpy.context.preferences.filepaths.use_scripts_auto_execute = False
    control_root, inputs_root, definition, _definition_path, module_paths = load_capture(args)
    bundle = inputs_root / "reference/human_base_meshes_bundle.blend"
    if sha256(bundle) != definition["reference"]["bundle_sha256"]:
        raise ValueError("read-only human base-mesh bundle SHA-256 mismatch")
    if args.output.exists():
        raise FileExistsError(f"refusing to reuse Blender output: {args.output}")
    coupled = load_module("ck_frozen_coupled_body", module_paths["coupled"])
    anatomy = load_module("ck_frozen_anatomical_body", module_paths["anatomy"])
    frame_backend = load_module("ck_frozen_integrate_body", module_paths["frame"])
    render_scene = load_module("ck_frozen_render_scene", module_paths["render_scene"])
    binding_module = load_module("ck_frozen_residual_binding", module_paths["binder"])
    started = time.monotonic()
    if args.phase == "baseline":
        baseline_phase(args, bpy, Vector, BVHTree, coupled, anatomy,
                       frame_backend, render_scene, binding_module, definition,
                       control_root, inputs_root)
    else:
        if args.baseline_root is None:
            raise ValueError("forward phase requires --baseline-root")
        forward_phase(args, bpy, Vector, BVHTree, coupled, anatomy,
                      frame_backend, render_scene, binding_module, definition,
                      control_root, inputs_root)
    print(json.dumps({"phase": args.phase,
                      "blender_version": bpy.app.version_string,
                      "elapsed_seconds": time.monotonic() - started,
                      "project_limit": "diagnostic control only; no production asset/runtime claim"}),
          flush=True)


if __name__ == "__main__":
    main()
