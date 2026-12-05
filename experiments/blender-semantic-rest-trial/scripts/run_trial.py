#!/usr/bin/env python3
"""Capture and run the frozen semantic-rest diagnostic.

Capture mode is standard-library only. Geometry libraries are imported only by
the Blender worker, after the host verifies the reviewed capture digest.
"""

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path


WORKTREE = Path("/home/ben/src/creature-kernel-worktrees/blender-direction-proposal")
CACHE = Path("/home/ben/.cache/creature-kernel/blender-semantic-rest-trial-20261005")
SOURCE_CAPTURE = CACHE / "source003"
INPUT_CAPTURE = CACHE / "input003"
PINNED_BLENDER = Path("/home/ben/.local/opt/blender-5.2.2-linux-x64")
LAUNCHER_SOURCE = Path("/home/ben/.cache/creature-kernel/blender-reference-driver-control-20261005/frozen-inputs-002/renderer/run_blender.sh")
HELPER_SOURCE = Path("/home/ben/.cache/creature-kernel/blender-reference-driver-control-20261005/source-004/scripts/build_control.py")
DRIVER_ROOT = Path("/home/ben/.cache/creature-kernel/blender-reference-driver-control-20261005/frozen-inputs-002")
BASELINE_ROOT = Path("/home/ben/.cache/creature-kernel/blender-surface-deform-control-20261005/frozen-inputs-001")
INPUT_SPECS = (
    (DRIVER_ROOT / "driver/coupled_body.py", "driver/coupled_body.py"),
    (DRIVER_ROOT / "driver/anatomical_body.py", "driver/anatomical_body.py"),
    (DRIVER_ROOT / "driver/integrate_body.py", "driver/integrate_body.py"),
    (DRIVER_ROOT / "recipes/human/reference-recipe.json", "recipes/human/reference-recipe.json"),
    (DRIVER_ROOT / "recipes/anthro/reference-recipe.json", "recipes/anthro/reference-recipe.json"),
    (DRIVER_ROOT / "control/driver-definition.json", "control/driver-definition.json"),
    (BASELINE_ROOT / "baseline/baseline-state.json", "baseline/baseline-state.json"),
    (BASELINE_ROOT / "baseline/baseline-enclosure.json", "baseline/baseline-enclosure.json"),
)
SOURCE_SPECS = (
    (HELPER_SOURCE, "helpers/build_control.py"),
    (DRIVER_ROOT / "renderer/render_scene.py", "renderer/render_scene.py"),
    (LAUNCHER_SOURCE, "renderer/run_blender.sh"),
    (WORKTREE / "experiments/blender-semantic-rest-trial/README.md", "protocol/README.md"),
    (WORKTREE / "experiments/blender-semantic-rest-trial/scripts/inspect_case.py", "scripts/inspect_case.py"),
    (WORKTREE / "experiments/blender-semantic-rest-trial/scripts/run_trial.py", "scripts/run_trial.py"),
)
UPSTREAM_MANIFESTS = (
    Path("/home/ben/.cache/creature-kernel/blender-surface-deform-control-20261005/frozen-inputs-001/manifest.json"),
    Path("/home/ben/.cache/creature-kernel/blender-reference-driver-control-20261005/frozen-inputs-002/manifest.json"),
    Path("/home/ben/.cache/creature-kernel/blender-reference-driver-control-20261005/source-004/source-manifest.json"),
)
SCALE = 1.0686164771846538
Z_SHIFT = -0.024578179023017916
KERNEL_L = 0.180
DEADLINE_UTC = dt.datetime(2026, 10, 5, 2, 35, tzinfo=dt.timezone.utc)


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")


def file_record(source, relative, root):
    path = Path(source)
    if not path.is_file():
        raise FileNotFoundError(path)
    return {"relative_path": relative, "origin_path": str(path),
            "sha256": sha256(path), "bytes": path.stat().st_size,
            "mode_octal": f"{path.stat().st_mode & 0o777:04o}"}


def verify_upstream_source_identities():
    manifests = [json.loads(path.read_text()) for path in UPSTREAM_MANIFESTS]
    record_sets = [{row["relative_path"]: row for row in doc.get("files", [])}
                   for doc in manifests]
    expected = {
        str(BASELINE_ROOT / "baseline/baseline-state.json"): (0, "baseline/baseline-state.json"),
        str(BASELINE_ROOT / "baseline/baseline-enclosure.json"): (0, "baseline/baseline-enclosure.json"),
        str(DRIVER_ROOT / "driver/coupled_body.py"): (1, "driver/coupled_body.py"),
        str(DRIVER_ROOT / "driver/anatomical_body.py"): (1, "driver/anatomical_body.py"),
        str(DRIVER_ROOT / "driver/integrate_body.py"): (1, "driver/integrate_body.py"),
        str(DRIVER_ROOT / "recipes/human/reference-recipe.json"): (1, "recipes/human/reference-recipe.json"),
        str(DRIVER_ROOT / "recipes/anthro/reference-recipe.json"): (1, "recipes/anthro/reference-recipe.json"),
        str(DRIVER_ROOT / "control/driver-definition.json"): (1, "control/driver-definition.json"),
        str(DRIVER_ROOT / "renderer/render_scene.py"): (1, "renderer/render_scene.py"),
        str(LAUNCHER_SOURCE): (1, "renderer/run_blender.sh"),
        str(HELPER_SOURCE): (2, "scripts/build_control.py"),
    }
    for source_text, (manifest_index, relative) in expected.items():
        row = record_sets[manifest_index].get(relative)
        if row is None:
            raise ValueError(f"source is absent from its frozen upstream manifest: {relative}")
        source = Path(source_text)
        if sha256(source) != row["sha256"] or source.stat().st_size != row["bytes"]:
            raise ValueError(f"source differs from frozen upstream identity: {source}")
        if "frozen_mode_octal" in row and f"{source.stat().st_mode & 0o777:04o}" != row["frozen_mode_octal"]:
            raise ValueError(f"frozen source mode differs from upstream manifest: {source}")


def capture_tree(root, specs, manifest_name, upstream):
    if root.exists():
        raise FileExistsError(f"refusing to reuse capture: {root}")
    root.mkdir(parents=True)
    rows = []
    for source, relative in specs:
        row = file_record(source, relative, root)
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        os.chmod(target, int(row["mode_octal"], 8))
        if sha256(target) != row["sha256"]:
            raise IOError(f"capture copy hash mismatch: {relative}")
        rows.append(row)
    upstream_rows = [{"path": str(path), "sha256": sha256(path)} for path in upstream]
    manifest = {"schema_version": 1, "capture_status": "frozen-not-executed",
                "capture_root": str(root), "file_count": len(rows),
                "files": rows, "upstream_manifests": upstream_rows,
                "protocol": "semantic-rest diagnostic; two cases only; no refinement",
                "scale": SCALE, "z_shift_m": Z_SHIFT, "kernel_L_m": KERNEL_L}
    write_json(root / manifest_name, manifest)
    return manifest


