"""Inspect one frozen envelope case and render matched cage/skin views.

Blender, the reviewed builder, and renderer are injected by the trial runner.
This module performs no geometry work at import time.
"""

import hashlib
import json
import struct
from pathlib import Path


BASELINE_VIEWS = ("front", "side", "rear", "threequarter")
MOTION_VIEWS = ("side", "rear")
RENDER_WIDTH = 720
RENDER_HEIGHT = 960


def _write_json(path, value):
    Path(path).write_text(
        json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n"
    )


def _sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _png_dimensions(path):
    with Path(path).open("rb") as stream:
        header = stream.read(24)
    if (len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n"
            or header[12:16] != b"IHDR"):
        raise ValueError(f"renderer did not write a valid PNG header: {path}")
    return struct.unpack(">II", header[16:24])


def _image_record(path, *, case, artifact_kind, view):
    width, height = _png_dimensions(path)
    return {
        "case_id": case["id"],
        "context": case["context"],
        "kind": case["kind"],
        "artifact_kind": artifact_kind,
        "view": view,
        "path": str(path),
        "sha256": _sha256(path),
        "bytes": Path(path).stat().st_size,
        "width": width,
        "height": height,
    }


def _mesh_object(bpy, name, vertices, faces, *, subdivision_level=0):
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if subdivision_level:
        modifier = obj.modifiers.new("Inspection_Subdivision", "SUBSURF")
        modifier.subdivision_type = "CATMULL_CLARK"
        modifier.levels = subdivision_level
        modifier.render_levels = subdivision_level
    return obj


def _mesh_snapshot(mesh):
    return {
        "vertices": [[float(value) for value in vertex.co] for vertex in mesh.vertices],
        "faces": [list(polygon.vertices) for polygon in mesh.polygons],
    }


