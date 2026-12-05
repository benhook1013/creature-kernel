"""Run one frozen reference-driver phase serially through the pinned Blender launcher."""

import argparse
import hashlib
import importlib.util
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path


PINNED_BLENDER = Path("/home/ben/.local/opt/blender-5.2.2-linux-x64/blender")
TIMEOUT_SECONDS = 1200
VIEWS = ("front", "side", "rear", "threequarter")
CONTROL_FILES = (
    "README.md",
    "inputs/driver-definition.json",
    "scripts/build_control.py",
    "scripts/run_control.py",
    "scripts/residual_binding.py",
)
INPUT_FILES = (
    "control/driver-definition.json", "driver/coupled_body.py",
    "driver/anatomical_body.py", "driver/integrate_body.py",
    "recipes/human/reference-recipe.json", "recipes/anthro/reference-recipe.json",
    "reference/human_base_meshes_bundle.blend", "reference/inspection.json",
    "renderer/render_scene.py", "renderer/run_blender.sh",
)


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True,
                                    allow_nan=False) + "\n")


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load captured module: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def expected_paths(control_root, inputs_root):
    paths = {}
    for relative in CONTROL_FILES:
        path = control_root / relative
        if not path.is_file():
            raise FileNotFoundError(f"captured control input is missing: {path}")
        paths[f"control/{relative}"] = path
    manifest_path = inputs_root / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    if manifest.get("file_count") != len(INPUT_FILES):
        raise ValueError("frozen inputs manifest has an unexpected source count")
    records = {record["relative_path"]: record for record in manifest.get("files", [])}
    if set(records) != set(INPUT_FILES):
        raise ValueError("frozen inputs manifest file set differs from the expected ten inputs")
    for relative in INPUT_FILES:
        path = inputs_root / relative
        if not path.is_file():
            raise FileNotFoundError(f"frozen inputs copy is missing: {path}")
        record = records[relative]
        if sha256(path) != record["sha256"] or path.stat().st_size != record["bytes"]:
            raise ValueError(f"frozen inputs manifest verification failed: {relative}")
        paths[f"inputs/{relative}"] = path
    paths["inputs/manifest.json"] = manifest_path
    source_definition = control_root / "inputs/driver-definition.json"
    frozen_definition = inputs_root / "control/driver-definition.json"
    if sha256(source_definition) != sha256(frozen_definition):
        raise ValueError("captured control definition differs from frozen input tree")
    launcher_mode = inputs_root / "renderer/run_blender.sh"
    if launcher_mode.stat().st_mode & 0o777 != 0o755:
        raise ValueError("frozen Blender launcher executable mode is not 0755")
    return paths


def validate_reference_inputs(definition, reference_inspection, bundle):
    if sha256(bundle) != definition["reference"]["bundle_sha256"]:
        raise ValueError("human reference bundle SHA-256 differs from the frozen definition")
    record = json.loads(reference_inspection.read_text())
    if record.get("selected_object_names") != [definition["reference"]["object"]]:
        raise ValueError("selected reference receipt names a different source object")
    source_meshes = record.get("source_meshes", [])
    if len(source_meshes) != 1:
        raise ValueError("selected reference receipt must contain exactly one source mesh")
    source = source_meshes[0]
    if source.get("mesh_name") != "female_v006lowresUV":
        raise ValueError("selected reference mesh identity differs from frozen inspection")
    if source.get("modifiers") and any(
            item.get("inspection_show_viewport") or item.get("inspection_show_render")
            for item in source["modifiers"]):
        raise ValueError("source reference modifiers were not recorded disabled")
    return record


def run_binding_smoke(binding_module, output):
    base = [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]
    triangles = [[0, 1, 2]]
    reference = [[0.2, 0.3, 0.2], [0.4, 0.3, -0.1], [0.1, 0.1, 0.05]]

    def query(point, _index):
        return 0, [point[0], point[1], 0.0]

    binding = binding_module.bind_reference(
        reference, base, triangles, query,
        "fixture has one triangle; no equidistant face tie")
    restored = binding_module.transport(binding, base, triangles, 1.0)
    anchor_only = binding_module.transport(binding, base, triangles, 0.0)
    identity_error = max(math_distance(a, b) for a, b in zip(reference, restored))
    if identity_error > 1e-10:
        raise AssertionError(f"full-residual identity fixture error {identity_error}")

    rotated_driver = [[-point[1] + 2.0, point[0] - 1.0, point[2] + 0.5]
                      for point in base]
    rotated_reference = [[-point[1] + 2.0, point[0] - 1.0, point[2] + 0.5]
                         for point in reference]
    rotated = binding_module.transport(binding, rotated_driver, triangles, 1.0)
    rigid_error = max(math_distance(a, b)
                      for a, b in zip(rotated_reference, rotated))
    if rigid_error > 1e-10:
        raise AssertionError(f"rigid-transform fixture error {rigid_error}")

    def rejects(call, label):
        try:
            call()
        except (ValueError, TypeError):
            return {"name": label, "passed": True}
        raise AssertionError(f"invalid fixture was accepted: {label}")

    invalid_query = rejects(
        lambda: binding_module.bind_reference(
            reference[:1], base, triangles,
            lambda _point, _index: (4, [0.1, 0.1, 0.0]), "invalid-index fixture"),
        "invalid-nearest-triangle-index")
    topology_drift = rejects(
        lambda: binding_module.transport(binding, base, [[0, 2, 1]], 1.0),
        "frozen-topology-drift")
    degenerate = rejects(
        lambda: binding_module.bind_reference(
            reference[:1], [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [2.0, 0.0, 0.0]],
            triangles, query, "degenerate-fixture"),
        "degenerate-source-triangle")
    report = {
        "status": "passed",
        "scope": "small arithmetic fixtures only; not geometry or visual evidence",
        "identity_max_error_m": identity_error,
        "zero_residual_anchor_count": len(anchor_only),
        "rigid_transform_max_error_m": rigid_error,
        "rejections": [invalid_query, topology_drift, degenerate],
    }
    write_json(output / "binding-smoke.json", report)
    return report