def capture():
    for path in UPSTREAM_MANIFESTS:
        if not path.is_file():
            raise FileNotFoundError(path)
    verify_upstream_source_identities()
    source = capture_tree(SOURCE_CAPTURE, SOURCE_SPECS, "source-manifest.json", UPSTREAM_MANIFESTS)
    inputs = capture_tree(INPUT_CAPTURE, INPUT_SPECS, "input-manifest.json", UPSTREAM_MANIFESTS)
    digest = hashlib.sha256(canonical_json({"source": source, "inputs": inputs})).hexdigest()
    print(json.dumps({"status": "captured-not-executed", "source_manifest": str(SOURCE_CAPTURE / "source-manifest.json"),
                      "input_manifest": str(INPUT_CAPTURE / "input-manifest.json"),
                      "approval_digest": digest}, sort_keys=True))


def verify_tree(root, manifest_name):
    manifest_path = root / manifest_name
    manifest = json.loads(manifest_path.read_text())
    if manifest.get("capture_status") != "frozen-not-executed":
        raise ValueError(f"capture status is not frozen-not-executed: {root}")
    for row in manifest["files"]:
        path = root / row["relative_path"]
        if not path.is_file() or path.stat().st_size != row["bytes"] or sha256(path) != row["sha256"]:
            raise ValueError(f"captured file hash/size changed: {path}")
        if f"{path.stat().st_mode & 0o777:04o}" != row["mode_octal"]:
            raise ValueError(f"captured file mode changed: {path}")
    return manifest


def capture_digest():
    source = verify_tree(SOURCE_CAPTURE, "source-manifest.json")
    inputs = verify_tree(INPUT_CAPTURE, "input-manifest.json")
    return hashlib.sha256(canonical_json({"source": source, "inputs": inputs})).hexdigest()


