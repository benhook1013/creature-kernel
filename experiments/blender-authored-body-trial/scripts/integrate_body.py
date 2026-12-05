"""Frozen-reference, frame-attached geometric tissue-envelope surrogate.

Compilation is an authoring operation, performed once on the retained cage.
Its explicit mapping policy is authored experimental knowledge, not recovered
muscle anatomy. Forward generation consumes the immutable JSON recipe only.
There is no nearest-surface binding, output fitting, biological simulation,
contact correction, or production compiler/runtime integration.

Coordinates: metres, +X lateral, +Y posterior, +Z superior. All positive pose
angles follow the named anatomical direction; ``side='L'`` means +X. Binding
and replay concern SOURCE CAGE nodes. Subdivision evaluates the posed envelope;
this module makes no evaluated-vertex skin-weight/lineage claim.

No import constructs geometry. Only build_skin imports Blender, after the
experiment's source-ready/freeze barrier. The harness owns scenes and artifacts.
"""

from copy import deepcopy
from hashlib import sha256
import json
from math import cos, isfinite, pi, sin, sqrt


VERSION = "frame-envelope-02"
REGIONS = ("pelvis", "abdomen", "thorax", "upper_arm", "forearm", "thigh", "calf")
IDENTITY = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
SEGMENTS = (
    ("trunk_lower", "pelvis", "chest", None),
    ("trunk_upper", "chest", "neck", "trunk_lower"),
    ("head", "neck", "head", "trunk_upper"),
) + tuple(entry for side in ("L", "R") for entry in (
    (f"clavicle.{side}", "chest", f"shoulder.{side}", "trunk_lower"),
    (f"upper_arm.{side}", f"shoulder.{side}", f"elbow.{side}", f"clavicle.{side}"),
    (f"forearm.{side}", f"elbow.{side}", f"wrist.{side}", f"upper_arm.{side}"),
    (f"pelvic.{side}", "pelvis", f"hip.{side}", None),
    (f"thigh.{side}", f"hip.{side}", f"knee.{side}", f"pelvic.{side}"),
    (f"calf.{side}", f"knee.{side}", f"ankle.{side}", f"thigh.{side}"),
))


def _add(a, b):
    return [a[i] + b[i] for i in range(3)]


def _sub(a, b):
    return [a[i] - b[i] for i in range(3)]


def _mul(a, scalar):
    return [v * scalar for v in a]


def _dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _norm(a):
    return sqrt(_dot(a, a))


def _unit(a):
    length = _norm(a)
    if length < 1e-10:
        raise ValueError("Degenerate structural axis")
    return _mul(a, 1.0 / length)


def _mv(matrix, vector):
    return [_dot(row, vector) for row in matrix]


def _mm(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)]
            for i in range(3)]


def _rotation(axis, degrees):
    x, y, z = _unit(axis)
    c, s = cos(degrees * pi / 180.0), sin(degrees * pi / 180.0)
    d = 1.0 - c
    return [[c + x*x*d, x*y*d - z*s, x*z*d + y*s],
            [y*x*d + z*s, c + y*y*d, y*z*d - x*s],
            [z*x*d - y*s, z*y*d + x*s, c + z*z*d]]


def _smooth(lo, hi, value):
    if hi <= lo:
        raise ValueError("Invalid authored mask interval")
    t = min(1.0, max(0.0, (value - lo) / (hi - lo)))
    return t * t * (3.0 - 2.0 * t)


def _finite_number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    return float(value)


def _point(value, name):
    if not isinstance(value, (tuple, list)) or len(value) != 3:
        raise ValueError(f"{name} must have three coordinates")
    return [_finite_number(v, name) for v in value]


