"""One frozen reference-derived envelope compiler and cage-only skin decoder.

Blender access is injected by the reviewed experiment launcher. This module
performs no input discovery, imports of anatomy/drivers, rendering or execution.
"""

import copy
import math
from collections import Counter


VERSION = "reference-envelope-001"
DECIMATION_RATIO = 0.19
CAGE_VERTEX_LIMITS = (1500, 2500)
BODY_REGIONS = ("torso", "pelvis", "thigh", "calf")


def add(a, b):
    return [x + y for x, y in zip(a, b)]


def sub(a, b):
    return [x - y for x, y in zip(a, b)]


def mul(a, value):
    return [x * value for x in a]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2],
            a[0]*b[1]-a[1]*b[0]]


def norm(a):
    return math.sqrt(dot(a, a))


def unit(a):
    length = norm(a)
    if length <= 1e-12 or not math.isfinite(length):
        raise ValueError("degenerate/nonfinite local triangle basis")
    return mul(a, 1.0 / length)


def smoothstep(low, high, value):
    t = max(0.0, min(1.0, (value-low)/(high-low)))
    return t*t*(3.0-2.0*t)


def quantile(values, fraction):
    if not values:
        raise ValueError("empty preregistered measurement population")
    ordered = sorted(values)
    return ordered[int(math.ceil(fraction*(len(ordered)-1)))]


def distribution(values):
    return {"count": len(values), "p50_m": quantile(values, 0.5),
            "p95_m": quantile(values, 0.95), "maximum_m": max(values)}


def mesh_quality(vertices, faces):
    edges, directions = Counter(), Counter()
    adjacency = [set() for _ in vertices]
    degenerate, invalid = [], []
    volume = 0.0
    finite = all(len(point) == 3 and all(math.isfinite(float(v)) for v in point)
                 for point in vertices)
    for face_id, face in enumerate(faces):
        if (len(face) < 3 or len(set(face)) != len(face)
                or any(not isinstance(i, int) or i < 0 or i >= len(vertices)
                       for i in face)):
            invalid.append(face_id)
            continue
        area = 0.0
        for j in range(1, len(face)-1):
            a, b, c = (vertices[i] for i in (face[0], face[j], face[j+1]))
            area += norm(cross(sub(b, a), sub(c, a))) * 0.5
            volume += dot(a, cross(b, c))/6.0
        if not math.isfinite(area) or area <= 1e-12:
            degenerate.append(face_id)
        for a, b in zip(face, list(face[1:])+[face[0]]):
            edges[tuple(sorted((a, b)))] += 1
            directions[(a, b)] += 1
            adjacency[a].add(b)
            adjacency[b].add(a)
    unseen, components = set(range(len(vertices))), 0
    while unseen:
        components += 1
        stack = [unseen.pop()]
        while stack:
            for neighbor in adjacency[stack.pop()]:
                if neighbor in unseen:
                    unseen.remove(neighbor)
                    stack.append(neighbor)
    boundary = sum(n == 1 for n in edges.values())
    nonmanifold = sum(n != 2 for n in edges.values())
    winding_errors = sum(directions[(a, b)] != 1 or directions[(b, a)] != 1
                         for a, b in edges if edges[(a, b)] == 2)
    return {"vertex_count": len(vertices), "face_count": len(faces),
            "finite_coordinates": finite, "connected_components": components,
            "boundary_edge_count": boundary,
            "nonmanifold_edge_count": nonmanifold,
            "inconsistent_edge_winding_count": winding_errors,
            "degenerate_face_count": len(degenerate),
            "degenerate_face_indices": degenerate,
            "invalid_face_indices": invalid, "signed_volume_m3": volume,
            "closed_valid": (finite and components == 1 and not boundary
                             and not nonmanifold and not winding_errors
                             and not invalid and not degenerate)}


def fan_triangles(faces):
    """Same fixed cyclic fan as retained semantic diagnostics."""
    triangles = []
    for face in faces:
        loop = list(face[1:])+[face[0]]
        triangles.extend([[loop[0], loop[j], loop[j+1]]
                          for j in range(1, len(loop)-1)])
    return triangles


