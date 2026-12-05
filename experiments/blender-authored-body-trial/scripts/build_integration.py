"""Compile a frozen authored reference or generate one recipe-only case.

The repeat mode is intentionally standard-library only and does not launch
Blender or reopen an authored scene.
"""
import argparse
import copy
import hashlib
import json
import math
import sys
import time
from pathlib import Path


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
CONSTRUCTION = REPO / "experiments/blender-construction-trial/scripts"

CASE_NAMES = (
    "baseline", "shoulder_spread", "hip_spread", "fullness",
    "combined_pose", "midpoint_pose", "heldout_rest", "heldout_pose",
)
RENDER_VIEWS = {
    "baseline": ("front", "side", "rear", "threequarter"),
    "shoulder_spread": ("front", "side"),
    "hip_spread": ("front", "side"),
    "fullness": ("front", "side"),
    "combined_pose": ("front", "side", "rear", "threequarter"),
    "midpoint_pose": ("front", "side"),
    "heldout_rest": ("front", "side"),
    "heldout_pose": ("front", "side", "rear", "threequarter"),
}


def write_json(path, value):
    path = Path(path)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")


def canonical_hash(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def case_inputs(core, case):
    if case not in CASE_NAMES:
        raise ValueError(f"unknown generation case {case!r}")
    inputs = core.default_inputs()
    inputs = json.loads(json.dumps(inputs))
    structure = inputs["structure"]
    tissue = inputs["tissue"]
    pose = inputs["pose"]
    combined = {
        "side": "L", "shoulder_abduction": 20.0, "elbow_flexion": 15.0,
        "hip_flexion": 25.0, "knee_flexion": 15.0,
    }
    if case == "shoulder_spread":
        structure["shoulder_spread"] = 0.012
    elif case == "hip_spread":
        structure["hip_spread"] = 0.010
    elif case == "fullness":
        tissue["fullness"] = 1.12
    elif case == "combined_pose":
        pose.update(combined)
    elif case == "midpoint_pose":
        pose.update({"side": "L", "shoulder_abduction": 10.0,
                     "elbow_flexion": 7.5, "hip_flexion": 12.5,
                     "knee_flexion": 7.5})
    elif case in ("heldout_rest", "heldout_pose"):
        structure.update({"shoulder_spread": -0.009, "hip_spread": 0.013,
                          "limb_length_scale": 1.055})
        tissue["fullness"] = 0.92
        if case == "heldout_pose":
            pose.update(combined)
    return inputs


def load_core():
    sys.path.insert(0, str(HERE))
    import integrate_body
    return integrate_body


def run_repeat(recipe_path, output_path):
    core = load_core()
    recipe = json.loads(Path(recipe_path).read_text())
    first = core.generate_envelope(copy.deepcopy(recipe), core.default_inputs())
    second = core.generate_envelope(copy.deepcopy(recipe), core.default_inputs())
    first_hash = canonical_hash(first)
    second_hash = canonical_hash(second)
    write_json(output_path, {
        "context": recipe.get("context"),
        "recipe_sha256": core.recipe_digest(recipe),
        "calls_same_process": True,
        "python_executable": sys.executable,
        "python_version": sys.version,
        "result_sha256": first_hash,
        "repeat_result_sha256": second_hash,
        "same_environment_exact": first == second and first_hash == second_hash,
        "result": first,
        "repeat_result": second,
    })


def run_compile(context, reference_blend, metrics_path, output_dir):
    import bpy

    core = load_core()
    bpy.ops.wm.open_mainfile(filepath=str(reference_blend))
    body = bpy.data.objects.get(f"AuthoredBody_{context}")
    if body is None or body.type != "MESH":
        raise ValueError(f"saved authored reference lacks mesh AuthoredBody_{context}")
    report = json.loads(Path(metrics_path).read_text())
    metadata = report["metadata"]
    landmarks = report["landmarks"]
    recipe = core.compile_reference(body, metadata, landmarks, context)
    recipe_hash = core.recipe_digest(recipe)
    if recipe.get("recipe_sha256") not in (None, recipe_hash):
        raise ValueError("compiled recipe digest disagrees with core digest")
    write_json(output_dir / "reference-recipe.json", recipe)
    write_json(output_dir / "compile.json", {
        "context": context,
        "reference_blend": str(reference_blend),
        "reference_metrics": str(metrics_path),
        "reference_cage_vertices": len(body.data.vertices),
        "reference_cage_faces": len(body.data.polygons),
        "recipe_sha256": recipe_hash,
        "recipe_only_generation": True,
    })


def run_generate(context, case, recipe_path, output_dir):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)

    core = load_core()
    recipe = json.loads(Path(recipe_path).read_text())
    inputs = case_inputs(core, case)
    started = time.monotonic()
    result = core.generate_envelope(recipe, inputs)
    skin = core.build_skin(result)
    if skin is None or skin.type != "MESH":
        raise TypeError("build_skin must return one Blender mesh object")

    sys.path.insert(0, str(HERE))
    sys.path.insert(0, str(CONSTRUCTION))
    import build_trial as authored
    import render_scene

    cage_report = authored.mesh_diagnostics(skin.data)
    cage_topology_hash = authored.topology_hash(skin.data)
    def evaluate_object(obj, diagnostics=False):
        obj_eval = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh_eval = obj_eval.to_mesh()
        try:
            report = authored.mesh_diagnostics(mesh_eval) if diagnostics else None
            topology = authored.topology_hash(mesh_eval)
            points = [list(vertex.co) for vertex in mesh_eval.vertices]
            faces = [list(poly.vertices) for poly in mesh_eval.polygons]
            if any(not math.isfinite(float(c)) for point in points for c in point):
                raise ValueError("evaluated skin contains non-finite coordinates")
            return report, topology, points, faces
        finally:
            obj_eval.to_mesh_clear()

    evaluated_report, evaluated_topology_hash, evaluated_points, evaluated_faces = evaluate_object(
        skin, diagnostics=True
    )
    rest_mesh = bpy.data.meshes.new(f"RestEnvelope_{context}_{case}")
    rest_mesh.from_pydata(result["rest_envelope"], [], result["faces"])
    rest_mesh.update()
    rest_object = bpy.data.objects.new(f"RestEnvelope_{context}_{case}", rest_mesh)
    bpy.context.scene.collection.objects.link(rest_object)
    rest_subdivision = rest_object.modifiers.new("Generated envelope subdivision", "SUBSURF")
    rest_subdivision.subdivision_type = "CATMULL_CLARK"
    rest_subdivision.levels = rest_subdivision.render_levels = 2
    rest_report, rest_topology_hash, rest_evaluated_points, rest_evaluated_faces = evaluate_object(
        rest_object, diagnostics=True
    )
    bpy.data.objects.remove(rest_object, do_unlink=True)
    bpy.data.meshes.remove(rest_mesh)
    source_attributes = {
        name: [item.value for item in skin.data.attributes[name].data]
        for name in ("authored_vertex", "authored_face", "authored_region")
    }
    modifiers = [{"name": mod.name, "type": mod.type,
                  "levels": getattr(mod, "levels", None),
                  "render_levels": getattr(mod, "render_levels", None)}
                 for mod in skin.modifiers]
    skin_points = [list(v.co) for v in skin.data.vertices]
    if any(not math.isfinite(float(c)) for point in skin_points for c in point):
        raise ValueError("generated skin contains non-finite source-cage coordinates")
    render_scene.configure_scene()
    images = []
    digests = {}
    for view in RENDER_VIEWS[case]:
        path = output_dir / f"{case}-{view}.png"
        render_scene.render_view(str(path), view, width=540, height=720)
        images.append(path.name)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        digests[path.name] = digest

    blend_path = output_dir / "skin.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    recipe_hash = core.recipe_digest(recipe)
    result_hash = canonical_hash(result)
    write_json(output_dir / "inputs.json", inputs)
    write_json(output_dir / "result.json", result)
    write_json(output_dir / "metrics.json", {
        "context": context,
        "case": case,
        "scope": "experimental causal-generation case; no collision or biological claim",
        "recipe_sha256": recipe_hash,
        "result_sha256": result_hash,
        "elapsed_seconds": time.monotonic() - started,
        "blender_version": bpy.app.version_string,
        "source_cage": {
            "mesh": cage_report,
            "topology_sha256": cage_topology_hash,
            "source_points": skin_points,
        },
        "evaluated_skin": {
            "mesh": evaluated_report,
            "topology_sha256": evaluated_topology_hash,
            "points": evaluated_points,
            "faces": evaluated_faces,
            "rest_mesh": rest_report,
            "rest_topology_sha256": rest_topology_hash,
            "rest_points": rest_evaluated_points,
            "rest_faces": rest_evaluated_faces,
        },
        "skin_faces": [list(poly.vertices) for poly in skin.data.polygons],
        "skin_source_attributes": source_attributes,
        "subdivision_modifiers": modifiers,
        "images": images,
        "image_sha256": digests,
        "skin_blend": {"path": blend_path.name,
                        "sha256": hashlib.sha256(blend_path.read_bytes()).hexdigest()},
    })
    print("INTEGRATION_CASE " + json.dumps({
        "context": context, "case": case, "recipe_sha256": recipe_hash,
        "result_sha256": result_hash, "source_cage": cage_report,
        "evaluated_skin": evaluated_report,
        "images": images,
    }, separators=(",", ":")), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("compile", "generate", "repeat"), required=True)
    parser.add_argument("--context", choices=("human", "anthro"), required=True)
    parser.add_argument("--case", choices=CASE_NAMES)
    parser.add_argument("--reference-blend", type=Path)
    parser.add_argument("--reference-metrics", type=Path)
    parser.add_argument("--recipe", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    args.output.mkdir(parents=True, exist_ok=True)
    if args.mode == "compile":
        if args.reference_blend is None or args.reference_metrics is None:
            parser.error("compile requires --reference-blend and --reference-metrics")
        run_compile(args.context, args.reference_blend, args.reference_metrics, args.output)
    elif args.mode == "generate":
        if args.case is None or args.recipe is None:
            parser.error("generate requires --case and --recipe")
        run_generate(args.context, args.case, args.recipe, args.output)
    else:
        if args.recipe is None:
            parser.error("repeat requires --recipe")
        run_repeat(args.recipe, args.output / "repeat.json")


if __name__ == "__main__":
    main()