def _frame(origin, end):
    axis = _unit(_sub(end, origin))
    # This convention is shared by both contexts. Reject a nearly parallel
    # depth reference instead of silently changing basis/sign on a variant.
    depth_vector = _sub([0.0, 1.0, 0.0], _mul(axis, axis[1]))
    if _norm(depth_vector) < .05:
        raise ValueError("Structural path is too parallel to authored +Y depth axis")
    depth = _unit(depth_vector)
    transverse = _unit(_cross(depth, axis))
    return {"origin": list(origin), "axis": axis, "transverse": transverse,
            "depth": depth, "length": _norm(_sub(end, origin)),
            "rotation": deepcopy(IDENTITY)}


def _frames(anchors):
    return {name: _frame(anchors[start], anchors[end])
            for name, start, end, _ in SEGMENTS}


def _coordinate(point, frame):
    delta = _sub(point, frame["origin"])
    return [_dot(delta, frame["axis"]) / frame["length"],
            _dot(delta, frame["transverse"]), _dot(delta, frame["depth"])]


def _evaluate(coordinate, frame):
    t, u, v = coordinate
    return _add(frame["origin"], _add(_mul(frame["axis"], t * frame["length"]),
                _add(_mul(frame["transverse"], u), _mul(frame["depth"], v))))


def _attachment_weights(point, anchors, frames):
    """Common continuous fields over every node, including junction vertices.

    No face-region label switches these primary fields. The separate intrinsic
    arm-material floor rises smoothly beyond the shared shoulder junction.
    This is an explicit experimental mapping policy, not inferred anatomy.
    Glute-height nodes retain primarily axial trunk support; the thigh share
    increases toward the proximal leg. Midline blends both sides continuously.
    """
    x, _, z = point
    hip_z = (anchors["hip.L"][2] + anchors["hip.R"][2]) * .5
    hip_width = (abs(anchors["hip.L"][0]) + abs(anchors["hip.R"][0])) * .5
    chest_z, neck_z = anchors["chest"][2], anchors["neck"][2]
    leg_total = 1.0 - _smooth(hip_z - .15, hip_z + .12, z)
    left_leg = _smooth(-.25 * hip_width, .25 * hip_width, x)
    arm_scores = {}
    for side, sign in (("L", 1.0), ("R", -1.0)):
        shoulder = anchors[f"shoulder.{side}"]
        wrist = anchors[f"wrist.{side}"]
        width = abs(shoulder[0])
        lateral = sign * x
        girdle = (.80 * _smooth(.48 * width, 1.03 * width, lateral)
                  * _smooth(chest_z - .12, shoulder[2] - .035, z)
                  * (1.0 - _smooth(neck_z - .015, neck_z + .04, z)))
        # A descending arm occupies a lateral column that moves away from the
        # torso. Using shoulder width alone here would accidentally assign an
        # outer thigh to a forearm at wrist height.
        descent = min(1.0, max(0.0, (shoulder[2] - z) / (shoulder[2] - wrist[2])))
        column = width + descent * (abs(wrist[0]) - width)
        distal = (_smooth(column - .065, column - .015, lateral)
                  * _smooth(.015, .13, shoulder[2] - z)
                  * _smooth(wrist[2] - .18, wrist[2] - .06, z)
                  * (1.0 - _smooth(shoulder[2] + .02, neck_z + .04, z)))
        arm_scores[side] = girdle + (1.0 - girdle) * distal
    arm_total = min(1.0, sum(arm_scores.values()))
    weights = {}
    for side in ("L", "R"):
        arm_weight = (arm_scores[side] / sum(arm_scores.values()) * arm_total
                      if sum(arm_scores.values()) else 0.0)
        arm_t = _coordinate(point, frames[f"upper_arm.{side}"])[0]
        distal_arm = _smooth(.82, 1.14, arm_t)
        weights[f"upper_arm.{side}"] = arm_weight * (1.0 - distal_arm)
        weights[f"forearm.{side}"] = arm_weight * distal_arm
        leg_weight = (1.0 - arm_total) * leg_total * (left_leg if side == "L" else 1.0 - left_leg)
        leg_t = _coordinate(point, frames[f"thigh.{side}"])[0]
        distal_leg = _smooth(.84, 1.13, leg_t)
        weights[f"thigh.{side}"] = leg_weight * (1.0 - distal_leg)
        weights[f"calf.{side}"] = leg_weight * distal_leg
    axial = (1.0 - arm_total) * (1.0 - leg_total)
    upper = _smooth(chest_z - .045, chest_z + .045, z)
    head = _smooth(neck_z - .025, neck_z + .025, z)
    weights["trunk_lower"] = axial * (1.0 - upper)
    weights["trunk_upper"] = axial * upper * (1.0 - head)
    weights["head"] = axial * head
    weights = {name: value for name, value in weights.items() if value > 0.0}
    total = sum(weights.values())
    if total <= 0.0:
        raise ValueError("Uncovered source node")
    return {name: weight / total for name, weight in sorted(weights.items())}


