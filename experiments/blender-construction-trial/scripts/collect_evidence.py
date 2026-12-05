#!/usr/bin/env python3
"""Validate the finished Blender trial suite and compose labeled contact sheets."""

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = Path("/home/ben/.cache/creature-kernel/blender-trial-20261004/final")
SCRIPTS = (
    "build.py",
    "run_suite.py",
    "run_blender.sh",
    "check_dependencies.py",
    "recipe.py",
    "limbs.py",
    "render_scene.py",
    "check_export.py",
    "collect_evidence.py",
)
REQUIRED_RUNS = {
    "baseline-human": "baseline-human",
    "baseline-anthro": "baseline-anthro",
    "repeat-human": "baseline-human",
    "repeat-anthro": "baseline-anthro",
    "human-width": "width-high-human",
    "human-length": "length-high-human",
    "human-fullness": "fullness-high-human",
    "human-combined": "combined-human",
    "anthro-width": "width-high-anthro",
    "anthro-length": "length-high-anthro",
    "anthro-fullness": "fullness-high-anthro",
    "anthro-combined": "combined-anthro",
}
PROBE_RUNS = {
    "human-probe-shoulder.L": ("human", "shoulder.L"),
    "human-probe-pelvic_rim.L": ("human", "pelvic_rim.L"),
    "anthro-probe-shoulder.L": ("anthro", "shoulder.L"),
    "anthro-probe-pelvic_rim.L": ("anthro", "pelvic_rim.L"),
}
BASELINE_RUN = {"human": "baseline-human", "anthro": "baseline-anthro"}
VARIATION_RUNS = {
    "human": {
        "baseline": "baseline-human",
        "width": "human-width",
        "length": "human-length",
        "fullness": "human-fullness",
        "combined": "human-combined",
    },
    "anthro": {
        "baseline": "baseline-anthro",
        "width": "anthro-width",
        "length": "anthro-length",
        "fullness": "anthro-fullness",
        "combined": "anthro-combined",
    },
}


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path):
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def _same_controls(actual, expected):
    if not isinstance(actual, dict) or set(actual) != set(expected):
        return False
    return all(
        isinstance(actual[key], (int, float))
        and not isinstance(actual[key], bool)
        and math.isfinite(actual[key])
        and math.isclose(float(actual[key]), float(value), rel_tol=0.0, abs_tol=1e-12)
        for key, value in expected.items()
    )


def _validate_metrics(metrics, run_name):
    if not isinstance(metrics, dict):
        raise ValueError(f"{run_name}: metrics root is not an object")
    if metrics.get("finite") is not True:
        raise ValueError(f"{run_name}: rest-mesh finite flag is not true")
    components = metrics.get("components")
    if not isinstance(components, list) or len(components) != 1:
        raise ValueError(f"{run_name}: expected exactly one rest-mesh component, got {components!r}")
    if isinstance(components[0], bool) or not isinstance(components[0], int) or components[0] <= 0:
        raise ValueError(f"{run_name}: component size is invalid")
    if components[0] != metrics.get("vertices"):
        raise ValueError(f"{run_name}: sole component does not cover all vertices")
    if metrics.get("nonmanifold_edges") != 0:
        raise ValueError(f"{run_name}: nonmanifold_edges is not zero")
    if not isinstance(metrics.get("mesh_sha256"), str) or len(metrics["mesh_sha256"]) != 64:
        raise ValueError(f"{run_name}: mesh_sha256 is missing or malformed")
    weights_error = metrics.get("weight_sum_max_error")
    if (
        isinstance(weights_error, bool)
        or not isinstance(weights_error, (int, float))
        or not math.isfinite(weights_error)
        or weights_error > 1e-6
    ):
        raise ValueError(f"{run_name}: normalized weight sum error exceeds 1e-6")
    for pose_name in ("rest", "pose"):
        pose = metrics.get(pose_name)
        if not isinstance(pose, dict) or pose.get("finite") is not True:
            raise ValueError(f"{run_name}: {pose_name} finite flag is not true")
        bounds = pose.get("bounds")
        if not isinstance(bounds, list) or len(bounds) != 3:
            raise ValueError(f"{run_name}: {pose_name} bounds are malformed")
        for axis, pair in enumerate(bounds):
            if not isinstance(pair, list) or len(pair) != 2:
                raise ValueError(f"{run_name}: {pose_name} bounds[{axis}] are malformed")
            if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in pair):
                raise ValueError(f"{run_name}: {pose_name} bounds[{axis}] are non-finite")


