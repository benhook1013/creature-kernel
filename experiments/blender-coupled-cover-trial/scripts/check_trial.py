"""Check one frozen rest-gate or forward coupled-cover output."""
import argparse
import hashlib
import importlib.util
import json
import math
import sys
import time
from pathlib import Path


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
ANATOMY_BACKEND = REPO / "experiments/blender-anatomical-mass-trial/scripts/anatomical_body.py"
CONTEXTS = ("human", "anthro")
CASES = ("baseline", "support_iliac", "glute_fullness", "midpoint_pose",
         "hip35_pose", "heldout_pose")
PHASE_CASES = {"rest": ("baseline",), "forward": CASES}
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
REPLAY_EPSILON_M = 1e-6


def read_json(path):
    return json.loads(Path(path).read_text())


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True,
                                     allow_nan=False) + "\n")


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_hash(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"),
                       allow_nan=False).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load captured module: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def expected_inputs(coupled_body, case):
    inputs = coupled_body.default_inputs()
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


def flattened_delta(left, right):
    def flatten(value):
        if isinstance(value, (list, tuple)):
            result = []
            for item in value:
                result.extend(flatten(item))
            return result
        return [float(value)]

    a, b = flatten(left), flatten(right)
    if len(a) != len(b):
        return {"same_length": False, "max_abs_delta": None}
    return {"same_length": True,
            "max_abs_delta": max((abs(x-y) for x, y in zip(a, b)), default=0.0)}


def check_mesh(mesh, label, checks):
    expected = {"finite_coordinates": True, "connected_components": 1,
                "boundary_edge_count": 0, "nonmanifold_edge_count": 0,
                "degenerate_face_count": 0}
    failures = {key: {"expected": value, "actual": mesh.get(key)}
                for key, value in expected.items() if mesh.get(key) != value}
    if mesh.get("vertex_count", 0) <= 0 or mesh.get("face_count", 0) <= 0:
        failures["counts"] = {"vertices": mesh.get("vertex_count"),
                               "faces": mesh.get("face_count")}
    if mesh.get("invalid_face_ids"):
        failures["invalid_faces"] = mesh["invalid_face_ids"]
    checks.append({"id": label, "status": "failed" if failures else "passed",
                   "detail": failures or {"vertices": mesh.get("vertex_count"),
                                           "faces": mesh.get("face_count")}})


def expected_image_names(case):
    views = CASE_VIEWS[case]
    anatomical = {f"anatomy-{case}-{view}.png" for view in views}
    frame = ({f"frame-{case}-{view}.png" for view in views}
             if case in MATCHED_CASES else set())
    masses = set()
    if case in ("baseline", "hip35_pose"):
        masses.update(f"masses-{case}-{view}.png" for view in ("side", "rear"))
    if case == "baseline":
        masses.update(f"mass-through-skin-{case}-{view}.png"
                      for view in ("side", "rear"))
    if case in ("baseline", "hip35_pose"):
        anatomical.add(f"wholebody-anatomy-{case}-threequarter.png")
        frame.add(f"wholebody-frame-{case}-threequarter.png")
    return {"anatomical": anatomical, "frame_comparator": frame,
            "visible_masses": masses}