def _trunk_regions(point, anchors):
    z = point[2]
    pelvis = 1.0 - _smooth(anchors["pelvis"][2] + .08, anchors["pelvis"][2] + .16, z)
    thorax = _smooth(anchors["chest"][2] - .15, anchors["chest"][2] - .07, z)
    return {"pelvis": pelvis, "abdomen": (1.0 - pelvis) * (1.0 - thorax),
            "thorax": (1.0 - pelvis) * thorax}


def _intrinsic_arm_weights(weights, identity, point, frames):
    """Keep distal arm material on its own chain, without changing shoulders.

    A position-only wrist-height fade otherwise gives hand tips and inner
    forearms axial/thigh support. Material branch IDs are supplied authored
    topology knowledge. The axial floor is continuous, reaches one before the
    elbow, and stays below existing support throughout the retained deltoid
    junction. It is compiled ONCE, never inferred again on generated variants.
    """
    branch = identity.split(":", 1)[0]
    if branch not in ("arm.L", "arm.R", "hand_cap.L", "hand_cap.R"):
        return weights
    side = branch[-1]
    upper, lower = f"upper_arm.{side}", f"forearm.{side}"
    t = _coordinate(point, frames[upper])[0]
    own = weights.get(upper, 0.0) + weights.get(lower, 0.0)
    target = max(own, _smooth(.25, .70, t))
    if target == own:
        return weights
    corrected = {}
    for segment, weight in weights.items():
        if segment not in (upper, lower) and own < 1.0:
            corrected[segment] = weight * (1.0 - target) / (1.0 - own)
    # Preserve the parent-chain articulation blend; no wrist articulation or
    # output-shape adjustment is introduced. A zero-coverage input can still
    # use the exact same authored elbow transition as the primary fields.
    distal = weights.get(lower, 0.0) / own if own else _smooth(.82, 1.14, t)
    corrected[upper] = target * (1.0 - distal)
    corrected[lower] = target * distal
    return {segment: weight for segment, weight in sorted(corrected.items()) if weight > 0.0}


def _node(point, identity, anchors, frames):
    attachments = []
    deferred = any(word in identity for word in ("head_", "cranial", "jaw_", "hand_", "palm_", "fingers_", "sole", "foot_", "heel_root"))
    weights = _intrinsic_arm_weights(_attachment_weights(point, anchors, frames), identity, point, frames)
    for segment, weight in weights.items():
        coordinates = _coordinate(point, frames[segment])
        if segment.startswith("trunk"):
            regions = _trunk_regions(point, anchors)
            mask = .75
        elif segment == "head":
            regions, mask = {}, 0.0
        else:
            region = segment.split(".")[0]
            regions = {region: 1.0}
            # A small floor preserves joint-region response; the dominant
            # fullness acts between attachments. Axial t is NEVER scaled.
            t = min(1.0, max(0.0, coordinates[0]))
            mask = .20 + .80 * sin(pi * t) ** 2
        attachments.append({"segment": segment, "weight": weight,
                            "coordinates": coordinates, "regions": regions,
                            "fullness_mask": 0.0 if deferred else mask,
                            "reference_extent": sqrt(coordinates[1] ** 2 + coordinates[2] ** 2)})
    return {"id": identity, "attachments": attachments}