def math_distance(left, right):
    return sum((float(a) - float(b)) ** 2 for a, b in zip(left, right)) ** 0.5


def owned_process(command, environment, log_path, timeout_seconds):
    started = time.monotonic()
    with log_path.open("w") as log:
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                                  env=environment, start_new_session=True)
        timed_out = False
        try:
            code = process.wait(timeout=timeout_seconds)
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                pass
            try:
                os.killpg(process.pid, 0)
            except ProcessLookupError:
                pass
            else:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            code = process.wait()
    return code, timed_out, time.monotonic() - started


def artifact_hashes(root):
    records = {}
    if not root.exists():
        return records
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        records[str(path.relative_to(root))] = {
            "sha256": sha256(path), "bytes": path.stat().st_size}
    return records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=("baseline", "forward", "binding-smoke"),
                        required=True)
    parser.add_argument("--control-root", type=Path, required=True,
                        help="frozen experiment root containing README, inputs, scripts")
    parser.add_argument("--inputs-root", type=Path, required=True,
                        help="mechanically frozen ten-file input tree")
    parser.add_argument("--output", type=Path, required=True,
                        help="fresh phase output directory")
    parser.add_argument("--baseline-root", type=Path,
                        help="completed baseline-run-001 directory for forward phase")
    args = parser.parse_args()

    if args.output.exists():
        raise FileExistsError(f"refusing to reuse phase output: {args.output}")
    control_root = args.control_root.resolve()
    inputs_root = args.inputs_root.resolve()
    paths = expected_paths(control_root, inputs_root)
    inputs_before = {name: sha256(path) for name, path in paths.items()}
    definition = json.loads((inputs_root / "control/driver-definition.json").read_text())
    reference_inspection = inputs_root / "reference/inspection.json"
    bundle = inputs_root / "reference/human_base_meshes_bundle.blend"
    if args.phase != "binding-smoke":
        validate_reference_inputs(definition, reference_inspection, bundle)
    if args.phase == "forward":
        if args.baseline_root is None or not args.baseline_root.is_dir():
            raise ValueError("forward phase requires a completed --baseline-root")
        baseline_run_path = args.baseline_root / "run.json"
        baseline_run = json.loads(baseline_run_path.read_text())
        if baseline_run.get("phase") != "baseline" or baseline_run.get("exit_code") != 0:
            raise ValueError("forward phase requires a successful frozen baseline run")
        prior_inputs = baseline_run.get("inputs_sha256_before", {})
        if any(prior_inputs.get(name) != digest for name, digest in inputs_before.items()
               if name.startswith("inputs/")):
            raise ValueError("frozen baseline and forward backend/input hashes differ")
        for name in ("blender-output/baseline-state.json",
                     "blender-output/baseline-binding.json"):
            if name not in baseline_run.get("artifacts", {}):
                raise ValueError(f"baseline is missing frozen binding artifact {name}")

    args.output.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    code, timed_out = 0, False
    duration = 0.0
    if args.phase == "binding-smoke":
        binder = load_module("ck_reference_driver_residual_binding",
                             control_root / "scripts/residual_binding.py")
        report = run_binding_smoke(binder, args.output)
        print(json.dumps(report, sort_keys=True), flush=True)
    else:
        launcher = inputs_root / "renderer/run_blender.sh"
        builder = control_root / "scripts/build_control.py"
        blender_output = args.output / "blender-output"
        command = [str(launcher), str(builder), "--phase", args.phase,
                   "--control-root", str(control_root),
                   "--inputs-root", str(inputs_root),
                   "--output", str(blender_output)]
        if args.phase == "forward":
            command.extend(("--baseline-root", str(args.baseline_root.resolve())))
        environment = os.environ.copy()
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        environment["PATH"] = str(PINNED_BLENDER.parent) + os.pathsep + environment.get("PATH", "")
        if not launcher.is_file() or not builder.is_file() or not PINNED_BLENDER.is_file():
            raise FileNotFoundError("captured runner, builder, or pinned Blender binary is missing")
        code, timed_out, duration = owned_process(
            command, environment, args.output / "launcher.log", TIMEOUT_SECONDS)
    inputs_after = {name: sha256(path) for name, path in paths.items()}
    artifacts = artifact_hashes(args.output)
    run = {
        "phase": args.phase,
        "status": "completed" if code == 0 and not timed_out and inputs_before == inputs_after else "failed",
        "exit_code": code,
        "timed_out": timed_out,
        "timeout_seconds": 1200 if args.phase != "binding-smoke" else None,
        "elapsed_seconds": duration if args.phase != "binding-smoke" else time.monotonic() - start,
        "control_root": str(control_root),
        "inputs_root": str(inputs_root),
        "baseline_root": str(args.baseline_root.resolve()) if args.baseline_root else None,
        "reference_inspection": str(reference_inspection),
        "bundle": str(bundle),
        "inputs_sha256_before": inputs_before,
        "inputs_sha256_after": inputs_after,
        "inputs_unchanged": inputs_before == inputs_after,
        "artifacts": artifacts,
    }
    write_json(args.output / "run.json", run)
    print(json.dumps({"phase": args.phase, "status": run["status"],
                      "exit_code": code, "elapsed_seconds": run["elapsed_seconds"],
                      "inputs_unchanged": run["inputs_unchanged"]}, sort_keys=True),
          flush=True)
    sys.exit(0 if run["status"] == "completed" else (code or 1))


if __name__ == "__main__":
    main()
