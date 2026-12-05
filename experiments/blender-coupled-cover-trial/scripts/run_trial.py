"""Run one frozen coupled-cover phase serially through the Blender launcher."""
import argparse
import copy
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
LAUNCHER = REPO / "experiments/blender-construction-trial/scripts/run_blender.sh"
PINNED_BLENDER = Path("/home/ben/.local/opt/blender-5.2.2-linux-x64/blender")
DEFAULT_REFERENCE_ROOT = Path(
    "/home/ben/.cache/creature-kernel/blender-authored-body-20261005/"
    "integration-corrected"
)
FRAME_BACKEND = REPO / "experiments/blender-authored-body-trial/scripts/integrate_body.py"
ANATOMY_BACKEND = REPO / "experiments/blender-anatomical-mass-trial/scripts/anatomical_body.py"
PHASE_CASES = {"rest": ("baseline",), "forward": (
    "baseline", "support_iliac", "glute_fullness", "midpoint_pose",
    "hip35_pose", "heldout_pose")}
CONTEXTS = ("human", "anthro")
CASES = (
    "baseline", "support_iliac", "glute_fullness", "midpoint_pose",
    "hip35_pose", "heldout_pose",
)
MATCHED_CASES = ("baseline", "hip35_pose", "heldout_pose")


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_hash(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"),
                         allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True,
                                    allow_nan=False) + "\n")