def recipe_digest(recipe):
    payload = {key: value for key, value in recipe.items() if key != "recipe_sha256"}
    return sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode("utf-8")).hexdigest()


def compile_reference(body, metadata, landmarks, context):
    """One-time authoring compilation; never called on generated variants."""
    if context not in ("human", "anthro") or metadata.get("context") != context:
        raise ValueError("Reference context mismatch")
    if metadata.get("version") != "authored-cage-03":
        raise ValueError("Only the retained authored-cage-03 is authorized")
    if any(abs(_finite_number(v, "object transform") - expected) > 1e-12 for v, expected in
           zip(tuple(body.location) + tuple(body.rotation_euler) + tuple(body.scale),
               (0., 0., 0., 0., 0., 0., 1., 1., 1.))):
        raise ValueError("Reference object must have identity transforms")
    vertices = [_point(list(vertex.co), "reference vertex") for vertex in body.data.vertices]
    faces = [list(polygon.vertices) for polygon in body.data.polygons]
    if faces != metadata["source_faces"] or len(vertices) != len(metadata["vertex_ids"]):
        raise ValueError("Reference topology/metadata mismatch")
    if len(set(metadata["vertex_ids"])) != len(vertices):
        raise ValueError("Duplicate persistent source node IDs")
    if len(faces) != len(metadata["face_ids"]) or len(set(metadata["face_ids"])) != len(faces):
        raise ValueError("Invalid persistent source face IDs")
    if len(metadata["face_regions"]) != len(faces) or len(metadata["face_patch_coordinates"]) != len(faces):
        raise ValueError("Reference face metadata coverage mismatch")
    anchors = {name: _point(point, name) for name, point in landmarks.items()}
    required = {name for _, start, end, _ in SEGMENTS for name in (start, end)}
    if not required.issubset(anchors):
        raise ValueError(f"Missing supplied structural anchors: {sorted(required - anchors.keys())}")
    if abs(anchors["hip.L"][2] - anchors["hip.R"][2]) > 1e-8 or abs(anchors["ankle.L"][2] - anchors["ankle.R"][2]) > 1e-8:
        raise ValueError("Length placement convention requires symmetric rest hip/ankle heights")
    frames = _frames(anchors)
    nodes = [_node(point, identity, anchors, frames)
             for point, identity in zip(vertices, metadata["vertex_ids"])]
    recipe = {"version": VERSION, "context": context,
              "reference_version": metadata["version"], "reference_vertices": vertices,
              "rest_anchors": anchors, "reference_frames": frames,
              "segments": [{"id": name, "start": start, "end": end, "parent": parent}
                           for name, start, end, parent in SEGMENTS], "nodes": nodes,
              "mapping_policy": "shared continuous anchor-relative fields plus intrinsic distal-arm support; explicit surrogate envelope",
              "arm_branch_support_floor": "authored arm/hand IDs: smoothstep(0.25,0.70,upper_arm axial station); unchanged shoulder fields",
              "tissue_model": "geometric tissue-envelope surrogate; transverse extent from authored reference",
              "length_convention": "preserve rest ankle height by source-path-derived axial rise, then scale limb chains",
              "pose_convention": "front -Y; shoulder outward, hip anterior, knee posterior, elbow anterior",
              "binding_scope": "source-cage-only; no evaluated-vertex weights or biological tissue claim"}
    for key in ("vertex_ids", "face_ids", "face_regions", "region_names", "face_patch_coordinates"):
        recipe[key] = deepcopy(metadata[key])
    recipe["faces"] = faces
    auxiliary = {}
    for name, point in anchors.items():
        if name in required:
            continue
        # Anatomical guide points use the very same continuous attachment
        # policy as envelope nodes. Compile once; never fit them from a variant.
        node = _node(point, name, anchors, frames)
        for attachment in node["attachments"]:
            attachment["fullness_mask"] = 0.0
            attachment["regions"] = {}
        auxiliary[name] = node
    recipe["auxiliary_attachments"] = auxiliary
    recipe["structural_link_scope"] = (
        "clavicle.* and pelvic.* are parent-chain structural links, not active tissue supports; "
        "envelope supports are trunk/head/upper_arm/forearm/thigh/calf frames")
    recipe["source_attributes"] = {
        name: [item.value for item in body.data.attributes[name].data]
        for name in ("authored_vertex", "authored_face", "authored_region")
    }
    recipe["recipe_sha256"] = recipe_digest(recipe)
    return recipe