def load_cases(root, phase, checks, coupled_body):
    run = read_json(root / "run.json")
    cases = PHASE_CASES[phase]
    checks.append({"id": "run.phase_and_matrix",
                   "status": "passed" if run.get("phase") == phase
                   and run.get("cases") == list(cases)
                   and run.get("contexts") == list(CONTEXTS) else "failed",
                   "detail": {"phase": run.get("phase"), "cases": run.get("cases"),
                              "contexts": run.get("contexts")}})
    checks.append({"id": "run.completed",
                   "status": "passed" if run.get("status") == "completed" else "failed",
                   "detail": run.get("status")})
    job_status = [(j.get("context"), j.get("case"), j.get("exit_code"))
                  for j in run.get("jobs", [])]
    expected_jobs = {(context, case) for context in CONTEXTS for case in cases}
    actual_jobs = {(context, case) for context, case, _ in job_status}
    jobs_ok = actual_jobs == expected_jobs and all(code == 0 for _, _, code in job_status)
    checks.append({"id": "run.all_jobs_succeeded",
                   "status": "passed" if jobs_ok else "failed",
                   "detail": {"expected": sorted(expected_jobs),
                              "actual": job_status}})
    records = {context: {} for context in CONTEXTS}
    for context in CONTEXTS:
        frame_recipe_path = root / context / "frame-recipe.json"
        cover_recipe_path = root / context / "cover-recipe.json"
        frame_recipe, cover_recipe = read_json(frame_recipe_path), read_json(cover_recipe_path)
        recipe_hashes = {"frame": sha256(frame_recipe_path),
                         "cover": sha256(cover_recipe_path)}
        for case in cases:
            case_root = root / context / case
            output = case_root / "blender-output"
            required = (case_root / "inputs.json", output / "result.json",
                        output / "metrics.json", output / "case.blend")
            missing = [str(path) for path in required if not path.is_file()]
            checks.append({"id": f"artifacts.present.{context}.{case}",
                           "status": "failed" if missing else "passed",
                           "detail": {"missing": missing}})
            if missing:
                continue
            inputs, result = read_json(case_root / "inputs.json"), read_json(output / "result.json")
            metrics = read_json(output / "metrics.json")
            records[context][case] = {"inputs": inputs, "result": result,
                                      "metrics": metrics, "output": output,
                                      "frame_recipe": frame_recipe,
                                      "cover_recipe": cover_recipe}
            case_hash = run.get("case_inputs_sha256", {}).get(context, {}).get(case)
            inputs_ok = sha256(case_root / "inputs.json") == case_hash and result.get("inputs") == inputs
            checks.append({"id": f"inputs.hash_and_result_binding.{context}.{case}",
                           "status": "passed" if inputs_ok else "failed",
                           "detail": {"recorded_sha256": case_hash,
                                      "actual_sha256": sha256(case_root / "inputs.json"),
                                      "result_matches_sidecar": result.get("inputs") == inputs}})
            expected = expected_inputs(coupled_body, case)
            checks.append({"id": f"inputs.full_pinned_controls.{context}.{case}",
                           "status": "passed" if inputs == expected else "failed",
                           "detail": {"expected_sha256": canonical_hash(expected),
                                      "actual_sha256": canonical_hash(inputs)}})
            recipe_ok = (metrics.get("frame_recipe_sha256") == recipe_hashes["frame"]
                         and metrics.get("cover_recipe_sha256") == recipe_hashes["cover"]
                         and result.get("recipe_sha256") == cover_recipe.get("recipe_sha256")
                         and cover_recipe.get("reference_recipe_sha256") == frame_recipe.get("recipe_sha256"))
            checks.append({"id": f"recipes.hash_and_identity.{context}.{case}",
                           "status": "passed" if recipe_ok else "failed",
                           "detail": {"expected_hashes": recipe_hashes,
                                      "recorded_frame": metrics.get("frame_recipe_sha256"),
                                      "recorded_cover": metrics.get("cover_recipe_sha256")}})
            if metrics.get("context") != context or metrics.get("case") != case:
                checks.append({"id": f"artifact.identity.{context}.{case}", "status": "failed",
                               "detail": {"context": metrics.get("context"),
                                          "case": metrics.get("case")}})
            image_failures = {}
            for name, recorded in metrics.get("image_sha256", {}).items():
                path = output / name
                if not path.is_file() or sha256(path) != recorded:
                    image_failures[name] = {"recorded": recorded,
                                            "actual": sha256(path) if path.is_file() else None}
            expected_groups = expected_image_names(case)
            expected_pngs = set().union(*expected_groups.values())
            if set(metrics.get("image_sha256", {})) != expected_pngs:
                image_failures["recorded_image_set"] = {
                    "expected": sorted(expected_pngs),
                    "actual": sorted(metrics.get("image_sha256", {}))}
            group_failures = {group: {"expected": sorted(names),
                                      "actual": sorted(metrics.get("images", {}).get(group, {}))}
                              for group, names in expected_groups.items()
                              if set(metrics.get("images", {}).get(group, {})) != names}
            actual_pngs = {p.name for p in output.glob("*.png")}
            if expected_pngs != actual_pngs:
                group_failures["png_files"] = {"expected": sorted(expected_pngs),
                                                "actual": sorted(actual_pngs)}
            checks.append({"id": f"captures.complete_and_hashed.{context}.{case}",
                           "status": "failed" if image_failures or group_failures else "passed",
                           "detail": {"image_hash_failures": image_failures,
                                      "view_failures": group_failures}})
            blend = metrics.get("blend", {})
            blend_path = output / blend.get("path", "")
            blend_ok = blend_path.is_file() and sha256(blend_path) == blend.get("sha256")
            checks.append({"id": f"artifact.blend_hash.{context}.{case}",
                           "status": "passed" if blend_ok else "failed",
                           "detail": {"recorded": blend.get("sha256"),
                                      "actual": sha256(blend_path) if blend_path.is_file() else None}})
            result_skin = result.get("skin", {})
            for mesh_name in ("source_mesh", "evaluated_mesh"):
                check_mesh(metrics.get("skin", {}).get(mesh_name, {}),
                           f"skin.{mesh_name}.{context}.{case}", checks)
            for mass in metrics.get("masses", []):
                check_mesh(mass.get("source_mesh", {}),
                           f"mass.source.{context}.{case}.{mass.get('id')}", checks)
                check_mesh(mass.get("evaluated_mesh", {}),
                           f"mass.evaluated.{context}.{case}.{mass.get('id')}", checks)
            ids = result_skin.get("vertex_ids", [])
            faces = result_skin.get("faces", [])
            recipe = cover_recipe
            attrs = result_skin.get("source_attributes", {})
            n_original = recipe.get("original_vertex_count", -1)
            attr_ok = (attrs == recipe.get("source_attributes")
                       and len(attrs.get("authored_vertex", [])) == len(ids)
                       and len(attrs.get("authored_face", [])) == len(faces)
                       and len(attrs.get("authored_region", [])) == len(faces)
                       and all(value == -1 for value in attrs.get("authored_vertex", [])[n_original:]))
            topology_ok = (ids == recipe.get("vertex_ids")
                           and result_skin.get("face_ids") == recipe.get("face_ids")
                           and faces == recipe.get("faces")
                           and len(set(ids)) == len(ids)
                           and len(set(result_skin.get("face_ids", []))) == len(faces)
                           and len(result_skin.get("face_regions", [])) == len(faces))
            original_ids_ok = (0 <= n_original <= len(ids)
                               and ids[:n_original] == frame_recipe.get("vertex_ids"))
            checks.append({"id": f"skin.ids_faces_attributes.{context}.{case}",
                           "status": "passed" if topology_ok and attr_ok and original_ids_ok else "failed",
                           "detail": {"topology_matches_compiled_recipe": topology_ok,
                                      "attributes_match_recipe_and_refinement": attr_ok,
                                      "original_source_ids_retained": original_ids_ok,
                                      "original_vertices": n_original,
                                      "vertices": len(ids), "faces": len(faces)}})
            evidence = result.get("node_evidence", [])
            binding_nodes = result.get("binding", {}).get("nodes", [])
            evidence_ok = (len(evidence) == len(ids) == len(binding_nodes)
                           and all(e.get("id") == ids[i]
                                   and e.get("id") == binding_nodes[i].get("id")
                                   and e.get("cover_coordinate") == binding_nodes[i].get("coordinate")
                                   for i, e in enumerate(evidence)))
            classes_ok = all(
                (node.get("class") == "untreated"
                 and node.get("patch") == "context"
                 and node.get("reference_position_weight") == 1.0
                 and isinstance(node.get("source_index"), int))
                or (node.get("class") == "boundary"
                    and node.get("reference_position_weight") is None)
                or (node.get("class") == "interior"
                    and node.get("reference_position_weight") == 0.0)
                for node in evidence)
            untreated_sources = {str(node["source_index"]) for node in evidence
                                 if node.get("class") == "untreated"
                                 and isinstance(node.get("source_index"), int)}
            recorded_context_sources = set(result.get("binding", {}).get("context_points", {}))
            interior_indices = [i for i, node in enumerate(evidence)
                                if node.get("class") == "interior"]
            no_interior_reference = (evidence_ok and all(evidence[i].get("reference_position_weight") == 0.0
                                         and binding_nodes[i].get("coordinate", {}).get("type") != "context"
                                         for i in interior_indices)
                                     and recorded_context_sources == untreated_sources)
            checks.append({"id": f"cover.correspondence_and_ownership.{context}.{case}",
                           "status": "passed" if evidence_ok and classes_ok and no_interior_reference else "failed",
                           "detail": {"node_count": len(evidence),
                                      "binding_aligned": evidence_ok,
                                      "ownership_classes_valid": classes_ok,
                                      "interior_has_no_context_fallback": no_interior_reference,
                                      "class_counts": {kind: sum(n.get("class") == kind for n in evidence)
                                                       for kind in ("untreated", "boundary", "interior")}}})
            outside_points, point_failures = [], []
            frame = metrics.get("frame_comparator", {}).get("frame_result", {})
            rest_frame, posed_frame = frame.get("rest_envelope", []), frame.get("posed_envelope", [])
            for i, node in enumerate(evidence):
                if node.get("class") == "untreated":
                    source_index = node["source_index"]
                    if source_index >= len(rest_frame) or source_index >= len(posed_frame):
                        point_failures.append({"index": i, "source_index": source_index,
                                               "reason": "index outside frame result"})
                        continue
                    if (result_skin["rest_vertices"][i] != rest_frame[source_index]
                            or result_skin["vertices"][i] != posed_frame[source_index]):
                        point_failures.append({"index": i, "source_index": source_index,
                                               "reason": "untreated source point changed"})
                    binding_context = result.get("binding", {}).get("context_points", {})
                    if str(source_index) not in binding_context:
                        point_failures.append({"index": i, "reason": "untreated binding point missing"})
            untreated_ok = not point_failures
            checks.append({"id": f"context.untreated_exact_same_input.{context}.{case}",
                           "status": "passed" if untreated_ok else "failed",
                           "detail": {"failures": point_failures[:12],
                                      "checked_nodes": sum(n.get("class") == "untreated" for n in evidence)}})
            parity = metrics.get("mass_surface_skin_parity", {})
            totals = parity.get("totals", {})
            count = 8 * 3 * 8
            complete = (parity.get("sample_count") == count
                        and len(parity.get("samples", [])) == count
                        and all(len(s.get("rays", [])) == 3
                                and s.get("source_vertex_id") and s.get("source_mass_point")
                                and s.get("material_coordinates") for s in parity.get("samples", [])))
            parity_status = "failed" if not complete or totals.get("outside", 0) or totals.get("bounded_out", 0) else (
                "inconclusive" if totals.get("ambiguous", 0) else "passed")
            checks.append({"id": f"mass_skin.sampled_parity.{context}.{case}",
                           "status": parity_status,
                           "detail": {"complete": complete, "sample_count": parity.get("sample_count"),
                                      "expected": count, "totals": totals,
                                      "interpretation": "bounded sampled diagnostic only; not containment proof"}})
            camera = metrics.get("pelvis_camera", {})
            camera_ok = (camera.get("source_anchor_names") ==
                         ["pelvis", "hip.L", "hip.R", "knee.L", "knee.R"]
                         and camera.get("ortho_scale", 0) > 0)
            checks.append({"id": f"camera.fixed_reference_anchors.{context}.{case}",
                           "status": "passed" if camera_ok else "failed",
                           "detail": camera})
    refs_before, refs_after = run.get("reference_sha256_before", {}), run.get("reference_sha256_after", {})
    refs_current = {context: sha256(Path(record["path"]))
                    for context, record in run.get("references", {}).items()
                    if Path(record.get("path", "")).is_file()}
    checks.append({"id": "inputs.references_unchanged",
                   "status": "passed" if run.get("references_unchanged") is True
                   and refs_before == refs_after == refs_current else "failed",
                   "detail": {"before": refs_before, "after": refs_after,
                              "current": refs_current}})
    repeat = run.get("same_process_generation_repeat", {})
    for context in CONTEXTS:
        record = repeat.get(context, {})
        checks.append({"id": f"generation.same_process_repeat.{context}",
                       "status": "passed" if record.get("exact_match") is True else "failed",
                       "detail": record})
    return run, records