def load_module(name, path):
    if not path.is_file():
        raise FileNotFoundError(f"captured dependency is missing: {path}")
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load captured dependency from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def case_inputs(anatomy, case):
    if case not in CASES:
        raise ValueError(f"unknown case {case!r}")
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=tuple(PHASE_CASES), required=True,
                        help="Rest gate or the six-case forward matrix")
    parser.add_argument("--reference-root", type=Path, default=DEFAULT_REFERENCE_ROOT,
                        help="Frozen corrected frame-envelope02 outputs")
    parser.add_argument("--output", type=Path, required=True,
                        help="Fresh candidate output directory")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"refusing to reuse output: {args.output}")
    if not LAUNCHER.is_file():
        raise FileNotFoundError(f"pinned Blender launcher is missing: {LAUNCHER}")
    if not PINNED_BLENDER.is_file():
        raise FileNotFoundError(f"pinned Blender binary is missing: {PINNED_BLENDER}")
    if not args.reference_root.is_dir():
        raise FileNotFoundError(f"reference output directory is missing: {args.reference_root}")

    sys.path.insert(0, str(HERE))
    import coupled_body
    anatomy_backend = load_module("ck_captured_anatomy_backend", ANATOMY_BACKEND)
    integrate_body = load_module("ck_frozen_frame_backend", FRAME_BACKEND)
    cases = PHASE_CASES[args.phase]

    references = {}
    cover_recipes = {}
    all_inputs = {}
    for context in CONTEXTS:
        recipe_path = args.reference_root / context / "compiled" / "reference-recipe.json"
        if not recipe_path.is_file():
            raise FileNotFoundError(recipe_path)
        recipe = json.loads(recipe_path.read_text())
        cover_recipe = coupled_body.compile_cover(copy.deepcopy(recipe), anatomy_backend)
        references[context] = {"path": str(recipe_path),
                               "sha256": sha256(recipe_path), "recipe": recipe}
        cover_recipes[context] = cover_recipe
        all_inputs[context] = {case: case_inputs(coupled_body, case) for case in cases}

    args.output.mkdir(parents=True)
    for context in CONTEXTS:
        context_dir = args.output / context
        context_dir.mkdir()
        write_json(context_dir / "frame-recipe.json", references[context]["recipe"])
        write_json(context_dir / "cover-recipe.json", cover_recipes[context])
        for case in cases:
            case_dir = context_dir / case
            case_dir.mkdir()
            write_json(case_dir / "inputs.json", all_inputs[context][case])

    repeat_records = {}
    for context in CONTEXTS:
        reference = references[context]["recipe"]
        cover_recipe = cover_recipes[context]
        inputs = all_inputs[context]["baseline"]
        first = coupled_body.generate_cover(
            copy.deepcopy(reference), copy.deepcopy(cover_recipe),
            copy.deepcopy(inputs), integrate_body, anatomy_backend,
        )
        second = coupled_body.generate_cover(
            copy.deepcopy(reference), copy.deepcopy(cover_recipe),
            copy.deepcopy(inputs), integrate_body, anatomy_backend,
        )
        repeat_records[context] = {
            "same_process": True,
            "first_result_sha256": canonical_hash(first),
            "repeat_result_sha256": canonical_hash(second),
            "exact_match": first == second,
            "render_repeat_claim": False,
        }
        write_json(args.output / context / "repeat.json", repeat_records[context])

    reference_hashes = {context: sha256(Path(record["path"]))
                        for context, record in references.items()}
    manifest = {
        "status": "running",
        "study": "exploratory jointly authored pelvic masses and covering skin",
        "phase": args.phase,
        "cover_backend": str(HERE / "coupled_body.py"),
        "cover_backend_sha256": sha256(HERE / "coupled_body.py"),
        "started_local": time.strftime("%Y-%m-%d %H:%M:%S %z"),
        "python": {"executable": sys.executable, "version": sys.version},
        "reference_root": str(args.reference_root),
        "references": {context: {"path": record["path"],
                                  "sha256": record["sha256"]}
                       for context, record in references.items()},
        "reference_sha256_before": reference_hashes,
        "launcher": str(LAUNCHER),
        "blender_binary": str(PINNED_BLENDER),
        "frame_backend": str(FRAME_BACKEND),
        "frame_backend_sha256": sha256(FRAME_BACKEND),
        "anatomy_backend": str(ANATOMY_BACKEND),
        "anatomy_backend_sha256": sha256(ANATOMY_BACKEND),
        "contexts": list(CONTEXTS),
        "cases": list(cases),
        "matched_old_new_cases": list(MATCHED_CASES),
        "case_inputs_sha256": {
            context: {case: sha256(args.output / context / case / "inputs.json")
                      for case in cases} for context in CONTEXTS},
        "same_process_generation_repeat": repeat_records,
        "jobs": [],
    }
    run_path = args.output / "run.json"
    write_json(run_path, manifest)
    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment["PATH"] = str(PINNED_BLENDER.parent) + os.pathsep + environment.get("PATH", "")

    for context in CONTEXTS:
        context_dir = args.output / context
        for case in cases:
            case_dir = context_dir / case
            command = [
                str(LAUNCHER), str(HERE / "build_trial.py"),
                "--context", context, "--case", case,
                "--frame-recipe", str(context_dir / "frame-recipe.json"),
                "--cover-recipe", str(context_dir / "cover-recipe.json"),
                "--inputs", str(case_dir / "inputs.json"),
                "--output", str(case_dir / "blender-output"),
            ]
            started = time.monotonic()
            log_path = case_dir / "launcher.log"
            with log_path.open("w") as log:
                completed = subprocess.run(command, stdout=log,
                                           stderr=subprocess.STDOUT,
                                           text=True, env=environment, check=False)
            job = {"context": context, "case": case,
                   "command": command, "exit_code": completed.returncode,
                   "elapsed_seconds": time.monotonic() - started,
                   "log": str(log_path)}
            manifest["jobs"].append(job)
            write_json(run_path, manifest)
            print(json.dumps(job, sort_keys=True), flush=True)
            if completed.returncode != 0:
                manifest["status"] = "failed"
                manifest["ended_local"] = time.strftime("%Y-%m-%d %H:%M:%S %z")
                write_json(run_path, manifest)
                raise SystemExit(completed.returncode)

    reference_hashes_after = {context: sha256(Path(record["path"]))
                              for context, record in references.items()}
    manifest["reference_sha256_after"] = reference_hashes_after
    manifest["references_unchanged"] = reference_hashes_after == reference_hashes
    manifest["status"] = "completed"
    manifest["ended_local"] = time.strftime("%Y-%m-%d %H:%M:%S %z")
    write_json(run_path, manifest)


if __name__ == "__main__":
    main()
