"""Check the frozen anatomical-mass outputs without making quality claims."""
import argparse
import copy
import hashlib
import json
import math
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
CONTEXTS = ("human", "anthro")
CASES = (
    "baseline", "support_iliac", "glute_fullness", "midpoint_pose",
    "hip35_pose", "heldout_pose",
)
MATCHED_CASES = ("baseline", "hip35_pose", "heldout_pose")
CASE_VIEWS = {
    "baseline": ("front", "side", "rear", "threequarter"),
    "support_iliac": ("front", "side"),
    "glute_fullness": ("front", "side"),
    "midpoint_pose": ("front", "side"),
    "hip35_pose": ("front", "side", "rear", "threequarter"),
    "heldout_pose": ("front", "side", "rear", "threequarter"),
}
EPSILON = 1e-10


def expected_case_inputs(anatomy, case):
    inputs = copy.deepcopy(anatomy.default_inputs())
    frame = inputs["frame"]
    if case == "support_iliac":
        inputs["support"]["iliac_spread"] = 0.012
    elif case == "glute_fullness":
        inputs["mass"]["glute_main_fullness"] = 1.12
    elif case == "midpoint_pose":
        frame["pose"].update({"side": "L", "hip_flexion": 17.5,
                              "knee_flexion": 7.5})
    elif case in ("hip35_pose", "heldout_pose"):
        frame["pose"].update({"side": "L", "hip_flexion": 35.0,
                              "knee_flexion": 15.0})
        if case == "heldout_pose":
            frame["structure"].update({"hip_spread": 0.008,
                                       "limb_length_scale": 1.04})
            inputs["mass"]["glute_main_fullness"] = 1.08
    return inputs


def read_json(path):
    return json.loads(Path(path).read_text())


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def flattened_delta(left, right):
    def flatten(value):
        if isinstance(value, (list, tuple)):
            result = []
            for item in value:
                result.extend(flatten(item))
            return result
        return [float(value)]

    left_flat, right_flat = flatten(left), flatten(right)
    if len(left_flat) != len(right_flat):
        return {"same_length": False, "max_abs_delta": None}
    maximum = max((abs(a - b) for a, b in zip(left_flat, right_flat)), default=0.0)
    return {"same_length": True, "max_abs_delta": maximum}


def check_mesh(mesh, label, checks):
    if not isinstance(mesh, dict):
        checks.append({"id": label + ".record", "status": "failed",
                       "detail": "mesh diagnostics missing"})
        return
    expected = {
        "finite_coordinates": True,
        "connected_components": 1,
        "boundary_edge_count": 0,
        "nonmanifold_edge_count": 0,
        "degenerate_face_count": 0,
    }
    failed = {key: {"expected": value, "actual": mesh.get(key)}
              for key, value in expected.items() if mesh.get(key) != value}
    checks.append({"id": label + ".finite_connected_closed_nondegenerate",
                   "status": "passed" if not failed else "failed",
                   "detail": failed or {
                       "vertices": mesh.get("vertex_count"),
                       "faces": mesh.get("face_count")}})
    checks.append({"id": label + ".face_indices",
                   "status": "passed" if not mesh.get("invalid_face_ids") else "failed",
                   "detail": mesh.get("invalid_face_ids", [])})