def fold_report(reference_vertices, vertices, faces):
    collapsed, reversed_ids = [], []
    for index, (a, b, c) in enumerate(fan_triangles(faces)):
        rn = cross(sub(reference_vertices[b], reference_vertices[a]),
                   sub(reference_vertices[c], reference_vertices[a]))
        cn = cross(sub(vertices[b], vertices[a]), sub(vertices[c], vertices[a]))
        if norm(cn)*0.5 <= 1e-12:
            collapsed.append(index)
        elif dot(rn, cn) < 0.0:
            reversed_ids.append(index)
    return {"collapsed_count": len(collapsed),
            "reversed_count": len(reversed_ids),
            "collapsed_triangle_indices": collapsed,
            "reversed_triangle_indices": reversed_ids,
            "scope": "finite triangle orientation relative to corresponding context baseline; not collision or hip-quality proof"}


def _region(point, chart):
    x, _, z = point
    ankle = chart["rings"]["ankle"]["centroid"][2]
    knee = chart["rings"]["knee"]["centroid"][2]
    proximal = chart["rings"]["proximal"]["centroid"][2]
    hip = chart["axes"]["hip.L"][2]
    if z >= 1.55:
        return "head-deferred"
    if z < ankle:
        return "feet-deferred"
    if z >= proximal and abs(x) > 0.26:
        return "arms-hands-deferred"
    if z < knee:
        return "calf"
    if z < proximal:
        return "thigh"
    if z <= hip+0.15:
        return "pelvis"
    return "torso"


def source_populations(vertices, ids, chart):
    rows = {name: {"indices": [], "vertex_ids": []} for name in
            BODY_REGIONS+("head-deferred", "feet-deferred", "arms-hands-deferred",
                          "posterior-pelvis", "upper-body-fixed")}
    hip = chart["axes"]["hip.L"]
    chest_z = chart["fixed"]["chest"][0][2]
    for index, (point, identity) in enumerate(zip(vertices, ids)):
        region = _region(point, chart)
        names = [region]
        if (region == "pelvis" and point[1] >= hip[1]+0.04
                and hip[2]-0.15 < point[2] < hip[2]+0.15):
            names.append("posterior-pelvis")
        if point[2] >= chest_z:
            names.append("upper-body-fixed")
        for name in names:
            rows[name]["indices"].append(index)
            rows[name]["vertex_ids"].append(identity)
    if any(not row["indices"] for row in rows.values()):
        raise ValueError("a frozen source population is empty")
    return rows


def _section_loops(vertices, faces, z):
    """Trace triangle-plane loops by immutable mesh-edge provenance."""
    nodes, adjacency, segments = {}, {}, []
    for triangle_id, triangle in enumerate(fan_triangles(faces)):
        hits = {}
        for a, b in zip(triangle, triangle[1:]+triangle[:1]):
            pa, pb = vertices[a], vertices[b]
            da, db = pa[2]-z, pb[2]-z
            if abs(da) <= 1e-12 and abs(db) <= 1e-12:
                raise ValueError("fixed section is coplanar with a mesh edge")
            if abs(da) <= 1e-12:
                key, fraction, point = ("v", a), 0.0, list(pa)
            elif abs(db) <= 1e-12:
                key, fraction, point = ("v", b), 1.0, list(pb)
            elif da*db < 0.0:
                lo, hi = sorted((a, b))
                fraction = (z-vertices[lo][2])/(vertices[hi][2]-vertices[lo][2])
                point = add(vertices[lo], mul(sub(vertices[hi], vertices[lo]), fraction))
                key = ("e", lo, hi)
            else:
                continue
            hits[key] = point
            nodes.setdefault(key, {"point": point, "mesh_edge_or_vertex": list(key),
                                   "intersection_fraction": fraction})
        if len(hits) == 1:
            continue  # Plane touches a vertex but does not cross the triangle.
        if not hits:
            continue
        if len(hits) != 2:
            raise ValueError("fixed section has ambiguous triangle intersection")
        first, second = sorted(hits)
        adjacency.setdefault(first, set()).add(second)
        adjacency.setdefault(second, set()).add(first)
        segments.append({"triangle_index": triangle_id,
                         "endpoints": [list(first), list(second)]})
    if not nodes or any(len(neighbors) != 2 for neighbors in adjacency.values()):
        raise ValueError("fixed section does not form unambiguous closed loops")
    remaining, loops = set(adjacency), []
    while remaining:
        first = min(remaining)
        previous, current, keys = None, first, []
        while True:
            if current in keys:
                if current != first:
                    raise ValueError("section tracing entered a different cycle")
                break
            keys.append(current)
            choices = sorted(adjacency[current] - ({previous} if previous else set()))
            following = choices[0]
            previous, current = current, following
        remaining.difference_update(keys)
        points = [nodes[key]["point"] for key in keys]
        area = abs(sum(a[0]*b[1]-b[0]*a[1]
                       for a, b in zip(points, points[1:]+points[:1])))*0.5
        selected = set(keys)
        loops.append({"loop_index": len(loops), "points": points,
                      "area_m2": area,
                      "x_bounds_m": [min(p[0] for p in points), max(p[0] for p in points)],
                      "mean_x_m": sum(p[0] for p in points)/len(points),
                      "node_provenance": [nodes[key] for key in keys],
                      "triangle_indices": [row["triangle_index"] for row in segments
                                           if tuple(row["endpoints"][0]) in selected]})
    return loops


