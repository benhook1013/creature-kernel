#!/usr/bin/env python3
"""Capture and launch the bounded reference-envelope trial.

Capture/host paths use the standard library only. The worker verifies Root's
exact source/input approval before importing Blender or captured geometry code.
"""

import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import traceback


WORKTREE = Path("/home/ben/src/creature-kernel-worktrees/blender-direction-proposal")
EXPERIMENT = WORKTREE / "experiments/blender-reference-envelope-trial"
CACHE = Path("/home/ben/.cache/creature-kernel/blender-reference-envelope-trial-20261005")
SOURCE_CAPTURE = CACHE / "source001"
INPUT_CAPTURE = CACHE / "input001"
UPSTREAM = Path("/home/ben/.cache/creature-kernel/blender-semantic-rest-trial-20261005")
PINNED_BLENDER = Path("/home/ben/.local/opt/blender-5.2.2-linux-x64")
APPROVAL_ENV = "CK_REFERENCE_ENVELOPE_APPROVED_CAPTURE_SHA256"
DEADLINE_UTC = dt.datetime(2026, 10, 5, 3, 45, tzinfo=dt.timezone.utc)
SOURCE_SPECS = (
    (EXPERIMENT / "README.md", "protocol/README.md"),
    (EXPERIMENT / "scripts/build_envelope.py", "scripts/build_envelope.py"),
    (EXPERIMENT / "scripts/inspect_case.py", "scripts/inspect_case.py"),
    (EXPERIMENT / "scripts/run_trial.py", "scripts/run_trial.py"),
    (UPSTREAM / "source003/scripts/run_trial.py", "helpers/semantic_math.py"),
    (UPSTREAM / "source003/renderer/render_scene.py", "renderer/render_scene.py"),
    (UPSTREAM / "source003/renderer/run_blender.sh", "renderer/run_blender.sh"),
)
INPUT_SPECS = (
    (UPSTREAM / "input003/baseline/baseline-state.json", "baseline/baseline-state.json"),
    (UPSTREAM / "runs/run-002/chart-receipt.json", "chart/chart-receipt.json"),
    (UPSTREAM / "input003/recipes/human/reference-recipe.json", "recipes/human/reference-recipe.json"),
    (UPSTREAM / "input003/recipes/anthro/reference-recipe.json", "recipes/anthro/reference-recipe.json"),
)
UPSTREAM_MANIFESTS = (
    UPSTREAM / "source003/source-manifest.json",
    UPSTREAM / "input003/input-manifest.json",
    UPSTREAM / "runs/run-002/run-receipt.json",
)


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+"\n")


def file_record(path, relative=None):
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(path)
    result = {"sha256": sha256(path), "bytes": path.stat().st_size,
              "mode_octal": f"{path.stat().st_mode & 0o777:04o}"}
    if relative is not None:
        result.update({"relative_path": relative, "origin_path": str(path)})
    return result


def _verify_upstream_inputs():
    source = json.loads(UPSTREAM_MANIFESTS[0].read_text())
    inputs = json.loads(UPSTREAM_MANIFESTS[1].read_text())
    checks = (
        (source, UPSTREAM / "source003", "scripts/run_trial.py"),
        (source, UPSTREAM / "source003", "renderer/render_scene.py"),
        (source, UPSTREAM / "source003", "renderer/run_blender.sh"),
        (inputs, UPSTREAM / "input003", "baseline/baseline-state.json"),
        (inputs, UPSTREAM / "input003", "recipes/human/reference-recipe.json"),
        (inputs, UPSTREAM / "input003", "recipes/anthro/reference-recipe.json"),
    )
    for manifest, root, relative in checks:
        records = {row["relative_path"]: row for row in manifest["files"]}
        row = records[relative]
        path = root / relative
        if sha256(path) != row["sha256"] or path.stat().st_size != row["bytes"]:
            raise ValueError(f"upstream frozen source hash/size changed: {path}")
        expected_mode = row.get("frozen_mode_octal", row.get("mode_octal"))
        if expected_mode and f"{path.stat().st_mode & 0o777:04o}" != expected_mode:
            raise ValueError(f"upstream frozen source mode changed: {path}")