def load_cases(root, checks):
    records = {}
    run = read_json(root / "run.json")
    checks.append({"id": "run.completed",
                   "status": "passed" if run.get("status") == "completed" else "failed",
                   "detail": run.get("status")})
    if run.get("contexts") != list(CONTEXTS) or run.get("cases") != list(CASES):
        checks.append({"id": "run.matrix", "status": "failed",
                       "detail": {"contexts": run.get("contexts"),
                                  "cases": run.get("cases")}})
    else:
        checks.append({"id": "run.matrix", "status": "passed",
                       "detail": {"contexts": CONTEXTS, "cases": CASES}})
    for context in CONTEXTS:
        records[context] = {}
        for case in CASES:
            case_root = root / context / case
            output = case_root / "blender-output"
            required = (case_root / "inputs.json", output / "result.json",
                        output / "metrics.json", output / "case.blend")
            missing = [str(path) for path in required if not path.is_file()]
            checks.append({"id": f"artifact.{context}.{case}",
                           "status": "failed" if missing else "passed",
                           "detail": {"missing": missing}})
            if missing:
                continue
            inputs = read_json(case_root / "inputs.json")
            result = read_json(output / "result.json")
            metrics = read_json(output / "metrics.json")
            records[context][case] = {"inputs": inputs, "result": result,
                                      "metrics": metrics, "output": output}
            expected_input_hash = run.get("case_inputs_sha256", {}).get(context, {}).get(case)
            actual_input_hash = sha256(case_root / "inputs.json")
            checks.append({"id": f"inputs.hash.{context}.{case}",
                           "status": "passed" if actual_input_hash == expected_input_hash else "failed",
                           "detail": {"expected": expected_input_hash,
                                      "actual": actual_input_hash}})
            checks.append({"id": f"inputs.result_matches_sidecar.{context}.{case}",
                           "status": "passed" if result.get("inputs") == inputs else "failed",
                           "detail": "generated result records exactly match the input sidecar"})
            recipe_hashes = {
                "frame": sha256(root / context / "frame-recipe.json"),
                "anatomy": sha256(root / context / "anatomy-recipe.json"),
            }
            recipe_hashes_match = (
                metrics.get("frame_recipe_sha256") == recipe_hashes["frame"]
                and metrics.get("anatomy_recipe_sha256") == recipe_hashes["anatomy"]
            )
            checks.append({"id": f"controls.recipe_hashes.{context}.{case}",
                           "status": "passed" if recipe_hashes_match else "failed",
                           "detail": {"expected": recipe_hashes,
                                      "recorded": {
                                          "frame": metrics.get("frame_recipe_sha256"),
                                          "anatomy": metrics.get("anatomy_recipe_sha256")}}})
            image_records = metrics.get("image_sha256", {})
            image_file_failures = {}
            for filename, recorded_hash in image_records.items():
                image_path = output / filename
                if not image_path.is_file():
                    image_file_failures[filename] = {"missing": True}
                else:
                    actual_hash = sha256(image_path)
                    if actual_hash != recorded_hash:
                        image_file_failures[filename] = {
                            "expected": recorded_hash, "actual": actual_hash}
            expected_anatomy = {f"anatomy-{case}-{view}.png"
                                for view in CASE_VIEWS[case]}
            if case in ("baseline", "hip35_pose"):
                expected_anatomy.add(f"wholebody-anatomy-{case}-threequarter.png")
            expected_frame = ({f"frame-{case}-{view}.png"
                               for view in CASE_VIEWS[case]} if case in MATCHED_CASES else set())
            if case in ("baseline", "hip35_pose"):
                expected_frame.add(f"wholebody-frame-{case}-threequarter.png")
            expected_masses = set()
            if case in ("baseline", "hip35_pose"):
                expected_masses.update(f"masses-{case}-{view}.png" for view in ("side", "rear"))
            if case == "baseline":
                expected_masses.update(f"mass-through-skin-{case}-{view}.png"
                                       for view in ("side", "rear"))
            image_groups = metrics.get("images", {})
            expected_groups = {
                "anatomical": expected_anatomy,
                "frame_comparator": expected_frame,
                "visible_masses": expected_masses,
            }
            expected_all = set().union(*expected_groups.values())
            actual_all = {path.name for path in output.glob("*.png")}
            view_failures = {
                group: {"expected": sorted(expected),
                        "actual": sorted(image_groups.get(group, {}))}
                for group, expected in expected_groups.items()
                if set(image_groups.get(group, {})) != expected
            }
            if actual_all != expected_all:
                view_failures["all_png_files"] = {
                    "expected": sorted(expected_all), "actual": sorted(actual_all)}
            checks.append({"id": f"captures.expected_views_and_hashes.{context}.{case}",
                           "status": "passed" if not image_file_failures and not view_failures else "failed",
                           "detail": {"image_hash_failures": image_file_failures,
                                      "view_set_failures": view_failures}})
            blend_record = metrics.get("blend", {})
            blend_path = output / blend_record.get("path", "")
            blend_ok = (blend_path.is_file()
                        and sha256(blend_path) == blend_record.get("sha256"))
            checks.append({"id": f"artifact.blend_hash.{context}.{case}",
                           "status": "passed" if blend_ok else "failed",
                           "detail": {"path": blend_record.get("path"),
                                      "recorded_sha256": blend_record.get("sha256"),
                                      "actual_sha256": sha256(blend_path) if blend_path.is_file() else None}})
            if metrics.get("context") != context or metrics.get("case") != case:
                checks.append({"id": f"artifact.identity.{context}.{case}",
                               "status": "failed",
                               "detail": {"context": metrics.get("context"),
                                          "case": metrics.get("case")}})
            for name, source in (("skin", metrics.get("skin", {}).get("source_mesh")),
                                 ("skin_evaluated", metrics.get("skin", {}).get("evaluated_mesh"))):
                check_mesh(source, f"{context}.{case}.{name}", checks)
            for mass in metrics.get("masses", []):
                check_mesh(mass.get("source_mesh"),
                           f"{context}.{case}.mass.{mass.get('id')}", checks)
                check_mesh(mass.get("evaluated_mesh"),
                           f"{context}.{case}.mass_evaluated.{mass.get('id')}", checks)
            parity = metrics.get("mass_surface_skin_parity", {})
            parity_totals = parity.get("totals", {})
            expected_samples = 8 * 3 * 8
            parity_complete = (
                parity.get("sample_count") == expected_samples
                and len(parity.get("samples", [])) == expected_samples
                and all(len(sample.get("rays", [])) == 3 for sample in parity.get("samples", []))
                and all(sample.get("source_vertex_id") and sample.get("source_mass_point")
                        and sample.get("material_coordinates")
                        for sample in parity.get("samples", []))
            )
            outside = parity_totals.get("outside", 0)
            ambiguous = parity_totals.get("ambiguous", 0)
            bounded = parity_totals.get("bounded_out", 0)
            parity_status = ("failed" if not parity_complete or outside or bounded else
                             "inconclusive" if ambiguous else "passed")
            checks.append({"id": f"mass_skin.sampled_three_ray_parity.{context}.{case}",
                           "status": parity_status,
                           "detail": {"complete": parity_complete,
                                      "sample_count": parity.get("sample_count"),
                                      "expected_sample_count": expected_samples,
                                      "totals": parity_totals,
                                      "interpretation": "sampled parity diagnostic only; not full collision proof"}})
            skin = result.get("skin", {})
            source_attributes = skin.get("source_attributes", {})
            attr_sizes = {
                "authored_vertex": len(skin.get("vertices", [])),
                "authored_face": len(skin.get("faces", [])),
                "authored_region": len(skin.get("faces", [])),
            }
            attr_failures = {name: {"expected": attr_sizes.get(name),
                                    "actual": len(values) if isinstance(values, list) else None}
                             for name, values in source_attributes.items()
                             if name not in attr_sizes or not isinstance(values, list)
                             or len(values) != attr_sizes[name]}
            expected_attrs = {"authored_vertex", "authored_face", "authored_region"}
            if set(source_attributes) != expected_attrs:
                attr_failures["names"] = {"expected": sorted(expected_attrs),
                                           "actual": sorted(source_attributes)}
            checks.append({"id": f"skin.ids_faces_attrs.{context}.{case}",
                           "status": "passed" if not attr_failures else "failed",
                           "detail": attr_failures or {
                               "vertices": len(skin.get("vertex_ids", [])),
                               "faces": len(skin.get("face_ids", []))}})
            ids_ok = (len(skin.get("vertex_ids", [])) == len(skin.get("vertices", []))
                      and len(set(skin.get("vertex_ids", []))) == len(skin.get("vertex_ids", []))
                      and len(skin.get("face_ids", [])) == len(skin.get("faces", []))
                      and len(set(skin.get("face_ids", []))) == len(skin.get("face_ids", []))
                      and len(skin.get("face_regions", [])) == len(skin.get("faces", [])))
            checks.append({"id": f"skin.stable_ids.{context}.{case}",
                           "status": "passed" if ids_ok else "failed",
                           "detail": "unique vertex/face IDs and region mapping have matching cardinality"})

    refs_before = run.get("reference_sha256_before", {})
    refs_after = run.get("reference_sha256_after", {})
    checks.append({"id": "inputs.references_unchanged",
                   "status": "passed" if run.get("references_unchanged") is True
                   and refs_before == refs_after else "failed",
                   "detail": {"before": refs_before, "after": refs_after}})
    for context in CONTEXTS:
        repeat = run.get("same_process_generation_repeat", {}).get(context, {})
        checks.append({"id": f"generation.same_process_repeat.{context}",
                       "status": "passed" if repeat.get("exact_match") is True else "failed",
                       "detail": repeat})
    return run, records


