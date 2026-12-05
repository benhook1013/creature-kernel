#!/usr/bin/env python3
"""Freeze, prepare, and launch the whole-body envelope trial.

Host capture and process management use only the Python standard library.
The Blender worker validates Root's exact approvals before importing Blender
or any captured geometry helpers. Preparation and the ten-case matrix are
separate processes over one immutable source/input capture.
"""

import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import traceback


WORKTREE = Path("/home/ben/src/creature-kernel-worktrees/blender-direction-proposal")
EXPERIMENT = WORKTREE / "experiments/blender-whole-body-envelope-trial"
CACHE = Path("/home/ben/.cache/creature-kernel/blender-whole-body-envelope-trial-20261005")
SOURCE_CAPTURE = CACHE / "source002"
INPUT_CAPTURE = CACHE / "input002"
PREPARATION = CACHE / "preparation/prep-002"
MATRIX_OUTPUT = CACHE / "runs/run-001"
UPSTREAM = Path("/home/ben/.cache/creature-kernel/blender-reference-envelope-trial-20261005")
SEMANTIC_UPSTREAM = Path("/home/ben/.cache/creature-kernel/blender-semantic-rest-trial-20261005")
PINNED_BLENDER = Path("/home/ben/.local/opt/blender-5.2.2-linux-x64")
APPROVAL_ENV = "CK_WHOLE_BODY_ENVELOPE_APPROVED_CAPTURE_SHA256"
PREPARED_APPROVAL_ENV = "CK_WHOLE_BODY_ENVELOPE_APPROVED_PREPARED_CHART_SHA256"
DEADLINE_UTC = dt.datetime(2026, 10, 5, 4, 40, tzinfo=dt.timezone.utc)

SOURCE_SPECS = (
    (EXPERIMENT / "README.md", "protocol/README.md"),
    (EXPERIMENT / "scripts/build_upper_chart.py", "scripts/build_upper_chart.py"),
    (EXPERIMENT / "scripts/build_body.py", "scripts/build_body.py"),
    (EXPERIMENT / "scripts/inspect_case.py", "scripts/inspect_case.py"),
    (EXPERIMENT / "scripts/run_trial.py", "scripts/run_trial.py"),
    (UPSTREAM / "source001/scripts/build_envelope.py", "helpers/frozen_lower_builder.py"),
    (UPSTREAM / "source001/helpers/semantic_math.py", "helpers/frozen_semantic_math.py"),
    (UPSTREAM / "source001/renderer/render_scene.py", "renderer/render_scene.py"),
    (UPSTREAM / "source001/renderer/run_blender.sh", "renderer/run_blender.sh"),
)
INPUT_SPECS = (
    (SEMANTIC_UPSTREAM / "input003/baseline/baseline-state.json", "baseline/baseline-state.json"),
    (SEMANTIC_UPSTREAM / "runs/run-002/chart-receipt.json", "chart/lower-chart-receipt.json"),
    (SEMANTIC_UPSTREAM / "input003/recipes/human/reference-recipe.json", "recipes/human/reference-recipe.json"),
    (SEMANTIC_UPSTREAM / "input003/recipes/anthro/reference-recipe.json", "recipes/anthro/reference-recipe.json"),
    (UPSTREAM / "runs/run-001/compiled-reference.json", "reference/compiled-reference.json"),
)
UPSTREAM_MANIFESTS = (
    UPSTREAM / "source001/source-manifest.json",
    UPSTREAM / "input001/input-manifest.json",
    UPSTREAM / "runs/run-001/run-receipt.json",
    UPSTREAM / "runs/run-001/artifact-manifest.json",
    SEMANTIC_UPSTREAM / "source003/source-manifest.json",
    SEMANTIC_UPSTREAM / "input003/input-manifest.json",
    SEMANTIC_UPSTREAM / "runs/run-002/run-receipt.json",
)


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def write_json(path, value):
    Path(path).write_text(json.dumps(value, sort_keys=True, indent=2,
                                     allow_nan=False) + "\n")


