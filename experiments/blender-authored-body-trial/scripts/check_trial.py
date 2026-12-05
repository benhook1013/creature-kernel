"""Check captured Stage 1 artifacts without importing Blender or model code."""
import argparse
import hashlib
import json
import math
from pathlib import Path


VIEWS = ("front", "side", "rear", "threequarter")
CONTEXTS = ("human", "anthro")


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def finite_tree(value):
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return True
    if isinstance(value, (int, float)):
        return math.isfinite(value)
    if isinstance(value, list):
        return all(finite_tree(item) for item in value)
    if isinstance(value, dict):
        return all(finite_tree(item) for item in value.values())
    return False


def check_context(root, context, run):
    folder = root / context
    report_path = folder / "metrics.json"
    report = json.loads(report_path.read_text())
    checks = {}
    checks["context_matches"] = report.get("context") == context
    checks["scope_is_rest_only"] = "rest-form only" in report.get("scope", "")
    checks["landmarks_finite"] = finite_tree(report.get("landmarks"))
    checks["metadata_json_finite"] = finite_tree(report.get("metadata"))
    metadata = report.get("metadata", {})
    source_mesh = report.get("source_mesh", {})
    face_vertices = metadata.get("source_faces", [])
    patch_coordinates = metadata.get("face_patch_coordinates", [])
    checks["vertex_identity_count_matches"] = len(metadata.get("vertex_ids", [])) == source_mesh.get("vertices")
    checks["face_identity_count_matches"] = len(metadata.get("face_ids", [])) == source_mesh.get("faces")
    checks["face_region_count_matches"] = len(metadata.get("face_regions", [])) == source_mesh.get("faces")
    checks["source_face_connectivity_count_matches"] = len(face_vertices) == source_mesh.get("faces")
    checks["patch_coordinate_face_count_matches"] = len(patch_coordinates) == source_mesh.get("faces")
    checks["patch_corner_coordinate_counts_match"] = (
        len(face_vertices) == len(patch_coordinates)
        and all(len(face) == len(patch.get("corner_uv", []))
                for face, patch in zip(face_vertices, patch_coordinates))
    )
    for prefix in ("source_mesh", "evaluated_mesh"):
        mesh = report.get(prefix, {})
        checks[f"{prefix}_coordinates_finite"] = mesh.get("finite_coordinates") is True
        checks[f"{prefix}_single_component"] = mesh.get("connected_components") == 1
        checks[f"{prefix}_closed"] = mesh.get("boundary_edge_count") == 0
        checks[f"{prefix}_manifold"] = mesh.get("nonmanifold_edge_count") == 0
        checks[f"{prefix}_nondegenerate"] = mesh.get("degenerate_face_count") == 0
    modifiers = report.get("subdivision_modifiers", [])
    checks["level2_subdivision_retained"] = any(
        item.get("type") == "SUBSURF" and item.get("levels") == 2
        and item.get("render_levels") == 2 for item in modifiers
    )
    authored = report.get("authored", {})
    blend_path = folder / authored.get("blend", "")
    checks["authored_blend_exists"] = blend_path.is_file()
    checks["authored_blend_hash_matches"] = (
        blend_path.is_file() and sha256(blend_path) == authored.get("sha256")
    )
    expected_reference = run.get("inputs", {}).get(context, {})
    reference = report.get("reference", {})
    checks["reference_hash_matches_run_input"] = (
        reference.get("sha256") == expected_reference.get("sha256")
        and expected_reference.get("unchanged") is True
        and expected_reference.get("post_sha256") == expected_reference.get("sha256")
    )
    expected_images = {
        "authored": [f"authored-{view}.png" for view in VIEWS],
        "reference": [f"procedural-reference-{view}.png" for view in VIEWS],
    }
    for label, names in expected_images.items():
        capture = report.get(label, {})
        images = capture.get("images", [])
        checks[f"{label}_view_set_complete"] = images == names and all(
            (folder / name).is_file() and (folder / name).stat().st_size > 0
            for name in names
        )
        digests = capture.get("image_sha256", {})
        checks[f"{label}_image_hashes_match"] = all(
            (folder / name).is_file() and digests.get(name) == sha256(folder / name)
            for name in names
        )
    return report, checks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    root = args.root
    run_path = root / "run.json"
    run = json.loads(run_path.read_text())
    all_checks = {
        "runner_completed": run.get("status") == "completed",
        "frozen_reference_inputs_unchanged": run.get("input_files_unchanged") is True,
    }
    reports = {}
    for context in CONTEXTS:
        report, checks = check_context(root, context, run)
        reports[context] = report
        all_checks.update({f"{context}.{name}": value for name, value in checks.items()})
    all_checks["shared_source_topology_matches"] = (
        reports["human"]["source_mesh"].get("topology_sha256")
        == reports["anthro"]["source_mesh"].get("topology_sha256")
    )
    for key in ("vertex_ids", "face_ids", "face_regions"):
        all_checks[f"shared_{key}_match"] = (
            reports["human"].get("metadata", {}).get(key)
            == reports["anthro"].get("metadata", {}).get(key)
        )
    result = {
        "status": "passed" if all(all_checks.values()) else "failed",
        "checks": all_checks,
        "symmetry_measurements": {
            context: report.get("symmetry") for context, report in reports.items()
        },
        "scope": "artifact integrity and source topology only; visual quality, tissue, binding and movement are not established",
    }
    (root / "checks.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True), flush=True)
    if result["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