def compare_case_response(context, records, checks):
    base = records.get("baseline")
    if not base:
        return
    base_result, base_metrics = base["result"], base["metrics"]
    base_skin = base_result["skin"]
    for case in CASES[1:]:
        current = records.get(case)
        if not current:
            continue
        skin = current["result"]["skin"]
        same_ids = (skin.get("vertex_ids") == base_skin.get("vertex_ids")
                    and skin.get("face_ids") == base_skin.get("face_ids")
                    and skin.get("faces") == base_skin.get("faces"))
        checks.append({"id": f"topology.same_treatment_ids.{context}.{case}",
                       "status": "passed" if same_ids else "failed",
                       "detail": "face and vertex identity compared with baseline"})
    support = records.get("support_iliac")
    if support:
        frame_held = support["inputs"]["frame"] == base["inputs"]["frame"]
        mass_changed = flattened_delta(
            [vertex for item in support["result"]["masses"] for vertex in item["vertices"]],
            [vertex for item in base_result["masses"] for vertex in item["vertices"]])
        skin_changed = flattened_delta(
            support["result"]["skin"]["vertices"], base_skin["vertices"])
        evaluated_changed = flattened_delta(
            support["metrics"]["skin"]["evaluated_vertices"],
            base_metrics["skin"]["evaluated_vertices"])
        passed = (frame_held and mass_changed.get("same_length")
                  and mass_changed.get("max_abs_delta", 0) > EPSILON
                  and skin_changed.get("same_length")
                  and skin_changed.get("max_abs_delta", 0) > EPSILON
                  and evaluated_changed.get("same_length")
                  and evaluated_changed.get("max_abs_delta", 0) > EPSILON)
        checks.append({"id": f"causal.support_to_masses_and_skin.{context}",
                       "status": "passed" if passed else "failed",
                       "detail": {"frame_inputs_held": frame_held,
                                  "mass_delta": mass_changed,
                                  "skin_source_delta": skin_changed,
                                  "skin_evaluated_delta": evaluated_changed}})
    fullness = records.get("glute_fullness")
    if fullness:
        support_held = fullness["result"]["support"] == base_result["support"]
        changed_mass = flattened_delta(
            [item["vertices"] for item in fullness["result"]["masses"]],
            [item["vertices"] for item in base_result["masses"]])
        skin_changed = flattened_delta(
            fullness["metrics"]["skin"]["evaluated_vertices"],
            base_metrics["skin"]["evaluated_vertices"])
        passed = (support_held and changed_mass.get("same_length")
                  and changed_mass.get("max_abs_delta", 0) > EPSILON
                  and skin_changed.get("same_length")
                  and skin_changed.get("max_abs_delta", 0) > EPSILON)
        checks.append({"id": f"causal.mass_to_visible_mass_and_skin.{context}",
                       "status": "passed" if passed else "failed",
                       "detail": {"support_sites_held": support_held,
                                  "visible_mass_delta": changed_mass,
                                  "skin_evaluated_delta": skin_changed}})

    for case in CASES:
        record = records.get(case)
        if not record:
            continue
        result, metrics = record["result"], record["metrics"]
        result_skin = result["skin"]
        frame = metrics["frame_comparator"]["frame_result"]
        evidence = result["node_evidence"]
        indices = [index for index, node in enumerate(evidence)
                   if node.get("alpha") == 0.0]
        rest_equal = all(result_skin["rest_vertices"][index] == frame["rest_envelope"][index]
                         for index in indices)
        posed_equal = all(result_skin["vertices"][index] == frame["posed_envelope"][index]
                          for index in indices)
        checks.append({"id": f"context.alpha_zero_exact.{context}.{case}",
                       "status": "passed" if indices and rest_equal and posed_equal else "failed",
                       "detail": {"alpha_zero_vertex_count": len(indices),
                                  "rest_exact": rest_equal,
                                  "posed_exact": posed_equal}})