def bulk_sections(vertices, faces, chart):
    hip = chart["axes"]["hip.L"]
    glute_z = hip[2]-0.035
    calf_z = (chart["rings"]["knee"]["centroid"][2]
              + chart["rings"]["ankle"]["centroid"][2])*0.5
    result = {}
    for name, z in (("glute", glute_z), ("calf", calf_z)):
        loops = _section_loops(vertices, faces, z)
        if name == "glute":
            eligible = [loop for loop in loops
                        if loop["x_bounds_m"][0] < 0.0 < loop["x_bounds_m"][1]]
            if len(eligible) != 1:
                raise ValueError("glute section must have one central closed trunk loop crossing the midline")
            selected = eligible[0]
            points = [p for p in selected["points"] if p[0] >= 0.0]
            # Include exact midline crossings so half-width has no sampling bias.
            for a, b in zip(selected["points"], selected["points"][1:]+selected["points"][:1]):
                if a[0]*b[0] < 0.0:
                    points.append(add(a, mul(sub(b, a), -a[0]/(b[0]-a[0]))))
            measurements = {"lateral_width_m": max(p[0] for p in points)-min(p[0] for p in points),
                            "posterior_projection_m": max(p[1] for p in points)-hip[1]}
            selection_rule = "unique central closed trunk loop crossing x=0; use its x>=0 half including exact midline crossings"
        else:
            eligible = [loop for loop in loops if loop["x_bounds_m"][0] > 0.0]
            if len(eligible) != 1:
                raise ValueError("calf section must have one complete positive-X leg loop")
            selected, points = eligible[0], eligible[0]["points"]
            measurements = {"lateral_width_m": max(p[0] for p in points)-min(p[0] for p in points),
                            "anterior_posterior_depth_m": max(p[1] for p in points)-min(p[1] for p in points)}
            selection_rule = "unique closed leg loop wholly on positive X"
        if any(v <= 0.0 for v in measurements.values()):
            raise ValueError("nonpositive bulk section measurement")
        result[name] = {"z_m": z, "selection_rule": selection_rule,
                        "selected_loop_index": selected["loop_index"],
                        "measurements": measurements, "loops": loops}
    return result


def _local_coordinates(point, origin, edge1, edge2):
    delta = sub(point, origin)
    aa, ab, bb = dot(edge1, edge1), dot(edge1, edge2), dot(edge2, edge2)
    determinant = aa*bb-ab*ab
    if determinant <= 1e-24:
        raise ValueError("collapsed correspondence triangle Gram matrix")
    u = (dot(delta, edge1)*bb-dot(delta, edge2)*ab)/determinant
    v = (dot(delta, edge2)*aa-dot(delta, edge1)*ab)/determinant
    return u, v


