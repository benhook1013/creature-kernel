#!/usr/bin/env python3
"""Pure-Python checks for the Blender trial's authored dependency recipe.

These checks inspect recipe landmarks and tissue primitives. They do not
invoke Blender or claim anything about voxel union, final skin, rigging, or
visual quality.
"""

from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import math
import sys
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
INPUTS = HERE.parent / "inputs" / "variants.json"
TOLERANCE = 1e-10


class CheckFailure(Exception):
    """A recipe dependency check did not meet its expected behavior."""


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise CheckFailure(f"Cannot load module at {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _vector(value: Any, label: str) -> tuple[float, ...]:
    if not isinstance(value, (list, tuple)) or not value:
        raise CheckFailure(f"{label} must be a non-empty coordinate/radius list")
    try:
        result = tuple(float(component) for component in value)
    except (TypeError, ValueError) as exc:
        raise CheckFailure(f"{label} contains a non-numeric value") from exc
    if not all(math.isfinite(component) for component in result):
        raise CheckFailure(f"{label} contains a non-finite value")
    return result


def _recipe_signature(value: Any) -> str:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise CheckFailure(f"Recipe is not deterministic JSON-compatible data: {exc}") from exc


def _tissues(recipe_module: Any, limbs_module: Any, recipe: Any) -> list[dict[str, Any]]:
    if not isinstance(recipe, dict) or recipe.get("context") not in ("human", "anthro"):
        raise CheckFailure("make_recipe must return top-level context='human' or 'anthro'")
    if not isinstance(recipe.get("controls"), dict):
        raise CheckFailure("make_recipe must return a controls mapping")
    core = recipe_module.make_core_tissues(recipe)
    limbs = limbs_module.make_tissues(recipe)
    if not isinstance(core, (list, tuple)) or not isinstance(limbs, (list, tuple)):
        raise CheckFailure("make_core_tissues and make_tissues must return tissue lists")
    all_tissues = list(core) + list(limbs)
    if not all_tissues:
        raise CheckFailure("Recipe produced no core or limb tissues")
    normalized = []
    seen = set()
    for index, tissue in enumerate(all_tissues):
        if not isinstance(tissue, dict):
            raise CheckFailure(f"Tissue {index} is not a mapping")
        name = tissue.get("name")
        kind = tissue.get("kind")
        if not isinstance(name, str) or not name or not isinstance(kind, str):
            raise CheckFailure(f"Tissue {index} is missing a non-empty name or kind")
        key = (kind, name)
        if key in seen:
            raise CheckFailure(f"Duplicate tissue identity {key!r}")
        seen.add(key)
        placement: dict[str, tuple[float, ...]]
        if kind == "ellipsoid":
            placement = {"center": _vector(tissue.get("center"), f"{name}.center")}
            radii = _vector(tissue.get("radii"), f"{name}.radii")
        elif kind == "loft":
            points = tissue.get("points")
            radii = tissue.get("radii")
            if not isinstance(points, (list, tuple)) or not isinstance(radii, (list, tuple)):
                raise CheckFailure(f"{name} loft needs points and per-point radii")
            placement = {
                "points": tuple(_vector(point, f"{name}.points[{i}]") for i, point in enumerate(points))
            }
            radii = tuple(_vector(radius, f"{name}.radii[{i}]") for i, radius in enumerate(radii))
            if len(placement["points"]) != len(radii):
                raise CheckFailure(f"{name} loft point/radius counts differ")
        else:
            raise CheckFailure(f"Unsupported tissue kind {kind!r} on {name}")
        if any(radius <= 0 for group in (radii,) for radius in _flatten_vectors(group)):
            raise CheckFailure(f"{name} contains a non-positive radius")
        normalized.append({"key": key, "placement": placement, "radii": radii})
    return sorted(normalized, key=lambda item: item["key"])


def _flatten_vectors(value: Any):
    if isinstance(value, tuple) and value and isinstance(value[0], tuple):
        for vector in value:
            yield from vector
    elif isinstance(value, tuple):
        yield from value
    else:
        yield float(value)


def _positions_equal(left: list[dict[str, Any]], right: list[dict[str, Any]]) -> bool:
    return all(a["key"] == b["key"] and a["placement"] == b["placement"] for a, b in zip(left, right)) and len(left) == len(right)


def _radii_changed(left: list[dict[str, Any]], right: list[dict[str, Any]]) -> bool:
    return any(a["key"] != b["key"] or a["radii"] != b["radii"] for a, b in zip(left, right)) or len(left) != len(right)


def _positions_changed(left: list[dict[str, Any]], right: list[dict[str, Any]]) -> bool:
    if len(left) != len(right):
        return True
    for a, b in zip(left, right):
        if a["key"] != b["key"] or a["placement"].keys() != b["placement"].keys():
            return True
        for field in a["placement"]:
            av, bv = a["placement"][field], b["placement"][field]
            if len(av) != len(bv):
                return True
            for x, y in zip(av, bv):
                if isinstance(x, tuple):
                    if len(x) != len(y) or any(abs(i - j) > TOLERANCE for i, j in zip(x, y)):
                        return True
                elif abs(x - y) > TOLERANCE:
                    return True
    return False


def _named_tissue_changed(
    left: list[dict[str, Any]],
    right: list[dict[str, Any]],
    name: str,
    field: str = "placement",
) -> bool:
    if field not in ("placement", "radii"):
        raise CheckFailure(f"Unsupported named tissue response field {field!r}")

    def find(records: list[dict[str, Any]]) -> dict[str, Any] | None:
        matches = [record for record in records if record["key"][1] == name]
        if len(matches) != 1:
            raise CheckFailure(f"Expected exactly one tissue named {name!r}; found {len(matches)}")
        return matches[0]

    before, after = find(left), find(right)
    return before[field] != after[field]


def _require_direct_landmark_dependency(
    recipe_module: Any,
    limbs_module: Any,
    baseline_recipe: dict[str, Any],
    landmark: str,
    name: str,
    expected_to_move: tuple[str, ...],
    expected_fixed: tuple[str, ...],
    axis: str = "x",
    response: str = "placement",
) -> None:
    axis_indices = {"x": 0, "y": 1, "z": 2}
    if axis not in axis_indices:
        raise CheckFailure(f"Direct {name} counterfactual has unsupported axis {axis!r}")
    changed_recipe = copy.deepcopy(baseline_recipe)
    original_controls = copy.deepcopy(baseline_recipe["controls"])
    point = list(changed_recipe["landmarks"][landmark])
    point[axis_indices[axis]] += 0.02
    changed_recipe["landmarks"][landmark] = tuple(point)
    if changed_recipe["controls"] != original_controls:
        raise CheckFailure(f"Direct {name} counterfactual unexpectedly changed controls")

    before = _tissues(recipe_module, limbs_module, baseline_recipe)
    after = _tissues(recipe_module, limbs_module, changed_recipe)
    for tissue_name in expected_to_move:
        if not _named_tissue_changed(before, after, tissue_name, response):
            raise CheckFailure(
                f"Direct {name} counterfactual did not change {tissue_name} {response}"
            )
    for tissue_name in expected_fixed:
        if _named_tissue_changed(before, after, tissue_name, response):
            raise CheckFailure(
                f"Direct {name} counterfactual changed expected-fixed {tissue_name} {response}"
            )


def _require_axial_support_dependency(
    recipe_module: Any,
    limbs_module: Any,
    baseline_recipe: dict[str, Any],
    landmark: str,
    context: str,
    axis: str = "x",
    response: str = "placement",
) -> None:
    _require_direct_landmark_dependency(
        recipe_module,
        limbs_module,
        baseline_recipe,
        landmark,
        f"axial {context} support",
        ("axial_body",),
        (),
        axis=axis,
        response=response,
    )


def _landmarks(recipe: Any) -> dict[str, tuple[float, ...]]:
    if not isinstance(recipe, dict) or not isinstance(recipe.get("landmarks"), dict):
        raise CheckFailure("make_recipe must return a mapping with a landmarks mapping")
    return {name: _vector(point, f"landmarks.{name}") for name, point in recipe["landmarks"].items()}


def _make(recipe_module: Any, variant: dict[str, Any]) -> Any:
    controls = variant["controls"]
    return recipe_module.make_recipe(
        variant["context"],
        width=controls["width"],
        length=controls["length"],
        fullness=controls["fullness"],
    )


def run_checks() -> dict[str, Any]:
    missing = [path.name for path in (HERE / "recipe.py", HERE / "limbs.py") if not path.is_file()]
    if missing:
        return {
            "status": "deferred",
            "reason": "Authored recipe modules are not present yet.",
            "missing": missing,
            "final_skin_checks": "deferred until Blender sidecars exist",
        }

    with INPUTS.open(encoding="utf-8") as handle:
        data = json.load(handle)
    variants = data.get("variants")
    if not isinstance(variants, list) or len(variants) != 10:
        raise CheckFailure("variants.json must define exactly five pinned variants per context")
    by_id = {variant.get("id"): variant for variant in variants}
    expected_ids = {
        f"{variant}-{context}"
        for context in ("human", "anthro")
        for variant in ("baseline", "width-high", "length-high", "fullness-high", "combined")
    }
    if set(by_id) != expected_ids:
        raise CheckFailure(f"Variant IDs differ from the pinned set: {sorted(by_id)}")

    recipe_module = _load_module("trial_recipe", HERE / "recipe.py")
    limbs_module = _load_module("trial_limbs", HERE / "limbs.py")
    records = {}
    for variant in variants:
        recipe = _make(recipe_module, variant)
        records[variant["id"]] = {
            "recipe": recipe,
            "landmarks": _landmarks(recipe),
            "tissues": _tissues(recipe_module, limbs_module, recipe),
        }

    for context in ("human", "anthro"):
        baseline = records[f"baseline-{context}"]
        repeated = _make(recipe_module, by_id[f"baseline-{context}"])
        repeated_tissues = _tissues(recipe_module, limbs_module, repeated)
        if _recipe_signature(repeated) != _recipe_signature(baseline["recipe"]):
            raise CheckFailure(f"Repeated {context} baseline recipe differs")
        if repeated_tissues != baseline["tissues"]:
            raise CheckFailure(f"Repeated {context} baseline tissue records differ")

        fullness = records[f"fullness-high-{context}"]
        if fullness["landmarks"] != baseline["landmarks"]:
            changed = [name for name in baseline["landmarks"] if baseline["landmarks"].get(name) != fullness["landmarks"].get(name)]
            raise CheckFailure(f"Fullness-only change moved {context} landmarks: {changed}")
        axial_supports = baseline["recipe"].get("dependencies", {}).get("axial")
        if not isinstance(axial_supports, list) or not axial_supports:
            raise CheckFailure(f"{context} recipe must name its axial support landmarks")
        missing_supports = [name for name in axial_supports if name not in baseline["landmarks"]]
        if missing_supports:
            raise CheckFailure(f"{context} axial dependencies name missing landmarks: {missing_supports}")
        moved_supports = [
            name for name in axial_supports
            if baseline["landmarks"][name] != fullness["landmarks"].get(name)
        ]
        if moved_supports:
            raise CheckFailure(f"Fullness-only change moved {context} axial supports: {moved_supports}")
        if not _positions_equal(baseline["tissues"], fullness["tissues"]):
            raise CheckFailure(f"Fullness-only change moved {context} tissue placements")
        if not _radii_changed(baseline["tissues"], fullness["tissues"]):
            raise CheckFailure(f"Fullness-only change did not change any actual {context} tissue radius")

        width = records[f"width-high-{context}"]
        length = records[f"length-high-{context}"]
        if not _positions_changed(baseline["tissues"], width["tissues"]):
            raise CheckFailure(f"Width change did not carry any actual {context} tissue position")
        if not _positions_changed(baseline["tissues"], length["tissues"]):
            raise CheckFailure(f"Length change did not carry any actual {context} tissue position")
        for side in ("L", "R"):
            for name in (f"trial.deltoid.{side}", f"trial.gluteal.{side}", f"trial.thigh.{side}"):
                if not _named_tissue_changed(baseline["tissues"], width["tissues"], name):
                    raise CheckFailure(f"Width change did not move {name} in {context}")
                if not _named_tissue_changed(baseline["tissues"], length["tissues"], name):
                    raise CheckFailure(f"Length change did not move {name} in {context}")

        _require_direct_landmark_dependency(
            recipe_module,
            limbs_module,
            baseline["recipe"],
            "shoulder.L",
            f"{context} shoulder anchor",
            ("trial.deltoid.L",),
            ("trial.deltoid.R",),
        )
        _require_direct_landmark_dependency(
            recipe_module,
            limbs_module,
            baseline["recipe"],
            "pelvic_rim.L",
            f"{context} pelvic rim anchor",
            ("trial.gluteal.L", "trial.thigh.L"),
            ("trial.gluteal.R", "trial.thigh.R"),
        )
        _require_axial_support_dependency(
            recipe_module,
            limbs_module,
            baseline["recipe"],
            "ribcage_body.L",
            f"{context} ribcage",
        )
        _require_axial_support_dependency(
            recipe_module,
            limbs_module,
            baseline["recipe"],
            "pelvic_rim.L",
            f"{context} pelvis",
        )
        _require_axial_support_dependency(
            recipe_module,
            limbs_module,
            baseline["recipe"],
            "ribcage_lower.back",
            f"{context} posterior ribcage",
            axis="y",
        )
        _require_direct_landmark_dependency(
            recipe_module,
            limbs_module,
            baseline["recipe"],
            "pelvic_rim.L",
            f"{context} posterior pelvic support",
            ("axial_body", "trial.gluteal.L"),
            ("trial.gluteal.R",),
            axis="y",
            response="placement",
        )

    rejected = []
    for control, value in (("width", 1.100001), ("length", 1.060001), ("fullness", 1.150001), ("width", 0.899999), ("length", 0.939999), ("fullness", 0.849999)):
        kwargs = {"width": 1.0, "length": 1.0, "fullness": 1.0}
        kwargs[control] = value
        try:
            recipe_module.make_recipe("human", **kwargs)
        except (ValueError, TypeError):
            rejected.append({"control": control, "value": value})
        else:
            raise CheckFailure(f"Unsupported {control}={value} was accepted")
    try:
        recipe_module.make_recipe("unsupported-context", width=1.0, length=1.0, fullness=1.0)
    except (ValueError, TypeError):
        rejected.append({"context": "unsupported-context"})
    else:
        raise CheckFailure("Unsupported context was accepted")

    return {
        "status": "passed",
        "variants": [variant["id"] for variant in variants],
        "checks": {
            "human": "passed",
            "anthro": "passed",
            "direct_landmark_counterfactuals": "passed for both contexts",
            "axial_support_counterfactuals": "ribcage_body.L and pelvic_rim.L moved axial_body placement in both contexts at unchanged controls",
            "posterior_support_counterfactuals": "ribcage_lower.back Y moved axial_body; pelvic_rim.L Y moved axial_body and trial.gluteal.L while trial.gluteal.R stayed fixed, in both contexts",
            "axial_supports_preserved_under_fullness": "passed for both contexts",
            "counterfactual_scope": "source primitive response at unchanged controls; not final skin or a valid shifted morphology",
            "unsupported_controls_and_context_rejected": "passed",
        },
        "rejected_inputs": rejected,
        "final_skin_checks": "deferred until Blender sidecars exist",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write the JSON report to this path instead of stdout")
    args = parser.parse_args()
    try:
        report = run_checks()
        exit_code = 0 if report["status"] in ("passed", "deferred") else 1
    except Exception as exc:
        report = {
            "status": "failed",
            "error": str(exc),
            "final_skin_checks": "deferred until Blender sidecars exist",
        }
        exit_code = 1
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