def file_record(path, relative=None):
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(path)
    row = {"sha256": sha256(path), "bytes": path.stat().st_size,
           "mode_octal": f"{path.stat().st_mode & 0o777:04o}"}
    if relative is not None:
        row.update({"relative_path": relative, "origin_path": str(path)})
    return row


def _manifest_rows(path):
    data = json.loads(Path(path).read_text())
    rows = {}
    for row in data.get("files", []):
        relative = row.get("relative_path")
        if relative:
            rows[relative] = row
    return data, rows


def _verify_against_manifest(manifest_path, root, relative):
    _, rows = _manifest_rows(manifest_path)
    if relative not in rows:
        raise ValueError(f"upstream manifest lacks {relative}: {manifest_path}")
    path = Path(root) / relative
    row = rows[relative]
    actual = file_record(path)
    expected_mode = row.get("frozen_mode_octal", row.get("mode_octal"))
    if actual["sha256"] != row["sha256"] or actual["bytes"] != row["bytes"]:
        raise ValueError(f"upstream frozen hash/size changed: {path}")
    if expected_mode and actual["mode_octal"] != expected_mode:
        raise ValueError(f"upstream frozen mode changed: {path}")


def _verify_upstream():
    old_source = UPSTREAM / "source001"
    _verify_against_manifest(UPSTREAM_MANIFESTS[0], old_source, "scripts/build_envelope.py")
    _verify_against_manifest(UPSTREAM_MANIFESTS[0], old_source, "helpers/semantic_math.py")
    _verify_against_manifest(UPSTREAM_MANIFESTS[0], old_source, "renderer/render_scene.py")
    _verify_against_manifest(UPSTREAM_MANIFESTS[0], old_source, "renderer/run_blender.sh")
    old_artifacts = UPSTREAM / "runs/run-001"
    _verify_against_manifest(UPSTREAM_MANIFESTS[3], old_artifacts, "compiled-reference.json")
    old_inputs = SEMANTIC_UPSTREAM / "input003"
    _verify_against_manifest(SEMANTIC_UPSTREAM / "input003/input-manifest.json",
                             old_inputs, "baseline/baseline-state.json")
    _verify_against_manifest(SEMANTIC_UPSTREAM / "input003/input-manifest.json",
                             old_inputs, "recipes/human/reference-recipe.json")
    _verify_against_manifest(SEMANTIC_UPSTREAM / "input003/input-manifest.json",
                             old_inputs, "recipes/anthro/reference-recipe.json")


def _capture_tree(root, specs, manifest_name, upstream_paths, protocol):
    if root.exists():
        raise FileExistsError(f"refusing to overwrite immutable capture: {root}")
    root.mkdir(parents=True)
    records = []
    for origin, relative in specs:
        source_record = file_record(origin, relative)
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origin, target)
        os.chmod(target, int(source_record["mode_octal"], 8))
        copied = file_record(target)
        if copied != {key: source_record[key] for key in ("sha256", "bytes", "mode_octal")}:
            raise IOError(f"capture copy identity mismatch: {target}")
        records.append(source_record)
    manifest = {"schema_version": 1, "capture_status": "frozen-not-executed",
                "capture_root": str(root), "files": records,
                "file_count": len(records),
                "upstream_records": [{"path": str(path), **file_record(path)}
                                     for path in upstream_paths],
                "protocol": protocol, "deadline_utc": DEADLINE_UTC.isoformat()}
    write_json(root / manifest_name, manifest)
    return manifest


