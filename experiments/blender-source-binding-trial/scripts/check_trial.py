#!/usr/bin/env python3
"""Check frozen-input integrity, binding rows, replay, and capture completeness."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path

INPUT_NAMES = ("recipe.json", "tissues.json", "replay.json", "body.blend")
CASES = {
    "human-baseline": ("human", (1.0, 1.0, 1.0)),
    "anthro-baseline": ("anthro", (1.0, 1.0, 1.0)),
    "human-combined": ("human", (0.9, 1.06, 1.15)),
    "anthro-combined": ("anthro", (0.9, 1.06, 1.15)),
}
POSES_WITHOUT_TAIL = (
    "rest", "restrained-combined", "hip35-knee-bend", "hip70-knee-bend",
    "shoulder-abduction-elbow", "isolated-hand.L40", "isolated-hip.L35",
)
POSES_WITH_TAIL = POSES_WITHOUT_TAIL + ("isolated-tail.0-25",)
VIEWS = ("front", "side", "rear", "threequarter")
WHOLE_POSE_VIEWS = {
    "rest": VIEWS,
    "restrained-combined": VIEWS,
    "hip70-knee-bend": ("side", "rear"),
    "shoulder-abduction-elbow": ("front", "threequarter"),
}
REGION_POSE_VIEWS = {
    "hip35-knee-bend": ("side",),
    "hip70-knee-bend": ("side", "rear", "threequarter"),
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def replay(rest, rows, names, matrices):
    points = []
    for vertex, row in zip(rest, rows):
        point = [0.0, 0.0, 0.0]
        for bone_index, weight in row:
            matrix = matrices[names[bone_index]]
            for axis in range(3):
                point[axis] += weight * (
                    sum(matrix[axis][column] * vertex[column] for column in range(3))
                    + matrix[axis][3]
                )
        points.append(point)
    return points


def finite(value):
    if isinstance(value, (int, float)):
        return math.isfinite(float(value))
    if isinstance(value, (list, tuple)):
        return all(finite(child) for child in value)
    return True


def check_case(root: Path, case: str, input_manifest: dict):
    directory = root / case
    metrics_path = directory / "metrics.json"
    bundle_path = directory / "source-binding-and-points.json.gz"
    metrics = json.loads(metrics_path.read_text())
    with gzip.open(bundle_path, "rt", encoding="utf-8") as stream:
        bundle = json.load(stream)
    expected_context, expected_controls = CASES[case]
    actual_controls = tuple(metrics["controls"][key]
                            for key in ("width", "length", "fullness"))
    expected_input_hashes = {
        name: input_manifest["cases"][case][name]["sha256"] for name in INPUT_NAMES
    }
    coverage = metrics["source_binding_coverage_and_ambiguity"]
    weights = bundle["source_owned_binding"]["weights"]
    eligible = bundle["source_owned_binding"]["eligible_bone_indices"]
    contributions = bundle["source_owned_binding"]["sourcecontributions"]
    bone_count = len(bundle["bone_names"])
    vertex_count = metrics["rest_geometry"]["vertex_count"]
    expected_pose_names = POSES_WITH_TAIL if "tail.0" in bundle["bone_names"] else POSES_WITHOUT_TAIL
    lengths_match = (
        len(bundle["rest_vertices"]) == vertex_count
        and len(bundle["old_weights"]) == vertex_count
        and len(weights) == vertex_count
        and len(eligible) == vertex_count
        and len(contributions) == vertex_count
        and len(bundle["triangles"]) == metrics["rest_geometry"]["triangle_count"]
        and set(bundle["poses"]) == set(expected_pose_names)
        and all(len(state["old_lbs_points"]) == vertex_count
                and len(state["source_owned_lbs_points"]) == vertex_count
                for state in bundle["poses"].values())
    )
    row_errors = []
    invalid_rows = 0
    outside_declared = 0
    for row, allowed in zip(weights, eligible):
        total = sum(float(weight) for index, weight in row)
        row_errors.append(abs(total - 1.0))
        if not row or abs(total - 1.0) > 1e-6:
            invalid_rows += 1
        if any(index < 0 or index >= bone_count or not math.isfinite(weight)
               or weight < 0.0 or weight > 1.0 for index, weight in row):
            invalid_rows += 1
        if any(index not in allowed for index, weight in row):
            outside_declared += 1
    contribution_errors = []
    malformed_contributions = 0
    for records, allowed in zip(contributions, eligible):
        if not records:
            malformed_contributions += 1
            continue
        contribution_errors.append(abs(sum(float(record["contribution"])
                                           for record in records) - 1.0))
        for record in records:
            owner_weights = record["owner_weights"]
            total = sum(float(weight) for weight in owner_weights.values())
            if abs(total - 1.0) > 1e-6 or any(
                not math.isfinite(float(weight)) or weight < 0.0
                for weight in owner_weights.values()
            ):
                malformed_contributions += 1
    checks = {
        "registered_context_and_controls": metrics["context"] == expected_context
            and actual_controls == expected_controls,
        "input_hashes_match_prelaunch_manifest": metrics["input_hashes_sha256"]
            == expected_input_hashes,
        "rest_coordinates_and_triangles_exactly_match_frozen_scene":
            metrics["rest_geometry"]["loaded_blend_coordinates_exact"]
            and metrics["rest_geometry"]["loaded_blend_triangles_exact"]
            and not metrics["rest_geometry"]["remesh_or_regeneration_performed"],
        "nonempty_normalized_finite_weight_rows": invalid_rows == 0,
        "weight_rows_within_declared_owner_sets": outside_declared == 0,
        "source_contribution_rows_normalized": malformed_contributions == 0
            and (not contribution_errors or max(contribution_errors) <= 1e-6),
        "source_binding_fully_covered": coverage["uncovered_vertex_count"] == 0
            and coverage["status"] == "covered",
        "all_topology_and_pose_array_lengths_match": lengths_match,
        "registered_isolated_locality_poses_present": set(metrics["poses_evaluated"])
            == set(expected_pose_names),
        "all_saved_pose_points_finite": all(
            finite(points) for state in bundle["poses"].values()
            for points in (state["old_lbs_points"], state["source_owned_lbs_points"])
        ),
    }
    replay_errors = {}
    for pose_name, state in bundle["poses"].items():
        old_points = replay(bundle["rest_vertices"], bundle["old_weights"],
                            bundle["bone_names"], state["matrices"])
        source_points = replay(bundle["rest_vertices"], weights,
                               bundle["bone_names"], state["matrices"])
        replay_errors[pose_name] = {
            "old_lbs_max_error_m": max(math.dist(a, b) for a, b in
                                        zip(old_points, state["old_lbs_points"])),
            "source_owned_lbs_max_error_m": max(math.dist(a, b) for a, b in
                                                  zip(source_points,
                                                      state["source_owned_lbs_points"])),
        }
    maximum_replay_error = max(
        (error for pose in replay_errors.values() for error in pose.values()), default=0.0
    )
    checks["independent_standard_library_lbs_replay_within_2um"] = maximum_replay_error <= 2e-6
    recorded_matrix_deltas = [
        metrics["pose_metrics"][pose]["matrix_max_abs_delta_from_prior_recorded_pose"]
        for pose in ("rest", "hip35-knee-bend", "hip70-knee-bend")
    ]
    checks["recorded_rest_and_hip_pose_matrices_match_within_1e-5"] = all(
        delta is not None and delta <= 1e-5 for delta in recorded_matrix_deltas
    )

    expected_images = {
        f"{method}-{pose}-whole-{view}.png"
        for method in ("old-lbs", "source-owned-lbs")
        for pose, views in WHOLE_POSE_VIEWS.items() for view in views
    } | {
        f"{method}-{pose}-hip-region-{view}.png"
        for method in ("old-lbs", "source-owned-lbs")
        for pose, views in REGION_POSE_VIEWS.items() for view in views
    }
    image_dir = directory / "images"
    missing_images = sorted(name for name in expected_images if not (image_dir / name).is_file())
    checks["all_registered_native_captures_present"] = not missing_images and all(
        (image_dir / name).stat().st_size > 0 for name in expected_images
        if (image_dir / name).is_file()
    )
    checks["finite_pose_matrices"] = all(finite(matrix)
                                          for state in bundle["poses"].values()
                                          for matrix in state["matrices"].values())
    checks["pose_diagnostics_retained_for_both_methods"] = all(
        "old_lbs_diagnostics" in data and "source_owned_diagnostics" in data
        for data in metrics["pose_metrics"].values()
    )
    return {
        "case": case,
        "status": "passed" if all(checks.values()) else "failed",
        "checks": checks,
        "failed_image_names": missing_images,
        "weight_rows": len(weights),
        "max_weight_row_normalization_error": max(row_errors, default=None),
        "max_source_contribution_normalization_error": max(contribution_errors, default=None),
        "max_standard_library_replay_error_m": maximum_replay_error,
        "pose_replay_errors_m": replay_errors,
        "uncovered_vertex_count": coverage["uncovered_vertex_count"],
        "eligible_owner_violations": outside_declared,
        "pose_diagnostics": metrics["pose_metrics"],
        "edge_weight_variation": metrics["neighbor_edge_weight_variation"],
        "interpretation": "Integrity and arithmetic replay do not establish binding quality, collision freedom, or product acceptance.",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    manifest_path = root / "input-manifest.json"
    if not manifest_path.is_file():
        parser.error(f"missing prelaunch input manifest: {manifest_path}")
    input_manifest = json.loads(manifest_path.read_text())
    input_root = Path(input_manifest["input_root"])
    input_files_unchanged = True
    input_hash_errors = []
    for case, files in input_manifest["cases"].items():
        for name, record in files.items():
            path = Path(record["path"])
            if not path.is_file() or sha256(path) != record["sha256"]:
                input_files_unchanged = False
                input_hash_errors.append(str(path))

    receipt_path = root / "run-receipt.json"
    receipt = json.loads(receipt_path.read_text()) if receipt_path.is_file() else {}
    completed_jobs = receipt.get("jobs", [])
    runner_complete = len(completed_jobs) == len(CASES) and all(
        job.get("exit_code") == 0 for job in completed_jobs
    )
    results = []
    for case in CASES:
        if (root / case / "metrics.json").is_file():
            results.append(check_case(root, case, input_manifest))
        else:
            results.append({"case": case, "status": "missing"})
    checks = {
        "all_four_registered_cases_present": len(results) == len(CASES)
            and all(result["status"] == "passed" for result in results),
        "runner_receipt_all_four_jobs_zero": runner_complete,
        "frozen_input_files_unchanged_since_prelaunch_hash": input_files_unchanged,
    }
    report = {
        "status": "passed" if all(checks.values()) else "failed",
        "checks": checks,
        "input_hash_mismatches": input_hash_errors,
        "registered_case_results": results,
        "scope": "Frozen-rest binding integrity and standard-library LBS arithmetic replay only; no product, anatomy, continuous collision, runtime portability, or acceptance claim.",
    }
    (root / "check-trial.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