def default_inputs():
    return {"structure": {"shoulder_spread": 0.0, "hip_spread": 0.0, "limb_length_scale": 1.0},
            "tissue": {"fullness": 1.0, "regions": {}},
            "pose": {"side": "L", "shoulder_abduction": 0.0, "elbow_flexion": 0.0,
                     "hip_flexion": 0.0, "knee_flexion": 0.0}}


def combined_pose_inputs(factor=1.0, side="L"):
    result = default_inputs()
    factor = _finite_number(factor, "pose factor")
    result["pose"].update(side=side, shoulder_abduction=20.0 * factor,
                          elbow_flexion=15.0 * factor, hip_flexion=25.0 * factor,
                          knee_flexion=15.0 * factor)
    return result


def _inputs(inputs):
    if not isinstance(inputs, dict) or set(inputs) - {"structure", "tissue", "pose"}:
        raise ValueError("Unknown input group")
    result = default_inputs()
    for group in result:
        supplied = inputs.get(group, {})
        if not isinstance(supplied, dict) or set(supplied) - result[group].keys():
            raise ValueError(f"Unknown {group} input")
        result[group].update(deepcopy(supplied))
    for name, value in result["structure"].items():
        result["structure"][name] = _finite_number(value, name)
    if result["structure"]["limb_length_scale"] <= 0.0:
        raise ValueError("limb_length_scale must be positive")
    result["tissue"]["fullness"] = _finite_number(result["tissue"]["fullness"], "fullness")
    if result["tissue"]["fullness"] <= 0.0:
        raise ValueError("fullness must be positive")
    regions = result["tissue"]["regions"]
    if not isinstance(regions, dict) or set(regions) - set(REGIONS):
        raise ValueError("Unknown tissue region")
    for name, value in regions.items():
        regions[name] = _finite_number(value, name)
        if regions[name] <= 0.0:
            raise ValueError("Regional fullness must be positive")
    if result["pose"]["side"] not in ("L", "R"):
        raise ValueError("Pose side must be L or R")
    for name in result["pose"]:
        if name != "side":
            result["pose"][name] = _finite_number(result["pose"][name], name)
    return result


def _rest_structure(recipe, inputs):
    reference = recipe["rest_anchors"]
    controls = inputs["structure"]
    scale = controls["limb_length_scale"]
    rise = (scale - 1.0) * (reference["hip.L"][2] - reference["ankle.L"][2])
    anchors = {name: _add(point, [0.0, 0.0, rise]) for name, point in reference.items()}
    for side, sign in (("L", 1.0), ("R", -1.0)):
        shoulder = f"shoulder.{side}"
        hip = f"hip.{side}"
        anchors[shoulder][0] += sign * controls["shoulder_spread"]
        anchors[hip][0] += sign * controls["hip_spread"]
        if sign * anchors[shoulder][0] <= 0.0 or sign * anchors[hip][0] <= 0.0:
            raise ValueError("Spread inverted structural sides")
        for chain in ((shoulder, f"elbow.{side}", f"wrist.{side}"),
                      (hip, f"knee.{side}", f"ankle.{side}")):
            for start, end in zip(chain, chain[1:]):
                anchors[end] = _add(anchors[start], _mul(_sub(reference[end], reference[start]), scale))
    return anchors, rise


