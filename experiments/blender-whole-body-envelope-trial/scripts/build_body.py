"""Frozen reference-envelope upper/lower construction and material diagnostics.

No geometry runs at import. The reviewed runner injects the retained lower
adapter, decoder, semantic math and BVH primitives. No chart fitting occurs.
"""

import math


VERSION = "whole-body-envelope-001"
JACOBIAN_STEP_M = 1e-5
MINIMUM_LOCAL_DETERMINANT = 1e-8
DISTORTION_RATIO_LIMITS = (0.20, 5.0)
UPPER_SEGMENTS = ("thorax", "shoulder_bridge.L", "upper_arm.L", "forearm.L",
                  "shoulder_bridge.R", "upper_arm.R", "forearm.R")


def add(a, b):
    return [x+y for x, y in zip(a, b)]


def sub(a, b):
    return [x-y for x, y in zip(a, b)]


def mul(a, scalar):
    return [x*scalar for x in a]


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def cross(a, b):
    return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]


def norm(a):
    return math.sqrt(dot(a, a))


def unit(a):
    length = norm(a)
    if not math.isfinite(length) or length <= 1e-12:
        raise ValueError("degenerate/nonfinite vector")
    return mul(a, 1.0/length)


def qmul(a, b):
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return [aw*bw-ax*bx-ay*by-az*bz,
            aw*bx+ax*bw+ay*bz-az*by,
            aw*by-ax*bz+ay*bw+az*bx,
            aw*bz+ax*by-ay*bx+az*bw]


def qconj(q):
    return [q[0], -q[1], -q[2], -q[3]]


def qrotate(q, point):
    return qmul(qmul(q, [0.0]+list(point)), qconj(q))[1:]


def qaxis(axis, degrees):
    angle = math.radians(degrees)*0.5
    return [math.cos(angle)]+mul(unit(axis), math.sin(angle))


def shortest_arc(source, target):
    a, b = unit(source), unit(target)
    cosine = max(-1.0, min(1.0, dot(a, b)))
    if cosine < -1.0+1e-10:
        raise ValueError("antiparallel segment frame has no declared shortest-arc axis")
    return unit([1.0+cosine]+cross(a, b))


def _dual_quaternion(rotation, translation):
    return list(rotation), mul(qmul([0.0]+list(translation), rotation), 0.5)


def _dq_blend(transforms, weights):
    reference = transforms[max(weights, key=weights.get)][0]
    real, dual = [0.0]*4, [0.0]*4
    for name, weight in weights.items():
        qr, qd = transforms[name]
        sign = -1.0 if dot(qr, reference) < 0.0 else 1.0
        real = add(real, mul(qr, sign*weight))
        dual = add(dual, mul(qd, sign*weight))
    length = norm(real)
    if length <= 1e-12 or not math.isfinite(length):
        raise ValueError("dual-quaternion blend has a zero/nonfinite real part")
    real, dual = mul(real, 1.0/length), mul(dual, 1.0/length)
    dual = sub(dual, mul(real, dot(real, dual)))
    translation = mul(qmul(dual, qconj(real))[1:], 2.0)
    return real, translation


def _dq_point(transforms, weights, point):
    rotation, translation = _dq_blend(transforms, weights)
    return add(qrotate(rotation, point), translation)


def _smoothstep(low, high, value):
    t = max(0.0, min(1.0, (value-low)/(high-low)))
    return t*t*(3.0-2.0*t)


def _quantile(values, q):
    if not values:
        raise ValueError("empty frozen measurement population")
    ordered = sorted(values)
    return ordered[int(math.ceil(q*(len(ordered)-1)))]


def _distribution(values):
    return {"count": len(values), "p95_m": _quantile(values, .95),
            "maximum_m": max(values)}


def build_cases():
    recipes = (("baseline", 1.0, 1.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0),
               ("structural", 1.08, 1.10, 1.10, 0.0, 0.0, 0.0, 0.0, 0.0),
               ("profiles", 1.0, 1.0, 1.0, .10, .20, 0.0, 0.0, 0.0),
               ("pose", 1.0, 1.0, 1.0, 0.0, 0.0, 25.0, 20.0, 20.0),
               ("combined", 1.08, 1.10, 1.10, .10, .20, 25.0, 20.0, 20.0))
    names = ("kind", "shoulder_span_multiplier", "upper_arm_length_multiplier",
             "thigh_length_multiplier", "upper_arm_girth_control", "posterior_depth_control",
             "left_shoulder_flexion_degrees", "left_elbow_flexion_degrees", "hip_flexion_degrees")
    return [{"id": f"{context}-{row[0]}", "context": context, **dict(zip(names, row))}
            for context in ("human", "upright-anthro-structural") for row in recipes]