def compile_reference(*, bpy, Vector, BVHTree, baseline, chart):
    """Run exactly one topology reduction and freeze correspondence/profile."""
    source = baseline["reference_vertices"]
    source_faces = baseline["reference_faces"]
    if len(source) != 10582 or len(source_faces) != 10590:
        raise ValueError("reference input counts differ from reviewed source")
    mesh = bpy.data.meshes.new("ReferenceEnvelope_CompilationInput")
    mesh.from_pydata(source, [], source_faces)
    mesh.update()
    obj = bpy.data.objects.new("ReferenceEnvelope_CompilationInput", mesh)
    bpy.context.scene.collection.objects.link(obj)
    try:
        modifier = obj.modifiers.new("Frozen_Ratio_019", "DECIMATE")
        modifier.decimate_type = "COLLAPSE"
        modifier.ratio = DECIMATION_RATIO
        modifier.use_collapse_triangulate = True
        modifier.use_symmetry = False
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        output_mesh = evaluated.to_mesh()
        try:
            vertices = [[float(v) for v in row.co] for row in output_mesh.vertices]
            faces = [list(row.vertices) for row in output_mesh.polygons]
        finally:
            evaluated.to_mesh_clear()
    finally:
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)
    if any(len(face) != 3 for face in faces):
        raise ValueError("frozen collapse triangulation returned non-triangles")
    cage_quality = mesh_quality(vertices, faces)
    source_quality = mesh_quality(source, source_faces)
    vertex_limit_pass = CAGE_VERTEX_LIMITS[0] <= len(vertices) <= CAGE_VERTEX_LIMITS[1]
    if not cage_quality["closed_valid"] or not vertex_limit_pass:
        raise ValueError(f"frozen coarsening failed: {cage_quality}; vertex_limits_pass={vertex_limit_pass}")
    populations = source_populations(source, baseline["reference_vertex_ids"], chart)
    tree = BVHTree.FromPolygons([Vector(p) for p in vertices], faces, all_triangles=True)
    reference_areas = [norm(cross(sub(vertices[b], vertices[a]),
                                  sub(vertices[c], vertices[a]))) for a, b, c in faces]
    rows, residual_lengths = [], []
    for point in source:
        closest, _, triangle_index, _ = tree.find_nearest(Vector(point))
        if closest is None or triangle_index is None:
            raise ValueError("no nearest coarse cage triangle")
        a, b, c = (vertices[i] for i in faces[triangle_index])
        e1, e2 = sub(b, a), sub(c, a)
        near = [float(v) for v in closest]
        bu, bv = _local_coordinates(near, a, e1, e2)
        residual = sub(point, near)
        du, dv = _local_coordinates(residual, [0.0]*3, e1, e2)
        normal_distance = dot(residual, unit(cross(e1, e2)))
        rows.append({"triangle_index": int(triangle_index),
                     "barycentric": [1.0-bu-bv, bu, bv],
                     "local_detail": [du, dv, normal_distance]})
        residual_lengths.append(norm(residual))
    residuals = {name: distribution([residual_lengths[i] for i in population["indices"]])
                 for name, population in populations.items()}
    hip = chart["axes"]["hip.L"]
    profile_weights, depth_vectors = [], []
    for x, y, z in vertices:
        t = (z-(hip[2]-0.15))/0.30
        zw = math.sin(math.pi*t)**2 if 0.0 < t < 1.0 else 0.0
        weight = zw*smoothstep(0.02, 0.10, y-hip[1])*(1.0-smoothstep(0.22, 0.26, abs(x)))
        profile_weights.append(weight)
        depth_vectors.append([0.0, max(y-hip[1], 0.0), 0.0])
    cage = {"vertices": vertices, "faces": faces,
            "vertex_ids": [f"{VERSION}:envelope:v{i:05d}" for i in range(len(vertices))],
            "face_ids": [f"{VERSION}:envelope:f{i:05d}" for i in range(len(faces))]}
    binding = {"triangles": faces, "rows": rows,
               "reference_double_areas": reference_areas,
               "skin_faces": copy.deepcopy(source_faces),
               "skin_vertex_ids": list(baseline["reference_vertex_ids"]),
               "skin_face_ids": list(baseline["reference_face_ids"]),
               "source_populations": populations,
               "offset_law": "edge-local tangential detail plus normal distance times sqrt(current/reference double-area); geometric heuristic only"}
    decoded = decode_skin(cage, binding)
    reconstruction_error = max(norm(sub(a, b)) for a, b in zip(source, decoded))
    source_sections = bulk_sections(source, source_faces, chart)
    cage_sections = bulk_sections(vertices, faces, chart)
    bulk_comparisons = {}
    for section_name in source_sections:
        bulk_comparisons[section_name] = {}
        for name, reference in source_sections[section_name]["measurements"].items():
            current = cage_sections[section_name]["measurements"][name]
            absolute_error = abs(current-reference)
            relative_error = absolute_error/reference
            bulk_comparisons[section_name][name] = {
                "reference_m": reference, "cage_m": current,
                "absolute_error_m": absolute_error, "relative_error": relative_error,
                "pass": absolute_error <= 0.010 and relative_error <= 0.05}
    gates = {"cage_vertex_limits": vertex_limit_pass,
             "closed_cage": cage_quality["closed_valid"],
             "closed_reference": source_quality["closed_valid"],
             "positive_cage_volume": cage_quality["signed_volume_m3"] > 0.0,
             "neutral_reconstruction": reconstruction_error <= 1e-6,
             "body_residual_limits": all(residuals[name]["p95_m"] <= 0.008
                                         and residuals[name]["maximum_m"] <= 0.020
                                         for name in BODY_REGIONS),
             "coarse_bulk_sections": all(row["pass"] for section in bulk_comparisons.values()
                                         for row in section.values())}
    return {"version": VERSION, "cage": cage, "binding": binding,
            "profile": {"weights": profile_weights, "depth_vectors": depth_vectors,
                        "active_vertex_indices": [i for i, w in enumerate(profile_weights) if w > 0.0],
                        "scope": "independent posterior pelvic depth surrogate"},
            "chart": copy.deepcopy(chart),
            "compilation": {"decimation_ratio": DECIMATION_RATIO,
                            "quality": cage_quality, "source_quality": source_quality,
                            "residuals": residuals,
                            "bulk_sections": {"source": source_sections, "cage": cage_sections,
                                              "comparisons": bulk_comparisons},
                            "neutral_reconstruction_error_m": reconstruction_error,
                            "gates": gates}}