def _evaluated_snapshot(bpy, obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        return _mesh_snapshot(mesh)
    finally:
        evaluated.to_mesh_clear()


def _remove_objects(bpy, objects):
    for obj in objects:
        if obj is None:
            continue
        mesh = obj.data if obj.type == "MESH" else None
        if obj.name in bpy.data.objects:
            bpy.data.objects.remove(obj, do_unlink=True)
        if mesh is not None and mesh.users == 0:
            bpy.data.meshes.remove(mesh)


def _clear_factory_objects(bpy):
    """Remove the factory-startup Cube, Light, and Camera before rendering."""
    for name in ("Cube", "Light", "Camera"):
        obj = bpy.data.objects.get(name)
        if obj is None:
            continue
        data = obj.data
        kind = obj.type
        if kind == "CAMERA" and bpy.context.scene.camera == obj:
            bpy.context.scene.camera = None
        bpy.data.objects.remove(obj, do_unlink=True)
        if data is not None and data.users == 0:
            if kind == "MESH":
                bpy.data.meshes.remove(data)
            elif kind == "LIGHT":
                bpy.data.lights.remove(data)
            elif kind == "CAMERA":
                bpy.data.cameras.remove(data)


def _oriented_fold(builder, reference, current, faces, topology_matches):
    if not topology_matches:
        return {
            "collapsed_count": None,
            "reversed_count": None,
            "collapsed_triangle_indices": [],
            "reversed_triangle_indices": [],
            "scope": "not computed because baseline/current evaluated topology differs",
        }
    return builder.fold_report(reference, current, faces)


def _ids_for_evaluated(case_id, count, kind):
    # Generated modifier order is preserved for this captured Blender build;
    # these ordinal IDs are not semantic source-vertex correspondence.
    return [f"{case_id}:{kind}:v{index:06d}" for index in range(count)]


def _face_ids_for_evaluated(case_id, count, kind):
    return [f"{case_id}:{kind}:f{index:06d}" for index in range(count)]


def inspect_case(*, bpy, Vector, BVHTree, builder, render_scene, compiled, case,
                 evaluated, skin_vertices, baseline_evaluated, baseline_skin,
                 response, output_dir, views):
    """Return measurements and native images for one already-evaluated case.

    Numeric measurements use Blender float32 mesh readbacks. The requested
    Python arrays and level-one evaluated skin are retained separately so the
    exact arrays shown in the cage/skin renders can be audited.
    """
    del Vector, BVHTree  # Supplied by the frozen runner; this inspector needs no BVH query.
    case = dict(case)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=False)
    _clear_factory_objects(bpy)
    expected_views = BASELINE_VIEWS if case["kind"] == "baseline" else MOTION_VIEWS
    views = tuple(views)
    if views != expected_views:
        raise ValueError(
            f"{case['id']} views {views!r} differ from frozen views {expected_views!r}"
        )

    cage_faces_requested = [list(face) for face in evaluated["faces"]]
    skin_faces_requested = [list(face) for face in compiled["binding"]["skin_faces"]]
    base_cage_faces_requested = [list(face) for face in baseline_evaluated["faces"]]
    cage_obj = skin_obj = base_cage_obj = base_skin_obj = None
    try:
        cage_obj = _mesh_object(
            bpy, f"Envelope_{case['id']}_Cage", evaluated["vertices"],
            cage_faces_requested
        )
        skin_obj = _mesh_object(
            bpy, f"Envelope_{case['id']}_Skin", skin_vertices,
            skin_faces_requested, subdivision_level=1
        )
        base_cage_obj = _mesh_object(
            bpy, f"Envelope_{case['id']}_BaselineCage",
            baseline_evaluated["vertices"], base_cage_faces_requested
        )
        base_skin_obj = _mesh_object(
            bpy, f"Envelope_{case['id']}_BaselineSkin", baseline_skin,
            skin_faces_requested, subdivision_level=1
        )
        scene = bpy.context.scene
        render_scene.configure_scene(
            scene=scene, width=RENDER_WIDTH, height=RENDER_HEIGHT
        )
        bpy.context.view_layer.update()

        cage_requested_faces = cage_faces_requested
        cage_readback = _mesh_snapshot(cage_obj.data)
        skin_readback = _mesh_snapshot(skin_obj.data)
        base_cage_readback = _mesh_snapshot(base_cage_obj.data)
        base_skin_readback = _mesh_snapshot(base_skin_obj.data)
        evaluated_skin_readback = _evaluated_snapshot(bpy, skin_obj)
        base_evaluated_skin_readback = _evaluated_snapshot(bpy, base_skin_obj)

        cage_request_matches = cage_readback["faces"] == cage_requested_faces
        skin_request_matches = skin_readback["faces"] == skin_faces_requested
        baseline_cage_matches = (
            base_cage_readback["faces"] == cage_readback["faces"]
        )
        baseline_skin_matches = (
            base_skin_readback["faces"] == skin_readback["faces"]
        )
        evaluated_skin_topology_matches = (
            evaluated_skin_readback["faces"]
            == base_evaluated_skin_readback["faces"]
        )
        current_cage_faces = cage_readback["faces"]
        current_skin_faces = skin_readback["faces"]
        evaluated_skin_faces = evaluated_skin_readback["faces"]

        cage_quality = builder.mesh_quality(
            cage_readback["vertices"], current_cage_faces
        )
        base_cage_quality = builder.mesh_quality(
            base_cage_readback["vertices"], base_cage_readback["faces"]
        )
        cage_folds = _oriented_fold(
            builder, base_cage_readback["vertices"], cage_readback["vertices"],
            current_cage_faces, baseline_cage_matches
        )
        skin_quality = builder.mesh_quality(
            skin_readback["vertices"], current_skin_faces
        )
        base_skin_quality = builder.mesh_quality(
            base_skin_readback["vertices"], base_skin_readback["faces"]
        )
        skin_folds = _oriented_fold(
            builder, base_skin_readback["vertices"], skin_readback["vertices"],
            current_skin_faces, baseline_skin_matches
        )
        evaluated_skin_quality = builder.mesh_quality(
            evaluated_skin_readback["vertices"], evaluated_skin_faces
        )
        base_evaluated_skin_quality = builder.mesh_quality(
            base_evaluated_skin_readback["vertices"],
            base_evaluated_skin_readback["faces"]
        )
        evaluated_skin_folds = _oriented_fold(
            builder, base_evaluated_skin_readback["vertices"],
            evaluated_skin_readback["vertices"], evaluated_skin_faces,
            evaluated_skin_topology_matches
        )

        vertex_ids = compiled["cage"]["vertex_ids"]
        face_ids = compiled["cage"]["face_ids"]
        source_skin_vertex_ids = compiled["binding"]["skin_vertex_ids"]
        source_skin_face_ids = compiled["binding"]["skin_face_ids"]
        gates = {
            "cage_readback_topology_matches_requested": cage_request_matches,
            "cage_readback_topology_matches_context_baseline": baseline_cage_matches,
            "skin_readback_topology_matches_frozen_source": skin_request_matches,
            "skin_readback_topology_matches_context_baseline": baseline_skin_matches,
            "evaluated_skin_topology_matches_context_baseline": evaluated_skin_topology_matches,
            "cage_finite_closed_valid": cage_quality["closed_valid"],
            "skin_raw_finite_closed_valid": skin_quality["closed_valid"],
            "skin_evaluated_finite_closed_valid": evaluated_skin_quality["closed_valid"],
            "cage_zero_reversals_and_collapses": (
                cage_folds["reversed_count"] == 0 and cage_folds["collapsed_count"] == 0
            ),
            "skin_raw_zero_reversals_and_collapses": (
                skin_folds["reversed_count"] == 0 and skin_folds["collapsed_count"] == 0
            ),
            "skin_evaluated_zero_reversals_and_collapses": (
                evaluated_skin_folds["reversed_count"] == 0
                and evaluated_skin_folds["collapsed_count"] == 0
            ),
        }
        diagnostics = {
            "case_id": case["id"],
            "context": case["context"],
            "kind": case["kind"],
            "coordinate_precision": {
                "requested": "Python float arrays produced by the frozen builder/decoder",
                "raw_readback": "Blender mesh vertex coordinates after from_pydata (float32 storage)",
                "rendered_cage": "raw Blender cage readback; smooth shading; no subdivision",
                "rendered_skin": "Blender evaluated level-one Catmull-Clark skin mesh",
                "response_metrics": "builder response uses requested arrays; mesh quality/folds/volume use readback arrays",
            },
            "requested_arrays": {
                "cage_vertices": evaluated["vertices"],
                "cage_faces": cage_faces_requested,
                "decoded_skin_vertices": skin_vertices,
                "skin_faces": skin_faces_requested,
            },
            "raw_readback": {
                "cage": {
                    **cage_readback,
                    "vertex_ids": vertex_ids,
                    "face_ids": face_ids,
                },
                "decoded_skin": {
                    **skin_readback,
                    "vertex_ids": source_skin_vertex_ids,
                    "face_ids": source_skin_face_ids,
                },
                "context_baseline_cage": {
                    **base_cage_readback,
                    "vertex_ids": vertex_ids,
                    "face_ids": face_ids,
                },
                "context_baseline_skin": {
                    **base_skin_readback,
                    "vertex_ids": source_skin_vertex_ids,
                    "face_ids": source_skin_face_ids,
                },
            },
            "rendered_evaluated_skin": {
                **evaluated_skin_readback,
                "vertex_ids": _ids_for_evaluated(
                    "reference-derived-skin-subd1", len(evaluated_skin_readback["vertices"]), "v"
                ),
                "face_ids": _face_ids_for_evaluated(
                    "reference-derived-skin-subd1", len(evaluated_skin_readback["faces"]), "f"
                ),
                "topology_identity_scope": "ordinal Blender evaluated-mesh order; not semantic source-vertex correspondence",
            },
            "context_baseline_evaluated_skin": {
                **base_evaluated_skin_readback,
                "vertex_ids": _ids_for_evaluated(
                    "reference-derived-skin-subd1", len(base_evaluated_skin_readback["vertices"]), "v"
                ),
                "face_ids": _face_ids_for_evaluated(
                    "reference-derived-skin-subd1", len(base_evaluated_skin_readback["faces"]), "f"
                ),
                "topology_identity_scope": "ordinal Blender evaluated-mesh order; not semantic source-vertex correspondence",
            },
            "quality": {
                "raw_cage": cage_quality,
                "context_baseline_raw_cage": base_cage_quality,
                "raw_cage_folds_vs_context_baseline": cage_folds,
                "raw_decoded_skin": skin_quality,
                "context_baseline_raw_skin": base_skin_quality,
                "raw_skin_folds_vs_context_baseline": skin_folds,
                "evaluated_skin_subd1": evaluated_skin_quality,
                "context_baseline_evaluated_skin_subd1": base_evaluated_skin_quality,
                "evaluated_skin_folds_vs_context_baseline": evaluated_skin_folds,
            },
            "gates": gates,
            "builder_response": response,
        }
        diagnostics_path = output_dir / "mesh-diagnostics.json"
        _write_json(diagnostics_path, diagnostics)

        # Baseline comparison objects are hidden; the two visible objects are
        # exactly the raw cage and modifier-evaluated skin measured above.
        base_cage_obj.hide_render = True
        base_skin_obj.hide_render = True
        images = []
        for artifact_kind, visible, hidden in (
            ("cage", cage_obj, skin_obj),
            ("decoded-skin", skin_obj, cage_obj),
        ):
            visible.hide_render = False
            hidden.hide_render = True
            for view in views:
                image_path = output_dir / f"{case['id']}-{artifact_kind}-{view}.png"
                render_scene.render_view(
                    str(image_path), view, overlay=False,
                    width=RENDER_WIDTH, height=RENDER_HEIGHT, scene=scene
                )
                images.append(_image_record(
                    image_path, case=case, artifact_kind=artifact_kind, view=view
                ))
        expected_count = 8 if case["kind"] == "baseline" else 4
        if len(images) != expected_count:
            raise RuntimeError(
                f"case {case['id']} rendered {len(images)} images; expected {expected_count}"
            )
        receipt = {
            "case_id": case["id"],
            "context": case["context"],
            "kind": case["kind"],
            "case": case,
            "scope": "reference-derived envelope with frozen skin detail; no anatomical containment, native-generation, or production claim",
            "mesh_diagnostics_path": str(diagnostics_path),
            "mesh_diagnostics_sha256": _sha256(diagnostics_path),
            "quality": diagnostics["quality"],
            "gates": gates,
            "response": response,
            "images": images,
            "image_count": len(images),
            "render_configuration": {
                "engine": "CYCLES CPU",
                "samples": 12,
                "threads": 2,
                "width": RENDER_WIDTH,
                "height": RENDER_HEIGHT,
                "views": list(views),
                "cage": "float32 Blender mesh readback; smooth polygon shading; no subdivision",
                "decoded_skin": "float32 Blender mesh readback with level-one Catmull-Clark render subdivision",
                "camera": "captured renderer fixed orthographic cameras and crop",
            },
        }
        _write_json(output_dir / "inspection.json", receipt)
        return receipt
    finally:
        _remove_objects(bpy, (cage_obj, skin_obj, base_cage_obj, base_skin_obj))
