"""Check causal-generation integrity, correspondence and measured responses."""
import argparse
import hashlib
import json
import math
from pathlib import Path


CONTEXTS = ("human", "anthro")
CASES = (
    "baseline", "shoulder_spread", "hip_spread", "fullness",
    "combined_pose", "midpoint_pose", "heldout_rest", "heldout_pose",
)
DELTA_EPS_M = 1e-7
ANCHOR_INVARIANCE_TOL_M = 1e-9
POINT_REPLAY_TOL_M = 1e-9
BLENDER_STORAGE_ROUNDING_TOL_M = 2e-7
WEIGHT_SUM_TOL = 1e-9


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_hash(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def recipe_hash(recipe):
    payload = {key: value for key, value in recipe.items() if key != "recipe_sha256"}
    return canonical_hash(payload)


def topology_hash(vertex_count, faces):
    payload = json.dumps({"vertex_count": vertex_count, "faces": faces}, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def finite_tree(value):
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return True
    if isinstance(value, (int, float)):
        return math.isfinite(value)
    if isinstance(value, list):
        return all(finite_tree(item) for item in value)
    if isinstance(value, dict):
        return all(finite_tree(item) for item in value.values())
    return False


def max_point_delta(left, right):
    if len(left) != len(right):
        raise ValueError(f"point correspondence mismatch: {len(left)} != {len(right)}")
    distances = []
    for a, b in zip(left, right):
        if len(a) != 3 or len(b) != 3:
            raise ValueError("expected three-dimensional point arrays")
        distances.append(math.sqrt(sum((float(x) - float(y)) ** 2 for x, y in zip(a, b))))
    return max(distances, default=0.0)


def compare_numeric_payload(reference, candidate):
    """Compare full JSON shape exactly, allowing only bounded numeric drift."""
    numeric_deltas = []
    mismatches = []

    def visit(left, right, path="$"):
        left_numeric = isinstance(left, (int, float)) and not isinstance(left, bool)
        right_numeric = isinstance(right, (int, float)) and not isinstance(right, bool)
        if left_numeric or right_numeric:
            if not left_numeric or not right_numeric:
                mismatches.append({"path": path, "kind": "numeric-type"})
                return
            if not math.isfinite(float(left)) or not math.isfinite(float(right)):
                mismatches.append({"path": path, "kind": "non-finite-number"})
                return
            numeric_deltas.append(abs(float(left) - float(right)))
            return
        if isinstance(left, dict) or isinstance(right, dict):
            if not isinstance(left, dict) or not isinstance(right, dict):
                mismatches.append({"path": path, "kind": "container-type"})
                return
            if left.keys() != right.keys():
                mismatches.append({"path": path, "kind": "object-keys"})
                return
            for key in left:
                visit(left[key], right[key], f"{path}.{key}")
            return
        if isinstance(left, list) or isinstance(right, list):
            if not isinstance(left, list) or not isinstance(right, list):
                mismatches.append({"path": path, "kind": "container-type"})
                return
            if len(left) != len(right):
                mismatches.append({"path": path, "kind": "array-length"})
                return
            for index, (left_item, right_item) in enumerate(zip(left, right)):
                visit(left_item, right_item, f"{path}[{index}]")
            return
        if type(left) is not type(right) or left != right:
            mismatches.append({"path": path, "kind": "non-numeric-value"})

    visit(reference, candidate)
    return {
        "shape_and_nonnumeric_exact": not mismatches,
        "first_mismatches": mismatches[:20],
        "mismatch_count": len(mismatches),
        "numeric_path_count": len(numeric_deltas),
        "max_absolute_numeric_delta": max(numeric_deltas, default=0.0),
    }


def max_numeric_tree_delta(left, right):
    def flatten(value, path=""):
        if isinstance(value, bool):
            return {}
        if isinstance(value, (int, float)):
            return {path: float(value)}
        if isinstance(value, list):
            values = {}
            for index, item in enumerate(value):
                values.update(flatten(item, f"{path}/{index}"))
            return values
        if isinstance(value, dict):
            values = {}
            for key in sorted(value):
                values.update(flatten(value[key], f"{path}/{key}"))
            return values
        return {}
    a, b = flatten(left), flatten(right)
    if a.keys() != b.keys():
        raise ValueError("numeric tree correspondence mismatch")
    return max((abs(a[key] - b[key]) for key in a), default=0.0)


def max_anchor_delta(left, right):
    if left.keys() != right.keys():
        raise ValueError("anchor-name correspondence mismatch")
    return max((max_point_delta([left[name]], [right[name]]) for name in left), default=0.0)


def check_case_inputs(case, inputs):
    structure = inputs.get("structure", {})
    tissue = inputs.get("tissue", {})
    pose = inputs.get("pose", {})
    expected_structure = {"shoulder_spread": 0.0, "hip_spread": 0.0,
                          "limb_length_scale": 1.0}
    expected_tissue = {"fullness": 1.0, "regions": {}}
    expected_pose = {"side": "L", "shoulder_abduction": 0.0,
                     "elbow_flexion": 0.0, "hip_flexion": 0.0,
                     "knee_flexion": 0.0}
    if case == "shoulder_spread":
        expected_structure["shoulder_spread"] = 0.012
    elif case == "hip_spread":
        expected_structure["hip_spread"] = 0.010
    elif case == "fullness":
        expected_tissue["fullness"] = 1.12
    elif case == "combined_pose":
        expected_pose.update({"shoulder_abduction": 20.0, "elbow_flexion": 15.0,
                              "hip_flexion": 25.0, "knee_flexion": 15.0})
    elif case == "midpoint_pose":
        expected_pose.update({"shoulder_abduction": 10.0, "elbow_flexion": 7.5,
                              "hip_flexion": 12.5, "knee_flexion": 7.5})
    elif case in ("heldout_rest", "heldout_pose"):
        expected_structure.update({"shoulder_spread": -0.009, "hip_spread": 0.013,
                                   "limb_length_scale": 1.055})
        expected_tissue["fullness"] = 0.92
        if case == "heldout_pose":
            expected_pose.update({"shoulder_abduction": 20.0, "elbow_flexion": 15.0,
                                  "hip_flexion": 25.0, "knee_flexion": 15.0})
    return (structure == expected_structure and tissue == expected_tissue
            and pose == expected_pose)


def binding_coordinates(result):
    return [attachment["coordinates"]
            for node in result["binding"]["nodes"]
            for attachment in node["attachments"]]


def hand_forearm_ownership(recipe, side):
    """Summarize saved source weights from supracondylar region through hand cap."""
    regions = {
        "supracondylar", "forearm_origin", "forearm_body", "forearm_taper",
        "wrist", "hand_cap", "palm_placeholder", "fingers_placeholder",
    }
    prefix = f"arm.{side}:"
    selected = [node for node in recipe.get("nodes", [])
                if node.get("id", "").startswith(prefix)
                and len(node.get("id", "").split(":")) >= 3
                and node.get("id", "").split(":")[1] in regions]
    rows = []
    for node in selected:
        weights = {}
        for attachment in node.get("attachments", []):
            segment = attachment["segment"]
            weights[segment] = weights.get(segment, 0.0) + float(attachment["weight"])
        own_arm = weights.get(f"upper_arm.{side}", 0.0) + weights.get(f"forearm.{side}", 0.0)
        leg = sum(value for name, value in weights.items()
                  if name.startswith("thigh.") or name.startswith("calf."))
        rows.append({"source_node": node["id"], "own_side_arm_weight": own_arm,
                     "off_arm_weight": sum(weights.values()) - own_arm,
                     "leg_weight": leg})
    if not rows:
        return {"selected_node_count": 0,
                "selection_rule": f"arm.{side}:<region>:<index> with region in {sorted(regions)}"}
    max_off_arm = max(rows, key=lambda row: row["off_arm_weight"])
    max_leg = max(rows, key=lambda row: row["leg_weight"])
    min_own_arm = min(rows, key=lambda row: row["own_side_arm_weight"])
    return {
        "selected_node_count": len(rows),
        "selection_rule": f"arm.{side}:<region>:<index> with region in {sorted(regions)}",
        "max_off_arm_weight": max_off_arm["off_arm_weight"],
        "max_off_arm_source_node": max_off_arm["source_node"],
        "max_leg_weight": max_leg["leg_weight"],
        "max_leg_source_node": max_leg["source_node"],
        "min_own_side_arm_weight": min_own_arm["own_side_arm_weight"],
        "min_own_side_arm_source_node": min_own_arm["source_node"],
    }


def load_context(root, context):
    context_dir = root / context
    recipe = json.loads((context_dir / "compiled/reference-recipe.json").read_text())
    records = {}
    for case in CASES:
        folder = context_dir / case
        result = json.loads((folder / "result.json").read_text())
        metrics = json.loads((folder / "metrics.json").read_text())
        inputs = json.loads((folder / "inputs.json").read_text())
        records[case] = {"result": result, "metrics": metrics, "inputs": inputs,
                         "folder": folder}
    repeat = json.loads((context_dir / "baseline-repeat/repeat.json").read_text())
    return recipe, records, repeat


def check_case(context, case, recipe, record):
    result, metrics, inputs = record["result"], record["metrics"], record["inputs"]
    checks = {}
    expected_points = len(recipe.get("reference_vertices", []))
    checks["context_matches"] = result.get("context") == context == metrics.get("context")
    checks["case_matches"] = metrics.get("case") == case
    checks["pinned_case_inputs_match"] = check_case_inputs(case, inputs)
    checks["executed_inputs_match_sidecar"] = result.get("inputs") == inputs
    checks["recipe_digest_matches"] = (
        recipe.get("recipe_sha256") == recipe_hash(recipe)
        and result.get("recipe_sha256") == recipe.get("recipe_sha256")
        == metrics.get("recipe_sha256")
    )
    checks["source_face_correspondence"] = result.get("faces") == recipe.get("faces")
    for key in ("vertex_ids", "face_ids", "face_regions", "face_patch_coordinates",
                "region_names", "source_attributes"):
        checks[f"{key}_correspondence"] = result.get(key) == recipe.get(key)
    checks["recipe_identity_cardinality"] = (
        set(recipe.get("source_attributes", {}))
        == {"authored_vertex", "authored_face", "authored_region"}
        and len(recipe.get("vertex_ids", [])) == expected_points
        and len(recipe.get("face_ids", [])) == len(recipe.get("faces", []))
        and len(recipe.get("face_regions", [])) == len(recipe.get("faces", []))
        and len(recipe.get("face_patch_coordinates", [])) == len(recipe.get("faces", []))
        and len(set(recipe.get("vertex_ids", []))) == expected_points
        and len(set(recipe.get("face_ids", []))) == len(recipe.get("faces", []))
        and all(len(attribute) == expected_points
                for name, attribute in recipe.get("source_attributes", {}).items()
                if name == "authored_vertex")
        and all(len(attribute) == len(recipe.get("faces", []))
                for name, attribute in recipe.get("source_attributes", {}).items()
                if name in ("authored_face", "authored_region"))
    )
    checks["recipe_face_indices_valid"] = all(
        isinstance(index, int) and 0 <= index < expected_points
        for face in recipe.get("faces", []) for index in face
    )
    rest = result.get("rest_envelope", [])
    posed = result.get("posed_envelope", [])
    checks["rest_envelope_count"] = len(rest) == expected_points
    checks["posed_envelope_count"] = len(posed) == expected_points
    checks["tissue_point_counts"] = (
        len(result.get("tissue", {}).get("rest_points", [])) == expected_points
        and len(result.get("tissue", {}).get("posed_points", [])) == expected_points
    )
    checks["result_finite"] = finite_tree(result) and finite_tree(inputs)
    checks["tissue_rest_matches_rest_envelope"] = (
        max_point_delta(result["tissue"]["rest_points"], rest) <= POINT_REPLAY_TOL_M
    )
    checks["tissue_pose_matches_pose_envelope"] = (
        max_point_delta(result["tissue"]["posed_points"], posed) <= POINT_REPLAY_TOL_M
    )
    source_cage = metrics.get("source_cage", {})
    evaluated_skin = metrics.get("evaluated_skin", {})
    checks["skin_source_count_matches"] = len(source_cage.get("source_points", [])) == expected_points
    checks["skin_matches_pose_envelope"] = (
        max_point_delta(source_cage.get("source_points", []), posed)
        <= BLENDER_STORAGE_ROUNDING_TOL_M
    )
    checks["evaluated_skin_points_finite"] = finite_tree(evaluated_skin.get("points", []))
    checks["evaluated_rest_skin_points_finite"] = finite_tree(evaluated_skin.get("rest_points", []))
    checks["evaluated_skin_has_geometry"] = (
        len(evaluated_skin.get("points", [])) > 0
        and len(evaluated_skin.get("faces", [])) > 0
    )
    checks["skin_faces_match"] = metrics.get("skin_faces") == recipe.get("faces")
    checks["skin_source_attributes_match"] = (
        metrics.get("skin_source_attributes") == recipe.get("source_attributes")
    )
    cage_mesh = source_cage.get("mesh", {})
    eval_mesh = evaluated_skin.get("mesh", {})
    checks["source_cage_mesh_finite"] = cage_mesh.get("finite_coordinates") is True
    checks["source_cage_mesh_connected"] = cage_mesh.get("connected_components") == 1
    checks["source_cage_mesh_closed_manifold"] = (
        cage_mesh.get("boundary_edge_count") == 0
        and cage_mesh.get("nonmanifold_edge_count") == 0
    )
    checks["source_cage_mesh_non_degenerate"] = cage_mesh.get("degenerate_face_count") == 0
    checks["source_cage_mesh_counts_match"] = (
        cage_mesh.get("vertices") == expected_points
        and cage_mesh.get("faces") == len(recipe.get("faces", []))
    )
    checks["source_cage_topology_hash_matches"] = (
        source_cage.get("topology_sha256")
        == topology_hash(expected_points, recipe.get("faces", []))
    )
    checks["evaluated_skin_mesh_finite"] = eval_mesh.get("finite_coordinates") is True
    checks["evaluated_skin_mesh_connected"] = eval_mesh.get("connected_components") == 1
    checks["evaluated_skin_mesh_closed_manifold"] = (
        eval_mesh.get("boundary_edge_count") == 0
        and eval_mesh.get("nonmanifold_edge_count") == 0
    )
    checks["evaluated_skin_mesh_non_degenerate"] = eval_mesh.get("degenerate_face_count") == 0
    checks["evaluated_skin_counts_match"] = (
        eval_mesh.get("vertices") == len(evaluated_skin.get("points", []))
        and eval_mesh.get("faces") == len(evaluated_skin.get("faces", []))
    )
    checks["evaluated_skin_topology_consistent"] = (
        evaluated_skin.get("topology_sha256")
        == topology_hash(len(evaluated_skin.get("points", [])), evaluated_skin.get("faces", []))
        and evaluated_skin.get("rest_topology_sha256")
        == topology_hash(len(evaluated_skin.get("rest_points", [])), evaluated_skin.get("rest_faces", []))
        and evaluated_skin.get("topology_sha256") == evaluated_skin.get("rest_topology_sha256")
        and evaluated_skin.get("faces") == evaluated_skin.get("rest_faces")
    )
    checks["evaluated_rest_skin_counts_match"] = (
        evaluated_skin.get("rest_mesh", {}).get("vertices") == len(evaluated_skin.get("rest_points", []))
        and evaluated_skin.get("rest_mesh", {}).get("faces") == len(evaluated_skin.get("rest_faces", []))
    )
    rest_eval_mesh = evaluated_skin.get("rest_mesh", {})
    checks["evaluated_rest_skin_mesh_integrity"] = (
        rest_eval_mesh.get("finite_coordinates") is True
        and rest_eval_mesh.get("connected_components") == 1
        and rest_eval_mesh.get("boundary_edge_count") == 0
        and rest_eval_mesh.get("nonmanifold_edge_count") == 0
        and rest_eval_mesh.get("degenerate_face_count") == 0
    )
    checks["level2_subdivision_present"] = any(
        m.get("type") == "SUBSURF" and m.get("levels") == 2 and m.get("render_levels") == 2
        for m in metrics.get("subdivision_modifiers", [])
    )
    checks["binding_is_source_cage_scoped"] = "source-cage-only" in result.get("binding", {}).get("scope", "")
    weights = [attachment["weight"] for node in result.get("binding", {}).get("nodes", [])
               for attachment in node.get("attachments", [])]
    checks["binding_weights_finite"] = all(math.isfinite(float(w)) for w in weights)
    checks["binding_weight_sums_within_tolerance"] = (
        result.get("metrics", {}).get("max_weight_sum_error", math.inf) <= WEIGHT_SUM_TOL
    )
    replay = result.get("replay", {})
    checks["same_evaluator_replay_finite"] = finite_tree(replay)
    checks["same_evaluator_replay_matches"] = (
        replay.get("max_rest_error", math.inf) <= POINT_REPLAY_TOL_M
        and replay.get("max_pose_error", math.inf) <= POINT_REPLAY_TOL_M
    )
    expected_names = {
        "baseline": ["front", "side", "rear", "threequarter"],
        "shoulder_spread": ["front", "side"], "hip_spread": ["front", "side"],
        "fullness": ["front", "side"],
        "combined_pose": ["front", "side", "rear", "threequarter"],
        "midpoint_pose": ["front", "side"], "heldout_rest": ["front", "side"],
        "heldout_pose": ["front", "side", "rear", "threequarter"],
    }[case]
    expected_images = [f"{case}-{view}.png" for view in expected_names]
    checks["image_set_complete"] = metrics.get("images") == expected_images and all(
        (record["folder"] / name).is_file() and (record["folder"] / name).stat().st_size > 0
        for name in expected_images
    )
    checks["image_hashes_match"] = all(
        metrics.get("image_sha256", {}).get(name) == sha256(record["folder"] / name)
        for name in expected_images
    )
    blend = metrics.get("skin_blend", {})
    checks["result_hash_matches"] = metrics.get("result_sha256") == canonical_hash(result)
    checks["skin_blend_hash_matches"] = (
        (record["folder"] / blend.get("path", "")).is_file()
        and sha256(record["folder"] / blend.get("path", "")) == blend.get("sha256")
    )
    return checks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    root = args.root
    run = json.loads((root / "run.json").read_text())
    checks = {
        "runner_completed": run.get("status") == "completed",
        "reference_inputs_unchanged": run.get("reference_inputs_unchanged") is True,
    }
    contexts = {}
    probes = {}
    ownership = {}
    for context in CONTEXTS:
        recipe, records, repeat = load_context(root, context)
        contexts[context] = {"recipe": recipe, "records": records}
        ownership[context] = {side: hand_forearm_ownership(recipe, side)
                              for side in ("L", "R")}
        checks[f"{context}.recipe_digest_self_check"] = recipe.get("recipe_sha256") == recipe_hash(recipe)
        for case in CASES:
            case_checks = check_case(context, case, recipe, records[case])
            checks.update({f"{context}.{case}.{name}": value
                           for name, value in case_checks.items()})
        baseline_result = records["baseline"]["result"]
        baseline_metrics = records["baseline"]["metrics"]
        baseline_reconstruction_delta = max_point_delta(
            baseline_result["rest_envelope"], recipe["reference_vertices"]
        )
        checks[f"{context}.baseline_source_reconstruction_measured"] = math.isfinite(
            baseline_reconstruction_delta
        )
        checks[f"{context}.baseline_source_reconstruction_matches_reference"] = (
            baseline_reconstruction_delta <= POINT_REPLAY_TOL_M
        )
        python_repeat = compare_numeric_payload(baseline_result, repeat.get("result"))
        same_environment_repeat = (
            repeat.get("calls_same_process") is True
            and repeat.get("context") == context
            and repeat.get("recipe_sha256") == recipe.get("recipe_sha256")
            and repeat.get("same_environment_exact") is True
            and repeat.get("result") == repeat.get("repeat_result")
            and repeat.get("result_sha256") == canonical_hash(repeat.get("result"))
            and repeat.get("repeat_result_sha256") == canonical_hash(repeat.get("repeat_result"))
            and repeat.get("result_sha256") == repeat.get("repeat_result_sha256")
        )
        checks[f"{context}.baseline_same_environment_repeat_exact"] = same_environment_repeat
        checks[f"{context}.baseline_cross_interpreter_shape_and_nonnumeric_exact"] = (
            python_repeat["shape_and_nonnumeric_exact"]
        )
        checks[f"{context}.baseline_cross_interpreter_numeric_within_tolerance"] = (
            python_repeat["max_absolute_numeric_delta"] <= POINT_REPLAY_TOL_M
        )
        repeat_comparison = {
            "same_environment_exact": same_environment_repeat,
            "cross_interpreter_numeric": python_repeat,
            "tolerance_m": POINT_REPLAY_TOL_M,
            "claim": "numeric recipe-generation agreement only; no render repeatability claim",
        }
        for case in CASES[1:]:
            candidate = records[case]["result"]
            candidate_evaluated = records[case]["metrics"]["evaluated_skin"]
            baseline_evaluated = records["baseline"]["metrics"]["evaluated_skin"]
            checks[f"{context}.{case}.topology_matches_baseline"] = (
                candidate.get("faces") == baseline_result.get("faces")
                and candidate.get("vertex_ids") == baseline_result.get("vertex_ids")
                and candidate.get("face_ids") == baseline_result.get("face_ids")
                and candidate.get("face_regions") == baseline_result.get("face_regions")
                and candidate_evaluated.get("topology_sha256") == baseline_evaluated.get("topology_sha256")
                and candidate_evaluated.get("rest_topology_sha256") == baseline_evaluated.get("rest_topology_sha256")
            )

        def delta_points(path, case, field, reference_field=None):
            ref = records["baseline"]["result"]
            other = records[case]["result"]
            if field == "skin_source_points":
                a = records["baseline"]["metrics"]["source_cage"]["source_points"]
                b = records[case]["metrics"]["source_cage"]["source_points"]
            elif field == "evaluated_skin_points":
                a = records["baseline"]["metrics"]["evaluated_skin"]["rest_points"]
                b = records[case]["metrics"]["evaluated_skin"]["rest_points"]
            elif field == "pose_evaluated_skin_points":
                a = records[case]["metrics"]["evaluated_skin"]["rest_points"]
                b = records[case]["metrics"]["evaluated_skin"]["points"]
            elif path == "structure.rest_anchors":
                return max_anchor_delta(
                    ref["structure"]["rest_anchors"], other["structure"]["rest_anchors"]
                )
            else:
                a = ref
                b = other
                for component in path.split("."):
                    a = a[component]
                    b = b[component]
            return max_point_delta(a, b)

        probe_values = {}
        for case, probe_name in (("shoulder_spread", "shoulder_structure"),
                                 ("hip_spread", "hip_structure"),
                                 ("fullness", "fullness")):
            anchor_delta = delta_points("structure.rest_anchors", case, "points")
            tissue_delta = delta_points("tissue.rest_points", case, "points")
            skin_delta = delta_points("", case, "skin_source_points")
            evaluated_skin_delta = delta_points("", case, "evaluated_skin_points")
            reference_binding = records["baseline"]["result"]["binding"]
            candidate_binding = records[case]["result"]["binding"]
            binding_frame_delta = max_numeric_tree_delta(
                reference_binding["rest_frames"], candidate_binding["rest_frames"]
            )
            binding_coordinate_delta = max_numeric_tree_delta(
                binding_coordinates(records["baseline"]["result"]),
                binding_coordinates(records[case]["result"]),
            )
            controls_delta = max_numeric_tree_delta(
                records["baseline"]["result"]["tissue"]["node_controls"],
                records[case]["result"]["tissue"]["node_controls"],
            )
            probe_values[probe_name] = {
                "anchor_max_delta_m": anchor_delta,
                "tissue_point_max_delta_m": tissue_delta,
                "skin_source_point_max_delta_m": skin_delta,
                "evaluated_skin_point_max_delta_m": evaluated_skin_delta,
                "binding_rest_frame_max_delta": binding_frame_delta,
                "binding_attachment_coordinate_max_delta": binding_coordinate_delta,
                "tissue_node_control_max_delta": controls_delta,
            }
            if probe_name == "fullness":
                checks[f"{context}.fullness.anchors_held_fixed"] = anchor_delta <= ANCHOR_INVARIANCE_TOL_M
                checks[f"{context}.fullness.structural_frames_held_fixed"] = binding_frame_delta <= ANCHOR_INVARIANCE_TOL_M
                checks[f"{context}.fullness.tissue_controls_respond"] = controls_delta > 0.0
                checks[f"{context}.fullness.tissue_points_respond"] = tissue_delta > DELTA_EPS_M
                checks[f"{context}.fullness.skin_responds"] = skin_delta > DELTA_EPS_M
                checks[f"{context}.fullness.evaluated_skin_responds"] = evaluated_skin_delta > DELTA_EPS_M
                checks[f"{context}.fullness.binding_extents_respond"] = binding_coordinate_delta > 0.0
            else:
                checks[f"{context}.{probe_name}.structure_responds"] = anchor_delta > DELTA_EPS_M
                checks[f"{context}.{probe_name}.tissue_responds"] = tissue_delta > DELTA_EPS_M
                checks[f"{context}.{probe_name}.skin_responds"] = skin_delta > DELTA_EPS_M
                checks[f"{context}.{probe_name}.evaluated_skin_responds"] = evaluated_skin_delta > DELTA_EPS_M
                checks[f"{context}.{probe_name}.binding_frames_respond"] = binding_frame_delta > 0.0
                checks[f"{context}.{probe_name}.local_attachment_coordinates_preserved"] = binding_coordinate_delta <= POINT_REPLAY_TOL_M

        pose_values = {}
        for case in ("combined_pose", "midpoint_pose", "heldout_pose"):
            result = records[case]["result"]
            movement = max_point_delta(result["rest_envelope"], result["posed_envelope"])
            evaluated_movement = delta_points("", case, "pose_evaluated_skin_points")
            pose_values[case] = {"max_pose_displacement_m": movement,
                                 "evaluated_skin_max_pose_displacement_m": evaluated_movement,
                                 "reported_max_pose_from_rest_m": result["metrics"].get("max_pose_from_rest")}
            checks[f"{context}.{case}.surface_moves"] = movement > DELTA_EPS_M
            checks[f"{context}.{case}.evaluated_skin_moves"] = evaluated_movement > DELTA_EPS_M
        probes[context] = {"independent_controls": probe_values,
                           "pose_displacements": pose_values,
                           "repeat_comparison": repeat_comparison}

    human_recipe = contexts["human"]["recipe"]
    anthro_recipe = contexts["anthro"]["recipe"]
    for key in ("vertex_ids", "face_ids", "face_regions", "region_names",
                "face_patch_coordinates", "faces"):
        checks[f"shared_reference_{key}"] = human_recipe.get(key) == anthro_recipe.get(key)
    result = {
        "status": "passed" if all(checks.values()) else "failed",
        "checks": checks,
        "measured_responses": probes,
        "saved_hand_forearm_source_ownership": ownership,
        "scope": "integrity, source-cage replay, saved hand/forearm attachment ownership and measured causal responses only; no collision safety, biological accuracy or broad anatomy-quality claim",
        "thresholds": {"causal_displacement_tolerance_m": DELTA_EPS_M,
                       "fullness_anchor_invariance_tolerance_m": ANCHOR_INVARIANCE_TOL_M,
                       "same_evaluator_replay_tolerance_m": POINT_REPLAY_TOL_M,
                       "Blender_float32_storage_tolerance_m": BLENDER_STORAGE_ROUNDING_TOL_M,
                       "weight_sum_tolerance": WEIGHT_SUM_TOL},
        "baseline_reference_reconstruction_max_delta_m": {
            context: max_point_delta(
                contexts[context]["records"]["baseline"]["result"]["rest_envelope"],
                contexts[context]["recipe"]["reference_vertices"],
            ) for context in CONTEXTS
        },
    }
    (root / "checks.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True), flush=True)
    if result["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