def check_context_boundaries(records, checks):
    for context, cases in records.items():
        for case, record in cases.items():
            result, metrics = record["result"], record["metrics"]
            recipe, evidence, skin = record["cover_recipe"], result["node_evidence"], result["skin"]
            frame = metrics["frame_comparator"]["frame_result"]
            frame_recipe = record["frame_recipe"]
            failures, checked = [], 0
            ring_cache = {}
            for i, node in enumerate(evidence):
                desc = node.get("cover_coordinate", {})
                boundary_match = ((desc.get("type") == "torso" and desc.get("level") == 4.0)
                                  or (desc.get("type") == "leg" and desc.get("level") == 3.0))
                if not boundary_match:
                    continue
                if desc["type"] == "torso":
                    key = "torso:lower_abdomen"
                else:
                    key = f"leg.{('L' if desc.get('side') == 'left' else 'R')}:quadriceps"
                if key not in ring_cache:
                    indexes = [index for index, identity in enumerate(frame_recipe["vertex_ids"])
                               if identity.rsplit(":", 1)[0] == key]
                    ring_cache[key] = ([frame["rest_envelope"][j] for j in indexes],
                                       [frame["posed_envelope"][j] for j in indexes])
                rest_ring, posed_ring = ring_cache[key]
                angle = float(desc["angle"]) % len(rest_ring)
                lo = int(angle)
                fraction = angle - lo
                rest_expected = [rest_ring[lo][axis] * (1-fraction)
                                 + rest_ring[(lo+1) % len(rest_ring)][axis] * fraction
                                 for axis in range(3)]
                posed_expected = [posed_ring[lo][axis] * (1-fraction)
                                  + posed_ring[(lo+1) % len(posed_ring)][axis] * fraction
                                  for axis in range(3)]
                rest_delta = max(abs(a-b) for a, b in zip(skin["rest_vertices"][i], rest_expected))
                posed_delta = max(abs(a-b) for a, b in zip(skin["vertices"][i], posed_expected))
                checked += 1
                if rest_delta > EPSILON or posed_delta > EPSILON:
                    failures.append({"index": i, "id": node.get("id"),
                                     "rest_delta": rest_delta, "posed_delta": posed_delta})
            checks.append({"id": f"cover.context_boundary_exact.{context}.{case}",
                           "status": "passed" if checked and not failures else "failed",
                           "detail": {"checked_boundary_nodes": checked, "failures": failures[:12],
                                      "scope": "outer authored context rings only"}})


