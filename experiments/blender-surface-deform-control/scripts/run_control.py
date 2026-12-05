"""Run the frozen, single-bind Blender Surface Deform comparison."""

import argparse
import hashlib
import importlib.util
import json
import math
import os
import signal
import subprocess
import sys
import time
import traceback
from collections import Counter, defaultdict
from pathlib import Path


PINNED_BLENDER = Path("/home/ben/.local/opt/blender-5.2.2-linux-x64/blender")
CACHE_ROOT = Path("/home/ben/.cache/creature-kernel/blender-surface-deform-control-20261005")
TIMEOUT_SECONDS = 1200
VIEWS = ("front", "side", "rear", "threequarter")
CONTROL_FILES = ("README.md", "scripts/run_control.py")
INPUT_FILES = (
    "baseline/baseline-state.json",
    "baseline/baseline-metrics.json",
    "baseline/baseline-enclosure.json",
    "baseline/run.json",
    "forward/forward-summary.json",
    "forward/run.json",
    "forward/human/shoulder_span/driver-result.json",
    "forward/human/shoulder_span/metrics.json",
    "forward/human/shoulder_span/glute-enclosure.json",
    "forward/human/glute_volume/driver-result.json",
    "forward/human/glute_volume/metrics.json",
    "forward/human/glute_volume/glute-enclosure.json",
    "forward/human/hip_flexion/driver-result.json",
    "forward/human/hip_flexion/metrics.json",
    "forward/human/hip_flexion/glute-enclosure.json",
    "forward/anthro/heldout_anthro/driver-result.json",
    "forward/anthro/heldout_anthro/metrics.json",
    "forward/anthro/heldout_anthro/glute-enclosure.json",
    "helpers/build_control.py",
    "renderer/render_scene.py",
    "renderer/run_blender.sh",
)
CASES = (
    ("human", "neutral"),
    ("human", "shoulder_span"),
    ("human", "glute_volume"),
    ("human", "hip_flexion"),
    ("anthro", "heldout_anthro"),
)
AREA_EPSILON_M2 = 1e-12


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True,
                                    allow_nan=False) + "\n")


def artifact_hashes(root):
    records = {}
    if not root.exists():
        return records
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        records[str(path.relative_to(root))] = {
            "sha256": sha256(path), "bytes": path.stat().st_size}
    return records


def captured_files(root, expected, manifest_name="manifest.json"):
    manifest_path = root / manifest_name
    if not manifest_path.is_file():
        raise FileNotFoundError(f"capture manifest is missing: {manifest_path}")
    manifest = json.loads(manifest_path.read_text())
    records = {row["relative_path"]: row for row in manifest.get("files", [])}
    if manifest.get("file_count") != len(expected) or set(records) != set(expected):
        raise ValueError(f"{manifest_name} does not list the exact frozen file set")
    paths = {}
    for relative in expected:
        path = root / relative
        if not path.is_file():
            raise FileNotFoundError(f"captured file is missing: {path}")
        record = records[relative]
        if path.stat().st_size != record.get("bytes") or sha256(path) != record.get("sha256"):
            raise ValueError(f"captured file hash/size mismatch: {relative}")
        expected_mode = record.get("frozen_mode_octal")
        if expected_mode:
            actual_mode = f"{path.stat().st_mode & 0o777:04o}"
            if actual_mode != expected_mode:
                raise ValueError(f"captured file mode mismatch for {relative}: {actual_mode}")
        paths[relative] = path
    return manifest, paths


def source_manifest(control_root):
    return captured_files(control_root, CONTROL_FILES, "source-manifest.json")


def input_manifest(inputs_root):
    manifest, paths = captured_files(inputs_root, INPUT_FILES)
    launcher = paths["renderer/run_blender.sh"]
    if launcher.stat().st_mode & 0o777 != 0o755:
        raise ValueError("captured Blender launcher must retain executable mode 0755")
    return manifest, paths