def _needed_files(root):
    paths = []
    for run_name in REQUIRED_RUNS:
        folder = root / run_name
        paths.extend(folder / name for name in ("metrics.json", "recipe.json", "tissues.json", "body.blend"))
    for run_name in PROBE_RUNS:
        folder = root / run_name
        paths.extend(folder / name for name in ("metrics.json", "recipe.json", "tissues.json", "body.blend"))
    paths.extend(
        root / run_name / "thin-export.json"
        for run_name in ("baseline-human", "baseline-anthro")
    )
    for run_name in ("baseline-human", "baseline-anthro"):
        folder = root / run_name
        paths.extend(
            folder / f"{pose}-{view}.png"
            for pose, view in (
                ("rest", "front"),
                ("rest", "threequarter"),
                ("pose", "front"),
                ("pose", "threequarter"),
                ("rest", "overlay"),
                ("pose", "overlay"),
            )
        )
    for context in ("human", "anthro"):
        paths.extend(
            root / run_name / "rest-front.png"
            for run_name in VARIATION_RUNS[context].values()
        )
    if not list(root.rglob("tissue-layer.png")):
        paths.append(root / "tissue-layer.png")
    return paths


def _load_variants():
    data = read_json(REPO_ROOT / "experiments/blender-construction-trial/inputs/variants.json")
    variants = data.get("variants") if isinstance(data, dict) else None
    if not isinstance(variants, list):
        raise ValueError("variants.json does not contain a variants array")
    result = {}
    for variant in variants:
        if not isinstance(variant, dict) or not isinstance(variant.get("id"), str):
            raise ValueError("variants.json contains an invalid variant entry")
        if variant["id"] in result:
            raise ValueError(f"variants.json repeats {variant['id']}")
        result[variant["id"]] = variant
    return result


def _collect_run(root, run_name, variant_id, variants):
    folder = root / run_name
    metrics_path = folder / "metrics.json"
    recipe_path = folder / "recipe.json"
    metrics = read_json(metrics_path)
    recipe = read_json(recipe_path)
    variant = variants.get(variant_id)
    if variant is None:
        raise ValueError(f"variants.json has no {variant_id!r} entry")
    if recipe.get("context") != variant.get("context"):
        raise ValueError(f"{run_name}: recipe context differs from pinned variant {variant_id}")
    if metrics.get("context") != variant.get("context"):
        raise ValueError(f"{run_name}: metrics context differs from pinned variant {variant_id}")
    if not _same_controls(recipe.get("controls"), variant.get("controls", {})):
        raise ValueError(f"{run_name}: recipe controls differ from pinned variant {variant_id}")
    if not _same_controls(metrics.get("controls"), variant.get("controls", {})):
        raise ValueError(f"{run_name}: metrics controls differ from pinned variant {variant_id}")
    _validate_metrics(metrics, run_name)

    artifacts = {}
    for name in ("metrics.json", "recipe.json", "tissues.json", "body.blend", "thin-export.json"):
        path = folder / name
        if path.is_file():
            artifacts[name] = {"sha256": sha256_file(path), "bytes": path.stat().st_size}
    images = {}
    for path in sorted(folder.glob("*.png")):
        images[path.name] = {"sha256": sha256_file(path), "bytes": path.stat().st_size}
    return {
        "variant_id": variant_id,
        "context": variant["context"],
        "controls": variant["controls"],
        "vertices": metrics["vertices"],
        "faces": metrics["faces"],
        "components": metrics["components"],
        "nonmanifold_edges": metrics["nonmanifold_edges"],
        "mesh_sha256": metrics["mesh_sha256"],
        "weight_sum_max_error": metrics["weight_sum_max_error"],
        "pose_bounds_finite": True,
        "bundle_sha256": artifacts,
        "image_sha256": images,
    }