def decode_skin(evaluated_cage, frozen_binding):
    """Construct skin solely from evaluated cage and frozen local detail.

    No frame/context/fullness/source-world input or position fallback exists.
    """
    vertices = evaluated_cage["vertices"]
    if evaluated_cage["faces"] != frozen_binding["triangles"]:
        raise ValueError("decoder cage topology differs from frozen binding")
    bases = []
    for triangle, reference_area in zip(frozen_binding["triangles"],
                                        frozen_binding["reference_double_areas"]):
        a, b, c = (vertices[i] for i in triangle)
        e1, e2 = sub(b, a), sub(c, a)
        normal_vector = cross(e1, e2)
        current_area = norm(normal_vector)
        if reference_area <= 1e-12 or current_area <= 1e-12:
            raise ValueError("skin decoder encountered collapsed cage triangle")
        bases.append((a, b, c, e1, e2, unit(normal_vector),
                      math.sqrt(current_area/reference_area)))
    output = []
    for row in frozen_binding["rows"]:
        a, b, c, e1, e2, normal, scale = bases[row["triangle_index"]]
        barycentric = row["barycentric"]
        point = [sum(barycentric[j]*p[axis] for j, p in enumerate((a, b, c)))
                 for axis in range(3)]
        u, v, distance = row["local_detail"]
        point = add(point, add(add(mul(e1, u), mul(e2, v)),
                               mul(normal, distance*scale)))
        if not all(math.isfinite(value) for value in point):
            raise ValueError("nonfinite decoded skin vertex")
        output.append(point)
    return output


