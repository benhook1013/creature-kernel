"""Render saved Surface Deform outputs with the matched smooth clay setup."""

import argparse
import hashlib
import json
import os
import signal
import struct
import subprocess
import sys
import time
from pathlib import Path


CACHE = Path("/home/ben/.cache/creature-kernel/blender-surface-deform-control-20261005")
BLENDER = Path("/home/ben/.local/opt/blender-5.2.2-linux-x64/blender")
TIMEOUT = 1200
VIEWS = ("front", "side", "rear", "threequarter")
CASES = (
    ("human", "neutral"),
    ("human", "shoulder_span"),
    ("human", "glute_volume"),
    ("human", "hip_flexion"),
    ("anthro", "heldout_anthro"),
)
INPUTS = (
    "reference/baseline-state.json",
    "reference/run-002.json",
    "reference/human/neutral/raw-deformed-vertices.json",
    "reference/human/shoulder_span/raw-deformed-vertices.json",
    "reference/human/glute_volume/raw-deformed-vertices.json",
    "reference/human/hip_flexion/raw-deformed-vertices.json",
    "reference/anthro/heldout_anthro/raw-deformed-vertices.json",
    "renderer/render_scene.py",
    "renderer/run_blender.sh",
)


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text())


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True,
                                    allow_nan=False) + "\n")


def verify_inputs(root):
    manifest_path = root / "manifest.json"
    manifest = read_json(manifest_path)
    rows = {row["relative_path"]: row for row in manifest.get("files", [])}
    if manifest.get("file_count") != len(INPUTS) or set(rows) != set(INPUTS):
        raise ValueError("presentation input manifest has the wrong file set")
    paths = {}
    for relative in INPUTS:
        path = root / relative
        row = rows[relative]
        mode = f"{path.stat().st_mode & 0o777:04o}"
        if (not path.is_file() or path.stat().st_size != row["bytes"]
                or sha256(path) != row["sha256"]
                or mode != row["frozen_mode_octal"]):
            raise ValueError(f"presentation input changed: {relative}")
        paths[relative] = path
    if paths["renderer/run_blender.sh"].stat().st_mode & 0o777 != 0o755:
        raise ValueError("captured renderer launcher must be mode 0755")
    return manifest, paths


def image_records(output):
    records = {}
    for path in sorted(output.rglob("*.png")):
        raw = path.read_bytes()
        if raw[:8] != b"\x89PNG\r\n\x1a\n":
            raise ValueError(f"invalid PNG signature: {path}")
        width, height = struct.unpack(">II", raw[16:24])
        records[str(path.relative_to(output))] = {
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "width": width, "height": height,
        }
    return records


