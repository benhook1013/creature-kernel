"""Build one authored context, inspect its rest mesh, and capture paired views.

This script is intended to run inside the repository's pinned headless Blender
launcher.  It deliberately makes no tissue, armature, or movement claims.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.kdtree import KDTree


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "experiments/blender-construction-trial/scripts"))
sys.path.insert(0, str(HERE))
import render_scene


VIEWS = ("front", "side", "rear", "threequarter")


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def mesh_diagnostics(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    adjacency = [[] for _ in bm.verts]
    for edge in bm.edges:
        a, b = edge.verts
        adjacency[a.index].append(b.index)
        adjacency[b.index].append(a.index)
    seen = set()
    components = 0
    for start in range(len(adjacency)):
        if start in seen:
            continue
        components += 1
        stack = [start]
        seen.add(start)
        while stack:
            current = stack.pop()
            for neighbor in adjacency[current]:
                if neighbor not in seen:
                    seen.add(neighbor)
                    stack.append(neighbor)

    finite = all(math.isfinite(float(c)) for v in bm.verts for c in v.co)
    degenerate_faces = [f.index for f in bm.faces if not math.isfinite(f.calc_area()) or f.calc_area() <= 1e-12]
    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "connected_components": components,
        "boundary_edge_count": sum(edge.is_boundary for edge in bm.edges),
        "nonmanifold_edge_count": sum(
            not edge.is_manifold and not edge.is_boundary for edge in bm.edges
        ),
        "degenerate_face_count": len(degenerate_faces),
        "degenerate_face_ids_first20": degenerate_faces[:20],
        "finite_coordinates": finite,
    }
    bm.free()
    return result


def topology_hash(mesh):
    payload = {
        "vertex_count": len(mesh.vertices),
        "faces": [list(poly.vertices) for poly in mesh.polygons],
    }
    encoded = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def symmetry_error(mesh):
    tree = KDTree(len(mesh.vertices))
    points = [v.co.copy() for v in mesh.vertices]
    for index, point in enumerate(points):
        tree.insert(point, index)
    tree.balance()
    distances = []
    for point in points:
        _, _, distance = tree.find(Vector((-point.x, point.y, point.z)))
        distances.append(distance)
    return {
        "max_nearest_mirror_distance_m": max(distances, default=0.0),
        "mean_nearest_mirror_distance_m": sum(distances) / len(distances) if distances else 0.0,
        "interpretation": "measurement only; no symmetry acceptance threshold",
    }


def render_named_views(output_dir, stem):
    paths = []
    digests = {}
    for view in VIEWS:
        path = output_dir / f"{stem}-{view}.png"
        render_scene.render_view(str(path), view, width=540, height=720)
        paths.append(path.name)
        digests[path.name] = sha256(path)
    return paths, digests


def render_reference(path, output_dir):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    render_scene.configure_scene()
    images, digests = render_named_views(output_dir, "procedural-reference")
    return {"images": images, "image_sha256": digests}


def run(context, reference, output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)
    reference_hash = sha256(reference)
    reference_capture = render_reference(reference, output_dir)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    # Import only after the caller has frozen and reviewed the complete source.
    from author_body import build_body

    built = build_body(context=context)
    body = built["body"]
    if body is None or body.type != "MESH":
        raise TypeError("build_body must return a mesh object in 'body'")
    guides = built.get("guides")
    landmarks = built.get("landmarks")
    metadata = built.get("metadata")
    if not isinstance(landmarks, dict) or not isinstance(metadata, dict):
        raise TypeError("build_body landmarks and metadata must be dictionaries")

    source_mesh = body.data
    source_report = mesh_diagnostics(source_mesh)
    source_hash = topology_hash(source_mesh)
    modifiers = [
        {"name": modifier.name, "type": modifier.type,
         "levels": getattr(modifier, "levels", None),
         "render_levels": getattr(modifier, "render_levels", None)}
        for modifier in body.modifiers
    ]
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    evaluated_mesh = evaluated.to_mesh()
    try:
        evaluated_report = mesh_diagnostics(evaluated_mesh)
        symmetry = symmetry_error(evaluated_mesh)
    finally:
        evaluated.to_mesh_clear()

    render_scene.configure_scene()
    authored_images, authored_digests = render_named_views(output_dir, "authored")
    blend_path = output_dir / "authored.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    guide_names = []
    if isinstance(guides, (list, tuple)):
        guide_names = [getattr(item, "name", str(item)) for item in guides]
    elif guides is not None:
        guide_names = [getattr(guides, "name", str(guides))]
    report = {
        "context": context,
        "method": "shared-authored-body-stage1",
        "scope": "rest-form only; no armature, tissue, skin binding, or movement evaluation",
        "reference": {"path": str(reference), "sha256": reference_hash,
                      **reference_capture},
        "authored": {"blend": blend_path.name, "sha256": sha256(blend_path),
                     "images": authored_images, "image_sha256": authored_digests},
        "source_mesh": {**source_report, "topology_sha256": source_hash},
        "evaluated_mesh": evaluated_report,
        "symmetry": symmetry,
        "subdivision_modifiers": modifiers,
        "guide_names": guide_names,
        "landmarks": landmarks,
        "metadata": metadata,
        "blender_version": bpy.app.version_string,
    }
    (output_dir / "metrics.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print("AUTHORED_BODY_REPORT " + json.dumps(report, separators=(",", ":")), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--context", choices=("human", "anthro"), required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if not args.reference.is_file():
        raise FileNotFoundError(args.reference)
    run(args.context, args.reference, args.output)


if __name__ == "__main__":
    main()