def build_cases():
    definitions = (("baseline", 1.0, 0.0, 0.0),
                   ("thigh-length", 1.1, 0.0, 0.0),
                   ("posterior-depth", 1.0, 0.20, 0.0),
                   ("hip-flexion", 1.0, 0.0, 20.0),
                   ("combined", 1.1, 0.20, 20.0))
    return [{"id": f"{context}-{kind}", "context": context, "kind": kind,
             "thigh_length_multiplier": length,
             "posterior_depth_control": depth,
             "hip_flexion_degrees": pose}
            for context in ("human", "anthro-lower-body")
            for kind, length, depth, pose in definitions]


def _rotate_hip(point, origin, degrees):
    x, y, z = sub(point, origin)
    angle = math.radians(degrees)
    cosine, sine = math.cos(angle), math.sin(angle)
    return add(origin, [x, y*cosine+z*sine, -y*sine+z*cosine])


def evaluate_envelope(compiled, case, human, anthro, semantic):
    """Independent profile then shared semantic frame mapping; no skin warp."""
    if case not in build_cases():
        raise ValueError("case differs from exact frozen ten-case matrix")
    chart = compiled["chart"]
    target_recipe = copy.deepcopy(human if case["context"] == "human" else anthro)
    for side in ("L", "R"):
        hip_key, knee_key, ankle_key = (f"{j}.{side}" for j in ("hip", "knee", "ankle"))
        source_delta = mul(sub(chart["axes"][knee_key], chart["axes"][hip_key]),
                           1.0/semantic.SCALE)
        context_thigh = add(source_delta, sub(
            sub(target_recipe["rest_anchors"][knee_key], human["rest_anchors"][knee_key]),
            sub(target_recipe["rest_anchors"][hip_key], human["rest_anchors"][hip_key])))
        knee_delta = mul(context_thigh, case["thigh_length_multiplier"]-1.0)
        for key in (knee_key, ankle_key):
            target_recipe["rest_anchors"][key] = add(target_recipe["rest_anchors"][key], knee_delta)
    labels, controls, targets = semantic.build_controls(chart, human, target_recipe, "heldout-anthro")
    # Retained stance construction plants forefoot z/y. Length adds the knee
    # translation to both foot controls, preserving that context's foot shape.
    # Axis/ring targets were already rebuilt above from translated ankles.
    for side in ("L", "R"):
        hip_key, knee_key = f"hip.{side}", f"knee.{side}"
        context_hip = add(chart["axes"][hip_key], mul(sub(
            (human if case["context"] == "human" else anthro)["rest_anchors"][hip_key],
            human["rest_anchors"][hip_key]), semantic.SCALE))
        context_knee = add(chart["axes"][knee_key], mul(sub(
            (human if case["context"] == "human" else anthro)["rest_anchors"][knee_key],
            human["rest_anchors"][knee_key]), semantic.SCALE))
        knee_delta_world = mul(sub(context_knee, context_hip),
                               case["thigh_length_multiplier"]-1.0)
        # Build the baseline foot controls separately; translate the entire
        # retained baseline foot instead of re-fitting stance after length.
        baseline_recipe = human if case["context"] == "human" else anthro
        base_labels, _, base_targets = semantic.build_controls(chart, human, baseline_recipe, "heldout-anthro")
        for name in (f"{side}.heel", f"{side}.forefoot"):
            targets[labels.index(name)] = add(base_targets[base_labels.index(name)], knee_delta_world)
        pivot = targets[labels.index(f"{side}.hipaxis")]
        for index, label in enumerate(labels):
            if label.startswith(side+".") and label != f"{side}.hipaxis":
                targets[index] = _rotate_hip(targets[index], pivot, case["hip_flexion_degrees"])
    coefficients, residual = semantic.solve_field(controls, targets)
    profiled = [add(point, mul(vector, case["posterior_depth_control"]*weight))
                for point, vector, weight in zip(compiled["cage"]["vertices"],
                                                 compiled["profile"]["depth_vectors"],
                                                 compiled["profile"]["weights"])]
    vertices = [semantic.field_eval(point, controls, coefficients) for point in profiled]
    anchors = {"pelvis": list(targets[labels.index("pelvis")])}
    for side in ("L", "R"):
        for joint in ("hip", "knee", "ankle"):
            anchors[f"{joint}.{side}"] = list(targets[labels.index(f"{side}.{joint}axis")])
    for index, label in enumerate(labels):
        if label.startswith("chest-extremum"):
            anchors[label] = list(targets[index])
    return {"vertices": vertices, "faces": compiled["cage"]["faces"],
            "frame_anchors": anchors, "control_ids": labels,
            "control_source": controls, "control_target": targets,
            "control_coefficients": coefficients, "control_residual_m": residual,
            "jacobian_grid": semantic.jacobian_grid(compiled["cage"]["vertices"], controls, coefficients),
            "profile_active_vertex_indices": compiled["profile"]["active_vertex_indices"],
            "scope": "human reference or lower-body upright-anthro recipe control; no ground contact or anatomy claim"}