def _pose_structure(rest_anchors, rest_frames, pose):
    posed_anchors = deepcopy(rest_anchors)
    frames = {}
    rotations = {}
    side = pose["side"]
    sign = 1.0 if side == "L" else -1.0
    joint_rotations = {
        f"upper_arm.{side}": _rotation([0.0, -sign, 0.0], pose["shoulder_abduction"]),
        f"forearm.{side}": _rotation([-1.0, 0.0, 0.0], pose["elbow_flexion"]),
        f"thigh.{side}": _rotation([-1.0, 0.0, 0.0], pose["hip_flexion"]),
        f"calf.{side}": _rotation([1.0, 0.0, 0.0], pose["knee_flexion"]),
    }
    for name, start, end, parent in SEGMENTS:
        parent_rotation = rotations[parent] if parent else IDENTITY
        rotation = _mm(parent_rotation, joint_rotations.get(name, IDENTITY))
        rotations[name] = rotation
        origin = list(posed_anchors[start])
        frame = rest_frames[name]
        frames[name] = {"origin": origin, "length": frame["length"], "rotation": rotation,
                        **{key: _mv(rotation, frame[key]) for key in ("axis", "transverse", "depth")}}
        posed_anchors[end] = _add(origin, _mul(frames[name]["axis"], frame["length"]))
    return posed_anchors, frames


def _auxiliary_landmarks(recipe, rest_frames, posed_frames, rest_anchors, posed_anchors):
    for name, node in recipe["auxiliary_attachments"].items():
        # Anatomy guides are supplied authoring inputs with explicit semantic
        # attachments, not estimated markers measured from generated skin.
        rest_anchors[name] = _blend_node(node, rest_frames)
        posed_anchors[name] = _blend_node(node, posed_frames)


def _blend_node(node, frames):
    point = [0.0, 0.0, 0.0]
    for attachment in node["attachments"]:
        point = _add(point, _mul(_evaluate(attachment["coordinates"], frames[attachment["segment"]]),
                                 attachment["weight"]))
    return point


def replay_binding(binding, posed=True):
    """Pure replay of saved cage-node coordinates against saved target frames."""
    frames = binding["posed_frames" if posed else "rest_frames"]
    return [_blend_node(node, frames) for node in binding["nodes"]]


def _max_delta(a, b):
    if len(a) != len(b):
        raise ValueError("Point correspondence mismatch")
    return max((_norm(_sub(p, q)) for p, q in zip(a, b)), default=0.0)