def run(output):
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"refusing to reuse output path: {output}")
    if not str(output).startswith(str(CACHE / "runs") + os.sep):
        raise ValueError("output must be a fresh child of the private cache runs directory")
    output.mkdir(parents=True)
    started_utc = dt.datetime.now(dt.timezone.utc)
    remaining = (DEADLINE_UTC - started_utc).total_seconds()
    if remaining <= 0:
        raise TimeoutError("study deadline has passed")
    timeout = min(1200.0, remaining)
    source_manifest = verify_tree(SOURCE_CAPTURE, "source-manifest.json")
    input_manifest = verify_tree(INPUT_CAPTURE, "input-manifest.json")
    digest = hashlib.sha256(canonical_json({"source": source_manifest, "inputs": input_manifest})).hexdigest()
    approval = os.environ.get("CK_SEMANTIC_REST_APPROVED_CAPTURE_SHA256")
    if approval != digest:
        raise PermissionError("Root capture approval is required: set CK_SEMANTIC_REST_APPROVED_CAPTURE_SHA256 to the reviewed digest")
    blender = PINNED_BLENDER / "blender"
    launcher = SOURCE_CAPTURE / "renderer/run_blender.sh"
    worker = SOURCE_CAPTURE / "scripts/run_trial.py"
    if not blender.is_file() or not os.access(launcher, os.X_OK):
        raise FileNotFoundError("pinned Blender or captured executable launcher is missing")
    env = os.environ.copy()
    env["PATH"] = str(PINNED_BLENDER) + os.pathsep + env.get("PATH", "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["OMP_NUM_THREADS"] = "2"
    env["OPENBLAS_NUM_THREADS"] = "2"
    command = [str(launcher), str(worker), "--blender-worker", "--source-root", str(SOURCE_CAPTURE),
               "--input-root", str(INPUT_CAPTURE), "--output", str(output)]
    receipt = {"status": "running", "command": command, "output": str(output),
               "approval_digest": digest, "source_manifest_sha256": sha256(SOURCE_CAPTURE / "source-manifest.json"),
               "input_manifest_sha256": sha256(INPUT_CAPTURE / "input-manifest.json"),
               "started_utc": started_utc.isoformat(), "timeout_seconds": timeout,
               "pid": None, "process_group": None, "exit_code": None, "timed_out": False}
    log_path = output / "launcher.log"
    process = None
    with log_path.open("wb") as log:
        process = subprocess.Popen(command, cwd=WORKTREE, env=env, stdout=log,
                                   stderr=subprocess.STDOUT, start_new_session=True)
        receipt["pid"] = process.pid
        receipt["process_group"] = process.pid
        try:
            receipt["exit_code"] = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            receipt["timed_out"] = True
            try:
                os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            receipt["exit_code"] = process.returncode
    receipt["ended_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    try:
        receipt["source_unchanged_after"] = capture_digest() == digest
    except Exception as error:
        receipt["source_unchanged_after"] = False
        receipt["source_after_check_error"] = f"{type(error).__name__}: {error}"
    receipt["status"] = "timed_out" if receipt["timed_out"] else "completed" if receipt["exit_code"] == 0 else "failed"
    write_json(output / "run-receipt.json", receipt)
    print(json.dumps(receipt, sort_keys=True))
    if receipt["status"] != "completed" or not receipt["source_unchanged_after"]:
        raise SystemExit(2)


def vec_add(a, b): return [a[i] + b[i] for i in range(3)]
def vec_sub(a, b): return [a[i] - b[i] for i in range(3)]
def vec_mul(a, s): return [a[i] * s for i in range(3)]
def vec_dot(a, b): return sum(a[i] * b[i] for i in range(3))
def vec_norm(a): return math.sqrt(vec_dot(a, a))


def unit(a, label):
    length = vec_norm(a)
    if not math.isfinite(length) or length <= 1e-12:
        raise ValueError(f"zero or nonfinite {label}")
    return vec_mul(a, 1.0 / length)


def rotate_shortest(point, source_axis, target_axis, label):
    """Rotate a vector by the unique shortest arc; reject antiparallel ambiguity."""
    a, b = unit(source_axis, label + " source axis"), unit(target_axis, label + " target axis")
    cross = [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
    c = max(-1.0, min(1.0, vec_dot(a, b)))
    s = vec_norm(cross)
    if s <= 1e-12:
        if c < 0.0:
            raise ValueError(f"antiparallel {label} axes have no unique shortest arc")
        return list(point)
    k = vec_mul(cross, 1.0 / s)
    angle_cos, angle_sin = c, s
    return vec_add(vec_add(vec_mul(point, angle_cos), vec_mul(
        [k[1]*point[2]-k[2]*point[1], k[2]*point[0]-k[0]*point[2], k[0]*point[1]-k[1]*point[0]], angle_sin)),
        vec_mul(k, vec_dot(k, point) * (1.0-angle_cos)))


def gaussian_solve(matrix, rhs):
    n = len(matrix)
    a = [list(map(float, row)) + [float(value)] for row, value in zip(matrix, rhs)]
    if any(not math.isfinite(x) for row in a for x in row):
        raise ValueError("nonfinite Gaussian system")
    for col in range(n):
        pivot = max(range(col, n), key=lambda row: abs(a[row][col]))
        if abs(a[pivot][col]) < 1e-10:
            raise ValueError(f"Gaussian pivot below 1e-10 at column {col}")
        a[col], a[pivot] = a[pivot], a[col]
        scale = a[col][col]
        a[col] = [x / scale for x in a[col]]
        for row in range(n):
            if row == col: continue
            factor = a[row][col]
            a[row] = [a[row][i] - factor*a[col][i] for i in range(n+1)]
    return [row[-1] for row in a]


def solve_field(points, targets):
    if len(points) != 43 or len(targets) != 43:
        raise ValueError("frozen control count must be exactly 43")
    for i, a in enumerate(points):
        if any(vec_norm(vec_sub(a, b)) <= 1e-10 for b in points[:i]):
            raise ValueError(f"duplicate controls at {i}")
    matrix = [[math.exp(-vec_dot(vec_sub(a, b), vec_sub(a, b)) / (2*KERNEL_L*KERNEL_L))
               for b in points] for a in points]
    deltas = [vec_sub(t, p) for p, t in zip(points, targets)]
    coeffs = [[gaussian_solve(matrix, [delta[axis] for delta in deltas]) for axis in range(3)]]
    coefficients = [[coeffs[0][axis][i] for axis in range(3)] for i in range(43)]
    residual = 0.0
    for i, point in enumerate(points):
        value = [point[a] + sum(matrix[i][j]*coefficients[j][a] for j in range(43)) for a in range(3)]
        residual = max(residual, vec_norm(vec_sub(value, targets[i])))
    if not math.isfinite(residual) or residual > 1e-6:
        raise ValueError(f"Gaussian control residual {residual} exceeds 1e-6 m")
    return coefficients, residual


def field_eval(point, controls, coefficients):
    value = list(point)
    for center, coefficient in zip(controls, coefficients):
        delta = vec_sub(point, center)
        weight = math.exp(-vec_dot(delta, delta) / (2*KERNEL_L*KERNEL_L))
        value = vec_add(value, vec_mul(coefficient, weight))
    return value


def determinant3(m):
    return (m[0][0]*(m[1][1]*m[2][2]-m[1][2]*m[2][1])
            -m[0][1]*(m[1][0]*m[2][2]-m[1][2]*m[2][0])
            +m[0][2]*(m[1][0]*m[2][1]-m[1][1]*m[2][0]))


def jacobian_grid(vertices, controls, coefficients):
    lows = [min(p[a] for p in vertices) for a in range(3)]
    highs = [max(p[a] for p in vertices) for a in range(3)]
    counts = [int(math.ceil((highs[a]-lows[a])/0.05)) for a in range(3)]
    rows, negative, collapsed = [], [], []
    for ix in range(counts[0]+1):
        for iy in range(counts[1]+1):
            for iz in range(counts[2]+1):
                point = [min(highs[a], lows[a]+0.05*index) for a,index in enumerate((ix,iy,iz))]
                jac = [[1.0 if r == c else 0.0 for c in range(3)] for r in range(3)]
                for center, coeff in zip(controls, coefficients):
                    delta = vec_sub(point, center)
                    weight = math.exp(-vec_dot(delta,delta)/(2*KERNEL_L*KERNEL_L))
                    gradient = [-delta[a]*weight/(KERNEL_L*KERNEL_L) for a in range(3)]
                    for r in range(3):
                        for c in range(3): jac[r][c] += coeff[r]*gradient[c]
                value = determinant3(jac)
                row = {"grid_id": [ix,iy,iz], "point": point, "determinant": value}
                rows.append(row)
                if not math.isfinite(value): negative.append(row["grid_id"]); collapsed.append(row["grid_id"])
                elif value < 0: negative.append(row["grid_id"])
                elif abs(value) <= 1e-8: collapsed.append(row["grid_id"])
    return {"method": "analytic Gaussian-field Jacobian; 0.05 m Cartesian lattice anchored at reference minimum bounds",
            "grid_shape": [n+1 for n in counts], "samples": rows,
            "negative_determinant_grid_ids": negative, "nearzero_or_nonfinite_grid_ids": collapsed,
            "scope": "sampled local orientation diagnostic, not an injectivity proof"}


def calibrate(point):
    return [SCALE * float(point[0]), SCALE * float(point[1]),
            SCALE * float(point[2]) + Z_SHIFT]


def edge_intersection(a, b, ai, bi, z):
    za, zb = float(a[2]), float(b[2])
    if not ((za <= z < zb) or (zb <= z < za)):
        return None
    t = (z - za) / (zb - za)
    point = [float(a[i]) + t * (float(b[i]) - float(a[i])) for i in range(3)]
    point[2] = z
    return {"point": point, "edge_vertex_ids": [ai, bi], "edge_fraction": t}


def section_loops(vertices, faces, z):
    """Intersect stable source fan triangles and require closed degree-two loops."""
    segments = []
    for face_id, face in enumerate(faces):
        for fan in range(1, len(face)-1):
            ids = (face[0], face[fan], face[fan+1])
            hits = []
            for a, b in ((0, 1), (1, 2), (2, 0)):
                hit = edge_intersection(vertices[ids[a]], vertices[ids[b]], ids[a], ids[b], z)
                if hit is not None:
                    key = tuple(round(v, 10) for v in hit["point"])
                    if not any(tuple(round(v, 10) for v in old["point"]) == key for old in hits):
                        hit["source_face_id"] = face_id
                        hit["source_fan_triangle_id"] = [face[0], face[fan], face[fan+1]]
                        hits.append(hit)
            if len(hits) == 2:
                segments.append(hits)
    nodes, edges = {}, []
    def key_of(record): return tuple(round(v, 8) for v in record["point"])
    for record_pair in segments:
        edge_index = len(edges)
        pair = [key_of(row) for row in record_pair]
        edges.append({"keys": pair, "records": record_pair})
        for key, record in zip(pair, record_pair):
            nodes.setdefault(key, {"record": record, "edges": []})["edges"].append(edge_index)
    if not edges:
        return []
    if any(len(value["edges"]) != 2 for value in nodes.values()):
        raise ValueError(f"plane z={z:.9f} has an open/ambiguous section graph")
    unused = set(range(len(edges)))
    loops = []
    while unused:
        first = min(unused)
        start = min(edges[first]["keys"])
        keys, provenance = [start], []
        current, prior_edge = start, None
        while True:
            choices = [i for i in nodes[current]["edges"] if i != prior_edge and i in unused]
            if not choices:
                if current != start:
                    raise ValueError("section traversal terminated before closing")
                break
            edge_index = min(choices)
            unused.remove(edge_index)
            edge = edges[edge_index]
            provenance.append(edge["records"])
            nxt = edge["keys"][0] if edge["keys"][1] == current else edge["keys"][1]
            if nxt == start:
                break
            keys.append(nxt)
            prior_edge, current = edge_index, nxt
        points = [nodes[key]["record"]["point"] for key in keys]
        area2 = sum(points[i][0]*points[(i+1)%len(points)][1] - points[(i+1)%len(points)][0]*points[i][1]
                    for i in range(len(points)))
        if abs(area2) <= 1e-12:
            raise ValueError("degenerate horizontal section loop")
        sign = 1.0 if area2 > 0 else -1.0
        cx = cy = 0.0
        for i, p in enumerate(points):
            q = points[(i+1)%len(points)]
            cross = p[0]*q[1]-q[0]*p[1]
            cx += (p[0]+q[0])*cross
            cy += (p[1]+q[1])*cross
        centroid = [cx/(3*area2), cy/(3*area2), z]
        loops.append({"points": points, "centroid": centroid, "area": abs(area2)*0.5,
                      "provenance": provenance, "z": z})
    return loops


def extrema(loop):
    points = loop["points"]
    # Stable first source encounter breaks exact coordinate ties.
    return {"anterior": min(points, key=lambda p: p[1]),
            "posterior": max(points, key=lambda p: p[1]),
            "medial": min(points, key=lambda p: p[0]),
            "lateral": max(points, key=lambda p: p[0])}


def left_leg_loop(loops, target):
    options = [row for row in loops if row["centroid"][0] > 0.0]
    if not options:
        return None
    return min(options, key=lambda row: ((row["centroid"][0]-target[0])**2 +
                                         (row["centroid"][1]-target[1])**2,
                                         row["area"], row["z"]))


def foot_vertex_components(vertices, faces, z, target_x):
    """Return the independently connected left/right source foot branches below z."""
    below = {i for i, point in enumerate(vertices) if point[2] <= z}
    adjacency = {i: set() for i in below}
    for face in faces:
        for offset, first in enumerate(face):
            second = face[(offset + 1) % len(face)]
            if first in below and second in below:
                adjacency[first].add(second)
                adjacency[second].add(first)
    components, unseen = [], set(below)
    while unseen:
        seed = min(unseen)
        unseen.remove(seed)
        component, stack = {seed}, [seed]
        while stack:
            current = stack.pop()
            for neighbor in adjacency[current] & unseen:
                unseen.remove(neighbor)
                component.add(neighbor)
                stack.append(neighbor)
        components.append(component)
    left = [c for c in components if sum(vertices[i][0] for i in c) / len(c) > 0.0]
    right = [c for c in components if sum(vertices[i][0] for i in c) / len(c) < 0.0]
    if not left or not right:
        raise ValueError("ankle cut has no independent left/right foot source components")
    left_component = min(left, key=lambda c: abs(sum(vertices[i][0] for i in c) / len(c) - target_x))
    right_component = min(right, key=lambda c: abs(sum(vertices[i][0] for i in c) / len(c) + target_x))
    return left_component, right_component


def foot_branch_roots(vertices, faces, z, loops, left_foot_ids, right_foot_ids):
    """Associate closed section loops with connected clipped surface branches below z."""
    vertex_count = len(vertices)
    triangles = [(face[0], face[index], face[index + 1])
                 for face in faces for index in range(1, len(face) - 1)]
    edge_nodes = {}
    for triangle in triangles:
        for a, b in ((triangle[0], triangle[1]), (triangle[1], triangle[2]), (triangle[2], triangle[0])):
            edge = tuple(sorted((a, b)))
            if edge not in edge_nodes:
                edge_nodes[edge] = vertex_count + len(edge_nodes)
    parent = list(range(vertex_count + len(edge_nodes)))
    rank = [0] * len(parent)

    def find(item):
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    def union(first, second):
        first, second = find(first), find(second)
        if first == second:
            return
        if rank[first] < rank[second]:
            first, second = second, first
        parent[second] = first
        if rank[first] == rank[second]:
            rank[first] += 1

    def section_node(first, second):
        if abs(vertices[first][2] - z) <= 1e-12:
            return first
        if abs(vertices[second][2] - z) <= 1e-12:
            return second
        return edge_nodes[tuple(sorted((first, second)))]

    for triangle in triangles:
        clipped = []
        for first, second in ((triangle[0], triangle[1]), (triangle[1], triangle[2]),
                              (triangle[2], triangle[0])):
            z_first, z_second = vertices[first][2], vertices[second][2]
            if z_first < z:
                clipped.append(first)
            if (z_first <= z < z_second) or (z_second <= z < z_first):
                clipped.append(section_node(first, second))
        clipped = list(dict.fromkeys(clipped))
        if len(clipped) > 1:
            for item in clipped[1:]:
                union(clipped[0], item)

    left_roots = {find(item) for item in left_foot_ids}
    right_roots = {find(item) for item in right_foot_ids}
    loop_roots = []
    for loop in loops:
        roots = set()
        for segment in loop["provenance"]:
            for hit in segment:
                roots.add(find(section_node(*hit["edge_vertex_ids"])))
        loop_roots.append(next(iter(roots)) if len(roots) == 1 else None)
    return left_roots, right_roots, loop_roots


def extract_chart(vertices, faces, human_recipe, baseline):
    anchors = human_recipe["rest_anchors"]
    world = {name: calibrate(point) for name, point in anchors.items()}
    hip_seed, knee_seed, ankle_seed = (world[name+".L"] for name in ("hip", "knee", "ankle"))
    # Fixed 2 mm scan; only the frozen seed bands are evaluated.
    def scan(low, high):
        step = 0.002 if high >= low else -0.002
        count = int(round(abs(high-low)/0.002))
        return [round(low + i*step, 9) for i in range(count+1)]
    section_cache = {}
    def loops_at(z):
        if z not in section_cache:
            section_cache[z] = section_loops(vertices, faces, z)
        return section_cache[z]
    knee_rows = []
    for z in scan(knee_seed[2]-0.080, knee_seed[2]+0.080):
        loop = left_leg_loop(loops_at(z), knee_seed)
        if loop: knee_rows.append(loop)
    if len(knee_rows) < 3:
        raise ValueError("knee band has too few unambiguous closed left-leg loops")
    low_row = min(knee_rows, key=lambda r: abs(r["z"]-(knee_seed[2]-0.080)))
    high_row = min(knee_rows, key=lambda r: abs(r["z"]-(knee_seed[2]+0.080)))
    low_front, high_front = extrema(low_row)["anterior"], extrema(high_row)["anterior"]
    def prominence(row):
        t = (row["z"]-low_row["z"])/(high_row["z"]-low_row["z"])
        line_y = low_front[1]*(1-t)+high_front[1]*t
        return line_y-extrema(row)["anterior"][1]
    knee_loop = max(knee_rows, key=lambda r: (prominence(r), -abs(r["z"]-knee_seed[2]), -r["z"]))
    ankle_rows = []
    for z in scan(ankle_seed[2]-0.060, ankle_seed[2]+0.060):
        loop = left_leg_loop(loops_at(z), ankle_seed)
        if loop: ankle_rows.append(loop)
    if not ankle_rows:
        raise ValueError("ankle band has no closed left-leg loop")
    ankle_loop = min(ankle_rows, key=lambda r: (r["area"], abs(r["z"]-ankle_seed[2]), r["z"]))
    left_foot_component, right_foot_component = foot_vertex_components(
        vertices, faces, ankle_loop["z"], ankle_seed[0])
    split_z = None
    split_left_loop = split_right_loop = None
    for z in scan(hip_seed[2]-0.060, hip_seed[2]-0.240):
        candidates = loops_at(z)
        left_roots, right_roots, loop_roots = foot_branch_roots(
            vertices, faces, z, candidates, left_foot_component, right_foot_component)
        if len(left_roots) != 1 or len(right_roots) != 1:
            raise ValueError(f"hip-leg split has ambiguous foot branches at z={z:.9f}")
        left_root, right_root = next(iter(left_roots)), next(iter(right_roots))
        if left_root != right_root:
            left_indices = [i for i, root in enumerate(loop_roots) if root == left_root]
            right_indices = [i for i, root in enumerate(loop_roots) if root == right_root]
            if (len(left_indices) != 1 or len(right_indices) != 1
                    or min(p[0] for p in candidates[left_indices[0]]["points"]) <= 0.0
                    or max(p[0] for p in candidates[right_indices[0]]["points"]) >= 0.0):
                raise ValueError(f"first separated foot branches have ambiguous section loops at z={z:.9f}")
            split_z = z
            split_left_loop = candidates[left_indices[0]]
            split_right_loop = candidates[right_indices[0]]
            break
    if split_z is None:
        raise ValueError("hip-leg split selector found no separate foot-connected left/right loops")
    proximal_z = round(split_z-0.020, 9)
    proximal_candidates = loops_at(proximal_z)
    left_roots, right_roots, loop_roots = foot_branch_roots(
        vertices, faces, proximal_z, proximal_candidates, left_foot_component, right_foot_component)
    if len(left_roots) != 1 or len(right_roots) != 1 or left_roots == right_roots:
        raise ValueError("proximal-thigh section does not retain distinct foot-connected branches")
    left_root = next(iter(left_roots))
    proximal_indices = [i for i, root in enumerate(loop_roots) if root == left_root]
    if (len(proximal_indices) != 1
            or min(p[0] for p in proximal_candidates[proximal_indices[0]]["points"]) <= 0.0):
        raise ValueError("proximal-thigh foot-connected section is ambiguous")
    proximal_loop = proximal_candidates[proximal_indices[0]]
    # The axis XY is carried to the raw hip seed height; source extrema stay at
    # the actual selected section height for complete offset preservation.
    hip_axis = [proximal_loop["centroid"][0], proximal_loop["centroid"][1], hip_seed[2]]
    knee_axis, ankle_axis = list(knee_loop["centroid"]), list(ankle_loop["centroid"])
    # Largest central closed trunk loop at the once-calibrated raw chest height.
    chest_seed = world["chest"][2]
    chest_candidates = [r for r in loops_at(chest_seed)
                        if min(p[0] for p in r["points"]) <= 0.0 <= max(p[0] for p in r["points"])]
    if not chest_candidates:
        raise ValueError("fixed chest slice has no central trunk loop")
    chest_loop = max(chest_candidates, key=lambda r: r["area"])
    chart = {"axes": {"hip.L": hip_axis, "knee.L": knee_axis, "ankle.L": ankle_axis,
                       "hip.R": [-hip_axis[0], hip_axis[1], hip_axis[2]],
                       "knee.R": [-knee_axis[0], knee_axis[1], knee_axis[2]],
                       "ankle.R": [-ankle_axis[0], ankle_axis[1], ankle_axis[2]]},
             "rings": {}, "feet": {}, "fixed": {"pelvis": world["pelvis"],
                    "chest": [extrema(chest_loop)[name] for name in ("anterior", "posterior", "medial", "lateral")]},
             "selectors": {"knee_z_m": knee_loop["z"], "ankle_z_m": ankle_loop["z"],
                           "hip_split_z_m": split_z, "proximal_source_z_m": proximal_z,
                           "knee_prominence_m": prominence(knee_loop),
                           "ankle_loop_area_m2": ankle_loop["area"],
                           "hip_split_foot_branch_rule": "unique one-sided section boundaries of distinct sublevel surface components connected to the independently identified left/right ankle-cut foot components",
                           "hip_split_left_loop_area_m2": split_left_loop["area"],
                           "hip_split_left_loop_centroid": split_left_loop["centroid"],
                           "hip_split_left_loop_provenance": split_left_loop["provenance"],
                           "hip_split_right_loop_area_m2": split_right_loop["area"],
                           "hip_split_right_loop_centroid": split_right_loop["centroid"],
                           "hip_split_right_loop_provenance": split_right_loop["provenance"],
                           "left_foot_component_source_vertex_ids": sorted(baseline["reference_vertex_ids"][i] for i in left_foot_component),
                           "right_foot_component_source_vertex_ids": sorted(baseline["reference_vertex_ids"][i] for i in right_foot_component)}}
    for name, loop in (("proximal", proximal_loop), ("knee", knee_loop), ("ankle", ankle_loop)):
        chart["rings"][name] = {"centroid": list(loop["centroid"]), "extrema": extrema(loop),
                                "section_z_m": loop["z"], "area_m2": loop["area"],
                                "edge_provenance": loop["provenance"]}
    # Reuse the independently identified left foot source branch.
    foot_ids = sorted(left_foot_component, key=lambda i: baseline["reference_vertex_ids"][i])
    heel_y = max(vertices[i][1] for i in foot_ids)
    fore_y = min(vertices[i][1] for i in foot_ids)
    heel_id = min((i for i in foot_ids if vertices[i][1] == heel_y),
                  key=lambda i: baseline["reference_vertex_ids"][i])
    fore_id = min((i for i in foot_ids if vertices[i][1] == fore_y),
                  key=lambda i: baseline["reference_vertex_ids"][i])
    chart["feet"] = {"heel": {"vertex_index": heel_id,
                                "source_vertex_id": baseline["reference_vertex_ids"][heel_id],
                                "point": list(vertices[heel_id])},
                     "forefoot": {"vertex_index": fore_id,
                                  "source_vertex_id": baseline["reference_vertex_ids"][fore_id],
                                  "point": list(vertices[fore_id])}}
    return chart


def right_mirror_discrepancies(chart, vertices, faces, Vector, BVHTree):
    right_faces = [face for face in faces
                   if sum(float(vertices[index][0]) for index in face)/len(face) < 0.0]
    if not right_faces:
        raise ValueError("right-surface discrepancy query has no negative-X polygons")
    tree = BVHTree.FromPolygons([Vector(point) for point in vertices], right_faces,
                                all_triangles=False)
    points = {}
    for key in ("hip.R", "knee.R", "ankle.R"):
        points[key] = chart["axes"][key]
    for ring_name, ring in chart["rings"].items():
        for part, point in ring["extrema"].items():
            mirrored_part = {"medial": "lateral", "lateral": "medial"}.get(part, part)
            actual_point = ring["extrema"][mirrored_part]
            points[f"{ring_name}.R.{part}"] = [-actual_point[0], actual_point[1], actual_point[2]]
    for part, record in chart["feet"].items():
        p = record["point"]
        points[f"foot.R.{part}"] = [-p[0], p[1], p[2]]
    rows = {}
    for label, point in points.items():
        nearest = tree.find_nearest(Vector(point))
        if nearest is None or nearest[0] is None:
            raise ValueError(f"no actual right surface for mirrored chart point {label}")
        location, normal, polygon_index, distance = nearest
        rows[label] = {"mirrored_chart_point": list(point),
            "nearest_actual_right_surface_point": [float(v) for v in location],
            "nearest_actual_right_surface_normal": [float(v) for v in normal.normalized()],
            "unsigned_distance_m": float(distance), "right_polygon_subset_index": int(polygon_index),
            "scope": "reported discrepancy only; mirrored chart is not moved to fit"}
    return rows


def build_controls(chart, human_recipe, anthro_recipe, case):
    """Return the fixed 43 controls and their targets; no extra witnesses."""
    axes = chart["axes"]
    source, labels = [], []
    targets_by_name = {}
    human_anchors, anthro_anchors = human_recipe["rest_anchors"], anthro_recipe["rest_anchors"]
    axis_targets = {}
    for side in ("L", "R"):
        for joint in ("hip", "knee", "ankle"):
            key = f"{joint}.{side}"
            axis_targets[key] = list(axes[key]) if case == "human-neutral" else vec_add(
                axes[key], vec_mul(vec_sub(anthro_anchors[key], human_anchors[key]), SCALE))
    for side in ("L", "R"):
        sign = 1.0 if side == "L" else -1.0
        hip, knee, ankle = (axes[f"{name}.{side}"] for name in ("hip", "knee", "ankle"))
        target_hip, target_knee, target_ankle = (axis_targets[f"{name}.{side}"] for name in ("hip", "knee", "ankle"))
        thigh, shank = vec_sub(knee, hip), vec_sub(ankle, knee)
        target_thigh, target_shank = vec_sub(target_knee, target_hip), vec_sub(target_ankle, target_knee)
        axis_points = {"hipaxis": hip, "kneeaxis": knee, "ankleaxis": ankle,
                       "thighmidaxis": vec_mul(vec_add(hip, knee), 0.5),
                       "shankmidaxis": vec_mul(vec_add(knee, ankle), 0.5)}
        axis_targets_side = {"hipaxis": target_hip, "kneeaxis": target_knee, "ankleaxis": target_ankle,
                             "thighmidaxis": vec_mul(vec_add(target_hip, target_knee), 0.5),
                             "shankmidaxis": vec_mul(vec_add(target_knee, target_ankle), 0.5)}
        for name, point in axis_points.items():
            labels.append(f"{side}.{name}"); source.append(list(point)); targets_by_name[labels[-1]] = list(axis_targets_side[name])
        for ring_name, start, end, ta, tb, rotation_source, rotation_target in (
            ("proximal", hip, knee, target_hip, target_knee, thigh, target_thigh),
            ("knee", knee, ankle, target_knee, target_ankle, vec_add(unit(thigh,"thigh"),unit(shank,"shank")),
             vec_add(unit(target_thigh,"target thigh"),unit(target_shank,"target shank"))),
            ("ankle", knee, ankle, target_knee, target_ankle, shank, target_shank)):
            ring = chart["rings"][ring_name]
            center = ring["centroid"]
            extrema_rows = ring["extrema"]
            if side == "R":
                center = [-center[0], center[1], center[2]]
            if ring_name == "proximal":
                t = vec_dot(vec_sub(center,start), vec_sub(end,start))/vec_dot(vec_sub(end,start),vec_sub(end,start))
                source_center = vec_add(start, vec_mul(vec_sub(end,start), t))
                target_center = vec_add(ta, vec_mul(vec_sub(tb,ta), t))
                target_center = vec_add(target_center, rotate_shortest(
                    vec_sub(center, source_center), rotation_source, rotation_target,
                    f"{side}.{ring_name}.centroid"))
            elif ring_name == "knee":
                source_center, target_center = start, ta
            else:
                source_center, target_center = end, tb
            for part in ("anterior", "posterior", "medial", "lateral"):
                source_part = ({"medial": "lateral", "lateral": "medial"}.get(part, part)
                               if side == "R" else part)
                p = list(extrema_rows[source_part])
                if side == "R": p[0] = -p[0]
                name = f"{side}.{ring_name}.{part}"
                source.append(list(p)); labels.append(name)
                moved = rotate_shortest(vec_sub(p, center), rotation_source, rotation_target, name)
                targets_by_name[name] = vec_add(target_center, moved)
        heel = chart["feet"]["heel"]["point"]
        fore = chart["feet"]["forefoot"]["point"]
        # Mirror the once-extracted left foot for the right chart.
        if side == "R":
            heel, fore = [-heel[0], heel[1], heel[2]], [-fore[0], fore[1], fore[2]]
        source_foot_axis = vec_sub(fore, ankle)
        source_len = vec_norm(source_foot_axis)
        if source_len <= 1e-12: raise ValueError("zero-length source foot axis")
        target_fore = [fore[0] + (target_ankle[0]-ankle[0]), fore[1], fore[2]]
        target_foot_axis = vec_sub(target_fore, target_ankle)
        target_len = vec_norm(target_foot_axis)
        if target_len <= 1e-12: raise ValueError("zero-length target foot axis")
        direction = vec_mul(source_foot_axis, 1.0/source_len)
        relative = vec_sub(heel, ankle)
        parallel = vec_mul(direction, vec_dot(relative, direction))
        transverse = vec_sub(relative, parallel)
        mapped = rotate_shortest(vec_add(vec_mul(parallel,target_len/source_len),transverse),
                                 source_foot_axis,target_foot_axis,f"{side}.foot")
        for name, point, target in (("heel",heel,vec_add(target_ankle,mapped)),
                                    ("forefoot",fore,target_fore)):
            label=f"{side}.{name}"; source.append(list(point)); labels.append(label); targets_by_name[label]=list(target)
    for point in chart["fixed"]["chest"]:
        name=f"chest-extremum-{len(labels)}"; labels.append(name); source.append(list(point)); targets_by_name[name]=list(point)
    # Pelvis is the calibrated raw recipe anchor and a fixed zero-displacement control.
    labels.insert(0,"pelvis"); source.insert(0,list(chart["fixed"]["pelvis"]))
    targets_by_name["pelvis"]=list(chart["fixed"]["pelvis"])
    if len(source) != 43:
        raise ValueError(f"control construction produced {len(source)}, expected 43")
    targets=[targets_by_name[name] for name in labels]
    if case == "human-neutral" and any(vec_norm(vec_sub(a,b)) > 1e-12 for a,b in zip(source,targets)):
        raise ValueError("human neutral frozen control identity failed")
    return labels, source, targets


def proxy_context(recipe, frame, anatomy, coupled, anatomy_recipe, anchors_world=None):
    """Build frame/support/glute proxies only; never generate a cover or skin."""
    import copy
    local_recipe = copy.deepcopy(recipe)
    if anchors_world:
        for key, point in anchors_world.items():
            local_recipe["rest_anchors"][key] = [point[0]/SCALE, point[1]/SCALE,
                                                   (point[2]-Z_SHIFT)/SCALE]
    inputs = anatomy._inputs(coupled.default_inputs())
    rest_anchors, rise = frame._rest_structure(local_recipe, inputs["frame"])
    rest_frames = frame._frames(rest_anchors)
    posed_anchors, posed_frames = frame._pose_structure(rest_anchors, rest_frames, inputs["frame"]["pose"])
    frame._auxiliary_landmarks(local_recipe, rest_frames, posed_frames, rest_anchors, posed_anchors)
    structure = {"rest_anchors": rest_anchors, "posed_anchors": posed_anchors,
                 "rest_frames": rest_frames, "posed_frames": posed_frames,
                 "parents": {name: parent for name, _, _, parent in frame.SEGMENTS},
                 "axial_rise": rise}
    support = anatomy._support(structure, anatomy_recipe["support_definition"], inputs["support"])
    states, meshes = {}, {}
    for side, code, sign in anatomy.SIDES:
        state = anatomy._mass_state(side, code, sign, "glute_main",
            anatomy_recipe["definition"]["masses"]["glute_main"], support, structure,
            inputs["mass"]["glute_main_fullness"])
        state["profile_slopes"] = [coupled._profile_slopes(state["profiles"], component)
                                   for component in (1, 2)]
        states[state["id"]] = state
        mesh = coupled._mass_mesh(state, anatomy, anatomy_recipe["definition"]["mass_resolution"])
        for key in ("vertices", "rest_vertices"):
            mesh[key] = [calibrate(point) for point in mesh[key]]
        meshes[state["id"]] = mesh
    return structure, support, states, meshes


def proxy_samples(states, anatomy, coupled):
    rows = []
    for side in ("left", "right"):
        state = states[side + "_glute_main"]
        for station in (0.12, 0.25, 0.5, 0.75, 0.9):
            for angle in (0, 45, 90, 135, 180, 225, 270, 315):
                point = coupled._mass_material(state, anatomy, station, math.radians(angle), True)[0]
                rows.append({"mass_id": side + "_glute_main", "station": station,
                             "angle_degrees": angle, "point": calibrate(point)})
    return rows


def validate_original_proxy(samples, archived):
    prior = {(row["mass_id"], float(row["station"]), int(row["angle_degrees"])): row["point"]
             for row in archived["samples"]}
    errors = [vec_norm(vec_sub(row["point"], prior[(row["mass_id"], float(row["station"]),
                                                        int(row["angle_degrees"]))]))
              for row in samples]
    maximum = max(errors, default=0.0)
    if maximum > 1e-6:
        raise ValueError(f"original PCHIP proxy replay differs from archived baseline by {maximum} m")
    return maximum


def worker_main(args):
    """Geometry worker entrypoint. Reached only through an approved capture."""
    from pathlib import Path as LocalPath
    import copy
    import importlib.util
    source_root, input_root, output = map(LocalPath, (args.source_root, args.input_root, args.output))
    if source_root.resolve() != SOURCE_CAPTURE.resolve() or input_root.resolve() != INPUT_CAPTURE.resolve():
        raise PermissionError("worker capture paths differ from the reviewed private cache")
    digest = capture_digest()
    if os.environ.get("CK_SEMANTIC_REST_APPROVED_CAPTURE_SHA256") != digest:
        raise PermissionError("Root capture approval digest is absent or does not match")
    if not str(output.resolve()).startswith(str(CACHE / "runs") + os.sep):
        raise ValueError("worker output is outside the private cache runs directory")
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    helper_spec = importlib.util.spec_from_file_location("ck_semantic_build_control", source_root / "helpers/build_control.py")
    helper = importlib.util.module_from_spec(helper_spec)
    helper_spec.loader.exec_module(helper)
    renderer_spec = importlib.util.spec_from_file_location("ck_semantic_renderer", source_root / "renderer/render_scene.py")
    render_scene = importlib.util.module_from_spec(renderer_spec)
    renderer_spec.loader.exec_module(render_scene)
    inspect_spec = importlib.util.spec_from_file_location("ck_semantic_inspect_case", source_root / "scripts/inspect_case.py")
    inspect_module = importlib.util.module_from_spec(inspect_spec)
    inspect_spec.loader.exec_module(inspect_module)
    def load(name, path):
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    coupled = load("ck_semantic_coupled", input_root / "driver/coupled_body.py")
    anatomy = load("ck_semantic_anatomy", input_root / "driver/anatomical_body.py")
    frame = load("ck_semantic_frame", input_root / "driver/integrate_body.py")
    baseline = json.loads((input_root / "baseline/baseline-state.json").read_text())
    human = json.loads((input_root / "recipes/human/reference-recipe.json").read_text())
    anthro = json.loads((input_root / "recipes/anthro/reference-recipe.json").read_text())
    driver_definition = json.loads((input_root / "control/driver-definition.json").read_text())
    chart = extract_chart(baseline["reference_vertices"], baseline["reference_faces"], human, baseline)
    chart["right_mirror_discrepancies"] = right_mirror_discrepancies(
        chart, baseline["reference_vertices"], baseline["reference_faces"], Vector, BVHTree)
    chart_receipt = {"status": "human-chart-frozen-before-candidate-cases",
                     "chart": chart,
                     "source_reference_vertex_ids": baseline["reference_vertex_ids"],
                     "source_reference_face_ids": baseline["reference_face_ids"],
                     "baseline_state_sha256": sha256(input_root / "baseline/baseline-state.json"),
                     "human_recipe_sha256": sha256(input_root / "recipes/human/reference-recipe.json")}
    write_json(output / "chart-receipt.json", chart_receipt)
    anatomy_definition = copy.deepcopy(anatomy._definition())
    mass_changes = coupled._definition()["mass_authoring_changes"]
    glute_definition = anatomy_definition["masses"]["glute_main"]
    glute_definition["centerline"][1]["local_offset"][1] = mass_changes[
        "glute_main_upper_centerline_depth_offset"]
    glute_definition["profiles"] = copy.deepcopy(mass_changes["glute_main_profiles"])
    radius_multiplier = float(driver_definition["baseline_driver_calibration"]["proxy_radius_multiplier"])
    if not math.isfinite(radius_multiplier) or radius_multiplier <= 0.0:
        raise ValueError("frozen proxy radius multiplier must be positive and finite")
    for mass in anatomy_definition["masses"].values():
        mass["semiwidth"] *= radius_multiplier
        mass["semidepth"] *= radius_multiplier
    anatomy_recipe = anatomy.compile_anatomy(human, anatomy_definition)
    original_structure, original_support, original_states, original_meshes = proxy_context(
        human, frame, anatomy, coupled, anatomy_recipe)
    original_samples = proxy_samples(original_states, anatomy, coupled)
    archived = json.loads((input_root / "baseline/baseline-enclosure.json").read_text())
    replay_delta = validate_original_proxy(original_samples, archived)
    saved_support = baseline["support_sites"]["rest_sites"]
    support_replay_delta = max(vec_norm(vec_sub(calibrate(point), saved_support[name]))
                               for name, point in original_support["rest_sites"].items())
    if support_replay_delta > 1e-6:
        raise ValueError(f"original support replay differs from archived world sites by {support_replay_delta} m")
    reconciled_structure, reconciled_support, reconciled_states, reconciled_meshes = proxy_context(
        human, frame, anatomy, coupled, anatomy_recipe, chart["axes"])
    reconciled_samples = proxy_samples(reconciled_states, anatomy, coupled)
    chart["proxy_compatibility"] = {"archived_original_max_delta_m": replay_delta,
        "archived_support_max_delta_m": support_replay_delta,
        "original_support_sites_world": {k: calibrate(v) for k, v in original_support["rest_sites"].items()},
        "reconciled_support_sites_world": {k: calibrate(v) for k, v in reconciled_support["rest_sites"].items()},
        "original_samples": original_samples, "reconciled_samples": reconciled_samples,
        "original_proxy_meshes": original_meshes, "reconciled_proxy_meshes": reconciled_meshes}
    report = {"scope": "held-out anthro lower-body correspondence control; pelvis/chest/upper body fixed",
              "applied_recipe_fields": ["rest_anchors.hip.L/R", "rest_anchors.knee.L/R",
                                         "rest_anchors.ankle.L/R", "declared foot stance"],
              "ignored_recipe_fields": ["all other rest anchors", "upper-body shape", "fullness",
                                        "tail", "other morphology fields", "all pose fields"],
              "chart": chart, "source_reference_vertex_ids": baseline["reference_vertex_ids"],
              "source_reference_face_ids": baseline["reference_face_ids"], "cases": {}}
    for case in ("human-neutral", "heldout-anthro"):
        labels, points, targets = build_controls(chart, human, anthro, case)
        coeffs, residual = solve_field(points, targets)
        moved = [field_eval(point, points, coeffs) for point in baseline["reference_vertices"]]
        if case == "human-neutral":
            identity_error = max(vec_norm(vec_sub(a,b)) for a,b in zip(moved,baseline["reference_vertices"]))
            if identity_error > 1e-6:
                raise ValueError(f"human neutral raw-skin identity error {identity_error} m")
            # Preserve the original serialized coordinates bit for bit after
            # proving the zero-displacement field within the frozen tolerance.
            moved = [list(point) for point in baseline["reference_vertices"]]
        proxy_meshes = {}
        for proxy_id, mesh in reconciled_meshes.items():
            proxy_meshes[proxy_id] = {**mesh,
                "vertices": [field_eval(p,points,coeffs) for p in mesh["vertices"]],
                "rest_vertices": [field_eval(p,points,coeffs) for p in mesh["rest_vertices"]]}
        transported_samples = [{**row, "point": field_eval(row["point"],points,coeffs)}
                              for row in reconciled_samples]
        if case == "human-neutral":
            inspection_samples = ([{**row,"sample_variant":"original"} for row in original_samples]
                                  + [{**row,"sample_variant":"reconciled"} for row in transported_samples])
        else:
            inspection_samples = [dict(row) for row in transported_samples]
        support_sites = {key: field_eval(calibrate(value),points,coeffs)
                         for key,value in reconciled_support["rest_sites"].items()}
        case_output = output / case
        report["cases"][case] = {"control_ids": labels, "control_source": points,
            "control_target": targets, "control_residual_m": residual,
            "raw_deformed_vertices": moved, "raw_source_vertex_ids": baseline["reference_vertex_ids"],
            "source_faces": baseline["reference_faces"], "source_face_ids": baseline["reference_face_ids"],
            "identity": case == "human-neutral",
            "jacobian_grid": jacobian_grid(baseline["reference_vertices"], points, coeffs)}
        report["cases"][case]["transported_proxy_meshes"] = proxy_meshes
        report["cases"][case]["proxy_volumes_m3"] = {
            proxy_id: {"original": helper.proxy_volume(mesh["vertices"],mesh["faces"]),
                       "reconciled": helper.proxy_volume(reconciled_meshes[proxy_id]["vertices"],mesh["faces"]),
                       "transported": helper.proxy_volume(proxy_meshes[proxy_id]["vertices"],mesh["faces"]),
                       "nominal_dimensions": mesh["dimensions"]}
            for proxy_id,mesh in original_meshes.items()}
        report["cases"][case]["transported_support_sites"] = support_sites
        report["cases"][case]["transported_samples"] = transported_samples
        report["cases"][case]["inspection"] = inspect_module.inspect_case(
            bpy=bpy, Vector=Vector, BVHTree=BVHTree, helper=helper, render_scene=render_scene,
            case_id=case, output_dir=case_output,
            reference_vertices=baseline["reference_vertices"], reference_faces=baseline["reference_faces"],
            raw_vertices=moved, raw_faces=baseline["reference_faces"],
            vertex_ids=baseline["reference_vertex_ids"], face_ids=baseline["reference_face_ids"],
            proxy_meshes=proxy_meshes, support_sites=support_sites,
            support_edges=reconciled_support["edges"], samples=inspection_samples)
        write_json(output / "candidate-evidence.json", report)
    if len(report["cases"]) != 2:
        raise ValueError("required two-case matrix did not finish")
    write_json(output / "candidate-evidence.json", report)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--capture", action="store_true")
    parser.add_argument("--run-output", type=Path)
    parser.add_argument("--blender-worker", action="store_true")
    parser.add_argument("--source-root")
    parser.add_argument("--input-root")
    parser.add_argument("--output")
    cli_argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None
    args = parser.parse_args(cli_argv)
    if args.capture:
        capture()
    elif args.blender_worker:
        worker_main(args)
    elif args.run_output:
        run(args.run_output)
    else:
        parser.error("choose --capture, --run-output FRESH_PRIVATE_CACHE_PATH, or internal --blender-worker")


if __name__ == "__main__":
    main()
