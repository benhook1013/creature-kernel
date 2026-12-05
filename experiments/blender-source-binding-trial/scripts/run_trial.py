#!/usr/bin/env python3
"""Run the frozen-geometry source-binding comparison serially."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
REPO = HERE.parents[2]
CASES = (
    "human-baseline",
    "anthro-baseline",
    "human-combined",
    "anthro-combined",
)
INPUT_CASES = {case: case + "-new" for case in CASES}
INPUT_NAMES = ("recipe.json", "tissues.json", "replay.json", "body.blend")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    input_root = args.input_root.resolve()
    if output.exists():
        parser.error(f"output path already exists: {output}")
    for case in CASES:
        case_dir = input_root / INPUT_CASES[case]
        missing = [name for name in INPUT_NAMES
                   if not (case_dir / name).is_file()]
        if missing:
            parser.error(f"{case}: missing frozen inputs: {', '.join(missing)}")

    output.mkdir(parents=True, exist_ok=False)
    input_manifest = {
        "input_root": str(input_root),
        "cases": {case: {name: {"path": str(input_root / INPUT_CASES[case] / name),
                                "sha256": sha256(input_root / INPUT_CASES[case] / name)}
                         for name in INPUT_NAMES}
                  for case in CASES},
        "capture_point": "hashed before the first Blender process starts",
    }
    (output / "input-manifest.json").write_text(json.dumps(input_manifest, indent=2) + "\n")
    launcher = REPO / "experiments/blender-construction-trial/scripts/run_blender.sh"
    build_script = HERE / "build_trial.py"
    receipt_path = output / "run-receipt.json"
    receipt = {
        "input_root": str(input_root),
        "input_manifest": "input-manifest.json",
        "launcher": str(launcher),
        "jobs": [],
        "execution": "serial; one headless Blender process at a time; two CPU threads",
    }
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    started = time.monotonic()

    for case in CASES:
        case_output = output / case
        stdout_path = output / f"{case}.stdout.log"
        stderr_path = output / f"{case}.stderr.log"
        command = [
            "bash", str(launcher), str(build_script),
            "--input-dir", str(input_root / INPUT_CASES[case]),
            "--output", str(case_output),
            "--case", case,
        ]
        job = {
            "case": case,
            "input_case_directory": str(input_root / INPUT_CASES[case]),
            "command": command,
            "stdout_log": stdout_path.name,
            "stderr_log": stderr_path.name,
        }
        job_started = time.monotonic()
        try:
            result = subprocess.run(
                command, capture_output=True, text=True, env=env, timeout=900,
                check=False,
            )
            stdout_path.write_text(result.stdout)
            stderr_path.write_text(result.stderr)
            job["exit_code"] = result.returncode
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout or ""
            stderr = exc.stderr or ""
            stdout_path.write_text(stdout.decode(errors="replace")
                                   if isinstance(stdout, bytes) else stdout)
            stderr_path.write_text(stderr.decode(errors="replace")
                                   if isinstance(stderr, bytes) else stderr)
            job["exit_code"] = None
            job["failure"] = "single-job timeout after 900 seconds; no retry"
        except OSError as exc:
            job["exit_code"] = None
            job["failure"] = f"launcher could not start: {exc}"
        job["elapsed_seconds"] = time.monotonic() - job_started
        receipt["jobs"].append(job)
        receipt["elapsed_seconds"] = time.monotonic() - started
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
        print(json.dumps({"case": case, "exit_code": job["exit_code"],
                          "elapsed_seconds": job["elapsed_seconds"],
                          "output": str(case_output)}), flush=True)
        if job["exit_code"] != 0:
            return job["exit_code"] or 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