def verify_saved_cases(inputs_root, paths):
    baseline_run = json.loads(paths["baseline/run.json"].read_text())
    forward_run = json.loads(paths["forward/run.json"].read_text())
    if (baseline_run.get("status") != "completed"
            or baseline_run.get("phase") != "baseline"
            or baseline_run.get("inputs_unchanged") is not True):
        raise ValueError("frozen baseline-004 completion receipt is not successful")
    if (forward_run.get("status") != "completed"
            or forward_run.get("phase") != "forward"
            or forward_run.get("inputs_unchanged") is not True):
        raise ValueError("frozen forward-004 completion receipt is not successful")
    summary = json.loads(paths["forward/forward-summary.json"].read_text())
    if summary.get("all_cases_completed") is not True:
        raise ValueError("frozen forward-004 summary is incomplete")
    for context, case in CASES[1:]:
        prefix = f"forward/{context}/{case}/"
        metrics = json.loads(paths[prefix + "metrics.json"].read_text())
        if (metrics.get("context") != context or metrics.get("case") != case
                or metrics.get("topology_match") is not True):
            raise ValueError(f"frozen forward case is not topology-matched: {context}/{case}")


def owned_process(command, environment, log_path, timeout_seconds):
    started = time.monotonic()
    timed_out = False
    with log_path.open("w") as log:
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                                   env=environment, start_new_session=True)
        try:
            code = process.wait(timeout=timeout_seconds)
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                pass
            try:
                os.killpg(process.pid, 0)
            except ProcessLookupError:
                pass
            else:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            code = process.wait()
    return code, timed_out, time.monotonic() - started


def run_wrapper(args):
    control_root = args.control_root.resolve()
    inputs_root = args.inputs_root.resolve()
    output = args.output.resolve()
    if not output.is_relative_to(CACHE_ROOT) or output == CACHE_ROOT:
        raise ValueError(f"output must be a fresh child of {CACHE_ROOT}")
    if output.exists():
        raise FileExistsError(f"output path must be fresh: {output}")
    if not PINNED_BLENDER.is_file():
        raise FileNotFoundError(f"pinned Blender is missing: {PINNED_BLENDER}")
    output.mkdir(parents=True)

    source_before, source_paths = source_manifest(control_root)
    frozen_before, frozen_paths = input_manifest(inputs_root)
    verify_saved_cases(inputs_root, frozen_paths)
    child = [str(frozen_paths["renderer/run_blender.sh"]),
             str(source_paths["scripts/run_control.py"]), "--worker",
             "--control-root", str(control_root),
             "--inputs-root", str(inputs_root), "--output", str(output)]
    environment = os.environ.copy()
    environment["PATH"] = f"{PINNED_BLENDER.parent}:{environment.get('PATH', '')}"
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment["OMP_NUM_THREADS"] = "2"
    environment["OPENBLAS_NUM_THREADS"] = "2"
    started_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    code, timed_out, elapsed = owned_process(child, environment,
                                             output / "launcher.log", TIMEOUT_SECONDS)
    source_after, _ = source_manifest(control_root)
    frozen_after, _ = input_manifest(inputs_root)
    unchanged = (source_before.get("files") == source_after.get("files")
                 and frozen_before.get("files") == frozen_after.get("files"))
    status = "completed" if code == 0 and not timed_out and unchanged else "failed"
    write_json(output / "run.json", {
        "experiment": "blender-surface-deform-control",
        "phase": "single-bind-five-case-comparison",
        "status": status,
        "exit_code": code,
        "timed_out": timed_out,
        "timeout_seconds": TIMEOUT_SECONDS,
        "elapsed_seconds": elapsed,
        "started_utc": started_utc,
        "control_root": str(control_root),
        "inputs_root": str(inputs_root),
        "source_manifest_sha256": sha256(control_root / "source-manifest.json"),
        "inputs_manifest_sha256": sha256(inputs_root / "manifest.json"),
        "source_unchanged": source_before.get("files") == source_after.get("files"),
        "inputs_unchanged": frozen_before.get("files") == frozen_after.get("files"),
        "artifact_hashes": artifact_hashes(output),
    })
    print(json.dumps({"status": status, "exit_code": code,
                      "timed_out": timed_out, "elapsed_seconds": elapsed,
                      "inputs_unchanged": unchanged}, sort_keys=True))
    return 0 if status == "completed" else 1


