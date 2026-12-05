"""Run the two serial authored-body rest-form builds with the pinned launcher."""
import argparse
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
LAUNCHER = REPO / "experiments/blender-construction-trial/scripts/run_blender.sh"
BUILD_SCRIPT = HERE / "build_trial.py"
INPUT_CASES = {
    "human": "human-baseline-new",
    "anthro": "anthro-baseline-new",
}


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-root", type=Path, required=True,
                        help="Frozen quality-ceiling refinement directory")
    parser.add_argument("--output", type=Path, required=True,
                        help="Fresh trial output directory")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"refusing to reuse output: {args.output}")
    if not LAUNCHER.is_file() or not BUILD_SCRIPT.is_file():
        raise FileNotFoundError("pinned launcher or build script is missing")

    input_records = {}
    for context, case in INPUT_CASES.items():
        blend = args.input_root / case / "body.blend"
        if not blend.is_file():
            raise FileNotFoundError(blend)
        input_records[context] = {"path": str(blend), "sha256": sha256(blend)}

    args.output.mkdir(parents=True)

    run_record = {
        "status": "running",
        "scope": "two serial rest-form comparisons; no movement or skin-binding test",
        "input_root": str(args.input_root),
        "inputs": input_records,
        "launcher": str(LAUNCHER),
        "jobs": [],
    }
    run_path = args.output / "run.json"
    run_path.write_text(json.dumps(run_record, indent=2, sort_keys=True) + "\n")
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    for context, case in INPUT_CASES.items():
        output_dir = args.output / context
        output_dir.mkdir()
        command = [
            str(LAUNCHER), str(BUILD_SCRIPT),
            "--context", context,
            "--reference", str(args.input_root / case / "body.blend"),
            "--output", str(output_dir),
        ]
        log_path = output_dir / "launcher.log"
        started = time.monotonic()
        with log_path.open("w") as log:
            completed = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT,
                                       text=True, env=env, check=False)
        job = {
            "context": context,
            "command": command,
            "exit_code": completed.returncode,
            "elapsed_seconds": time.monotonic() - started,
            "log": str(log_path),
        }
        run_record["jobs"].append(job)
        run_record["status"] = "running" if completed.returncode == 0 else "failed"
        run_path.write_text(json.dumps(run_record, indent=2, sort_keys=True) + "\n")
        print(json.dumps(job, sort_keys=True), flush=True)
        if completed.returncode != 0:
            raise SystemExit(completed.returncode)

    unchanged = True
    for context, record in input_records.items():
        after = sha256(Path(record["path"]))
        record["post_sha256"] = after
        record["unchanged"] = after == record["sha256"]
        unchanged = unchanged and record["unchanged"]
    run_record["input_files_unchanged"] = unchanged
    run_record["status"] = "completed" if unchanged else "failed"
    run_path.write_text(json.dumps(run_record, indent=2, sort_keys=True) + "\n")
    if not unchanged:
        raise SystemExit("a frozen reference input changed during execution")


if __name__ == "__main__":
    main()