def check_topology_and_response(records, phase, checks):
    human_base = records.get("human", {}).get("baseline")
    anthro_base = records.get("anthro", {}).get("baseline")
    if human_base and anthro_base:
        h, a = human_base["result"]["skin"], anthro_base["result"]["skin"]
        same_context_topology = (h.get("vertex_ids") == a.get("vertex_ids")
                                 and h.get("face_ids") == a.get("face_ids")
                                 and h.get("faces") == a.get("faces"))
        checks.append({"id": "topology.shared_across_contexts",
                       "status": "passed" if same_context_topology else "failed",
                       "detail": "compiled material topology and IDs compared across both baselines"})
    for context, cases in records.items():
        baseline = cases.get("baseline")
        if not baseline:
            continue
        base_result = baseline["result"]
        for case, record in cases.items():
            skin, base_skin = record["result"]["skin"], base_result["skin"]
            same = (skin.get("vertex_ids") == base_skin.get("vertex_ids")
                    and skin.get("face_ids") == base_skin.get("face_ids")
                    and skin.get("faces") == base_skin.get("faces"))
            checks.append({"id": f"topology.frozen_within_context.{context}.{case}",
                           "status": "passed" if same else "failed",
                           "detail": "IDs, refined faces and connectivity compared to baseline"})
        if phase != "forward":
            continue
        base_inputs, base_metrics = baseline["inputs"], baseline["metrics"]
        base_skin = base_result["skin"]
        support = cases.get("support_iliac")
        if support:
            frame_held = support["inputs"]["frame"] == base_inputs["frame"]
            masses_delta = flattened_delta(
                [m["vertices"] for m in support["result"]["masses"]],
                [m["vertices"] for m in base_result["masses"]])
            skin_delta = flattened_delta(support["metrics"]["skin"]["evaluated_vertices"],
                                         base_metrics["skin"]["evaluated_vertices"])
            ok = (frame_held and masses_delta.get("same_length")
                  and masses_delta.get("max_abs_delta", 0) > EPSILON
                  and skin_delta.get("same_length") and skin_delta.get("max_abs_delta", 0) > EPSILON)
            checks.append({"id": f"causal.support_to_mass_and_skin.{context}",
                           "status": "passed" if ok else "failed",
                           "detail": {"frame_inputs_held": frame_held,
                                      "mass_delta": masses_delta, "evaluated_skin_delta": skin_delta}})
        fullness = cases.get("glute_fullness")
        if fullness:
            support_held = fullness["result"]["support"] == base_result["support"]
            mass_delta = flattened_delta([m["vertices"] for m in fullness["result"]["masses"]],
                                         [m["vertices"] for m in base_result["masses"]])
            skin_delta = flattened_delta(fullness["metrics"]["skin"]["evaluated_vertices"],
                                         base_metrics["skin"]["evaluated_vertices"])
            ok = (support_held and mass_delta.get("same_length")
                  and mass_delta.get("max_abs_delta", 0) > EPSILON
                  and skin_delta.get("same_length") and skin_delta.get("max_abs_delta", 0) > EPSILON)
            checks.append({"id": f"causal.mass_to_cover_and_skin.{context}",
                           "status": "passed" if ok else "failed",
                           "detail": {"support_held": support_held,
                                      "mass_delta": mass_delta, "evaluated_skin_delta": skin_delta}})
        for case in CASES:
            record = cases.get(case)
            if not record:
                continue
            frame = record["metrics"]["frame_comparator"]["frame_result"]
            evidence, skin = record["result"]["node_evidence"], record["result"]["skin"]
            untouched = [i for i, node in enumerate(evidence) if node.get("class") == "untreated"]
            exact = bool(untouched) and all(
                skin["rest_vertices"][i] == frame["rest_envelope"][evidence[i]["source_index"]]
                and skin["vertices"][i] == frame["posed_envelope"][evidence[i]["source_index"]]
                for i in untouched)
            checks.append({"id": f"context.untreated_source_points_exact.{context}.{case}",
                           "status": "passed" if exact else "failed",
                           "detail": {"untreated_nodes": len(untouched), "exact": exact}})