def vec_sub(a, b):
    return [float(a[i]) - float(b[i]) for i in range(3)]


def vec_cross(a, b):
    return [a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0]]


def vec_dot(a, b):
    return sum(float(a[i]) * float(b[i]) for i in range(3))


def vec_length(v):
    return math.sqrt(vec_dot(v, v))


def face_normal(points, face):
    normal = [0.0, 0.0, 0.0]
    for index, current in enumerate(face):
        first = points[current]
        second = points[face[(index + 1) % len(face)]]
        cross = vec_cross(first, second)
        for axis in range(3):
            normal[axis] += cross[axis]
    return normal


def duplicate_coordinate_count(points):
    return len(points) - len({tuple(float(value) for value in point) for point in points})


def checked_mesh_report(helper, points, faces, label):
    report = helper.mesh_report(points, faces)
    report["duplicate_coordinate_vertex_count"] = duplicate_coordinate_count(points)
    report["duplicate_policy"] = "exact-equal-coordinate tuples; no weld or repair"
    report["scope"] = label
    return report


def face_owner_labels(faces, ownership):
    labels = []
    for face in faces:
        counts = Counter(ownership[index]["segment_id"] for index in face)
        labels.append(min(counts, key=lambda name: (-counts[name], name)))
    return labels


def normal_diagnostics(baseline_points, current_points, faces, owner_labels):
    collapsed_by_owner = Counter()
    reversed_by_owner = Counter()
    counts_by_owner = Counter()
    for face_index, face in enumerate(faces):
        owner = owner_labels[face_index]
        counts_by_owner[owner] += 1
        before = face_normal(baseline_points, face)
        after = face_normal(current_points, face)
        if vec_length(after) <= 2.0 * AREA_EPSILON_M2:
            collapsed_by_owner[owner] += 1
        elif vec_dot(before, after) < 0.0:
            reversed_by_owner[owner] += 1
    return {
        "collapsed_face_count": sum(collapsed_by_owner.values()),
        "reversed_face_count": sum(reversed_by_owner.values()),
        "by_frozen_reference_owner": {
            owner: {"face_count": counts_by_owner[owner],
                    "collapsed_face_count": collapsed_by_owner[owner],
                    "reversed_face_count": reversed_by_owner[owner]}
            for owner in sorted(counts_by_owner)},
        "scope": "source-polygon normal comparison to neutral raw borrowed surface; diagnostic only",
    }


def load_json(path):
    return json.loads(Path(path).read_text())