def summarize_response(compiled, case, evaluated, skin, baseline_evaluated, baseline_skin):
    populations = compiled["binding"]["source_populations"]
    source_movement = [norm(sub(a, b)) for a, b in zip(skin, baseline_skin)]
    cage_movement = [norm(sub(a, b)) for a, b in zip(evaluated["vertices"], baseline_evaluated["vertices"])]
    skin_by_population = {name: distribution([source_movement[i] for i in row["indices"]])
                          for name, row in populations.items()}
    active = compiled["profile"]["active_vertex_indices"]
    active_response = distribution([cage_movement[i] for i in active])
    anchor_error = max(norm(sub(evaluated["frame_anchors"][key], point))
                       for key, point in baseline_evaluated["frame_anchors"].items())
    intervention = decode_skin(baseline_evaluated, compiled["binding"])
    intervention_error = max(norm(sub(a, b)) for a, b in zip(intervention, baseline_skin))
    posterior_ids = populations["posterior-pelvis"]["indices"]
    skin_projection_delta = max(skin[i][1] for i in posterior_ids)-max(baseline_skin[i][1] for i in posterior_ids)
    cage_projection_delta = max(evaluated["vertices"][i][1] for i in active)-max(baseline_evaluated["vertices"][i][1] for i in active)
    knee_motion = {side: norm(sub(evaluated["frame_anchors"][f"knee.{side}"],
                                 baseline_evaluated["frame_anchors"][f"knee.{side}"]))
                   for side in ("L", "R")}
    gates = {"upper_body_motion": skin_by_population["upper-body-fixed"]["maximum_m"] <= 0.002,
             "baseline_decoder_intervention": intervention_error <= 1e-6}
    if case["kind"] == "posterior-depth":
        gates.update({"fullness_fixed_frame_anchors": anchor_error <= 1e-12,
                      "posterior_skin_response": skin_by_population["posterior-pelvis"]["p95_m"] >= 0.005,
                      "profile_active_cage_response": active_response["p95_m"] >= 0.005,
                      "posterior_skin_projection_increased": skin_projection_delta > 0.0,
                      "posterior_cage_projection_increased": cage_projection_delta > 0.0})
    if case["kind"] == "thigh-length":
        gates["bilateral_knee_length_response"] = all(value >= 0.030 for value in knee_motion.values())
        gates["skin_thigh_length_response"] = skin_by_population["thigh"]["p95_m"] >= 0.010
        gates["cage_length_response"] = max(cage_movement) >= 0.030
    return {"skin_movement_by_source_population": skin_by_population,
            "profile_active_cage_movement": active_response,
            "frame_anchor_maximum_delta_m": anchor_error,
            "decoder_baseline_envelope_intervention_error_m": intervention_error,
            "posterior_skin_projection_delta_m": skin_projection_delta,
            "posterior_cage_projection_delta_m": cage_projection_delta,
            "knee_motion_m": knee_motion, "gates": gates,
            "intervention_scope": "same compiled binding/detail, corresponding evaluated context baseline envelope; decoder has no fullness/context input"}