def _weights_from_attachments(attachments):
    weights = {}
    for row in attachments:
        name, weight = row["segment"], float(row["weight"])
        if name not in UPPER_SEGMENTS or weight < 0.0 or not math.isfinite(weight):
            raise ValueError("unknown segment or invalid frozen attachment weight")
        weights[name] = weights.get(name, 0.0)+weight
    if not weights or abs(sum(weights.values())-1.0) > 1e-6:
        raise ValueError("frozen geodesic attachment weights are not normalized")
    return weights


def _target_frame(source_frame, start, end):
    axis = unit(sub(end, start))
    rotation = shortest_arc(source_frame["axis"], axis)
    return {"origin": list(start), "end": list(end), "axis": axis,
            "transverse": qrotate(rotation, source_frame["transverse"]),
            "depth": qrotate(rotation, source_frame["depth"]),
            "length": norm(sub(end, start))}


def compile_measurement_populations(compiled_reference, upper_chart):
    """Preparation-only metric IDs; freeze in the chart before any body case."""
    result = {"selection_law": "per side: source cage upper_arm weight >= .5 and source material u in [.25,.75]; skin binding triangle ALL corners in that cage population",
              "upper_arm_girth": {}, "isolation_populations": {}}
    for side in ("L", "R"):
        name = f"upper_arm.{side}"
        length = upper_chart["frames"][name]["length"]
        cage_indices = []
        for index, entries in enumerate(upper_chart["attachments"]):
            own = next((row for row in entries if row["segment"] == name), None)
            if own is not None and own["weight"] >= .5 and .25 <= own["material_coordinates"][0]/length <= .75:
                cage_indices.append(index)
        members = set(cage_indices)
        binding = compiled_reference["binding"]
        skin_indices = [index for index, row in enumerate(binding["rows"])
                        if all(vertex in members for vertex in binding["triangles"][row["triangle_index"]])]
        if not cage_indices or not skin_indices:
            raise ValueError(f"frozen central upper-arm girth population is empty for {side}; no threshold fitting allowed")
        result["upper_arm_girth"][side] = {
            "cage_indices": cage_indices, "skin_indices": skin_indices,
            "cage_vertex_ids": [compiled_reference["cage"]["vertex_ids"][i] for i in cage_indices],
            "skin_vertex_ids": [binding["skin_vertex_ids"][i] for i in skin_indices],
            "cage_count": len(cage_indices), "skin_count": len(skin_indices)}
    for name in ("neck-head-fixed", "right-arm"):
        cage_indices = _mask_indices(upper_chart, name)
        skin_indices = upper_chart["source_masks"][name]
        if not cage_indices or not skin_indices:
            raise ValueError(f"frozen actual source isolation population is empty: {name}")
        result["isolation_populations"][name] = {
            "selection_law": "exact Astra chart cage mask and actual external-source mask, without binding-support filtering",
            "cage_indices": list(cage_indices), "skin_indices": list(skin_indices),
            "cage_vertex_ids": [compiled_reference["cage"]["vertex_ids"][i] for i in cage_indices],
            "skin_vertex_ids": [compiled_reference["binding"]["skin_vertex_ids"][i] for i in skin_indices],
            "cage_count": len(cage_indices), "skin_count": len(skin_indices)}
    return result