def _collect_probe(root, run_name, context, landmark_name, baseline):
    folder = root / run_name
    metrics = read_json(folder / "metrics.json")
    recipe = read_json(folder / "recipe.json")
    _validate_metrics(metrics, run_name)
    if recipe.get("context") != context or metrics.get("context") != context:
        raise ValueError(f"{run_name}: context differs from its paired baseline")
    if not _same_controls(recipe.get("controls"), baseline["recipe"].get("controls", {})):
        raise ValueError(f"{run_name}: controls differ from its paired baseline")
    if metrics.get("controls") != baseline["metrics"].get("controls"):
        raise ValueError(f"{run_name}: reported controls differ from its paired baseline")
    if recipe.get("bones") != baseline["recipe"].get("bones"):
        raise ValueError(f"{run_name}: source bones changed in a landmark-only probe")

    baseline_landmarks = baseline["recipe"].get("landmarks")
    probe_landmarks = recipe.get("landmarks")
    if not isinstance(baseline_landmarks, dict) or not isinstance(probe_landmarks, dict):
        raise ValueError(f"{run_name}: landmarks are missing")
    if set(probe_landmarks) != set(baseline_landmarks) or landmark_name not in baseline_landmarks:
        raise ValueError(f"{run_name}: landmark names differ from baseline")
    changed = []
    for name, baseline_point in baseline_landmarks.items():
        probe_point = probe_landmarks[name]
        if not isinstance(baseline_point, (list, tuple)) or len(baseline_point) != 3:
            raise ValueError(f"{run_name}: baseline landmark {name!r} is malformed")
        if not isinstance(probe_point, (list, tuple)) or len(probe_point) != 3:
            raise ValueError(f"{run_name}: probe landmark {name!r} is malformed")
        delta = [float(probe_point[axis]) - float(baseline_point[axis]) for axis in range(3)]
        if any(abs(value) > 1e-12 for value in delta):
            changed.append(name)
            if name != landmark_name or not math.isclose(delta[0], 0.02, rel_tol=0.0, abs_tol=1e-9) or not math.isclose(delta[1], 0.0, abs_tol=1e-12) or not math.isclose(delta[2], 0.0, abs_tol=1e-12):
                raise ValueError(f"{run_name}: unexpected landmark displacement at {name!r}: {delta}")
    if changed != [landmark_name]:
        raise ValueError(f"{run_name}: expected only {landmark_name!r} to move +0.02 m on X, got {changed}")
    if metrics["mesh_sha256"] == baseline["metrics"]["mesh_sha256"]:
        raise ValueError(f"{run_name}: skin mesh hash did not change from baseline")

    artifacts = {}
    for name in ("metrics.json", "recipe.json", "tissues.json", "body.blend"):
        path = folder / name
        artifacts[name] = {"sha256": sha256_file(path), "bytes": path.stat().st_size}
    return {
        "context": context,
        "landmark": landmark_name,
        "displacement_m": [0.02, 0.0, 0.0],
        "controls_match_baseline": True,
        "source_bones_unchanged": True,
        "skin_mesh_sha256": metrics["mesh_sha256"],
        "baseline_skin_mesh_sha256": baseline["metrics"]["mesh_sha256"],
        "skin_mesh_changed": True,
        "bundle_sha256": artifacts,
    }


def _check_exports(root):
    sys.path.insert(0, str(SCRIPT_DIR))
    import check_export

    checks = {}
    for run_name in ("baseline-human", "baseline-anthro"):
        payload = read_json(root / run_name / "thin-export.json")
        checks[run_name] = check_export.check_export(payload)
    return checks