def capture():
    if SOURCE_CAPTURE.exists() or INPUT_CAPTURE.exists():
        raise FileExistsError("refusing to overwrite source002/input002 immutable captures")
    if Path.cwd().resolve() != WORKTREE or Path(__file__).resolve() != EXPERIMENT / "scripts/run_trial.py":
        raise PermissionError("capture must run from the assigned worktree's live runner")
    for path, _ in SOURCE_SPECS + INPUT_SPECS:
        file_record(path)
    for path in UPSTREAM_MANIFESTS:
        file_record(path)
    _verify_upstream()
    CACHE.mkdir(parents=True, exist_ok=True)
    source = _capture_tree(
        SOURCE_CAPTURE, SOURCE_SPECS, "source-manifest.json", UPSTREAM_MANIFESTS,
        "reference-derived upper chart; exact ten-case whole-body envelope trial; two-stage preparation/chart appraisal then matrix")
    inputs = _capture_tree(
        INPUT_CAPTURE, INPUT_SPECS, "input-manifest.json", UPSTREAM_MANIFESTS,
        "unchanged external baseline/recipes and one previously compiled 2012/4020 reference envelope; no anatomy/proxy generation")
    digest = hashlib.sha256(canonical_json({"source": source, "inputs": inputs})).hexdigest()
    print(json.dumps({"status": "captured-not-executed", "approval_digest": digest,
                      "source_manifest": str(SOURCE_CAPTURE / "source-manifest.json"),
                      "input_manifest": str(INPUT_CAPTURE / "input-manifest.json")}, sort_keys=True))


