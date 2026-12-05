"""Run the frozen revision-03 recipe-generation matrix serially."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
LAUNCHER = REPO / "experiments/blender-construction-trial/scripts/run_blender.sh"
BUILD_SCRIPT = HERE / "build_integration.py"
CONTEXTS = ("human", "anthro")
CASES = (
    "baseline", "shoulder_spread", "hip_spread", "fullness",
    "combined_pose", "midpoint_pose", "heldout_rest", "heldout_pose",
)
VIEWS = {
    "baseline": ["front", "side", "rear", "threequarter"],
    "shoulder_spread": ["front", "side"],
    "hip_spread": ["front", "side"],
    "fullness": ["front", "side"],
    "combined_pose": ["front", "side", "rear", "threequarter"],
    "midpoint_pose": ["front", "side"],
    "heldout_rest": ["front", "side"],
    "heldout_pose": ["front", "side", "rear", "threequarter"],
}


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference-root", type=Path, required=True,
                        help="Frozen revision-03 authored-body run")
    parser.add_argument("--output", type=Path, required=True,
                        help="Fresh causal-generation output directory")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"refusing to reuse output: {args.output}")
    if not LAUNCHER.is_file() or not BUILD_SCRIPT.is_file():
        raise FileNotFoundError("pinned Blender launcher or integration builder is missing")

    reference_records = {}
    for context in CONTEXTS:
        folder = args.reference_root / context
        for name in ("authored.blend", "metrics.json"):
            path = folder / name
            if not path.is_file():
                raise FileNotFoundError(path)
            reference_records[f"{context}/{name}"] = {
                "path": str(path), "sha256": sha256(path),
            }

    args.output.mkdir(parents=True)
    run = {
        "status": "running",
        "scope": "compile each frozen reference once; subsequent cases receive only its immutable recipe and inputs",
        "reference_root": str(args.reference_root),
        "references": reference_records,
        "launcher": str(LAUNCHER),
        "contexts": list(CONTEXTS),
        "cases_per_context": list(CASES),
        "render_views": VIEWS,
        "baseline_repeat": "fresh standard-library generation process; numeric result only, no render",
        "jobs": [],
    }
    run_path = args.output / "run.json"
    run_path.write_text(json.dumps(run, indent=2, sort_keys=True) + "\n")
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    def execute(context, stage, command, log_path):
        started = time.monotonic()
        with log_path.open("w") as log:
            completed = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT,
                                       text=True, env=env, check=False)
        job = {"context": context, "stage": stage, "command": command,
               "exit_code": completed.returncode,
               "elapsed_seconds": time.monotonic() - started,
               "log": str(log_path)}
        run["jobs"].append(job)
        run_path.write_text(json.dumps(run, indent=2, sort_keys=True) + "\n")
        print(json.dumps(job, sort_keys=True), flush=True)
        if completed.returncode != 0:
            run["status"] = "failed"
            run_path.write_text(json.dumps(run, indent=2, sort_keys=True) + "\n")
            raise SystemExit(completed.returncode)

    for context in CONTEXTS:
        reference = args.reference_root / context
        context_dir = args.output / context
        context_dir.mkdir()
        compile_dir = context_dir / "compiled"
        compile_dir.mkdir()
        execute(context, "compile-reference", [
            str(LAUNCHER), str(BUILD_SCRIPT), "--mode", "compile",
            "--context", context,
            "--reference-blend", str(reference / "authored.blend"),
            "--reference-metrics", str(reference / "metrics.json"),
            "--output", str(compile_dir),
        ], compile_dir / "launcher.log")
        recipe = compile_dir / "reference-recipe.json"
        if not recipe.is_file():
            raise FileNotFoundError(recipe)

        for case in CASES:
            case_dir = context_dir / case
            case_dir.mkdir()
            execute(context, case, [
                str(LAUNCHER), str(BUILD_SCRIPT), "--mode", "generate",
                "--context", context, "--case", case,
                "--recipe", str(recipe), "--output", str(case_dir),
            ], case_dir / "launcher.log")
            if case == "baseline":
                repeat_dir = context_dir / "baseline-repeat"
                repeat_dir.mkdir()
                execute(context, "baseline-repeat", [
                    sys.executable, str(BUILD_SCRIPT), "--mode", "repeat",
                    "--context", context, "--recipe", str(recipe),
                    "--output", str(repeat_dir),
                ], repeat_dir / "repeat.log")

    unchanged = True
    for record in reference_records.values():
        after = sha256(record["path"])
        record["post_sha256"] = after
        record["unchanged"] = after == record["sha256"]
        unchanged = unchanged and record["unchanged"]
    run["reference_inputs_unchanged"] = unchanged
    run["status"] = "completed" if unchanged else "failed"
    run_path.write_text(json.dumps(run, indent=2, sort_keys=True) + "\n")
    if not unchanged:
        raise SystemExit("a frozen revision-03 reference input changed during execution")


if __name__ == "__main__":
    main()