class CaseMap:
    """One frozen case's full material point map; all fitting is upstream."""

    def __init__(self, *, compiled_reference, upper_chart, case, human_recipe,
                 anthro_recipe, lower_builder, semantic, Vector, BVHTree):
        if case not in build_cases():
            raise ValueError("case differs from frozen whole-body ten-case matrix")
        self.compiled_reference, self.upper_chart, self.case = compiled_reference, upper_chart, case
        self.lower_builder, self.semantic, self.Vector = lower_builder, semantic, Vector
        self.vertices = compiled_reference["cage"]["vertices"]
        self.faces = compiled_reference["cage"]["faces"]
        if len(self.vertices) != 2012 or len(self.faces) != 4020:
            raise ValueError("retained cage differs from frozen 2012/4020 topology")
        if len(upper_chart["attachments"]) != len(self.vertices):
            raise ValueError("upper-chart attachment coverage differs from retained cage")
        self.weights = [_weights_from_attachments(rows) for rows in upper_chart["attachments"]]
        self.frames = upper_chart["frames"]
        if any(name not in self.frames for name in UPPER_SEGMENTS):
            raise ValueError("upper chart does not cover required segment frames")
        self.measurement_populations = upper_chart["body_measurement_populations"]
        self.tree = BVHTree.FromPolygons([Vector(p) for p in self.vertices], self.faces, all_triangles=True)
        lower_kind = {"baseline": "baseline", "structural": "thigh-length",
                      "profiles": "posterior-depth", "pose": "hip-flexion",
                      "combined": "combined"}[case["kind"]]
        lower_context = "human" if case["context"] == "human" else "anthro-lower-body"
        lower_case = next(row for row in lower_builder.build_cases()
                          if row["context"] == lower_context and row["kind"] == lower_kind)
        self.lower_case = lower_case
        self.lower_evaluated = lower_builder.evaluate_envelope(
            compiled_reference, lower_case, human_recipe, anthro_recipe, semantic)
        self.context_anchor_deltas = {}
        self.rest_anchors = {name: list(point) for name, point in upper_chart["anchors"].items()}
        if case["context"] == "upright-anthro-structural":
            for side in ("L", "R"):
                for joint in ("shoulder", "elbow", "wrist"):
                    key = f"{joint}.{side}"
                    delta = mul(sub(anthro_recipe["rest_anchors"][key],
                                    human_recipe["rest_anchors"][key]), semantic.SCALE)
                    self.context_anchor_deltas[key] = delta
                    self.rest_anchors[key] = add(self.rest_anchors[key], delta)
        self.context_rest_anchors = {key: list(value) for key, value in self.rest_anchors.items()}
        chest = self.rest_anchors["chest"]
        for side in ("L", "R"):
            shoulder, elbow, wrist = (f"{joint}.{side}" for joint in ("shoulder", "elbow", "wrist"))
            lateral_delta = (self.rest_anchors[shoulder][0]-chest[0])*(case["shoulder_span_multiplier"]-1.0)
            for key in (shoulder, elbow, wrist):
                self.rest_anchors[key] = add(self.rest_anchors[key], [lateral_delta, 0.0, 0.0])
            length_delta = mul(sub(self.rest_anchors[elbow], self.rest_anchors[shoulder]),
                               case["upper_arm_length_multiplier"]-1.0)
            for key in (elbow, wrist):
                self.rest_anchors[key] = add(self.rest_anchors[key], length_delta)
        self.target_frames = {"thorax": self.frames["thorax"]}
        for side in ("L", "R"):
            for segment, start, end in ((f"shoulder_bridge.{side}", "chest", f"shoulder.{side}"),
                                        (f"upper_arm.{side}", f"shoulder.{side}", f"elbow.{side}"),
                                        (f"forearm.{side}", f"elbow.{side}", f"wrist.{side}")):
                self.target_frames[segment] = _target_frame(self.frames[segment], self.rest_anchors[start], self.rest_anchors[end])
        self.transforms = {name: _dual_quaternion([1.0, 0.0, 0.0, 0.0], [0.0]*3)
                           for name in UPPER_SEGMENTS}
        self.posed_anchors = {name: list(point) for name, point in self.rest_anchors.items()}
        shoulder, elbow, wrist = (self.rest_anchors[f"{name}.L"] for name in ("shoulder", "elbow", "wrist"))
        qshoulder = qaxis([-1.0, 0.0, 0.0], case["left_shoulder_flexion_degrees"])
        qforearm = qmul(qshoulder, qaxis([-1.0, 0.0, 0.0], case["left_elbow_flexion_degrees"]))
        posed_elbow = add(shoulder, qrotate(qshoulder, sub(elbow, shoulder)))
        posed_wrist = add(posed_elbow, qrotate(qforearm, sub(wrist, elbow)))
        self.posed_anchors["elbow.L"], self.posed_anchors["wrist.L"] = posed_elbow, posed_wrist
        self.transforms["upper_arm.L"] = _dual_quaternion(qshoulder, sub(shoulder, qrotate(qshoulder, shoulder)))
        self.transforms["forearm.L"] = _dual_quaternion(qforearm, sub(posed_elbow, qrotate(qforearm, elbow)))
        self.anchor_rotations = {"elbow.L": qshoulder, "wrist.L": qforearm}

    def weights_at(self, point, triangle_index=None):
        if triangle_index is None:
            nearest, _, triangle_index, _ = self.tree.find_nearest(self.Vector(point))
            if nearest is None:
                raise ValueError("no source-cage chart facet for query")
            query = list(nearest)
        else:
            query = point
        indices = self.faces[triangle_index]
        a, b, c = (self.vertices[i] for i in indices)
        e1, e2, delta = sub(b, a), sub(c, a), sub(query, a)
        aa, ab, bb = dot(e1, e1), dot(e1, e2), dot(e2, e2)
        determinant = aa*bb-ab*ab
        if determinant <= 1e-24:
            raise ValueError("source chart facet has a degenerate Gram matrix")
        u = (dot(delta, e1)*bb-dot(delta, e2)*ab)/determinant
        v = (dot(delta, e2)*aa-dot(delta, e1)*ab)/determinant
        weights = {}
        for index, bary in zip(indices, (1.0-u-v, u, v)):
            for name, weight in self.weights[index].items():
                weights[name] = weights.get(name, 0.0)+bary*weight
        return weights

    def lower_point(self, point):
        hip = self.compiled_reference["chart"]["axes"]["hip.L"]
        x, y, z = point
        u = (z-(hip[2]-.15))/.30
        weight = (math.sin(math.pi*u)**2 if 0.0 < u < 1.0 else 0.0)
        weight *= _smoothstep(.02, .10, y-hip[1])*(1.0-_smoothstep(.22, .26, abs(x)))
        profiled = add(point, [0.0, self.case["posterior_depth_control"]*weight*max(y-hip[1], 0.0), 0.0])
        return self.semantic.field_eval(profiled, self.lower_evaluated["control_source"],
                                        self.lower_evaluated["control_coefficients"])

    def upper_rest_point(self, point, weights):
        output = [0.0]*3
        for name, weight in weights.items():
            if name == "thorax":
                mapped = point
            else:
                source, target = self.frames[name], self.target_frames[name]
                relative = sub(point, source["origin"])
                axial = dot(relative, source["axis"])
                transverse = dot(relative, source["transverse"])
                depth = dot(relative, source["depth"])
                girth = 1.0
                if name.startswith("upper_arm."):
                    u = axial/source["length"]
                    if .12 < u < .88:
                        girth += self.case["upper_arm_girth_control"]*math.sin(math.pi*(u-.12)/.76)**2
                mapped = add(target["origin"], add(
                    mul(target["axis"], axial*target["length"]/source["length"]),
                    add(mul(target["transverse"], transverse*girth), mul(target["depth"], depth*girth))))
            output = add(output, mul(mapped, weight))
        return output

    def point_map(self, point, triangle_index=None, upper_pose_enabled=True, weights=None):
        weights = self.weights_at(point, triangle_index) if weights is None else weights
        combined = add(self.lower_point(point), sub(self.upper_rest_point(point, weights), point))
        output = _dq_point(self.transforms, weights, combined) if upper_pose_enabled else combined
        if not all(math.isfinite(value) for value in output):
            raise ValueError("nonfinite whole-body mapped point")
        return output

    def frame_anchors(self, upper_pose_enabled=True):
        target = self.posed_anchors if upper_pose_enabled else self.rest_anchors
        result = {}
        for name, source in self.upper_chart["anchors"].items():
            drift = sub(self.lower_point(source), source)
            if upper_pose_enabled and name in self.anchor_rotations:
                drift = qrotate(self.anchor_rotations[name], drift)
            result[name] = add(target[name], drift)
        result.update(self.lower_evaluated["frame_anchors"])
        return result