def verify_tree(root, manifest_name):
    manifest = json.loads((root / manifest_name).read_text())
    if (manifest.get("schema_version") != 1
            or manifest.get("capture_status") != "frozen-not-executed"
            or manifest.get("capture_root") != str(root)
            or manifest.get("file_count") != len(manifest.get("files", []))):
        raise ValueError(f"invalid frozen capture manifest: {root}")
    for row in manifest["files"]:
        relative = Path(row["relative_path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("unsafe capture path")
        actual = file_record(root / relative)
        expected = {key: row[key] for key in ("sha256", "bytes", "mode_octal")}
        if actual != expected:
            raise ValueError(f"captured hash/size/mode changed: {root / relative}")
    return manifest


def capture_digest():
    source = verify_tree(SOURCE_CAPTURE, "source-manifest.json")
    inputs = verify_tree(INPUT_CAPTURE, "input-manifest.json")
    return hashlib.sha256(canonical_json({"source": source, "inputs": inputs})).hexdigest()


def approved_capture_digest():
    actual = capture_digest()
    if os.environ.get(APPROVAL_ENV) != actual:
        raise PermissionError(f"Root exact source/input capture approval required through {APPROVAL_ENV}")
    return actual


def _read_json(path):
    return json.loads(Path(path).read_text())


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _worker_manifest(output, filename="artifact-manifest.json"):
    rows = []
    for path in sorted(output.rglob("*")):
        if not path.is_file() or path.name in (filename, "run-receipt.json", "launcher.log"):
            continue
        rows.append({"relative_path": str(path.relative_to(output)), **file_record(path)})
    write_json(output / filename, {"schema_version": 1, "files": rows,
                                   "file_count": len(rows)})


def _validate_output(stage, output, *, exists):
    output = Path(output).resolve()
    expected = PREPARATION.resolve() if stage == "prepare" else MATRIX_OUTPUT.resolve()
    if output != expected:
        raise ValueError(f"{stage} output must be the frozen private path {expected}")
    if output.exists() != exists or (exists and not output.is_dir()):
        raise FileExistsError(f"output directory state differs from {exists}: {output}")
    return output


def _validate_prepared(path, capture_sha, expected_sha):
    path = Path(path).resolve()
    canonical = (PREPARATION / "prepared-upper-chart.json").resolve()
    if path != canonical:
        raise ValueError(f"matrix must consume the exact prepared artifact {canonical}")
    if not path.is_file() or sha256(path) != expected_sha:
        raise PermissionError("Root-approved prepared-chart SHA does not match the frozen artifact")
    wrapper = _read_json(path)
    if (wrapper.get("schema_version") != 1
            or wrapper.get("capture_approval_digest") != capture_sha
            or wrapper.get("source_manifest_sha256") != sha256(SOURCE_CAPTURE / "source-manifest.json")
            or wrapper.get("input_manifest_sha256") != sha256(INPUT_CAPTURE / "input-manifest.json")
            or wrapper.get("compiled_reference_sha256") != sha256(INPUT_CAPTURE / "reference/compiled-reference.json")
            or wrapper.get("upper_chart", {}).get("body_measurement_populations") is None):
        raise ValueError("prepared chart provenance or frozen body measurement populations are invalid")
    return wrapper


def _remaining_timeout():
    remaining = (DEADLINE_UTC - dt.datetime.now(dt.timezone.utc)).total_seconds()
    if remaining <= 0:
        raise TimeoutError("whole-body-envelope study deadline has passed")
    return min(1200.0, remaining)


def _launch(stage, output, prepared_chart=None, prepared_sha=None):
    output = _validate_output(stage, output, exists=False)
    digest = approved_capture_digest()
    timeout = _remaining_timeout()
    if stage == "matrix":
        if not prepared_sha or os.environ.get(PREPARED_APPROVAL_ENV) != prepared_sha:
            raise PermissionError(f"Root exact prepared-chart approval required through {PREPARED_APPROVAL_ENV}")
        _validate_prepared(prepared_chart, digest, prepared_sha)
    launcher = SOURCE_CAPTURE / "renderer/run_blender.sh"
    if not (PINNED_BLENDER / "blender").is_file() or not os.access(launcher, os.X_OK):
        raise FileNotFoundError("pinned Blender or captured executable launcher is missing")
    env = os.environ.copy()
    env.update({"PATH": str(PINNED_BLENDER) + os.pathsep + env.get("PATH", ""),
                "OMP_NUM_THREADS": "2", "OPENBLAS_NUM_THREADS": "2",
                "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1"})
    command = [str(launcher), str(SOURCE_CAPTURE / "scripts/run_trial.py"),
               "--blender-worker", "--stage", stage,
               "--source-root", str(SOURCE_CAPTURE), "--input-root", str(INPUT_CAPTURE),
               "--output", str(output)]
    if stage == "matrix":
        command.extend(["--prepared-chart", str(Path(prepared_chart).resolve()),
                        "--prepared-sha256", prepared_sha])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.mkdir()
    receipt_path = output / "run-receipt.json"
    log_path = output / "launcher.log"
    start = dt.datetime.now(dt.timezone.utc)
    receipt = {"schema_version": 1, "status": "starting", "stage": stage,
               "command": command, "output": str(output),
               "capture_approval_digest": digest,
               "prepared_chart_sha256": prepared_sha,
               "started_utc": start.isoformat(), "timeout_seconds": timeout,
               "exit_code": None, "timed_out": False,
               "source_manifest_sha256_before": sha256(SOURCE_CAPTURE / "source-manifest.json"),
               "input_manifest_sha256_before": sha256(INPUT_CAPTURE / "input-manifest.json"),
               "pid": None, "process_group": None}
    write_json(receipt_path, receipt)
    process = None
    try:
        with log_path.open("wb") as log:
            process = subprocess.Popen(command, cwd=WORKTREE, env=env,
                                       stdout=log, stderr=subprocess.STDOUT,
                                       start_new_session=True)
            receipt.update({"status": "running", "pid": process.pid,
                            "process_group": process.pid})
            write_json(receipt_path, receipt)
            try:
                receipt["exit_code"] = process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                receipt["timed_out"] = True
                try:
                    os.killpg(process.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    process.wait()
                receipt["exit_code"] = process.returncode
    except Exception as error:
        receipt["host_error"] = f"{type(error).__name__}: {error}"
        if process is not None and process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
            receipt["exit_code"] = process.returncode
    finally:
        receipt["ended_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
        try:
            receipt["capture_unchanged_after"] = capture_digest() == digest
            receipt["source_manifest_sha256_after"] = sha256(SOURCE_CAPTURE / "source-manifest.json")
            receipt["input_manifest_sha256_after"] = sha256(INPUT_CAPTURE / "input-manifest.json")
        except Exception as error:
            receipt["capture_unchanged_after"] = False
            receipt["capture_after_error"] = f"{type(error).__name__}: {error}"
        if log_path.is_file():
            receipt["launcher_log"] = {"path": str(log_path), **file_record(log_path)}
        receipt["status"] = ("timed_out" if receipt["timed_out"] else
                             "completed" if receipt["exit_code"] == 0
                             and receipt["capture_unchanged_after"] else "failed")
        write_json(receipt_path, receipt)
        _worker_manifest(output)
    print(json.dumps(receipt, sort_keys=True))
    if receipt["status"] != "completed":
        raise SystemExit(2)


def _source_hash(path):
    return sha256(path)


def _worker_prepare(*, bpy, Vector, BVHTree, body, chart_builder, builder,
                    inspector, renderer, baseline, compiled_reference,
                    lower_chart, output, capture_sha):
    stage = "upper-chart-compilation"
    report = {"schema_version": 1, "status": "preparation-running",
              "capture_approval_digest": capture_sha,
              "scope": "upper chart and frozen measurement preparation only; no body cases",
              "blender_version": bpy.app.version_string}
    try:
        if lower_chart != compiled_reference["chart"]:
            raise ValueError("captured lower semantic chart differs from the compiled-reference chart")
        upper_chart = chart_builder.compile_upper_chart(
            baseline["reference_vertices"], baseline["reference_faces"],
            compiled_reference["cage"]["vertices"], compiled_reference["cage"]["faces"])
        stage = "frozen-measurement-populations"
        upper_chart["body_measurement_populations"] = body.compile_measurement_populations(
            compiled_reference, upper_chart)
        rigid = body.rigid_rotation_conformance()
        report["rigid_rotation_conformance"] = rigid
        rigid_pass = all(rigid["gates"].values())
        prepared = {"schema_version": 1,
                    "capture_approval_digest": capture_sha,
                    "source_manifest_sha256": sha256(SOURCE_CAPTURE / "source-manifest.json"),
                    "input_manifest_sha256": sha256(INPUT_CAPTURE / "input-manifest.json"),
                    "compiled_reference_sha256": sha256(INPUT_CAPTURE / "reference/compiled-reference.json"),
                    "baseline_state_sha256": sha256(INPUT_CAPTURE / "baseline/baseline-state.json"),
                    "lower_chart_receipt_sha256": sha256(INPUT_CAPTURE / "chart/lower-chart-receipt.json"),
                    "upper_chart": upper_chart,
                    "preparation_scope": "one immutable external-source chart, cage attachments, source/cage selections, and body measurement IDs; compiled once before any matrix case"}
        prepared_path = output / "prepared-upper-chart.json"
        write_json(prepared_path, prepared)
        prepared_sha = sha256(prepared_path)
        stage = "chart-collar-guide-rendering"
        guide_receipt = inspector.inspect_preparation(
            bpy=bpy, render_scene=renderer, baseline=baseline,
            compiled_reference=compiled_reference, upper_chart=upper_chart,
            output_dir=output / "guides")
        report.update({"status": "ready-for-root-chart-appraisal" if rigid_pass else "stopped-rigid-rotation-conformance-failure",
                       "prepared_chart": {"path": str(prepared_path), "sha256": prepared_sha,
                                          "bytes": prepared_path.stat().st_size},
                       "chart_summary": {"landmark_names": list(upper_chart["landmarks"]),
                                         "source_section_names": list(upper_chart["sections"]),
                                         "cage_section_names": list(upper_chart["cage_sections"]),
                                         "frame_names": list(upper_chart["frames"]),
                                         "mask_counts": {name: len(row.get("indices", row) if isinstance(row, dict) else row)
                                                         for name, row in upper_chart["masks"].items()},
                                         "measurement_populations": upper_chart["body_measurement_populations"]},
                       "guide_inspection": guide_receipt,
                       "matrix_executed": False,
                       "next_gate": "Root direct native appraisal and approval of exact prepared_chart.sha256 before --run-output"})
        if not rigid_pass:
            report["failed_gates"] = [name for name, passed in rigid["gates"].items() if not passed]
        write_json(output / "preparation-receipt.json", report)
        _worker_manifest(output)
        if not rigid_pass:
            raise RuntimeError("frozen known-rigid diagnostic failed; matrix stopped")
        return report
    except Exception as error:
        report.update({"status": "preparation-failed", "failed_stage": stage,
                       "error": f"{type(error).__name__}: {error}",
                       "traceback": traceback.format_exc(), "matrix_executed": False})
        write_json(output / "preparation-receipt.json", report)
        _worker_manifest(output)
        raise


def _case_map(body, *, compiled, chart, case, human, anthro, builder, semantic,
              Vector, BVHTree):
    return body.make_case_map(compiled_reference=compiled, upper_chart=chart,
                              case=case, human_recipe=human, anthro_recipe=anthro,
                              lower_builder=builder, semantic=semantic,
                              Vector=Vector, BVHTree=BVHTree)


def _worker_matrix(*, bpy, Vector, BVHTree, body, builder, inspector, renderer,
                   semantic, compiled, chart, human, anthro, output, capture_sha,
                   prepared_path, prepared_sha):
    cases = body.build_cases()
    expected_ids = [f"{context}-{kind}" for context in ("human", "upright-anthro-structural")
                    for kind in ("baseline", "structural", "profiles", "pose", "combined")]
    if [case["id"] for case in cases] != expected_ids or len(cases) != 10:
        raise ValueError("builder case matrix differs from frozen exact ten cases")
    if "body_measurement_populations" not in chart:
        raise ValueError("prepared chart lacks Root-approved frozen source measurement IDs")
    if sha256(prepared_path) != prepared_sha:
        raise ValueError("prepared chart hash changed before matrix")
    rigid = body.rigid_rotation_conformance()
    if not all(rigid["gates"].values()):
        raise ValueError("known rigid-rotation diagnostic failed; no cases run")
    report = {"schema_version": 1, "execution_status": "matrix-running",
              "root_appraisal": "pending", "capture_approval_digest": capture_sha,
              "prepared_chart": {"path": str(prepared_path), "sha256": prepared_sha},
              "compiled_reference_sha256": sha256(INPUT_CAPTURE / "reference/compiled-reference.json"),
              "scope": "reference-derived whole-body envelope control over human and upright-anthro structural contexts; not an anatomy model, native generator, physical simulation, or product claim",
              "blender_version": bpy.app.version_string,
              "rigid_rotation_conformance": rigid,
              "case_descriptors": cases, "cases": {}, "failed_numeric_gates": []}
    context_baselines = {}
    stage = "context-baseline-evaluations"
    for case in cases:
        if case["kind"] != "baseline":
            continue
        cmap = _case_map(body, compiled=compiled, chart=chart, case=case,
                         human=human, anthro=anthro, builder=builder,
                         semantic=semantic, Vector=Vector, BVHTree=BVHTree)
        evaluated = body.evaluate_body(cmap)
        context_baselines[case["context"]] = {"case_map": cmap, "evaluated": evaluated}

    state_root = output / "requested-case-states"
    state_root.mkdir()
    for case in cases:
        if dt.datetime.now(dt.timezone.utc) >= DEADLINE_UTC:
            raise TimeoutError("17:40 NZDT study deadline reached before the next matrix case")
        stage = case["id"]
        baseline = context_baselines[case["context"]]["evaluated"]
        if case["kind"] == "baseline":
            cmap = context_baselines[case["context"]]["case_map"]
            evaluated = baseline
        else:
            cmap = _case_map(body, compiled=compiled, chart=chart, case=case,
                             human=human, anthro=anthro, builder=builder,
                             semantic=semantic, Vector=Vector, BVHTree=BVHTree)
            evaluated = body.evaluate_body(cmap)
        response = body.summarize_response(cmap, evaluated, baseline)
        state_path = state_root / f"{case['id']}.json"
        write_json(state_path, {
            "case": case, "capture_approval_digest": capture_sha,
            "prepared_chart_sha256": prepared_sha,
            "compiled_reference_sha256": report["compiled_reference_sha256"],
            "requested_evaluated_body": evaluated,
            "frozen_cage_vertex_ids": compiled["cage"]["vertex_ids"],
            "frozen_cage_face_ids": compiled["cage"]["face_ids"],
            "frozen_skin_vertex_ids": compiled["binding"]["skin_vertex_ids"],
            "frozen_skin_face_ids": compiled["binding"]["skin_face_ids"],
            "response": response})
        inspection = inspector.inspect_case(
            bpy=bpy, builder=builder, body=body, render_scene=renderer, compiled=compiled,
            upper_chart=chart, case_map=cmap, case=case, evaluated=evaluated,
            baseline_evaluated=baseline, baseline_skin=baseline["skin_vertices"],
            response=response, output_dir=output / case["id"],
            views=("front", "side", "rear", "threequarter")
            if case["kind"] == "baseline" else ("side", "rear"))
        if sha256(prepared_path) != prepared_sha:
            raise ValueError("prepared chart changed during matrix evaluation")
        gates = {**response["gates"], **inspection["gates"]}
        failed = [name for name, passed in gates.items() if not passed]
        report["failed_numeric_gates"].extend(f"{case['id']}.{name}" for name in failed)
        report["cases"][case["id"]] = {
            "case": case, "prepared_chart_sha256": prepared_sha,
            "requested_case_state": {"path": str(state_path), **file_record(state_path)},
            "response": response, "inspection": inspection, "gates": gates}
        report["execution_status"] = "matrix-running"
        write_json(output / "candidate-evidence.json", report)
        if capture_digest() != capture_sha:
            raise ValueError("source/input capture changed during matrix execution")

    if len(report["cases"]) != 10:
        raise ValueError("exact ten-case matrix did not complete")
    report["execution_status"] = "matrix-completed"
    report["numeric_gates_passed"] = not report["failed_numeric_gates"]
    report["image_count"] = sum(row["inspection"]["image_count"]
                                 for row in report["cases"].values())
    report["expected_image_count"] = 48
    report["capture_unchanged_worker_after"] = capture_digest() == capture_sha
    report["prepared_chart_unchanged_worker_after"] = sha256(prepared_path) == prepared_sha
    write_json(output / "candidate-evidence.json", report)
    _worker_manifest(output)
    return report


def worker_main(args):
    if (Path(args.source_root).resolve() != SOURCE_CAPTURE
            or Path(args.input_root).resolve() != INPUT_CAPTURE):
        raise PermissionError("worker requires the exact reviewed capture roots")
    if Path(__file__).resolve() != SOURCE_CAPTURE / "scripts/run_trial.py":
        raise PermissionError("worker must execute the captured runner copy")
    output = _validate_output(args.stage, args.output, exists=True)
    capture_sha = approved_capture_digest()
    if dt.datetime.now(dt.timezone.utc) >= DEADLINE_UTC:
        raise TimeoutError("study deadline has passed before worker imports")
    prepared = None
    if args.stage == "matrix":
        if os.environ.get(PREPARED_APPROVAL_ENV) != args.prepared_sha256:
            raise PermissionError(f"Root exact prepared-chart approval required through {PREPARED_APPROVAL_ENV}")
        prepared = _validate_prepared(args.prepared_chart, capture_sha, args.prepared_sha256)
    report = {"schema_version": 1, "stage": args.stage,
              "status": "worker-starting", "capture_approval_digest": capture_sha,
              "prepared_chart_sha256": args.prepared_sha256}
    stage = "geometry-import"
    try:
        import bpy
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        if bpy.app.version != (5, 2, 2):
            raise RuntimeError(f"worker Blender version differs from pin: {bpy.app.version}")
        builder = _load_module("ck_whole_body_lower_builder",
                               SOURCE_CAPTURE / "helpers/frozen_lower_builder.py")
        body = _load_module("ck_whole_body_builder", SOURCE_CAPTURE / "scripts/build_body.py")
        inspector = _load_module("ck_whole_body_inspector", SOURCE_CAPTURE / "scripts/inspect_case.py")
        semantic = _load_module("ck_whole_body_semantic", SOURCE_CAPTURE / "helpers/frozen_semantic_math.py")
        renderer = _load_module("ck_whole_body_renderer", SOURCE_CAPTURE / "renderer/render_scene.py")
        report["blender_version"] = bpy.app.version_string
        baseline = _read_json(INPUT_CAPTURE / "baseline/baseline-state.json")
        compiled = _read_json(INPUT_CAPTURE / "reference/compiled-reference.json")
        human = _read_json(INPUT_CAPTURE / "recipes/human/reference-recipe.json")
        anthro = _read_json(INPUT_CAPTURE / "recipes/anthro/reference-recipe.json")
        if args.stage == "prepare":
            stage = "preparation"
            chart_builder = _load_module("ck_whole_body_chart_builder",
                                         SOURCE_CAPTURE / "scripts/build_upper_chart.py")
            lower_chart = _read_json(INPUT_CAPTURE / "chart/lower-chart-receipt.json")["chart"]
            report = _worker_prepare(
                bpy=bpy, Vector=Vector, BVHTree=BVHTree, body=body,
                chart_builder=chart_builder, builder=builder, inspector=inspector,
                renderer=renderer, baseline=baseline, compiled_reference=compiled,
                lower_chart=lower_chart, output=output, capture_sha=capture_sha)
        else:
            stage = "matrix"
            if prepared is None:
                raise ValueError("matrix worker has no approved prepared chart")
            report = _worker_matrix(
                bpy=bpy, Vector=Vector, BVHTree=BVHTree, body=body,
                builder=builder, inspector=inspector, renderer=renderer,
                semantic=semantic, compiled=compiled, chart=prepared["upper_chart"],
                human=human, anthro=anthro, output=output,
                capture_sha=capture_sha,
                prepared_path=Path(args.prepared_chart).resolve(),
                prepared_sha=args.prepared_sha256)
        report["capture_unchanged_worker_after"] = capture_digest() == capture_sha
        report["source_manifest_sha256_after"] = sha256(SOURCE_CAPTURE / "source-manifest.json")
        report["input_manifest_sha256_after"] = sha256(INPUT_CAPTURE / "input-manifest.json")
        if not report["capture_unchanged_worker_after"]:
            raise ValueError("immutable source/input capture changed during worker")
        _worker_manifest(output)
        return report
    except Exception as error:
        name = "preparation-receipt.json" if args.stage == "prepare" else "candidate-evidence.json"
        if (output / name).is_file():
            report = _read_json(output / name)
        report.update({"status": "worker-failed", "execution_status": "worker-failed",
                       "error": f"{type(error).__name__}: {error}",
                       "traceback": traceback.format_exc(),
                       "capture_unchanged_worker_after": capture_digest() == capture_sha})
        report.setdefault("failed_stage", stage)
        write_json(output / name, report)
        _worker_manifest(output)
        raise


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--capture", action="store_true")
    modes.add_argument("--prepare-output", type=Path)
    modes.add_argument("--run-output", type=Path)
    modes.add_argument("--blender-worker", action="store_true")
    parser.add_argument("--stage", choices=("prepare", "matrix"))
    parser.add_argument("--source-root", type=Path)
    parser.add_argument("--input-root", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--prepared-chart", type=Path)
    parser.add_argument("--prepared-sha256")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    args = parser.parse_args(argv)
    if args.capture:
        capture()
    elif args.blender_worker:
        if args.stage is None or args.source_root is None or args.input_root is None or args.output is None:
            parser.error("Blender worker requires --stage, --source-root, --input-root, and --output")
        if args.stage == "matrix" and (args.prepared_chart is None or args.prepared_sha256 is None):
            parser.error("matrix worker requires --prepared-chart and --prepared-sha256")
        worker_main(args)
    elif args.prepare_output is not None:
        _launch("prepare", args.prepare_output)
    else:
        prepared_path = PREPARATION / "prepared-upper-chart.json"
        prepared_sha = os.environ.get(PREPARED_APPROVAL_ENV)
        if not prepared_sha:
            parser.error(f"matrix requires exact Root approval in {PREPARED_APPROVAL_ENV}")
        _launch("matrix", args.run_output, prepared_path, prepared_sha)


if __name__ == "__main__":
    main()