def import_file_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load captured helper: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def blender_args():
    if "--" not in sys.argv:
        raise ValueError("Blender worker arguments require the launcher '--' separator")
    values = sys.argv[sys.argv.index("--") + 1:]
    parser = argparse.ArgumentParser()
    parser.add_argument("--worker", action="store_true", required=True)
    parser.add_argument("--control-root", type=Path, required=True)
    parser.add_argument("--inputs-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args(values)


def exact_identity(obj):
    return {
        "location": [float(value) for value in obj.location],
        "rotation_euler": [float(value) for value in obj.rotation_euler],
        "scale": [float(value) for value in obj.scale],
        "is_identity": (all(float(value) == 0.0 for value in obj.location)
                        and all(float(value) == 0.0 for value in obj.rotation_euler)
                        and all(float(value) == 1.0 for value in obj.scale)),
    }


def evaluated_mesh_data(obj, bpy):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        points = [[float(value) for value in vertex.co] for vertex in mesh.vertices]
        faces = [list(poly.vertices) for poly in mesh.polygons]
    finally:
        evaluated.to_mesh_clear()
    return points, faces


def set_target_points(mesh, points):
    if len(mesh.vertices) != len(points):
        raise ValueError("driver target vertex count changed; refusing to rebind")
    for index, point in enumerate(points):
        if len(point) != 3 or not all(math.isfinite(float(value)) for value in point):
            raise ValueError(f"nonfinite or malformed driver coordinate at vertex {index}")
        mesh.vertices[index].co = tuple(float(value) for value in point)
    mesh.update()


def mesh_integer_attribute(mesh, name, domain, values):
    attribute = mesh.attributes.new(name=name, type="INT", domain=domain)
    if len(attribute.data) != len(values):
        raise ValueError(f"mesh attribute size mismatch for {name}")
    for index, value in enumerate(values):
        attribute.data[index].value = int(value)


def materialize_mesh(bpy, scene, name, points, faces):
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(points, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj


def require_exact_list(actual, expected, label):
    if actual != expected:
        raise ValueError(f"frozen topology/semantic IDs drifted in {label}")


def read_cases(paths, baseline_state, baseline_metrics):
    driver_fields = ("faces", "vertex_ids", "face_ids", "face_regions", "region_names")
    cases = [{"context": "human", "case": "neutral",
              "driver_vertices": baseline_state["driver_vertices"],
              "glute_samples": load_json(paths["baseline/baseline-enclosure.json"])["samples"],
              "metrics": baseline_metrics}]
    for context, case in CASES[1:]:
        prefix = f"forward/{context}/{case}/"
        result = load_json(paths[prefix + "driver-result.json"])
        metrics = load_json(paths[prefix + "metrics.json"])
        if metrics["driver_calibration"] != baseline_metrics["driver_calibration"]:
            raise ValueError(f"driver calibration changed in {context}/{case}")
        skin = result["skin"]
        for field in driver_fields:
            require_exact_list(skin[field], baseline_state["driver_" + field],
                               f"{context}/{case} skin.{field}")
        enclosure = load_json(paths[prefix + "glute-enclosure.json"])
        cases.append({"context": context, "case": case,
                      "driver_vertices": skin["vertices"],
                      "glute_samples": enclosure["samples"],
                      "metrics": metrics})
    return cases


def nearest_surface_record(tree, sample, Vector):
    nearest = tree.find_nearest(Vector(sample["point"])) if tree is not None else None
    if nearest is None or nearest[0] is None:
        return {"nearest_surface": None, "nearest_surface_distance_m": None,
                "nearest_surface_normal": None, "nearest_surface_polygon_index": None}
    location, normal, polygon_index, distance = nearest
    return {
        "nearest_surface": [float(value) for value in location],
        "nearest_surface_distance_m": float(distance),
        "nearest_surface_normal": [float(value) for value in normal.normalized()],
        "nearest_surface_polygon_index": int(polygon_index),
        "nearest_distance_scope": "unsigned distance diagnostic; does not replace ray parity",
    }


def run_blender_worker(args):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    control_root = args.control_root.resolve()
    inputs_root = args.inputs_root.resolve()
    output = args.output.resolve()
    _, _ = source_manifest(control_root)
    _, paths = input_manifest(inputs_root)
    verify_saved_cases(inputs_root, paths)

    baseline_state = load_json(paths["baseline/baseline-state.json"])
    baseline_metrics = load_json(paths["baseline/baseline-metrics.json"])
    reference_points = baseline_state["reference_vertices"]
    reference_faces = baseline_state["reference_faces"]
    reference_vertex_ids = baseline_state["reference_vertex_ids"]
    reference_face_ids = baseline_state["reference_face_ids"]
    driver_points = baseline_state["driver_vertices"]
    driver_triangles = baseline_state["driver_triangles"]
    driver_triangle_ids = baseline_state["driver_triangle_ids"]
    driver_triangle_regions = baseline_state["driver_triangle_regions"]
    ownership = baseline_state["ownership"]
    if len(reference_points) != len(reference_vertex_ids) or len(reference_faces) != len(reference_face_ids):
        raise ValueError("frozen borrowed reference IDs do not match its vertex/polygon arrays")
    if len(driver_points) != len(baseline_state["driver_vertex_ids"]):
        raise ValueError("frozen driver vertex IDs do not match its target points")
    if (len(driver_triangles) != len(driver_triangle_ids)
            or len(driver_triangles) != len(driver_triangle_regions)):
        raise ValueError("frozen driver triangle IDs/regions do not match target triangles")
    if len(ownership) != len(reference_points):
        raise ValueError("frozen ownership rows do not match borrowed reference vertices")
    if len(set(reference_vertex_ids)) != len(reference_vertex_ids):
        raise ValueError("borrowed reference vertex IDs are not unique")
    if len(set(reference_face_ids)) != len(reference_face_ids):
        raise ValueError("borrowed reference face IDs are not unique")

    helper = import_file_module("surface_deform_frozen_driver_helper",
                                paths["helpers/build_control.py"])
    source_quality = checked_mesh_report(helper, reference_points, reference_faces,
                                         "raw borrowed reference pre-bind")
    target_quality = checked_mesh_report(helper, driver_points, driver_triangles,
                                         "frozen triangulated driver target pre-bind")
    source_preconditions = bool(
        source_quality["finite_coordinates"]
        and not source_quality["invalid_face_indices"]
        and source_quality["degenerate_face_count"] == 0
        and source_quality["boundary_edge_count"] == 0
        and source_quality["nonmanifold_edge_count"] == 0
        and source_quality["connected_components"] == 1)
    if not source_preconditions:
        raise ValueError(f"borrowed source failed mesh preconditions: {source_quality}")
    if (not target_quality["valid_for_enclosure_parity"]
            or target_quality["duplicate_coordinate_vertex_count"]):
        raise ValueError(f"frozen driver target failed pre-bind mesh checks: {target_quality}")

    render_scene = import_file_module("surface_deform_frozen_renderer",
                                     paths["renderer/render_scene.py"])
    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = render_scene.configure_scene(scene=scene, width=720, height=960)
    source = materialize_mesh(bpy, scene, "BorrowedReference_SurfaceDeform",
                              reference_points, reference_faces)
    target = materialize_mesh(bpy, scene, "FrozenDriver_TriangulatedTarget",
                              driver_points, driver_triangles)
    mesh_integer_attribute(source.data, "reference_source_vertex_index", "POINT",
                           range(len(reference_points)))
    mesh_integer_attribute(source.data, "reference_source_face_index", "FACE",
                           range(len(reference_faces)))
    mesh_integer_attribute(target.data, "frozen_driver_vertex_index", "POINT",
                           range(len(driver_points)))
    mesh_integer_attribute(target.data, "frozen_driver_triangle_index", "FACE",
                           range(len(driver_triangles)))
    target.hide_render = True
    clay = bpy.data.materials.get("CKTrial_NeutralClay")
    if clay is None:
        raise RuntimeError("captured renderer did not configure its neutral clay material")
    source.data.materials.append(clay)
    if not exact_identity(source)["is_identity"] or not exact_identity(target)["is_identity"]:
        raise ValueError("source and target object transforms must be identity")
    if len(source.vertex_groups) != 0:
        raise ValueError("borrowed source unexpectedly has vertex groups")

    deform = source.modifiers.new("Frozen_Surface_Deform", "SURFACE_DEFORM")
    deform.target = target
    deform.falloff = 4.0
    deform.strength = 1.0
    deform.use_sparse_bind = False
    deform.vertex_group = ""
    bpy.context.view_layer.objects.active = source
    source.select_set(True)
    target.select_set(False)
    bind_result = bpy.ops.object.surfacedeform_bind(modifier=deform.name)
    if "FINISHED" not in bind_result or not deform.is_bound:
        raise RuntimeError(f"Surface Deform bind did not finish: {sorted(bind_result)}")

    neutral_raw, neutral_faces = evaluated_mesh_data(source, bpy)
    if neutral_faces != reference_faces or len(neutral_raw) != len(reference_points):
        raise ValueError("raw neutral Surface Deform output changed source connectivity")
    identity_error = max(math.dist(a, b) for a, b in zip(neutral_raw, reference_points))
    if identity_error > 1e-6:
        raise RuntimeError(f"raw neutral identity error {identity_error:.9g} m exceeds 1e-6 m")

    display = source.modifiers.new("Display_Subdivision_Level_1", "SUBSURF")
    display.subdivision_type = "CATMULL_CLARK"
    display.levels = 1
    display.render_levels = 1
    owner_labels = face_owner_labels(reference_faces, ownership)
    cases = read_cases(paths, baseline_state, baseline_metrics)
    baseline_points = neutral_raw
    worker_receipt = {
        "status": "running",
        "modifier": {"type": deform.type, "falloff": float(deform.falloff),
                     "strength": float(deform.strength),
                     "sparse_bind": bool(deform.use_sparse_bind),
                     "vertex_group": deform.vertex_group or None,
                     "bind_count": 1, "is_bound": bool(deform.is_bound)},
        "source_transform": exact_identity(source),
        "target_transform": exact_identity(target),
        "source_mesh_quality_before_bind": source_quality,
        "target_triangle_mesh_quality_before_bind": target_quality,
        "neutral_raw_identity_max_error_m": identity_error,
        "source_vertex_count": len(reference_points),
        "source_polygon_count": len(reference_faces),
        "source_vertex_ids_sha256": hashlib.sha256(
            json.dumps(reference_vertex_ids, separators=(",", ":")).encode()).hexdigest(),
        "source_face_ids_sha256": hashlib.sha256(
            json.dumps(reference_face_ids, separators=(",", ":")).encode()).hexdigest(),
        "driver_triangle_ids_sha256": hashlib.sha256(
            json.dumps(driver_triangle_ids, separators=(",", ":")).encode()).hexdigest(),
        "driver_triangle_regions_sha256": hashlib.sha256(
            json.dumps(driver_triangle_regions, separators=(",", ":")).encode()).hexdigest(),
        "baseline_enclosure_compatibility": "failed" if any(
            sample.get("state") != "inside"
            for sample in load_json(paths["baseline/baseline-enclosure.json"])["samples"])
            else "sampled-inside-only",
        "cases": [],
    }
    (output / "blender-output").mkdir(parents=True, exist_ok=True)
    write_json(output / "blender-output/worker-state.json", worker_receipt)

    for case_row in cases:
        context = case_row["context"]
        case = case_row["case"]
        case_name = f"{context}-{case}"
        case_dir = output / "blender-output" / context / case
        case_dir.mkdir(parents=True, exist_ok=False)
        target_pointer_before = target.as_pointer()
        set_target_points(target.data, case_row["driver_vertices"])
        if target.as_pointer() != target_pointer_before or not deform.is_bound:
            raise RuntimeError("the bound target object changed or lost its bind state")

        display.show_viewport = False
        display.show_render = False
        raw_points, raw_faces = evaluated_mesh_data(source, bpy)
        if raw_faces != reference_faces or len(raw_points) != len(reference_points):
            raise RuntimeError(f"raw source topology drifted in {context}/{case}")
        if any(not math.isfinite(value) for point in raw_points for value in point):
            raise RuntimeError(f"Surface Deform emitted nonfinite raw points in {context}/{case}")
        source_quality_now = checked_mesh_report(helper, raw_points, raw_faces,
                                                 "raw deformed reference")
        normal_report = normal_diagnostics(baseline_points, raw_points,
                                           reference_faces, owner_labels)
        write_json(case_dir / "raw-deformed-vertices.json", {
            "context": context, "case": case,
            "source_vertex_ids": reference_vertex_ids,
            "vertices": raw_points,
            "connectivity_source": "baseline/baseline-state.json#reference_faces",
        })
        display.show_viewport = True
        display.show_render = True
        bpy.context.view_layer.update()
        evaluated_points, evaluated_faces = evaluated_mesh_data(source, bpy)
        helper_quality = helper.mesh_report(evaluated_points, evaluated_faces)
        evaluated_quality = checked_mesh_report(helper, evaluated_points, evaluated_faces,
                                                "evaluated level-one reference")
        tree = helper.build_skin_bvhs(evaluated_points, evaluated_faces, BVHTree, Vector)
        parity_samples = []
        for sample in case_row["glute_samples"]:
            parity = helper.classify_enclosure(sample["point"], tree, helper_quality,
                                               Vector, evaluated_points, evaluated_faces)
            nearest = nearest_surface_record(tree, sample, Vector)
            parity_samples.append({**sample, **parity, **nearest})
        parity_counts = {state: sum(row["state"] == state for row in parity_samples)
                         for state in ("inside", "outside", "ambiguous")}
        write_json(case_dir / "enclosure.json", {
            "context": context, "case": case,
            "sample_count": len(parity_samples), "counts": parity_counts,
            "samples": parity_samples,
            "nearest_distance_is_diagnostic_only": True,
            "parity_helper": "captured reference-driver source-004 helper",
            "skin_quality": helper_quality,
            "evaluated_surface_quality": evaluated_quality,
        })

        image_paths = {}
        for view in VIEWS:
            image = case_dir / f"surface-deform-{case_name}-{view}.png"
            render_scene.render_view(str(image), view, width=720, height=960, scene=scene)
            image_paths[view] = str(image)

        case_record = {
            "context": context, "case": case,
            "target_object_same_as_initial_bind": True,
            "target_topology_updated": False,
            "target_coordinates_updated_only": True,
            "target_driver_quality": checked_mesh_report(
                helper, case_row["driver_vertices"], driver_triangles,
                "case driver target with frozen triangle topology"),
            "raw_source_quality_after_deform": source_quality_now,
            "source_face_normal_diagnostics": normal_report,
            "evaluated_subdivision_level": 1,
            "evaluated_surface_quality": evaluated_quality,
            "glute_enclosure_counts": parity_counts,
            "images": image_paths,
        }
        write_json(case_dir / "metrics.json", case_record)
        worker_receipt["cases"].append(case_record)
        worker_receipt["status"] = "running"
        write_json(output / "blender-output/worker-state.json", worker_receipt)
        print(f"SURFACE_DEFORM_CASE_COMPLETE {context}/{case} "
              f"parity={parity_counts} normal_reversed={normal_report['reversed_face_count']} "
              f"normal_collapsed={normal_report['collapsed_face_count']}", flush=True)

    worker_receipt["status"] = "completed"
    worker_receipt["all_five_cases_completed"] = len(worker_receipt["cases"]) == 5
    write_json(output / "blender-output/worker-state.json", worker_receipt)
    write_json(output / "blender-output/summary.json", {
        "status": worker_receipt["status"],
        "all_five_cases_completed": worker_receipt["all_five_cases_completed"],
        "neutral_identity_max_error_m": identity_error,
        "baseline_layer_compatibility": worker_receipt["baseline_enclosure_compatibility"],
        "case_parity_counts": {
            f"{row['context']}/{row['case']}": row["glute_enclosure_counts"]
            for row in worker_receipt["cases"]},
        "scope": "built-in whole-stack control only; not interpolation-only, anatomy, or tissue proof",
    })


def worker_entry(args):
    try:
        run_blender_worker(args)
    except Exception:
        args.output.mkdir(parents=True, exist_ok=True)
        failure = args.output / "blender-output/failure.json"
        failure.parent.mkdir(parents=True, exist_ok=True)
        write_json(failure, {
            "status": "failed", "traceback": traceback.format_exc()})
        raise


def main():
    if "--" in sys.argv and "--worker" in sys.argv[sys.argv.index("--") + 1:]:
        worker_entry(blender_args())
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control-root", type=Path, required=True,
                        help="frozen source-001 directory")
    parser.add_argument("--inputs-root", type=Path, required=True,
                        help="frozen-inputs-001 directory")
    parser.add_argument("--output", type=Path, required=True,
                        help="fresh output directory beneath the experiment cache")
    return run_wrapper(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
