#!/usr/bin/env python3
"""Apply two binding methods to one frozen, already-generated skin."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
REPO = HERE.parents[2]
QUALITY_SCRIPTS = REPO / "experiments/blender-quality-ceiling-trial/scripts"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(QUALITY_SCRIPTS))

import bpy
from mathutils import Vector

import build_trial as quality
from source_binding import prepare_source_binding, source_lbs

VIEWS = ("front", "side", "rear", "threequarter")
POSES = (
    "rest",
    "restrained-combined",
    "hip35-knee-bend",
    "hip70-knee-bend",
    "shoulder-abduction-elbow",
    "isolated-hand.L40",
    "isolated-hip.L35",
    "isolated-tail.0-25",
)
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


def read_json(path: Path):
    return json.loads(path.read_text())


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def matrix_map(rig):
    bpy.context.view_layer.update()
    result = {}
    for bone in rig.pose.bones:
        matrix = bone.matrix @ rig.data.bones[bone.name].matrix_local.inverted()
        result[bone.name] = [[float(matrix[row][column]) for column in range(4)]
                             for row in range(4)]
    return result


def pose_matrices(rig, pose_name: str):
    quality.old.set_pose(rig, False)
    if pose_name == "restrained-combined":
        quality.old.set_pose(rig, True)
    elif pose_name == "hip35-knee-bend":
        quality.pose(rig, 35.0)
    elif pose_name == "hip70-knee-bend":
        quality.pose(rig, 70.0)
    elif pose_name == "shoulder-abduction-elbow":
        rig.pose.bones["upper_arm.L"].rotation_euler.z = math.radians(-45.0)
        rig.pose.bones["forearm.L"].rotation_euler.x = math.radians(60.0)
        bpy.context.view_layer.update()
    elif pose_name == "isolated-hand.L40":
        rig.pose.bones["hand.L"].rotation_euler.x = math.radians(40.0)
        bpy.context.view_layer.update()
    elif pose_name == "isolated-hip.L35":
        rig.pose.bones["thigh.L"].rotation_euler.x = math.radians(-35.0)
        bpy.context.view_layer.update()
    elif pose_name == "isolated-tail.0-25":
        rig.pose.bones["tail.0"].rotation_euler.x = math.radians(25.0)
        bpy.context.view_layer.update()
    return matrix_map(rig)


def old_lbs(rest, weights, bone_names, matrices):
    points = []
    indexed_matrices = [matrices[name] for name in bone_names]
    for vertex, row in zip(rest, weights):
        point = [0.0, 0.0, 0.0]
        for bone_index, weight in row:
            matrix = indexed_matrices[bone_index]
            for axis in range(3):
                point[axis] += weight * (
                    sum(matrix[axis][column] * vertex[column] for column in range(3))
                    + matrix[axis][3]
                )
        points.append(point)
    return points


def canonical_digest(value) -> str:
    payload = json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode()
    return hashlib.sha256(payload).hexdigest()


def finite_points(points) -> bool:
    return all(math.isfinite(float(component)) for point in points for component in point)


def update_skin(skin, points):
    if len(points) != len(skin.data.vertices):
        raise ValueError("Point count differs from frozen skin topology")
    for vertex, point in zip(skin.data.vertices, points):
        vertex.co = point
    skin.data.update()
    bpy.context.view_layer.update()


def save_gzip_json(path: Path, value):
    with gzip.open(path, "wt", encoding="utf-8") as stream:
        json.dump(value, stream, separators=(",", ":"))


def contribution_mass(rows, tissue_names, owners):
    """Per-vertex mass from observed tissue-source contributions and owner laws."""
    selected = set(tissue_names)
    masses = []
    for records in rows:
        mass = 0.0
        for record in records:
            if record["source"] not in selected:
                continue
            owner_weights = record["owner_weights"]
            mass += record["contribution"] * sum(owner_weights.get(name, 0.0)
                                                   for name in owners)
        masses.append(max(0.0, min(1.0, mass)))
    return masses


def weighted_motion(rest, points, masses):
    weighted = [(math.dist(a, b), mass) for a, b, mass in zip(rest, points, masses)
                if mass > 0.0]
    denominator = sum(mass for distance, mass in weighted)
    selected = [distance for distance, mass in weighted if mass >= 0.5]
    return {
        "source_weighted_vertex_count": len(weighted),
        "source_weight_mass": denominator,
        "mean_displacement_m_weighted_by_source_contribution":
            (sum(distance * mass for distance, mass in weighted) / denominator
             if denominator else None),
        "mean_displacement_m_for_vertices_with_source_mass_at_least_0_5":
            (sum(selected) / len(selected) if selected else None),
        "max_displacement_m_for_vertices_with_source_mass_at_least_0_5":
            (max(selected) if selected else None),
    }


def source_motion_summaries(rest, poses, source_contributions, tissues):
    names = {tissue["name"]: tissue.get("region", "") for tissue in tissues}
    groups = {
        "left_glute": ("trial.gluteal.L",),
        "left_thigh": tuple(name for name, region in names.items()
                             if region == "thigh.L"),
        "left_hand": tuple(name for name, region in names.items()
                           if region == "hand.L"),
        "tail": tuple(name for name, region in names.items()
                      if region == "tail" or name == "trial.tail"),
    }
    owners = {
        "left_glute": ("pelvis", "thigh.L"),
        "left_thigh": ("pelvis", "thigh.L"),
        "left_hand": ("hand.L",),
        "tail": ("tail.0", "tail.1"),
    }
    masks = {name: contribution_mass(source_contributions, tissue_names,
                                     owners[name])
             for name, tissue_names in groups.items()}
    summaries = {}
    for pose_name, methods in poses.items():
        summaries[pose_name] = {}
        for group_name, masses in masks.items():
            summaries[pose_name][group_name] = {
                method: weighted_motion(rest, points, masses)
                for method, points in methods.items()
            }
    return {"source_contribution_masks": {
                name: {"tissues": list(groups[name]), "owners": list(owners[name]),
                       "vertices_with_mass_at_least_0_5": sum(mass >= .5 for mass in masses),
                       "total_source_weight_mass": sum(masses)}
                for name, masses in masks.items()},
            "pose_motion": summaries,
            "interpretation": "Measured displacement on source-contribution masks; descriptive, not a causal or anatomy pass/fail by itself."}


def landmark_witness_summaries(rest, poses, landmarks, bone_names):
    requested = ["hip.L", "hand.L"]
    if "tail.0" in bone_names:
        requested.append("tail_mid")
    witnesses = {}
    for name in requested:
        target = landmarks[name]
        nearest = sorted(range(len(rest)), key=lambda index: math.dist(rest[index], target))[:64]
        witnesses[name] = {
            "landmark": list(target),
            "selected_count": len(nearest),
            "selection": "64 nearest frozen rest-skin vertices to the named recipe landmark",
            "poses": {},
        }
        for pose_name, methods in poses.items():
            witnesses[name]["poses"][pose_name] = {}
            for method, points in methods.items():
                distances = [math.dist(rest[index], points[index]) for index in nearest]
                witnesses[name]["poses"][pose_name][method] = {
                    "mean_displacement_m": sum(distances) / len(distances),
                    "max_displacement_m": max(distances),
                }
    return {"witnesses": witnesses,
            "interpretation": "Landmark-nearest samples are geometric witnesses, not source labels or a proof of anatomical fidelity."}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--case", required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    input_dir, output = args.input_dir.resolve(), args.output.resolve()
    if output.exists():
        parser.error(f"output path already exists: {output}")
    inputs = {name: input_dir / name for name in
              ("recipe.json", "tissues.json", "replay.json", "body.blend")}
    missing = [str(path) for path in inputs.values() if not path.is_file()]
    if missing:
        parser.error("missing frozen input(s): " + ", ".join(missing))

    recipe = read_json(inputs["recipe.json"])
    tissues = read_json(inputs["tissues.json"])
    replay = read_json(inputs["replay.json"])
    expected_cases = {
        "human-baseline": ("human", (1.0, 1.0, 1.0)),
        "anthro-baseline": ("anthro", (1.0, 1.0, 1.0)),
        "human-combined": ("human", (0.9, 1.06, 1.15)),
        "anthro-combined": ("anthro", (0.9, 1.06, 1.15)),
    }
    if args.case not in expected_cases:
        raise ValueError(f"Unregistered case: {args.case}")
    expected_context, expected_controls = expected_cases[args.case]
    actual_controls = tuple(recipe["controls"][key]
                            for key in ("width", "length", "fullness"))
    if recipe["context"] != expected_context or actual_controls != expected_controls:
        raise ValueError("Frozen recipe context or control values differ from registered fixture")
    if len(replay["rest_vertices"]) != len(replay["weights"]):
        raise ValueError("Frozen rest vertex and old-weight counts differ")
    rest = replay["rest_vertices"]
    triangles = replay["triangles"]
    bone_names = [bone["name"] for bone in recipe["bones"]]
    replay_bone_names = [bone["name"] for bone in replay["bones"]]
    if bone_names != replay_bone_names:
        raise ValueError("Recipe/replay bone order differs")

    bpy.ops.wm.open_mainfile(filepath=str(inputs["body.blend"]))
    skin = bpy.data.objects.get("Skin")
    rig = bpy.data.objects.get("Rig")
    if skin is None or skin.type != "MESH" or rig is None or rig.type != "ARMATURE":
        raise ValueError("Frozen Blender scene lacks Skin or Rig")
    for modifier in list(skin.modifiers):
        skin.modifiers.remove(modifier)
    skin.data.calc_loop_triangles()
    scene_rest = [list(vertex.co) for vertex in skin.data.vertices]
    scene_triangles = [list(loop.vertices) for loop in skin.data.loop_triangles]
    if scene_rest != rest:
        raise ValueError("Loaded Blender rest coordinates differ from frozen replay")
    if scene_triangles != triangles:
        raise ValueError("Loaded Blender triangle order differs from frozen replay")

    binding = prepare_source_binding(
        recipe, tissues, rest, triangles, quality.indexed_primitive, voxel_m=.008
    )
    if binding["bone_names"] != bone_names:
        raise ValueError("Source binding bone order differs from recipe order")
    if binding["vertex_count"] != len(rest):
        raise ValueError("Source binding vertex count differs from frozen skin")
    if "tail.0" not in bone_names:
        poses_to_evaluate = tuple(name for name in POSES if name != "isolated-tail.0-25")
    else:
        poses_to_evaluate = POSES

    output.mkdir(parents=True, exist_ok=False)
    (output / "images").mkdir()
    quality.render_scene.configure_scene(bpy.context.scene)
    local_triangles = [i for i, triangle in enumerate(triangles)
                       if any(.66 <= rest[v][2] <= 1.12 and abs(rest[v][0]) <= .24
                              for v in triangle)]
    pose_data = {}
    pose_metrics = {}
    pose_weight_motion = {}
    for pose_name in poses_to_evaluate:
        matrices = pose_matrices(rig, pose_name)
        old_points = old_lbs(rest, replay["weights"], bone_names, matrices)
        source_points = source_lbs(rest, matrices, binding)
        if len(old_points) != len(source_points):
            raise ValueError("Binding methods returned different vertex counts")
        if not finite_points(old_points) or not finite_points(source_points):
            raise ValueError(f"Non-finite points in {pose_name}")
        ref_key = {"rest": "rest-lbs", "hip35-knee-bend": "hip35-lbs",
                   "hip70-knee-bend": "hip70-lbs"}.get(pose_name)
        matrix_delta = None
        if ref_key:
            stored = replay["states"][ref_key]["matrices"]
            matrix_delta = max(abs(matrices[bone][i][j] - stored[bone][i][j])
                               for bone in bone_names for i in range(4) for j in range(4))
        old_diag = quality.diagnostics(old_points, triangles, local_triangles)
        source_diag = quality.diagnostics(source_points, triangles, local_triangles)
        pose_data[pose_name] = {
            "matrices": matrices,
            "old_lbs_points": old_points,
            "source_owned_lbs_points": source_points,
        }
        pose_metrics[pose_name] = {
            "matrix_max_abs_delta_from_prior_recorded_pose": matrix_delta,
            "old_lbs_diagnostics": old_diag,
            "source_owned_diagnostics": source_diag,
            "max_old_vs_source_displacement_m": max(
                math.dist(a, b) for a, b in zip(old_points, source_points)),
        }
        pose_weight_motion[pose_name] = {
            "old_lbs": old_points,
            "source_owned_lbs": source_points,
        }

        for method, points in (("old-lbs", old_points),
                               ("source-owned-lbs", source_points)):
            update_skin(skin, points)
            if pose_name in WHOLE_POSE_VIEWS:
                for view in WHOLE_POSE_VIEWS[pose_name]:
                    path = output / "images" / f"{method}-{pose_name}-whole-{view}.png"
                    quality.render_scene.render_view(str(path), view, width=540,
                                                     height=720, scene=bpy.context.scene)
            if pose_name in REGION_POSE_VIEWS:
                for view in REGION_POSE_VIEWS[pose_name]:
                    path = output / "images" / f"{method}-{pose_name}-hip-region-{view}.png"
                    quality.render_region(str(path), view, recipe)
    update_skin(skin, rest)

    source_motion = source_motion_summaries(rest, pose_weight_motion,
                                            binding["sourcecontributions"], tissues)
    landmark_motion = landmark_witness_summaries(
        rest, pose_weight_motion, recipe["landmarks"], bone_names
    )
    input_hashes = {name: digest(path) for name, path in inputs.items()}
    weight_diagnostics = {
        "old": weight_summary(replay["weights"], len(bone_names)),
        "source_owned": weight_summary(binding["weights"], len(bone_names)),
    }
    eligible = binding["eligible_bone_indices"]
    eligible_violations = sum(
        1 for row, allowed in zip(binding["weights"], eligible)
        if any(index not in allowed for index, weight in row)
    )
    edge_variations = []
    for triangle in triangles:
        for a, b in ((triangle[0], triangle[1]), (triangle[1], triangle[2]),
                     (triangle[2], triangle[0])):
            if a > b:
                a, b = b, a
            row_a = dict(binding["weights"][a])
            row_b = dict(binding["weights"][b])
            edge_variations.append((sum(abs(row_a.get(i, 0.0) - row_b.get(i, 0.0))
                                        for i in set(row_a) | set(row_b)), a, b))
    edge_variations.sort()
    edge_index = min(len(edge_variations) - 1,
                     math.ceil(.95 * len(edge_variations)) - 1)
    edge_variation_summary = {
        "per_triangle_edge_observation_count_including_shared_edge_duplicates": len(edge_variations),
        "maximum_l1_weight_difference": edge_variations[-1][0] if edge_variations else None,
        "maximum_edge_vertices": list(edge_variations[-1][1:]) if edge_variations else None,
        "p95_l1_weight_difference": edge_variations[edge_index][0] if edge_variations else None,
        "p95_edge_vertices": list(edge_variations[edge_index][1:]) if edge_variations else None,
        "maximum_edge_dominant_sources": [
            max(binding["sourcecontributions"][vertex],
                key=lambda item: item["contribution"])["source"]
            if binding["sourcecontributions"][vertex] else None
            for vertex in (edge_variations[-1][1:] if edge_variations else ())
        ],
        "p95_edge_dominant_sources": [
            max(binding["sourcecontributions"][vertex],
                key=lambda item: item["contribution"])["source"]
            if binding["sourcecontributions"][vertex] else None
            for vertex in (edge_variations[edge_index][1:] if edge_variations else ())
        ],
        "interpretation": "Descriptive per-triangle-edge weight variation; shared edges are counted once per incident triangle; no arbitrary acceptance threshold.",
    }
    report = {
        "case": args.case,
        "context": recipe["context"],
        "controls": recipe["controls"],
        "binding_version": binding["format"],
        "input_hashes_sha256": input_hashes,
        "rest_geometry": {
            "vertex_count": len(rest), "triangle_count": len(triangles),
            "replay_coordinate_sha256": canonical_digest(rest),
            "replay_triangle_sha256": canonical_digest(triangles),
            "loaded_blend_coordinates_exact": True,
            "loaded_blend_triangles_exact": True,
            "remesh_or_regeneration_performed": False,
        },
        "source_binding_coverage_and_ambiguity": binding["coverageambiguitydiagnostics"],
        "weight_rows": weight_diagnostics,
        "source_weights_outside_declared_eligible_set_count": eligible_violations,
        "neighbor_edge_weight_variation": edge_variation_summary,
        "owner_laws": binding["ownerlaws"],
        "pose_metrics": pose_metrics,
        "source_contribution_motion": source_motion,
        "landmark_witness_motion": landmark_motion,
        "poses_evaluated": list(poses_to_evaluate),
        "scopes": {
            "geometry": "fixed to v2 frozen source skin; binding ownership is the compared input",
            "crossing_test": "nonadjacent local triangles; proper noncoplanar crossings only; contact/coplanar/outside-region unverified",
            "movement_masks": "source-contribution weighted samples; descriptive, not causal proof",
            "runtime_portability": "unverified",
        },
        "blender_version": bpy.app.version_string,
    }
    save_gzip_json(output / "source-binding-and-points.json.gz", {
        "rest_vertices": rest, "triangles": triangles, "bone_names": bone_names,
        "old_weights": replay["weights"], "source_owned_binding": binding,
        "poses": pose_data,
    })
    (output / "metrics.json").write_text(json.dumps(report, indent=2) + "\n")
    print("SOURCE_BINDING_REPORT " + json.dumps(report), flush=True)


def weight_summary(rows, bone_count):
    bad_rows = 0
    max_sum_error = 0.0
    max_invalid_weight = 0.0
    for row in rows:
        total = sum(float(weight) for index, weight in row)
        max_sum_error = max(max_sum_error, abs(total - 1.0))
        invalid = max([0.0] + [max(-float(weight), float(weight) - 1.0)
                               for index, weight in row]
                      + [float(index < 0 or index >= bone_count) for index, weight in row])
        max_invalid_weight = max(max_invalid_weight, invalid)
        if not row or abs(total - 1.0) > 1e-6 or invalid > 0.0:
            bad_rows += 1
    return {"vertex_count": len(rows), "empty_or_invalid_row_count": bad_rows,
            "max_normalization_error": max_sum_error,
            "max_invalid_weight_or_bone_index": max_invalid_weight}


if __name__ == "__main__":
    main()