def check_replay(records, coupled_body, anatomy_backend, checks):
    for context, cases in records.items():
        for case, record in cases.items():
            result = record["result"]
            rest = coupled_body.replay_cover(result["binding"], anatomy_backend, posed=False)
            posed = coupled_body.replay_cover(result["binding"], anatomy_backend, posed=True)
            rest_delta = flattened_delta(rest, result["skin"]["rest_vertices"])
            posed_delta = flattened_delta(posed, result["skin"]["vertices"])
            ok = (rest_delta.get("same_length") and posed_delta.get("same_length")
                  and rest_delta.get("max_abs_delta", math.inf) <= REPLAY_EPSILON_M
                  and posed_delta.get("max_abs_delta", math.inf) <= REPLAY_EPSILON_M)
            checks.append({"id": f"binding.arithmetic_replay.{context}.{case}",
                           "status": "passed" if ok else "failed",
                           "detail": {"rest": rest_delta, "posed": posed_delta,
                                      "epsilon_m": REPLAY_EPSILON_M,
                                      "scope": "same saved binding arithmetic; not independent replay"}})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--phase", choices=tuple(PHASE_CASES), required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(HERE))
    import coupled_body
    anatomy_backend = load_module("ck_captured_anatomy_backend", ANATOMY_BACKEND)
    checks = []
    run, records = load_cases(args.root, args.phase, checks, coupled_body)
    for key, path in (("cover_backend", HERE / "coupled_body.py"),
                      ("anatomy_backend", ANATOMY_BACKEND),
                      ("frame_backend", REPO / "experiments/blender-authored-body-trial/scripts/integrate_body.py")):
        expected_hash = run.get(key + "_sha256")
        actual_hash = sha256(path) if path.is_file() else None
        checks.append({"id": f"source.{key}.frozen_hash",
                       "status": "passed" if expected_hash and actual_hash == expected_hash else "failed",
                       "detail": {"expected": expected_hash, "actual": actual_hash}})
    check_context_boundaries(records, checks)
    check_topology_and_response(records, args.phase, checks)
    check_replay(records, coupled_body, anatomy_backend, checks)
    passed = sum(row["status"] == "passed" for row in checks)
    failed = sum(row["status"] == "failed" for row in checks)
    unavailable = sum(row["status"] == "unavailable" for row in checks)
    inconclusive = sum(row["status"] == "inconclusive" for row in checks)
    report = {"status": "failed" if failed else
              ("inconclusive" if inconclusive or unavailable else "passed"),
              "phase": args.phase,
              "scope": "mesh/control integrity, evaluated-skin sampled parity, recorded causal response and same-binding arithmetic replay; no quality or complete containment proof",
              "checks": checks,
              "totals": {"passed": passed, "failed": failed,
                         "inconclusive": inconclusive, "unavailable": unavailable},
              "started_local": time.strftime("%Y-%m-%d %H:%M:%S %z"),
              "runner_status": run.get("status")}
    write_json(args.root / "checks.json", report)
    print(json.dumps({"status": report["status"], "phase": args.phase,
                      "totals": report["totals"], "output": str(args.root / "checks.json")},
                     sort_keys=True))
    raise SystemExit(0 if report["status"] == "passed" else 1)


if __name__ == "__main__":
    main()
