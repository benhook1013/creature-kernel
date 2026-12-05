#!/usr/bin/env python3
"""Replay and check the trial's exported linear-blend skinning sample."""

import argparse
import json
import math
import sys
from pathlib import Path


TOLERANCE_METERS = 2e-6


class ExportError(ValueError):
    pass


def _finite_number(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ExportError(f"{label} must be a number")
    value = float(value)
    if not math.isfinite(value):
        raise ExportError(f"{label} must be finite")
    return value


def _vector3(value, label):
    if not isinstance(value, list) or len(value) != 3:
        raise ExportError(f"{label} must contain three coordinates")
    return tuple(_finite_number(component, f"{label}[{index}]") for index, component in enumerate(value))


def _matrix4(value, label):
    if not isinstance(value, list) or len(value) != 4:
        raise ExportError(f"{label} must be a 4x4 matrix")
    rows = []
    for row_index, row in enumerate(value):
        if not isinstance(row, list) or len(row) != 4:
            raise ExportError(f"{label}[{row_index}] must contain four values")
        rows.append(
            tuple(
                _finite_number(component, f"{label}[{row_index}][{column_index}]")
                for column_index, component in enumerate(row)
            )
        )
    return tuple(rows)


def _transform(matrix, point):
    homogeneous = (*point, 1.0)
    return tuple(sum(matrix[row][column] * homogeneous[column] for column in range(4)) for row in range(3))


def check_export(payload):
    if not isinstance(payload, dict):
        raise ExportError("export root must be an object")
    if payload.get("format") != "trial-lbs-v1":
        raise ExportError("format must be 'trial-lbs-v1'")
    if payload.get("pose_operation") != "linear blend skinning; no live corrective":
        raise ExportError("pose_operation does not declare the expected thin LBS replay")

    vertices_raw = payload.get("vertices")
    faces = payload.get("faces")
    bones = payload.get("bones")
    weights_raw = payload.get("weights")
    regions = payload.get("regions")
    matrices = payload.get("matrices")
    expected_raw = payload.get("expected_posed_vertices")
    if not isinstance(vertices_raw, list) or not vertices_raw:
        raise ExportError("vertices must be a nonempty array")
    if not isinstance(faces, list) or not faces:
        raise ExportError("faces must be a nonempty array")
    if not isinstance(bones, list) or not bones:
        raise ExportError("bones must be a nonempty array")
    if not isinstance(weights_raw, list) or len(weights_raw) != len(vertices_raw):
        raise ExportError("weights must contain one entry per vertex")
    if not isinstance(regions, list) or len(regions) != len(vertices_raw):
        raise ExportError("regions must contain one entry per vertex")
    if not isinstance(matrices, dict) or not isinstance(matrices.get("pose"), dict):
        raise ExportError("matrices.pose must map bone names to 4x4 transforms")
    if not isinstance(expected_raw, list) or len(expected_raw) != len(vertices_raw):
        raise ExportError("expected_posed_vertices must contain one point per vertex")

    vertices = [_vector3(point, f"vertices[{index}]") for index, point in enumerate(vertices_raw)]
    expected = [
        _vector3(point, f"expected_posed_vertices[{index}]")
        for index, point in enumerate(expected_raw)
    ]

    bone_names = []
    bone_regions = set()
    for index, bone in enumerate(bones):
        if not isinstance(bone, dict):
            raise ExportError(f"bones[{index}] must be an object")
        name = bone.get("name")
        source_id = bone.get("source_id")
        region = bone.get("region")
        if not isinstance(name, str) or not name:
            raise ExportError(f"bones[{index}].name must be a nonempty string")
        if not isinstance(source_id, str) or not source_id:
            raise ExportError(f"bones[{index}].source_id must be a nonempty string")
        if not isinstance(region, str) or not region:
            raise ExportError(f"bones[{index}].region must be a nonempty string")
        if name in bone_names:
            raise ExportError(f"duplicate bone name: {name}")
        bone_names.append(name)
        bone_regions.add(region)

    if set(matrices["pose"]) != set(bone_names):
        missing = sorted(set(bone_names) - set(matrices["pose"]))
        extra = sorted(set(matrices["pose"]) - set(bone_names))
        raise ExportError(f"pose matrix/bone name mismatch; missing={missing}, extra={extra}")
    pose_matrices = {
        name: _matrix4(matrices["pose"][name], f"matrices.pose[{name!r}]")
        for name in bone_names
    }

    for face_index, face in enumerate(faces):
        if not isinstance(face, list) or len(face) < 3:
            raise ExportError(f"faces[{face_index}] must have at least three vertex indices")
        for corner, vertex_index in enumerate(face):
            if isinstance(vertex_index, bool) or not isinstance(vertex_index, int):
                raise ExportError(f"faces[{face_index}][{corner}] must be an integer")
            if not 0 <= vertex_index < len(vertices):
                raise ExportError(f"faces[{face_index}][{corner}] is outside the vertex array")

    normalized_weights = []
    for vertex_index, row in enumerate(weights_raw):
        if not isinstance(row, list) or not row:
            raise ExportError(f"weights[{vertex_index}] must be a nonempty array")
        entries = []
        seen_bones = set()
        for entry_index, entry in enumerate(row):
            if not isinstance(entry, list) or len(entry) != 2:
                raise ExportError(f"weights[{vertex_index}][{entry_index}] must be [bone_index, weight]")
            bone_index, weight_raw = entry
            if isinstance(bone_index, bool) or not isinstance(bone_index, int):
                raise ExportError(f"weights[{vertex_index}][{entry_index}] bone index must be an integer")
            if not 0 <= bone_index < len(bone_names):
                raise ExportError(f"weights[{vertex_index}][{entry_index}] references an unknown bone")
            if bone_index in seen_bones:
                raise ExportError(f"weights[{vertex_index}] repeats bone index {bone_index}")
            seen_bones.add(bone_index)
            weight = _finite_number(weight_raw, f"weights[{vertex_index}][{entry_index}][1]")
            if weight < 0.0:
                raise ExportError(f"weights[{vertex_index}][{entry_index}] is negative")
            entries.append((bone_index, weight))
        total = sum(weight for _, weight in entries)
        if not math.isclose(total, 1.0, rel_tol=0.0, abs_tol=1e-6):
            raise ExportError(f"weights[{vertex_index}] sum to {total:.9g}, expected 1")
        normalized_weights.append(entries)

    for vertex_index, region in enumerate(regions):
        if not isinstance(region, str) or not region:
            raise ExportError(f"regions[{vertex_index}] must be a nonempty string")
        if region not in bone_regions:
            raise ExportError(f"regions[{vertex_index}]={region!r} has no source bone region")

    maximum_error = 0.0
    for vertex_index, (vertex, expected_point, row) in enumerate(
        zip(vertices, expected, normalized_weights)
    ):
        replayed = [0.0, 0.0, 0.0]
        for bone_index, weight in row:
            transformed = _transform(pose_matrices[bone_names[bone_index]], vertex)
            for axis in range(3):
                replayed[axis] += weight * transformed[axis]
        if not all(math.isfinite(component) for component in replayed):
            raise ExportError(f"replayed vertex {vertex_index} is non-finite")
        error = math.sqrt(sum((replayed[axis] - expected_point[axis]) ** 2 for axis in range(3)))
        maximum_error = max(maximum_error, error)

    passed = maximum_error <= TOLERANCE_METERS
    return {
        "status": "passed" if passed else "failed",
        "scope": "thin exported linear-blend-skinning arithmetic replay only",
        "runtime_physics_or_portability_claim": False,
        "vertex_count": len(vertices),
        "face_count": len(faces),
        "bone_count": len(bones),
        "region_count": len(bone_regions),
        "maximum_error_m": maximum_error,
        "tolerance_m": TOLERANCE_METERS,
        "weights_finite_nonnegative_and_normalized": True,
        "bone_source_ids_complete": True,
        "vertex_region_mapping_complete": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export_path", type=Path)
    parser.add_argument("--output", type=Path, help="write the result JSON to this path")
    args = parser.parse_args()

    try:
        payload = json.loads(args.export_path.read_text(encoding="utf-8"))
        result = check_export(payload)
    except (OSError, json.JSONDecodeError, ExportError) as error:
        result = {
            "status": "failed",
            "scope": "thin exported linear-blend-skinning arithmetic replay only",
            "runtime_physics_or_portability_claim": False,
            "error": str(error),
            "input": str(args.export_path),
        }

    rendered = json.dumps(result, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