def make_case_map(**kwargs):
    return CaseMap(**kwargs)


def _mask_indices(chart, name):
    if name not in chart["masks"]:
        raise ValueError(f"frozen upper chart is missing population {name}")
    value = chart["masks"][name]
    return value["indices"] if isinstance(value, dict) else value


def evaluate_body(case_map):
    mapper = case_map
    vertices = [mapper.point_map(p, weights=w) for p, w in zip(mapper.vertices, mapper.weights)]
    off_vertices = [mapper.point_map(p, upper_pose_enabled=False, weights=w)
                    for p, w in zip(mapper.vertices, mapper.weights)]
    cage, off_cage = {"vertices": vertices, "faces": mapper.faces}, {"vertices": off_vertices, "faces": mapper.faces}
    skin = mapper.lower_builder.decode_skin(cage, mapper.compiled_reference["binding"])
    off_skin = mapper.lower_builder.decode_skin(off_cage, mapper.compiled_reference["binding"])
    anchors, off_anchors = mapper.frame_anchors(), mapper.frame_anchors(False)
    populations = mapper.measurement_populations["isolation_populations"]
    isolation = {}
    for name, prefix in (("neck-head-fixed", "neck_head"), ("right-arm", "contralateral_arm")):
        population = populations[name]
        isolation[f"{prefix}_cage_max_delta_m"] = max(norm(sub(vertices[i], off_vertices[i])) for i in population["cage_indices"])
        isolation[f"{prefix}_skin_max_delta_m"] = max(norm(sub(skin[i], off_skin[i])) for i in population["skin_indices"])
    isolation["neck_anchor_delta_m"] = norm(sub(anchors["neck"], off_anchors["neck"]))
    isolation["contralateral_frame_anchor_max_delta_m"] = max(norm(sub(anchors[f"{name}.R"], off_anchors[f"{name}.R"]))
                                                                for name in ("shoulder", "elbow", "wrist"))
    isolation["gates"] = {name: value <= 1e-6 for name, value in isolation.items()}
    lower_replay_error = max(norm(sub(mapper.lower_point(point), target))
                             for point, target in zip(mapper.vertices, mapper.lower_evaluated["vertices"]))
    return {"vertices": vertices, "faces": mapper.faces, "skin_vertices": skin,
            "frame_anchors": anchors, "rest_frame_anchors": mapper.rest_anchors,
            "upper_pose_off_vertices": off_vertices, "upper_pose_off_skin_vertices": off_skin,
            "upper_pose_off_frame_anchors": off_anchors, "lower_adapter": mapper.lower_evaluated,
            "isolation": isolation,
            "metadata": {"version": VERSION, "case": mapper.case,
                         "composition": "retained lower L(p); add upper M(p)-p; source-weighted normalized dual-quaternion pose",
                         "pose_axes": "world -X shoulder flexion; elbow -X composed under shoulder; front -Y",
                         "context_anchor_deltas_m": mapper.context_anchor_deltas,
                         "lower_adapter_point_replay_error_m": lower_replay_error,
                         "body_measurement_populations": mapper.measurement_populations,
                         "isolation_populations": populations,
                         "isolation_scope": "upper pose-on/off with identical lower hip, structure and profiles; no global rest isolation promise"}}