def capture_tree(root, specs, manifest_name):
    if root.exists():
        raise FileExistsError(f"refusing to overwrite capture: {root}")
    root.mkdir(parents=True)
    records = []
    for origin, relative in specs:
        row = file_record(origin, relative)
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origin, target)
        os.chmod(target, int(row["mode_octal"], 8))
        if file_record(target) != {key: row[key] for key in ("sha256", "bytes", "mode_octal")}:
            raise IOError(f"capture copy identity mismatch: {target}")
        records.append(row)
    manifest = {"schema_version": 1, "capture_status": "frozen-not-executed",
                "capture_root": str(root), "files": records, "file_count": len(records),
                "upstream_records": [{"path": str(path), **file_record(path)}
                                     for path in UPSTREAM_MANIFESTS],
                "protocol": "one compiled reference envelope; exact ten cases; no proxy/anatomy execution",
                "deadline_utc": DEADLINE_UTC.isoformat()}
    write_json(root / manifest_name, manifest)
    return manifest


def capture():
    # Preflight both destinations and all inputs before creating either tree.
    for root in (SOURCE_CAPTURE, INPUT_CAPTURE):
        if root.exists():
            raise FileExistsError(f"refusing to overwrite capture: {root}")
    for path, _ in SOURCE_SPECS+INPUT_SPECS:
        file_record(path)
    for path in UPSTREAM_MANIFESTS:
        file_record(path)
    _verify_upstream_inputs()
    source = capture_tree(SOURCE_CAPTURE, SOURCE_SPECS, "source-manifest.json")
    inputs = capture_tree(INPUT_CAPTURE, INPUT_SPECS, "input-manifest.json")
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
            raise ValueError("unsafe capture relative path")
        current = file_record(root / relative)
        if current != {key: row[key] for key in ("sha256", "bytes", "mode_octal")}:
            raise ValueError(f"captured hash/size/mode changed: {root / relative}")
    return manifest


def capture_digest():
    source = verify_tree(SOURCE_CAPTURE, "source-manifest.json")
    inputs = verify_tree(INPUT_CAPTURE, "input-manifest.json")
    return hashlib.sha256(canonical_json({"source": source, "inputs": inputs})).hexdigest()


def approved_digest():
    digest = capture_digest()
    if os.environ.get(APPROVAL_ENV) != digest:
        raise PermissionError(f"Root exact capture approval required through {APPROVAL_ENV}")
    return digest


def _check_output(output, *, existing):
    output = Path(output).resolve()
    if output.parent != (CACHE / "runs").resolve():
        raise ValueError("output must be an immediate private-cache runs child")
    if existing != output.is_dir() or (not existing and output.exists()):
        raise FileExistsError(f"output directory state differs from expected: {output}")
    return output