def worker(args):
    import bpy
    from importlib.util import module_from_spec, spec_from_file_location

    baseline = read_json(args.inputs_root / "reference/baseline-state.json")
    faces = baseline["reference_faces"]
    vertex_ids = baseline["reference_vertex_ids"]
    renderer_path = args.inputs_root / "renderer/render_scene.py"
    module_spec = spec_from_file_location("presentation_renderer", renderer_path)
    renderer = module_from_spec(module_spec)
    module_spec.loader.exec_module(renderer)
    scene = bpy.context.scene
    results = []

    for context, case in CASES:
        raw_path = (args.inputs_root / "reference" / context / case /
                    "raw-deformed-vertices.json")
        saved = read_json(raw_path)
        if saved.get("context") != context or saved.get("case") != case:
            raise ValueError(f"saved mesh case identity mismatch: {context}/{case}")
        if saved.get("source_vertex_ids") != vertex_ids:
            raise ValueError(f"saved source vertex IDs changed: {context}/{case}")
        points = saved.get("vertices")
        if len(points) != len(vertex_ids):
            raise ValueError(f"saved vertex count changed: {context}/{case}")

        for obj in list(bpy.data.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        scene = renderer.configure_scene(scene=scene, width=720, height=960)
        mesh = bpy.data.meshes.new(f"SavedSurfaceDeform_{context}_{case}")
        mesh.from_pydata(points, [], faces)
        mesh.update()
        expected_points = [struct.unpack("3f", struct.pack("3f", *point))
                           for point in points]
        actual_points = [tuple(vertex.co) for vertex in mesh.vertices]
        actual_faces = [tuple(polygon.vertices) for polygon in mesh.polygons]
        if actual_points != expected_points or actual_faces != [tuple(face) for face in faces]:
            raise ValueError(f"mesh materialization changed saved coordinates/topology: {context}/{case}")
        for polygon in mesh.polygons:
            polygon.use_smooth = True
        body = bpy.data.objects.new(mesh.name, mesh)
        scene.collection.objects.link(body)
        clay = bpy.data.materials.get("CKTrial_NeutralClay")
        if clay is None:
            raise RuntimeError("captured renderer did not create neutral clay")
        mesh.materials.append(clay)
        subdivision = body.modifiers.new("Display_Subdivision_Level_1", "SUBSURF")
        subdivision.subdivision_type = "CATMULL_CLARK"
        subdivision.levels = 1
        subdivision.render_levels = 1

        case_dir = args.output / context / case
        case_dir.mkdir(parents=True, exist_ok=False)
        images = {}
        for view in VIEWS:
            path = case_dir / f"smooth-surface-deform-{context}-{case}-{view}.png"
            renderer.render_view(path, view, overlay=False, width=720,
                                 height=960, scene=scene)
            images[view] = str(path)
        results.append({"context": context, "case": case,
                        "source_vertex_count": len(points),
                        "source_polygon_count": len(faces),
                        "smooth_polygons": len(mesh.polygons),
                        "subdivision_level": 1, "images": images})

    write_json(args.output / "presentation.json", {
        "status": "completed", "source": "saved raw-deformed vertices only",
        "raw_saved_coordinates_modified": False,
        "surface_deform_rebound": False,
        "smooth_polygon_shading": True, "cases": results,
    })


def blender_args():
    if "--" not in sys.argv:
        raise ValueError("Blender worker arguments must follow '--'")
    parser = argparse.ArgumentParser()
    parser.add_argument("--worker", action="store_true", required=True)
    parser.add_argument("--inputs-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:])


def owned_process(command, environment, log_path):
    started = time.monotonic()
    timed_out = False
    with log_path.open("w") as log:
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                                   env=environment, start_new_session=True)
        try:
            code = process.wait(timeout=TIMEOUT)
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--inputs-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source_root = args.source_root.resolve()
    inputs_root = args.inputs_root.resolve()
    output = args.output.resolve()
    if not output.is_relative_to(CACHE) or output == CACHE or output.exists():
        raise ValueError("output must be a fresh child of the presentation cache")
    if not BLENDER.is_file():
        raise FileNotFoundError(BLENDER)
    source_manifest = read_json(source_root / "source-manifest.json")
    script_path = source_root / "scripts/render_smooth.py"
    source_rows = {row["relative_path"]: row for row in source_manifest["files"]}
    if (source_manifest.get("file_count") != 1
            or set(source_rows) != {"scripts/render_smooth.py"}):
        raise ValueError("presentation source manifest has the wrong file set")
    source_row = source_rows["scripts/render_smooth.py"]
    if sha256(script_path) != source_row["sha256"]:
        raise ValueError("captured presentation script hash mismatch")
    frozen_before, paths = verify_inputs(inputs_root)
    prior_run = read_json(paths["reference/run-002.json"])
    if (prior_run.get("status") != "completed"
            or prior_run.get("inputs_unchanged") is not True):
        raise ValueError("saved Surface Deform run-002 is not complete and unchanged")
    output.mkdir(parents=True)
    command = [str(paths["renderer/run_blender.sh"]), str(script_path),
               "--worker", "--inputs-root", str(inputs_root),
               "--output", str(output)]
    environment = os.environ.copy()
    environment["PATH"] = f"{BLENDER.parent}:{environment.get('PATH', '')}"
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment["OMP_NUM_THREADS"] = "2"
    environment["OPENBLAS_NUM_THREADS"] = "2"
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    code, timed_out, elapsed = owned_process(command, environment,
                                              output / "launcher.log")
    frozen_after, _ = verify_inputs(inputs_root)
    unchanged = frozen_before["files"] == frozen_after["files"]
    images = image_records(output)
    status = "completed" if code == 0 and not timed_out and unchanged and len(images) == 20 else "failed"
    write_json(output / "run.json", {
        "status": status, "exit_code": code, "timed_out": timed_out,
        "timeout_seconds": TIMEOUT, "elapsed_seconds": elapsed,
        "started_utc": started, "source_manifest_sha256": sha256(source_root / "source-manifest.json"),
        "inputs_manifest_sha256": sha256(inputs_root / "manifest.json"),
        "inputs_unchanged": unchanged, "images": images,
    })
    print(json.dumps({"status": status, "exit_code": code,
                      "elapsed_seconds": elapsed, "image_count": len(images),
                      "inputs_unchanged": unchanged}, sort_keys=True))
    return 0 if status == "completed" else 1


if "--" in sys.argv and "--worker" in sys.argv[sys.argv.index("--") + 1:]:
    worker(blender_args())
elif __name__ == "__main__":
    raise SystemExit(main())