def _jacobian(point_map, point, step):
    columns = []
    for axis in range(3):
        shift = [0.0]*3
        shift[axis] = step
        columns.append(mul(sub(point_map(add(point, shift)), point_map(sub(point, shift))), .5/step))
    return [[columns[c][r] for c in range(3)] for r in range(3)]


def _matrix_vector(matrix, vector):
    return [dot(row, vector) for row in matrix]


def _determinant(matrix):
    return dot(matrix[0], cross(matrix[1], matrix[2]))


def _cofactor(matrix):
    return [cross(matrix[1], matrix[2]), cross(matrix[2], matrix[0]), cross(matrix[0], matrix[1])]


def _material_triangle_report(source, current, point_map, step=JACOBIAN_STEP_M):
    center = mul(add(add(source[0], source[1]), source[2]), 1.0/3.0)
    jacobian = _jacobian(point_map, center, step)
    determinant = _determinant(jacobian)
    reference_normal = cross(sub(source[1], source[0]), sub(source[2], source[0]))
    current_normal = cross(sub(current[1], current[0]), sub(current[2], current[0]))
    transported = _matrix_vector(_cofactor(jacobian), reference_normal)
    expected_area, current_area = norm(transported), norm(current_normal)
    alignment = dot(unit(transported), unit(current_normal)) if min(expected_area, current_area) > 1e-12 else None
    area_ratio = current_area/expected_area if expected_area > 1e-12 else None
    edge_ratios = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        expected = norm(_matrix_vector(jacobian, sub(source[j], source[i])))
        edge_ratios.append(norm(sub(current[j], current[i]))/expected if expected > 1e-12 else None)
    low, high = DISTORTION_RATIO_LIMITS
    gates = {"positive_local_determinant": math.isfinite(determinant) and determinant > MINIMUM_LOCAL_DETERMINANT,
             "noncollapsed_finite_triangle": math.isfinite(current_area) and current_area*.5 > 1e-12,
             "material_orientation": alignment is not None and alignment > 0.0,
             "area_distortion": area_ratio is not None and low <= area_ratio <= high,
             "edge_distortion": all(value is not None and low <= value <= high for value in edge_ratios)}
    return {"source_centroid": center, "jacobian": jacobian, "local_determinant": determinant,
            "actual_double_area_m2": current_area, "transported_double_area_m2": expected_area,
            "material_normal_alignment_cosine": alignment,
            "actual_to_local_affine_area_ratio": area_ratio,
            "actual_to_local_affine_edge_ratios": edge_ratios, "gates": gates}