def check_frozen_treatment(records, checks):
    signatures = {}
    for context in CONTEXTS:
        for case in CASES:
            record = records.get(context, {}).get(case)
            if not record:
                continue
            evidence = record["result"].get("node_evidence", [])
            signature = [(node.get("id"), node.get("alpha"), node.get("class"))
                         for node in evidence]
            signatures[(context, case)] = signature
            interior = [node for node in evidence if node.get("class") == "interior"]
            interior_ok = bool(interior) and all(
                node.get("alpha") == 1.0
                and node.get("reference_position_weight") == 0.0
                and len(node.get("samples", [])) > 0
                for node in interior)
            checks.append({"id": f"treatment.interior_zero_reference.{context}.{case}",
                           "status": "passed" if interior_ok else "failed",
                           "detail": {"interior_count": len(interior),
                                      "covered_count": sum(bool(node.get("samples")) for node in interior)}})
            binding_nodes = record["result"].get("binding", {}).get("nodes", [])
            contextual_failures = [index for index, node in enumerate(evidence)
                                   if node.get("alpha") == 1.0
                                   and index < len(binding_nodes)
                                   and ("contextual_rest" in binding_nodes[index]
                                        or "contextual_posed" in binding_nodes[index])]
            checks.append({"id": f"treatment.interior_no_context_binding.{context}.{case}",
                           "status": "passed" if not contextual_failures else "failed",
                           "detail": {"unexpected_contextual_indices": contextual_failures}})
    if signatures:
        baseline_signature = signatures.get(("human", "baseline"))
        all_same = baseline_signature is not None and all(
            signature == baseline_signature for signature in signatures.values())
        checks.append({"id": "treatment.ids_and_alpha_frozen",
                       "status": "passed" if all_same else "failed",
                       "detail": {"matrix_entries": len(signatures),
                                  "baseline_nodes": len(baseline_signature or [])}})


