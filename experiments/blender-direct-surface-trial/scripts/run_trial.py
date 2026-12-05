"""Run one frozen direct-surface rest candidate through the shared Blender launcher."""
import argparse
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
LAUNCHER = REPO / "experiments/blender-construction-trial/scripts/run_blender.sh"
BUILDER = HERE / "build_trial.py"
AUTHOR_SOURCE = HERE / "author_body.py"
FRAME_SOURCE = REPO / "experiments/blender-authored-body-trial/scripts/integrate_body.py"
RENDER_SOURCE = REPO / "experiments/blender-construction-trial/scripts/render_scene.py"
REFERENCE_RECIPE = REPO / "reference-root/human/compiled/reference-recipe.json"
PINNED_BLENDER = Path("/home/ben/.local/opt/blender-5.2.2-linux-x64/blender")


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True,
                        help="Fresh candidate directory under the direct-surface cache")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError(f"refusing to reuse output: {output}")
    for path in (LAUNCHER, BUILDER, AUTHOR_SOURCE, FRAME_SOURCE, RENDER_SOURCE,
                 REFERENCE_RECIPE, PINNED_BLENDER):
        if not path.is_file():
            raise FileNotFoundError(f"required frozen input is missing: {path}")
    output.mkdir(parents=True, exist_ok=False)
    blender_output = output / "blender-output"
    log_path = output / "launcher.log"
    sources = {
        "run_trial.py": HERE / "run_trial.py",
        "build_trial.py": BUILDER,
        "author_body.py": AUTHOR_SOURCE,
        "integrate_body.py": FRAME_SOURCE,
        "render_scene.py": RENDER_SOURCE,
        "reference_recipe.json": REFERENCE_RECIPE,
        "run_blender.sh": LAUNCHER,
        "blender": PINNED_BLENDER,
    }
    before = {name: sha256(path) for name, path in sources.items()}
    command = [str(LAUNCHER), str(BUILDER), "--output", str(blender_output)]
    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment["PATH"] = str(PINNED_BLENDER.parent) + os.pathsep + environment.get("PATH", "")
    started = time.strftime("%Y-%m-%d %H:%M:%S %z")
    start_clock = time.monotonic()
    timed_out = False
    exit_code = None
    timeout_termination = None
    with log_path.open("wb") as log:
        process = subprocess.Popen(command, cwd=REPO, env=environment,
                                   stdout=log, stderr=subprocess.STDOUT,
                                   start_new_session=True)
        try:
            exit_code = process.wait(timeout=600)
        except subprocess.TimeoutExpired:
            timed_out = True
            exit_code = 124
            try:
                os.killpg(process.pid, signal.SIGTERM)
                timeout_termination = "SIGTERM"
            except ProcessLookupError:
                timeout_termination = "already-exited"
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
            try:
                os.killpg(process.pid, 0)
            except ProcessLookupError:
                pass
            else:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                    timeout_termination = "SIGTERM+SIGKILL"
                except ProcessLookupError:
                    timeout_termination = "SIGTERM+group-exited"
            process.wait()
    elapsed = time.monotonic() - start_clock
    after = {name: sha256(path) for name, path in sources.items()}
    run = {
        "study": "static direct-surface human reference comparison",
        "phase": "rest",
        "status": "completed" if exit_code == 0 else "failed",
        "context": "human",
        "started_local": started,
        "elapsed_seconds": elapsed,
        "python": {"executable": sys.executable, "version": sys.version},
        "command": command,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "timeout_seconds": 600,
        "timeout_termination": timeout_termination,
        "launcher_log": str(log_path),
        "output": str(blender_output),
        "sources_sha256_before": before,
        "sources_sha256_after": after,
        "sources_unchanged": before == after,
        "references_unchanged": before["reference_recipe.json"] == after["reference_recipe.json"],
    }
    write_json(output / "run.json", run)
    print(json.dumps({"status": run["status"], "elapsed_seconds": elapsed,
                      "exit_code": exit_code, "run": str(output / 'run.json')}))
    if exit_code:
        raise SystemExit(exit_code)


if __name__ == "__main__":
    main()