def material_diagnostics(case_map, readback_vertices, faces):
    if faces != case_map.faces or len(readback_vertices) != len(case_map.vertices):
        raise ValueError("material diagnostic requires exact frozen cage topology")
    rows = []
    for index, face in enumerate(faces):
        point_map = lambda p, i=index: case_map.point_map(p, triangle_index=i)
        row = _material_triangle_report([case_map.vertices[i] for i in face],
                                        [readback_vertices[i] for i in face], point_map)
        rows.append({"triangle_index": index,
                     "triangle_id": case_map.compiled_reference["cage"]["face_ids"][index], **row})
    names = rows[0]["gates"]
    failed = {name: [row["triangle_id"] for row in rows if not row["gates"][name]] for name in names}
    return {"method": "current finite-triangle normal vs full composed point-map cofactor Jacobian",
            "extension": "each frozen source facet has affine barycentric attachment-weight interpolation, constant normal weight extension; rest coordinates, lower field and dual-quaternion normalization vary under all queries",
            "resolution": "all 4020 cage triangle centroids; central differences on three world axes",
            "step_m": JACOBIAN_STEP_M, "minimum_positive_determinant": MINIMUM_LOCAL_DETERMINANT,
            "distortion_ratio_limits": list(DISTORTION_RATIO_LIMITS),
            "sample_count": len(rows), "rows": rows,
            "failed_triangle_ids": failed, "gates": {name: not ids for name, ids in failed.items()},
            "scope": "local facet extension diagnostics only; not global injectivity, collision or anatomical proof"}


def rigid_rotation_conformance():
    source = [[.1, .2, .3], [.4, .2, .3], [.1, .6, .3]]
    rotation = qaxis([1.0, .3, .2], 160.0)
    translate = [.2, -.3, .5]
    mapping = lambda point: add(qrotate(rotation, point), translate)
    current = [mapping(point) for point in source]
    row = _material_triangle_report(source, current, mapping)
    world_dot = dot(unit(cross(sub(source[1], source[0]), sub(source[2], source[0]))),
                    unit(cross(sub(current[1], current[0]), sub(current[2], current[0]))))
    return {"triangle": row, "bare_world_normal_dot_informational": world_dot,
            "rotation_degrees": 160.0,
            "gates": {**row["gates"], "known_rigid_determinant": abs(row["local_determinant"]-1.0) <= 1e-8,
                      "known_rigid_area_ratio": abs(row["actual_to_local_affine_area_ratio"]-1.0) <= 1e-8,
                      "known_rigid_material_alignment": abs(row["material_normal_alignment_cosine"]-1.0) <= 1e-8}}


