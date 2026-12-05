"""Build and render one frozen direct-surface human reference in Blender."""
import argparse
import copy
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
AUTHOR_SOURCE = HERE / "author_body.py"
FRAME_SOURCE = REPO / "experiments/blender-authored-body-trial/scripts/integrate_body.py"
RENDER_SOURCE = REPO / "experiments/blender-construction-trial/scripts/render_scene.py"
REFERENCE_RECIPE = REPO / "reference-root/human/compiled/reference-recipe.json"
VIEWS = ("front", "side", "rear", "threequarter")
WIDTH, HEIGHT = 720, 960


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_hash(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")


def load_module(name, path):
    if not Path(path).is_file():
        raise FileNotFoundError(f"captured source is missing: {path}")
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load captured source: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def mesh_report(vertices, faces):
    edge_uses = {}
    adjacency = [[] for _ in vertices]
    edge_directions = {}
    invalid_faces = []
    degenerate_faces = []
    signed_volume = 0.0
    finite = True
    for point in vertices:
        if len(point) != 3:
            finite = False
            continue
        finite = finite and all(math.isfinite(float(value)) for value in point)
    for face_index, face in enumerate(faces):
        valid = (len(face) >= 3 and len(set(face)) == len(face)
                 and all(isinstance(index, int) and 0 <= index < len(vertices) for index in face))
        if not valid:
            invalid_faces.append(face_index)
            continue
        for offset, first in enumerate(face):
            second = face[(offset + 1) % len(face)]
            edge = (min(first, second), max(first, second))
            edge_uses[edge] = edge_uses.get(edge, 0) + 1
            edge_directions[edge] = edge_directions.get(edge, 0) + (1 if first < second else -1)
            adjacency[first].append(second)
            adjacency[second].append(first)
        origin = vertices[face[0]]
        face_area = 0.0
        for offset in range(1, len(face) - 1):
            left, right = vertices[face[offset]], vertices[face[offset + 1]]
            a = tuple(left[axis] - origin[axis] for axis in range(3))
            b = tuple(right[axis] - origin[axis] for axis in range(3))
            local_cross = (a[1] * b[2] - a[2] * b[1],
                           a[2] * b[0] - a[0] * b[2],
                           a[0] * b[1] - a[1] * b[0])
            face_area += 0.5 * math.sqrt(sum(component * component for component in local_cross))
            global_cross = (left[1] * right[2] - left[2] * right[1],
                            left[2] * right[0] - left[0] * right[2],
                            left[0] * right[1] - left[1] * right[0])
            signed_volume += sum(origin[axis] * global_cross[axis] for axis in range(3)) / 6.0
        if face_area <= 1e-12:
            degenerate_faces.append(face_index)
    unseen = set(range(len(vertices)))
    components = 0
    while unseen:
        components += 1
        stack = [unseen.pop()]
        while stack:
            index = stack.pop()
            for neighbor in adjacency[index]:
                if neighbor in unseen:
                    unseen.remove(neighbor)
                    stack.append(neighbor)
    boundary_edges = sum(count == 1 for count in edge_uses.values())
    nonmanifold_edges = sum(count > 2 for count in edge_uses.values())
    inconsistent_winding = sum(count == 2 and edge_directions[edge] != 0
                               for edge, count in edge_uses.items())
    return {
        "vertex_count": len(vertices),
        "face_count": len(faces),
        "connected_components": components,
        "boundary_edge_count": boundary_edges,
        "nonmanifold_edge_count": nonmanifold_edges,
        "inconsistent_winding_edge_count": inconsistent_winding,
        "signed_volume_m3": signed_volume,
        "signed_volume_orientation": "positive" if signed_volume > 0 else "negative" if signed_volume < 0 else "zero",
        "invalid_face_indices": invalid_faces,
        "degenerate_face_indices": degenerate_faces,
        "finite_coordinates": finite,
        "connected_closed_valid": bool(vertices and faces and finite and not invalid_faces
                                        and not degenerate_faces
                                        and components == 1 and boundary_edges == 0
                                        and nonmanifold_edges == 0 and inconsistent_winding == 0),
    }


def make_candidate_mesh(body_data):
    import bpy

    mesh = bpy.data.meshes.new("DirectSurface_ControlCage")
    mesh.from_pydata(body_data["vertices"], [], body_data["faces"])
    mesh.update()
    actual_faces = [list(poly.vertices) for poly in mesh.polygons]
    if actual_faces != body_data["faces"] or len(mesh.vertices) != len(body_data["vertices"]):
        raise RuntimeError("Blender changed the authored control-cage topology")
    for polygon in mesh.polygons:
        polygon.use_smooth = bool(body_data["display"]["shade_smooth"])
    obj = bpy.data.objects.new("DirectSurface_Candidate", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj["author_version"] = str(body_data["version"])
    obj["author_provenance_json"] = json.dumps(body_data["provenance"], sort_keys=True)
    obj["landmarks_json"] = json.dumps(body_data["landmarks"], sort_keys=True)
    modifier = obj.modifiers.new("Authored Catmull-Clark", "SUBSURF")
    modifier.subdivision_type = "CATMULL_CLARK"
    modifier.levels = int(body_data["display"]["subdivision_levels"])
    modifier.render_levels = int(body_data["display"]["render_subdivision_levels"])
    return obj


def evaluated_mesh_capture(obj):
    import bpy

    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        vertices = [list(vertex.co) for vertex in mesh.vertices]
        faces = [list(poly.vertices) for poly in mesh.polygons]
        return {"vertices": vertices, "faces": faces,
                "mesh_check": mesh_report(vertices, faces)}
    finally:
        evaluated.to_mesh_clear()


def make_cage_and_landmarks(body_data):
    import bpy

    curve = bpy.data.curves.new("DirectSurface_CageLines", type="CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 1
    curve.bevel_depth = 0.0014
    curve.bevel_resolution = 0
    edges = set()
    for face in body_data["faces"]:
        for offset, first in enumerate(face):
            second = face[(offset + 1) % len(face)]
            edges.add((min(first, second), max(first, second)))
    vertices = body_data["vertices"]
    for first, second in sorted(edges):
        spline = curve.splines.new("POLY")
        spline.points.add(1)
        spline.points[0].co = (*vertices[first], 1.0)
        spline.points[1].co = (*vertices[second], 1.0)
    cage = bpy.data.objects.new("DirectSurface_CageDiagnostic", curve)
    bpy.context.scene.collection.objects.link(cage)
    line_material = bpy.data.materials.new("DirectSurface_CageOrange")
    line_material.diffuse_color = (0.95, 0.24, 0.04, 1.0)
    line_material.use_nodes = True
    line_material.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.95, 0.24, 0.04, 1.0)
    curve.materials.append(line_material)

    landmark_material = bpy.data.materials.new("DirectSurface_LandmarkGold")
    landmark_material.diffuse_color = (1.0, 0.72, 0.06, 1.0)
    landmark_material.use_nodes = True
    landmark_material.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (1.0, 0.72, 0.06, 1.0)
    markers = []
    for name in selected_landmark_ids(body_data["landmarks"]):
        record = body_data["landmarks"][name]
        point = record["position"]
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4, radius=0.006,
                                             location=point)
        marker = bpy.context.object
        marker.name = "DirectSurface_Landmark_" + str(name)
        marker.data.materials.append(landmark_material)
        for polygon in marker.data.polygons:
            polygon.use_smooth = True
        markers.append(marker)
    return cage, markers


def set_visible(obj, visible):
    obj.hide_render = not visible


def selected_landmark_ids(landmarks):
    rows = {
        "pelvic_outlet", "glute_belly", "waist", "axilla_chest", "clavicle_acromion",
        "upper_thigh", "knee", "ankle", "deltoid", "elbow", "wrist",
    }
    selected = []
    for name, record in landmarks.items():
        role = record.get("role")
        suffix = name.rsplit(":", 1)[-1]
        if role in rows and suffix in {"00", "04", "08", "12"}:
            selected.append(name)
        elif role == "perineal_bridge" and suffix in {"00", "03", "06"}:
            selected.append(name)
    return sorted(selected)


def main():
    import bpy

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    render_dir = output / "renders"
    render_dir.mkdir()

    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    author = load_module("ck_direct_surface_author", AUTHOR_SOURCE)
    frame = load_module("ck_frozen_frame_reference", FRAME_SOURCE)
    renderer = load_module("ck_frozen_render_scene", RENDER_SOURCE)
    renderer.configure_scene(scene, width=WIDTH, height=HEIGHT)
    definition = author.default_definition()
    body_data = author.author_body(copy.deepcopy(definition))
    write_json(output / "authored-body.json", body_data)

    recipe = json.loads(REFERENCE_RECIPE.read_text())
    frame_result = frame.generate_envelope(copy.deepcopy(recipe), frame.default_inputs())
    frame_obj = frame.build_skin(frame_result)
    candidate_obj = make_candidate_mesh(body_data)
    marker_ids = selected_landmark_ids(body_data["landmarks"])
    cage_obj, landmark_objs = make_cage_and_landmarks(body_data)

    neutral = bpy.data.materials.get("CKTrial_NeutralClay")
    for obj in (candidate_obj, frame_obj):
        obj.data.materials.clear()
        obj.data.materials.append(neutral)
    landmark_material = bpy.data.materials.get("DirectSurface_LandmarkGold")
    for marker in landmark_objs:
        marker.data.materials.clear()
        marker.data.materials.append(landmark_material)
    ground = bpy.data.objects.get("CKTrial_Ground")
    candidate_evaluated = evaluated_mesh_capture(candidate_obj)
    frame_evaluated = evaluated_mesh_capture(frame_obj)
    mesh_capture = {
        "candidate_control_cage": {"vertices": body_data["vertices"],
                                    "faces": body_data["faces"],
                                    "vertex_ids": body_data["vertex_ids"],
                                    "face_ids": body_data["face_ids"],
                                    "face_regions": body_data["face_regions"]},
        "candidate_evaluated": candidate_evaluated,
        "frame_reference_control_cage": {"vertices": frame_result["posed_envelope"],
                                           "faces": frame_result["faces"]},
        "frame_reference_evaluated": frame_evaluated,
    }
    write_json(output / "mesh-capture.json", mesh_capture)
    mesh_metrics = {
        "candidate_control_cage": mesh_report(body_data["vertices"], body_data["faces"]),
        "candidate_evaluated": candidate_evaluated["mesh_check"],
        "frame_control_cage": mesh_report(frame_result["posed_envelope"], frame_result["faces"]),
        "frame_evaluated": frame_evaluated["mesh_check"],
    }
    artifacts = {}
    for view in VIEWS:
        set_visible(candidate_obj, False)
        set_visible(frame_obj, True)
        set_visible(cage_obj, False)
        for marker in landmark_objs:
            set_visible(marker, False)
        renderer.render_view(str(render_dir / f"frame-{view}.png"), view,
                             width=WIDTH, height=HEIGHT, scene=scene)
        set_visible(candidate_obj, True)
        set_visible(frame_obj, False)
        renderer.render_view(str(render_dir / f"candidate-{view}.png"), view,
                             width=WIDTH, height=HEIGHT, scene=scene)
        set_visible(candidate_obj, False)
        set_visible(cage_obj, True)
        for marker in landmark_objs:
            set_visible(marker, True)
        if ground is not None:
            ground.hide_render = True
        renderer.render_view(str(render_dir / f"cage-landmarks-{view}.png"), view,
                             width=WIDTH, height=HEIGHT, scene=scene)
        if ground is not None:
            ground.hide_render = False

    set_visible(candidate_obj, True)
    set_visible(frame_obj, False)
    set_visible(cage_obj, False)
    for marker in landmark_objs:
        set_visible(marker, False)
    blend_path = output / "direct-surface.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    for path in sorted(render_dir.glob("*.png")):
        artifacts[str(path.relative_to(output))] = sha256(path)
    artifacts[blend_path.name] = sha256(blend_path)
    authored_path = output / "authored-body.json"
    artifacts[authored_path.name] = sha256(authored_path)
    mesh_capture_path = output / "mesh-capture.json"
    artifacts[mesh_capture_path.name] = sha256(mesh_capture_path)

    fixed_render = {
        "width": WIDTH,
        "height": HEIGHT,
        "camera": "frozen render_scene.render_view orthographic 2.3 m, target (0,0,0.95), four fixed directions; same method for comparator, candidate, cage and landmarks",
        "material": "CKTrial_NeutralClay",
        "renderer_source_sha256": sha256(RENDER_SOURCE),
        "engine": scene.render.engine,
        "samples": scene.cycles.samples,
        "cpu_threads": scene.render.threads,
        "view_transform": scene.view_settings.view_transform,
    }
    result = {
        "status": "completed",
        "context": "human",
        "blender_version": bpy.app.version_string,
        "author_version": body_data["version"],
        "definition_sha256": canonical_hash(definition),
        "sources": {
            "author_body.py": {"path": str(AUTHOR_SOURCE), "sha256": sha256(AUTHOR_SOURCE)},
            "integrate_body.py": {"path": str(FRAME_SOURCE), "sha256": sha256(FRAME_SOURCE)},
            "render_scene.py": {"path": str(RENDER_SOURCE), "sha256": sha256(RENDER_SOURCE)},
            "reference_recipe.json": {"path": str(REFERENCE_RECIPE), "sha256": sha256(REFERENCE_RECIPE),
                                      "recipe_sha256": recipe.get("recipe_sha256")},
        },
        "mesh_checks": mesh_metrics,
        "landmarks": body_data["landmarks"],
        "rendered_landmark_ids": marker_ids,
        "limitations": body_data["limitations"],
        "fixed_render": fixed_render,
        "artifacts": artifacts,
    }
    write_json(output / "result.json", result)
    print(json.dumps({"status": result["status"], "context": "human",
                      "candidate_vertices": len(body_data["vertices"]),
                      "candidate_faces": len(body_data["faces"]),
                      "artifact_count": len(artifacts)}))


if __name__ == "__main__":
    main()