def _compose_sheet(root, name, rows, output_name):
    from PIL import Image, ImageDraw, ImageFont

    images = []
    for row in rows:
        row_images = []
        for caption, relative_path in row:
            path = root / relative_path
            image = Image.open(path)
            image.load()
            if image.mode not in ("RGB", "RGBA"):
                raise ValueError(f"{relative_path}: unsupported PNG mode {image.mode}")
            row_images.append((caption, relative_path, image.copy()))
        images.append(row_images)

    width, height = images[0][0][2].size
    mode = images[0][0][2].mode
    if any(
        image.size != (width, height) or image.mode != mode
        for row in images
        for _, _, image in row
    ):
        raise ValueError(f"{name}: source PNG dimensions or modes differ; no resampling applied")

    label_height = 28
    sheet = Image.new(mode, (width * len(images[0]), (height + label_height) * len(images)),
                      (235, 235, 235, 255) if mode == "RGBA" else (235, 235, 235))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    text_color = (25, 25, 25, 255) if mode == "RGBA" else (25, 25, 25)
    for row_index, row in enumerate(images):
        for column_index, (caption, _, image) in enumerate(row):
            x = column_index * width
            y = row_index * (height + label_height)
            draw.rectangle((x, y, x + width - 1, y + label_height - 1),
                           fill=(235, 235, 235, 255) if mode == "RGBA" else (235, 235, 235))
            draw.text((x + 6, y + 6), caption, fill=text_color, font=font)
            sheet.paste(image, (x, y + label_height))
    output = root / output_name
    sheet.save(output, format="PNG")
    return {
        "file": output_name,
        "sha256": sha256_file(output),
        "bytes": output.stat().st_size,
        "size": list(sheet.size),
        "pixel_content": "each source PNG is pasted unchanged without scaling or retouching",
        "panels": [
            {"caption": caption, "source": str(relative_path)}
            for row in rows
            for caption, relative_path in row
        ],
    }


def _sheet_rows():
    paired = []
    for context, baseline in (("human", "baseline-human"), ("anthro", "baseline-anthro")):
        paired.append(
            [
                (f"{context} {pose}-{view}", f"{baseline}/{pose}-{view}.png")
                for pose, view in (
                    ("rest", "front"),
                    ("rest", "threequarter"),
                    ("pose", "front"),
                    ("pose", "threequarter"),
                )
            ]
        )

    overlays = []
    for context, baseline in (("human", "baseline-human"), ("anthro", "baseline-anthro")):
        overlays.append(
            [(f"{context} {pose}-overlay", f"{baseline}/{pose}-overlay.png") for pose in ("rest", "pose")]
        )

    variations = []
    for context in ("human", "anthro"):
        variations.append(
            [
                (f"{context} {label}", f"{run_name}/rest-front.png")
                for label, run_name in VARIATION_RUNS[context].items()
            ]
        )
    return paired, overlays, variations