def run(output):
    output = _check_output(output, existing=False)
    digest = approved_digest()
    started = dt.datetime.now(dt.timezone.utc)
    remaining = (DEADLINE_UTC-started).total_seconds()
    if remaining <= 0:
        raise TimeoutError("16:45 NZDT study deadline has passed")
    timeout = min(1200.0, remaining)
    launcher = SOURCE_CAPTURE / "renderer/run_blender.sh"
    if not (PINNED_BLENDER / "blender").is_file() or not os.access(launcher, os.X_OK):
        raise FileNotFoundError("pinned Blender or captured executable launcher missing")
    env = os.environ.copy()
    env.update({"PATH": str(PINNED_BLENDER)+os.pathsep+env.get("PATH", ""),
                "OMP_NUM_THREADS": "2", "OPENBLAS_NUM_THREADS": "2",
                "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1"})
    command = [str(launcher), str(SOURCE_CAPTURE / "scripts/run_trial.py"),
               "--blender-worker", "--source-root", str(SOURCE_CAPTURE),
               "--input-root", str(INPUT_CAPTURE), "--output", str(output)]
    output.mkdir(parents=True)
    log_path = output / "launcher.log"
    receipt_path = output / "run-receipt.json"
    receipt = {"status": "starting", "command": command, "output": str(output),
               "approval_digest": digest, "started_utc": started.isoformat(),
               "timeout_seconds": timeout, "exit_code": None, "timed_out": False,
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
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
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
        if log_path.exists():
            receipt["launcher_log"] = {"path": str(log_path), **file_record(log_path)}
        receipt["status"] = ("timed_out" if receipt["timed_out"] else
                             "completed" if receipt["exit_code"] == 0
                             and receipt["capture_unchanged_after"] else "failed")
        write_json(receipt_path, receipt)
    print(json.dumps(receipt, sort_keys=True))
    if receipt["status"] != "completed":
        raise SystemExit(2)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _json_read(path):
    return json.loads(Path(path).read_text())


def _worker_manifest(output):
    rows = [{"relative_path": str(path.relative_to(output)), **file_record(path)}
            for path in sorted(output.rglob("*")) if path.is_file()
            and path.name not in ("artifact-manifest.json", "run-receipt.json", "launcher.log")]
    write_json(output / "artifact-manifest.json", {"schema_version": 1, "files": rows})


def _numeric_geometry_gates(evaluated, inspection):
    gates = {}
    for name in ("raw_cage", "raw_decoded_skin", "evaluated_skin_subd1"):
        volume = inspection["quality"][name]["signed_volume_m3"]
        gates[f"{name}_finite_positive_signed_volume"] = math.isfinite(volume) and volume > 0.0
    jacobian = evaluated["jacobian_grid"]
    gates["sampled_jacobian_no_negative_determinants"] = not jacobian["negative_determinant_grid_ids"]
    gates["sampled_jacobian_no_nearzero_or_nonfinite_determinants"] = not jacobian["nearzero_or_nonfinite_grid_ids"]
    return gates


def _failed_compilation_diagnostic(*, bpy, Vector, BVHTree, builder, inspector,
                                   renderer, compiled, output):
    """Identity pictures only, with no field evaluation or matrix execution."""
    cage = compiled["cage"]
    if not builder.mesh_quality(cage["vertices"], cage["faces"])["closed_valid"]:
        return {"status": "unavailable", "reason": "compiled cage is not finite/topologically safe"}
    skin = builder.decode_skin(cage, compiled["binding"])
    if not builder.mesh_quality(skin, compiled["binding"]["skin_faces"])["closed_valid"]:
        return {"status": "unavailable", "reason": "identity decoded skin is not finite/topologically safe"}
    case = dict(builder.build_cases()[0])
    case.update({"id": "failed-compilation-neutral-diagnostic",
                 "failed_compilation_diagnostic": True})
    response = {"scope": "failed-compilation identity diagnostic only; no frame field or case matrix",
                "gates": {}}
    inspection = inspector.inspect_case(
        bpy=bpy, Vector=Vector, BVHTree=BVHTree, builder=builder,
        render_scene=renderer, compiled=compiled, case=case,
        evaluated=cage, skin_vertices=skin, baseline_evaluated=cage,
        baseline_skin=skin, response=response,
        output_dir=output / case["id"],
        views=("front", "side", "rear", "threequarter"))
    return {"status": "rendered-failed-compilation-identity-diagnostic",
            "scope": response["scope"], "inspection": inspection}


def worker_main(args):
    if (Path(args.source_root).resolve() != SOURCE_CAPTURE
            or Path(args.input_root).resolve() != INPUT_CAPTURE):
        raise PermissionError("worker requires exact reviewed capture roots")
    if Path(__file__).resolve() != SOURCE_CAPTURE / "scripts/run_trial.py":
        raise PermissionError("worker must execute the captured runner")
    output = _check_output(args.output, existing=True)
    digest = approved_digest()  # Must precede bpy and every geometry import.
    if dt.datetime.now(dt.timezone.utc) >= DEADLINE_UTC:
        raise TimeoutError("study deadline has passed before worker import")
    report = {"schema_version": 1, "approval_digest": digest,
              "execution_status": "running", "root_appraisal": "pending",
              "scope": "reference-derived envelope surrogate; lower-body upright-anthro control; no anatomy/dynamics/native generation claim",
              "cases": {}, "failed_numeric_gates": []}
    stage = "geometry-import"
    try:
        import bpy
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        if bpy.app.version != (5, 2, 2):
            raise RuntimeError(f"worker Blender version differs from pin: {bpy.app.version}")
        builder = _load("ck_reference_envelope_builder", SOURCE_CAPTURE / "scripts/build_envelope.py")
        inspector = _load("ck_reference_envelope_inspector", SOURCE_CAPTURE / "scripts/inspect_case.py")
        semantic = _load("ck_reference_envelope_semantic_math", SOURCE_CAPTURE / "helpers/semantic_math.py")
        renderer = _load("ck_reference_envelope_renderer", SOURCE_CAPTURE / "renderer/render_scene.py")
        baseline = _json_read(INPUT_CAPTURE / "baseline/baseline-state.json")
        chart = _json_read(INPUT_CAPTURE / "chart/chart-receipt.json")["chart"]
        human = _json_read(INPUT_CAPTURE / "recipes/human/reference-recipe.json")
        anthro = _json_read(INPUT_CAPTURE / "recipes/anthro/reference-recipe.json")
        report["blender_version"] = bpy.app.version_string
        report["case_descriptors"] = builder.build_cases()
        stage = "one-time-compilation"
        compiled = builder.compile_reference(bpy=bpy, Vector=Vector, BVHTree=BVHTree,
                                             baseline=baseline, chart=chart)
        compiled_path = output / "compiled-reference.json"
        write_json(compiled_path, compiled)  # Frozen BEFORE any case evaluation.
        compiled_hash = sha256(compiled_path)
        compiled_content_hash = hashlib.sha256(canonical_json(compiled)).hexdigest()
        report["compiled_reference"] = {"path": str(compiled_path), "sha256": compiled_hash,
                                        "content_sha256": compiled_content_hash,
                                        "compilation": compiled["compilation"]}
        for name, passed in compiled["compilation"]["gates"].items():
            if not passed:
                report["failed_numeric_gates"].append(f"compilation.{name}")
        if report["failed_numeric_gates"]:
            report["execution_status"] = "stopped-compilation-numeric-failure"
            write_json(output / "candidate-evidence.json", report)
            try:
                report["failed_compilation_diagnostic"] = _failed_compilation_diagnostic(
                    bpy=bpy, Vector=Vector, BVHTree=BVHTree, builder=builder,
                    inspector=inspector, renderer=renderer, compiled=compiled,
                    output=output)
            except Exception as error:
                report["failed_compilation_diagnostic"] = {
                    "status": "unavailable", "error": f"{type(error).__name__}: {error}",
                    "traceback": traceback.format_exc()}
            report["numeric_gates_passed"] = False
            report["capture_unchanged_worker_after"] = capture_digest() == digest
            write_json(output / "candidate-evidence.json", report)
            _worker_manifest(output)
            return
        stage = "context-baselines"
        context_baselines = {}
        for case in report["case_descriptors"]:
            if case["kind"] == "baseline":
                evaluated = builder.evaluate_envelope(compiled, case, human, anthro, semantic)
                skin = builder.decode_skin(evaluated, compiled["binding"])
                context_baselines[case["context"]] = (evaluated, skin)
        states = output / "requested-case-states"
        states.mkdir()
        for case in report["case_descriptors"]:
            if dt.datetime.now(dt.timezone.utc) >= DEADLINE_UTC:
                raise TimeoutError("study deadline reached before next case")
            stage = case["id"]
            base_envelope, base_skin = context_baselines[case["context"]]
            if case["kind"] == "baseline":
                evaluated, skin = base_envelope, base_skin
            else:
                evaluated = builder.evaluate_envelope(compiled, case, human, anthro, semantic)
                skin = builder.decode_skin(evaluated, compiled["binding"])
            response = builder.summarize_response(compiled, case, evaluated, skin,
                                                  base_envelope, base_skin)
            state_path = states / f"{case['id']}.json"
            write_json(state_path, {"case": case, "compiled_reference_sha256": compiled_hash,
                                    "requested_evaluated_cage": evaluated,
                                    "requested_decoded_skin_vertices": skin,
                                    "skin_faces": compiled["binding"]["skin_faces"],
                                    "skin_vertex_ids": compiled["binding"]["skin_vertex_ids"],
                                    "skin_face_ids": compiled["binding"]["skin_face_ids"],
                                    "envelope_vertex_ids": compiled["cage"]["vertex_ids"],
                                    "envelope_face_ids": compiled["cage"]["face_ids"],
                                    "response": response})
            inspection = inspector.inspect_case(
                bpy=bpy, Vector=Vector, BVHTree=BVHTree, builder=builder,
                render_scene=renderer, compiled=compiled,
                case=case, evaluated=evaluated, skin_vertices=skin,
                baseline_evaluated=base_envelope, baseline_skin=base_skin,
                response=response, output_dir=output / case["id"],
                views=("front", "side", "rear", "threequarter")
                if case["kind"] == "baseline" else ("side", "rear"))
            if (hashlib.sha256(canonical_json(compiled)).hexdigest() != compiled_content_hash
                    or sha256(compiled_path) != compiled_hash):
                raise ValueError("compiled reference changed during case evaluation")
            gates = {**response["gates"], **inspection["gates"],
                     **_numeric_geometry_gates(evaluated, inspection)}
            for name, passed in gates.items():
                if not passed:
                    report["failed_numeric_gates"].append(f"{case['id']}.{name}")
            report["cases"][case["id"]] = {
                "case": case, "compiled_reference_sha256": compiled_hash,
                "requested_case_state": {"path": str(state_path), **file_record(state_path)},
                "response": response, "inspection": inspection, "gates": gates}
            write_json(output / "candidate-evidence.json", report)
        if len(report["cases"]) != 10:
            raise ValueError("exact ten-case matrix did not complete")
        report["execution_status"] = "matrix-completed"
        report["numeric_gates_passed"] = not report["failed_numeric_gates"]
        report["capture_unchanged_worker_after"] = capture_digest() == digest
        write_json(output / "candidate-evidence.json", report)
        _worker_manifest(output)
    except Exception as error:
        report.update({"execution_status": "worker-failed", "failed_stage": stage,
                       "error": f"{type(error).__name__}: {error}",
                       "traceback": traceback.format_exc()})
        write_json(output / "candidate-evidence.json", report)
        _worker_manifest(output)
        raise


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--capture", action="store_true")
    modes.add_argument("--run-output", type=Path)
    modes.add_argument("--blender-worker", action="store_true")
    parser.add_argument("--source-root", type=Path)
    parser.add_argument("--input-root", type=Path)
    parser.add_argument("--output", type=Path)
    argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else None
    args = parser.parse_args(argv)
    if args.capture:
        capture()
    elif args.blender_worker:
        if args.source_root is None or args.input_root is None or args.output is None:
            parser.error("worker requires --source-root, --input-root and --output")
        worker_main(args)
    else:
        run(args.run_output)


if __name__ == "__main__":
    main()