def generate_envelope(recipe, inputs):
    """Forward causal generation from immutable reference recipe + inputs."""
    if recipe.get("version") != VERSION or recipe.get("recipe_sha256") != recipe_digest(recipe):
        raise ValueError("Recipe version/digest mismatch: recompilation or mutation is not permitted")
    inputs = _inputs(inputs)
    rest_anchors, rise = _rest_structure(recipe, inputs)
    rest_frames = _frames(rest_anchors)
    posed_anchors, posed_frames = _pose_structure(rest_anchors, rest_frames, inputs["pose"])
    _auxiliary_landmarks(recipe, rest_frames, posed_frames, rest_anchors, posed_anchors)
    nodes = deepcopy(recipe["nodes"])
    node_controls = []
    for node in nodes:
        controls = []
        for attachment in node["attachments"]:
            regional = sum(weight * inputs["tissue"]["regions"].get(region, 1.0)
                           for region, weight in attachment["regions"].items())
            if not attachment["regions"]:
                regional = 1.0
            target = inputs["tissue"]["fullness"] * regional
            factor = 1.0 + attachment["fullness_mask"] * (target - 1.0)
            t, u, v = attachment["coordinates"]
            attachment["coordinates"] = [t, u * factor, v * factor]
            controls.append({"segment": attachment["segment"], "factor": factor,
                             "longitudinal_station": t, "reference_extent": attachment["reference_extent"],
                             "generated_extent": attachment["reference_extent"] * factor})
        node_controls.append({"id": node["id"], "contributions": controls})
    binding = {"scope": "source-cage-only; subdivision is evaluated afterwards",
               "nodes": nodes, "rest_frames": rest_frames, "posed_frames": posed_frames}
    # The very same tissue attachment evaluator determines both the envelope
    # and binding replay. There is no reference/baseline shortcut or output fix.
    rest_points, posed_points = replay_binding(binding, False), replay_binding(binding, True)
    rest_replay, pose_replay = replay_binding(deepcopy(binding), False), replay_binding(deepcopy(binding), True)
    result = {"version": VERSION, "context": recipe["context"], "recipe_sha256": recipe["recipe_sha256"],
              "inputs": inputs, "envelope": posed_points, "rest_envelope": rest_points,
              "posed_envelope": posed_points,
              "structure": {"rest_anchors": rest_anchors, "posed_anchors": posed_anchors,
                            "rest_frames": rest_frames, "posed_frames": posed_frames,
                            "parents": {name: parent for name, _, _, parent in SEGMENTS},
                            "guide_binding": deepcopy(recipe["auxiliary_attachments"]),
                            "structural_link_scope": recipe["structural_link_scope"],
                            "axial_rise": rise, "length_convention": recipe["length_convention"]},
              "tissue": {"model": recipe["tissue_model"], "rest_points": rest_points,
                         "posed_points": posed_points, "node_controls": node_controls},
              "binding": binding,
              "metrics": {"max_rest_from_reference": _max_delta(rest_points, recipe["reference_vertices"]),
                          "max_pose_from_rest": _max_delta(posed_points, rest_points),
                          "max_structural_rest_displacement": max(_norm(_sub(rest_anchors[name], point))
                              for name, point in recipe["rest_anchors"].items()),
                          "max_weight_sum_error": max(abs(sum(a["weight"] for a in node["attachments"]) - 1.0)
                              for node in nodes), "node_coverage": len(nodes)},
              "replay": {"scope": "same-evaluator arithmetic consistency only; not independent deformation verification",
                         "rest_points": rest_replay, "posed_points": pose_replay,
                         "max_rest_error": _max_delta(rest_replay, rest_points),
                         "max_pose_error": _max_delta(pose_replay, posed_points)},
              "limitations": ["Geometric tissue-envelope surrogate, not reconstructed individual muscles.",
                              "Attachment policy uses supplied arm-material IDs beyond shared shoulder fields; not inferred anatomy.",
                              "Source-cage frame blending can pinch or lose volume; visual motion validation required.",
                              "No collision, contact, biological physics, or evaluated-vertex skinning claim."]}
    for key in ("faces", "vertex_ids", "face_ids", "face_regions", "region_names", "face_patch_coordinates", "source_attributes"):
        result[key] = deepcopy(recipe[key])
    return result


def build_skin(result):
    """Create posed source cage + unapplied level-two subdivision only."""
    import bpy
    mesh = bpy.data.meshes.new(f"EnvelopeCage_{result['context']}")
    mesh.from_pydata(result["posed_envelope"], [], result["faces"])
    mesh.update()
    if [list(p.vertices) for p in mesh.polygons] != result["faces"]:
        raise RuntimeError("Skin creation changed frozen source face correspondence")
    body = bpy.data.objects.new(f"IntegratedBody_{result['context']}", mesh)
    bpy.context.scene.collection.objects.link(body)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    for name, domain, values in (
        ("authored_vertex", "POINT", result["source_attributes"]["authored_vertex"]),
        ("authored_face", "FACE", result["source_attributes"]["authored_face"]),
        ("authored_region", "FACE", result["source_attributes"]["authored_region"]),
    ):
        attribute = mesh.attributes.new(name, "INT", domain)
        for target, value in zip(attribute.data, values):
            target.value = value
    modifier = body.modifiers.new("Generated envelope subdivision", "SUBSURF")
    modifier.subdivision_type = "CATMULL_CLARK"
    modifier.levels = modifier.render_levels = 2
    modifier.show_only_control_edges = True
    body["integration_version"] = VERSION
    body["recipe_sha256"] = result["recipe_sha256"]
    body["binding_scope"] = "source-cage-only"
    body["tissue_model"] = result["tissue"]["model"]
    return body