def collect(root):
    root = root.resolve()
    missing = [str(path) for path in _needed_files(root) if not path.is_file()]
    if missing:
        return {"status": "deferred", "root": str(root), "missing": missing}

    result = {
        "status": "passed",
        "root": str(root),
        "scope": "reproducibility, rest-mesh integrity, pinned control coverage, and thin LBS replay",
        "limitations": [
            "Pose finiteness and bounds are recorded; posed collision, connectivity, and topology are not checked.",
            "This evidence does not establish runtime, physics, portability, product support, or direction acceptance.",
            "Contact sheets preserve source image pixels and add labels only outside each source panel.",
        ],
        "checks": {},
        "runs": {},
        "probes": {},
        "thin_export_checks": {},
        "source_sha256": {},
        "sheets": {},
        "errors": [],
    }
    try:
        variants = _load_variants()
        for run_name, variant_id in REQUIRED_RUNS.items():
            result["runs"][run_name] = _collect_run(root, run_name, variant_id, variants)

        baseline_data = {
            context: {
                "metrics": read_json(root / run_name / "metrics.json"),
                "recipe": read_json(root / run_name / "recipe.json"),
            }
            for context, run_name in BASELINE_RUN.items()
        }
        for run_name, (context, landmark_name) in PROBE_RUNS.items():
            result["probes"][run_name] = _collect_probe(
                root, run_name, context, landmark_name, baseline_data[context]
            )

        human_base = result["runs"]["baseline-human"]["mesh_sha256"]
        human_repeat = result["runs"]["repeat-human"]["mesh_sha256"]
        result["checks"]["repeat_human_mesh_sha256_matches"] = human_base == human_repeat
        if human_base != human_repeat:
            result["errors"].append("repeat-human mesh hash differs from baseline-human")
        anthro_base = result["runs"]["baseline-anthro"]["mesh_sha256"]
        anthro_repeat = result["runs"]["repeat-anthro"]["mesh_sha256"]
        result["checks"]["repeat_anthro_mesh_sha256_matches"] = anthro_base == anthro_repeat
        if anthro_base != anthro_repeat:
            result["errors"].append("repeat-anthro mesh hash differs from baseline-anthro")

        change_checks = {}
        for context, run_map in VARIATION_RUNS.items():
            base_hash = result["runs"][run_map["baseline"]]["mesh_sha256"]
            for label in ("width", "length", "fullness", "combined"):
                changed = result["runs"][run_map[label]]["mesh_sha256"] != base_hash
                change_checks[f"{context}_{label}_mesh_hash_changed"] = changed
                if not changed:
                    result["errors"].append(f"{context} {label} mesh hash did not change from baseline")
        result["checks"].update(change_checks)

        for run_name, run in result["runs"].items():
            result["checks"][f"{run_name}_metrics_valid"] = True
            result["checks"][f"{run_name}_controls_match"] = True

        result["thin_export_checks"] = _check_exports(root)
        for run_name, check in result["thin_export_checks"].items():
            if check.get("status") != "passed":
                result["errors"].append(f"{run_name} thin-export check failed")

        for path in (
            REPO_ROOT / "experiments/blender-construction-trial/inputs/variants.json",
            REPO_ROOT / "experiments/blender-construction-trial/README.md",
            *(SCRIPT_DIR / name for name in SCRIPTS),
        ):
            result["source_sha256"][str(path.relative_to(REPO_ROOT))] = sha256_file(path)

        result["intermediate_image_sha256"] = {
            str(path.relative_to(root)): {"sha256": sha256_file(path), "bytes": path.stat().st_size}
            for path in sorted(root.rglob("*.png"))
        }

        paired_rows, overlay_rows, variation_rows = _sheet_rows()
        try:
            result["sheets"]["paired"] = _compose_sheet(root, "paired", paired_rows, "paired.png")
            result["sheets"]["overlays"] = _compose_sheet(root, "overlays", overlay_rows, "overlays.png")
            result["sheets"]["variations"] = _compose_sheet(root, "variations", variation_rows, "variations.png")
            result["checks"]["contact_sheets_created"] = True
        except ImportError as error:
            result["checks"]["contact_sheets_created"] = False
            result["errors"].append(f"Pillow unavailable: {error}")
        except (OSError, ValueError) as error:
            result["checks"]["contact_sheets_created"] = False
            result["errors"].append(f"contact sheet creation failed: {error}")
    except Exception as error:
        result["errors"].append(f"evidence collection failed: {type(error).__name__}: {error}")

    result["status"] = "passed" if not result["errors"] else "failed"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT,
                        help="finished suite root (default: cache/final)")
    args = parser.parse_args()
    result = collect(args.root)
    rendered = json.dumps(result, indent=2, sort_keys=True)
    if result["status"] != "deferred":
        output = args.root / "evidence.json"
        output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if result["status"] == "passed" else 2 if result["status"] == "deferred" else 1


if __name__ == "__main__":
    sys.exit(main())