def summarize_response(case_map, evaluated, baseline_evaluated):
    mapper = case_map
    cage_movement = [norm(sub(a, b)) for a, b in zip(evaluated["vertices"], baseline_evaluated["vertices"])]
    skin_movement = [norm(sub(a, b)) for a, b in zip(evaluated["skin_vertices"], baseline_evaluated["skin_vertices"])]
    arm_response = {}
    for side, population in mapper.measurement_populations["upper_arm_girth"].items():
        arm_response[side] = {
            "cage": _distribution([cage_movement[i] for i in population["cage_indices"]]),
            "skin": _distribution([skin_movement[i] for i in population["skin_indices"]])}
    intervention = mapper.lower_builder.decode_skin(
        {"vertices": baseline_evaluated["vertices"], "faces": mapper.faces}, mapper.compiled_reference["binding"])
    intervention_error = max(norm(sub(a, b)) for a, b in zip(intervention, baseline_evaluated["skin_vertices"]))
    anchors = evaluated["rest_frame_anchors"]
    base_anchors = baseline_evaluated["rest_frame_anchors"]
    anchor_delta = max(norm(sub(anchors[name], point)) for name, point in base_anchors.items())
    shoulder_span = norm(sub(anchors["shoulder.L"], anchors["shoulder.R"]))
    base_span = norm(sub(base_anchors["shoulder.L"], base_anchors["shoulder.R"]))
    length_ratios = {side: norm(sub(anchors[f"elbow.{side}"], anchors[f"shoulder.{side}"]))/
                    norm(sub(base_anchors[f"elbow.{side}"], base_anchors[f"shoulder.{side}"])) for side in ("L", "R")}
    lower_skin = mapper.lower_builder.decode_skin(mapper.lower_evaluated, mapper.compiled_reference["binding"])
    base_lower = baseline_evaluated["lower_adapter"]
    base_lower_skin = mapper.lower_builder.decode_skin(base_lower, mapper.compiled_reference["binding"])
    lower_response = mapper.lower_builder.summarize_response(
        mapper.compiled_reference, mapper.lower_case, mapper.lower_evaluated,
        lower_skin, base_lower, base_lower_skin)
    gates = {"same_binding_baseline_envelope_intervention": intervention_error <= 1e-6,
             "exact_retained_lower_point_map_replay": evaluated["metadata"]["lower_adapter_point_replay_error_m"] <= 1e-10,
             "retained_lower_upper_body_drift": lower_response["gates"]["upper_body_motion"],
             **{f"retained_lower_{name}": value for name, value in lower_response["gates"].items()},
             **evaluated["isolation"]["gates"]}
    if mapper.case["kind"] == "profiles":
        gates.update({"profile_fixed_upper_frame_anchors": anchor_delta <= 1e-12,
                      "profile_bilateral_arm_cage_response": all(row["cage"]["p95_m"] >= .001 for row in arm_response.values()),
                      "profile_bilateral_arm_skin_response": all(row["skin"]["p95_m"] >= .001 for row in arm_response.values())})
    if mapper.case["kind"] in ("structural", "combined"):
        # The declared width control acts on lateral span; report 3D span too.
        lateral_ratio = abs(anchors["shoulder.L"][0]-anchors["shoulder.R"][0])/abs(base_anchors["shoulder.L"][0]-base_anchors["shoulder.R"][0])
        gates["shoulder_lateral_span_target"] = abs(lateral_ratio-1.08) <= 1e-10
        gates["bilateral_upper_arm_length_target"] = all(abs(value-1.10) <= 1e-10 for value in length_ratios.values())
    return {"arm_response": arm_response, "baseline_envelope_intervention_error_m": intervention_error,
            "rest_upper_anchor_max_delta_m": anchor_delta,
            "shoulder_span_m": shoulder_span, "baseline_shoulder_span_m": base_span,
            "upper_arm_length_ratios": length_ratios, "retained_lower_response": lower_response,
            "neck_global_movement_m": norm(sub(evaluated["frame_anchors"]["neck"], baseline_evaluated["frame_anchors"]["neck"])),
            "contralateral_global_anchor_movement_m": max(norm(sub(evaluated["frame_anchors"][f"{name}.R"], baseline_evaluated["frame_anchors"][f"{name}.R"])) for name in ("shoulder", "elbow", "wrist")),
            "gates": gates}