def check_replay(records, checks):
    sys.path.insert(0, str(HERE))
    import anatomical_body

    for context in CONTEXTS:
        for case in CASES:
            record = records.get(context, {}).get(case)
            if not record:
                continue
            result = record["result"]
            binding = result["binding"]
            replay_rest = anatomical_body.replay_anatomy(binding, posed=False)
            replay_posed = anatomical_body.replay_anatomy(binding, posed=True)
            rest_delta = flattened_delta(replay_rest, result["skin"]["rest_vertices"])
            posed_delta = flattened_delta(replay_posed, result["skin"]["vertices"])
            passed = (rest_delta.get("same_length") and posed_delta.get("same_length")
                      and rest_delta.get("max_abs_delta", math.inf) <= EPSILON
                      and posed_delta.get("max_abs_delta", math.inf) <= EPSILON)
            checks.append({"id": f"binding.arithmetic_replay.{context}.{case}",
                           "status": "passed" if passed else "failed",
                           "detail": {"rest": rest_delta, "posed": posed_delta,
                                      "scope": "same binding arithmetic only"}})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    checks = []
    run, records = load_cases(args.root, checks)
    sys.path.insert(0, str(HERE))
    import anatomical_body
    for context in CONTEXTS:
        for case, record in records.get(context, {}).items():
            expected = expected_case_inputs(anatomical_body, case)
            checks.append({"id": f"inputs.full_pinned_controls.{context}.{case}",
                           "status": "passed" if record["inputs"] == expected else "failed",
                           "detail": {"expected_sha256": hashlib.sha256(json.dumps(
                               expected, sort_keys=True, separators=(",", ":"),
                               allow_nan=False).encode("utf-8")).hexdigest(),
                               "actual_sha256": hashlib.sha256(json.dumps(
                                   record["inputs"], sort_keys=True, separators=(",", ":"),
                                   allow_nan=False).encode("utf-8")).hexdigest()}})
    for context in CONTEXTS:
        compare_case_response(context, records.get(context, {}), checks)
    check_frozen_treatment(records, checks)
    check_replay(records, checks)
    passed = sum(check["status"] == "passed" for check in checks)
    failed = sum(check["status"] == "failed" for check in checks)
    unavailable = sum(check["status"] == "unavailable" for check in checks)
    inconclusive = sum(check["status"] == "inconclusive" for check in checks)
    report = {
        "status": "failed" if failed else ("inconclusive" if inconclusive or unavailable else "passed"),
        "scope": "mechanical integrity, recorded finite-sample causal response and own-binding replay; no quality or collision proof",
        "checks": checks,
        "totals": {"passed": passed, "failed": failed,
                   "inconclusive": inconclusive, "unavailable": unavailable},
        "started_local": __import__("time").strftime("%Y-%m-%d %H:%M:%S %z"),
        "runner_status": run.get("status"),
    }
    output = args.root / "checks.json"
    output.write_text(json.dumps(report, indent=2, sort_keys=True,
                                 allow_nan=False) + "\n")
    print(json.dumps({"status": report["status"], "totals": report["totals"],
                      "output": str(output)}, sort_keys=True))
    raise SystemExit(0 if report["status"] == "passed" else 1)


if __name__ == "__main__":
    main()
