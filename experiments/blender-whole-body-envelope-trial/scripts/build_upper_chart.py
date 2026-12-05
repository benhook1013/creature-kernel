"""One-time, reference-specific upper chart; no import-time geometry or I/O.

All input coordinates are the existing calibrated reference WORLD metres.
Selections below were authored from the frozen 10,582-vertex external surface,
not transferred from recipe joints or from the unrelated authored cage.  They
are experimental exterior landmarks.  Inferred joint centres remain geometric
hypotheses; neither the sections nor their centroids establish skeletal anatomy.

Only the preparation launcher may call ``compile_upper_chart``.  Matrix runs
must load its frozen JSON result.  No per-case selection or fitting is supported.
"""

import heapq
import math


SEGMENTS = (
    "thorax", "shoulder_bridge.L", "upper_arm.L", "forearm.L",
    "shoulder_bridge.R", "upper_arm.R", "forearm.R",
)

# Ordinal IDs in the immutable raw external reference.  Incident polygon IDs
# and exact coordinates are retained in the returned artifact, never inferred
# from similarly numbered vertices in another mesh.
LANDMARK_IDS = {
    "neck_front": 9322, "neck_back": 8056,
    "sternum_surface": 9150, "back_midline": 8077,
    "shoulder_tip.L": 9573, "shoulder_tip.R": 4277,
    "axillary_front.L": 9201, "axillary_front.R": 3917,
    "axillary_back.L": 8348, "axillary_back.R": 3092,
    "elbow_front.L": 8269, "elbow_front.R": 3013,
    "elbow_back.L": 8304, "elbow_back.R": 3048,
    "wrist_front.L": 10179, "wrist_front.R": 4883,
    "wrist_back.L": 10022, "wrist_back.R": 4726,
}


def _add(a, b):
    return [a[i] + b[i] for i in range(3)]


def _sub(a, b):
    return [a[i] - b[i] for i in range(3)]


def _mul(a, k):
    return [x * k for x in a]


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0]]


def _norm(a):
    return math.sqrt(_dot(a, a))


def _unit(a):
    n = _norm(a)
    if n <= 1e-12:
        raise ValueError("Degenerate upper-chart direction")
    return _mul(a, 1.0 / n)


def _mid(a, b):
    return _mul(_add(a, b), 0.5)


def _frame(origin, end):
    delta = _sub(end, origin)
    axis = _unit(delta)
    # +Y is posterior. T x D = A; no implicit left/right sign convention.
    depth = _unit(_sub([0.0, 1.0, 0.0], _mul(axis, axis[1])))
    transverse = _unit(_cross(depth, axis))
    return {"origin": list(origin), "end": list(end), "axis": axis,
            "transverse": transverse, "depth": depth, "length": _norm(delta)}


def _graph(vertices, faces):
    graph = [dict() for _ in vertices]
    for face in faces:
        for a, b in zip(face, face[1:] + face[:1]):
            length = _norm(_sub(vertices[a], vertices[b]))
            if length <= 1e-12:
                raise ValueError("Zero-length graph edge")
            graph[a][b] = length
            graph[b][a] = length
    return graph


def _nearest(vertices, point):
    return min(range(len(vertices)),
               key=lambda i: (_dot(_sub(vertices[i], point),
                                   _sub(vertices[i], point)), i))


def _component(graph, start, blocked):
    if start in blocked:
        raise ValueError("Component witness belongs to its cutting section")
    found = {start}
    todo = [start]
    while todo:
        i = todo.pop()
        for j in graph[i]:
            if j not in blocked and j not in found:
                found.add(j)
                todo.append(j)
    return found


def _geodesic_ball(graph, start, radius):
    distances = {start: 0.0}
    queue = [(0.0, start)]
    while queue:
        distance, i = heapq.heappop(queue)
        if distance != distances[i]:
            continue
        for j, edge in graph[i].items():
            new = distance + edge
            if new <= radius and new < distances.get(j, math.inf):
                distances[j] = new
                heapq.heappush(queue, (new, j))
    return sorted(distances)


def _section(vertices, faces, z, side, name):
    """Exact edge/plane intersections, with connected-loop provenance.

    Horizontal sections are deliberately described as horizontal, not sections
    normal to a measured bone.  No candidate mesh is created or modified.
    """
    points, links, provenance = {}, {}, {}
    for fi, face in enumerate(faces):
        hits = []
        for a, b in zip(face, face[1:] + face[:1]):
            da, db = vertices[a][2] - z, vertices[b][2] - z
            if abs(da) < 1e-12 or abs(db) < 1e-12:
                raise ValueError(f"{name}: section crosses an exact vertex")
            if da * db < 0.0:
                key = tuple(sorted((a, b)))
                t = -da / (db - da)
                points[key] = _add(vertices[a], _mul(_sub(vertices[b], vertices[a]), t))
                hits.append(key)
        if not hits:
            continue
        if len(hits) != 2:
            raise ValueError(f"{name}: polygon has ambiguous section intersection")
        a, b = hits
        links.setdefault(a, set()).add(b)
        links.setdefault(b, set()).add(a)
        provenance[frozenset((a, b))] = fi
    if not points or any(len(links[k]) != 2 for k in points):
        raise ValueError(f"{name}: non-closed section graph")
    unseen, loops = set(points), []
    while unseen:
        start = min(unseen)
        order, previous, current = [], None, start
        while True:
            order.append(current)
            unseen.discard(current)
            nxt = min(links[current] - ({previous} if previous else set()))
            previous, current = current, nxt
            if current == start:
                break
            if current in order:
                raise ValueError(f"{name}: section does not form a simple cycle")
        ps = [points[k] for k in order]
        # Arms are disconnected closed loops at these declared levels. Reject a
        # torso/arm merged loop rather than taking its lateral subset.
        if all(side * p[0] > 0.19 for p in ps):
            loops.append((order, ps))
    if len(loops) != 1:
        raise ValueError(f"{name}: expected one isolated arm loop, got {len(loops)}")
    order, ps = loops[0]
    twice_area = sum(p[0] * q[1] - q[0] * p[1]
                     for p, q in zip(ps, ps[1:] + ps[:1]))
    if abs(twice_area) <= 1e-10:
        raise ValueError(f"{name}: zero section area")
    centroid = []
    for axis in (0, 1):
        centroid.append(sum((p[axis] + q[axis]) * (p[0] * q[1] - q[0] * p[1])
                            for p, q in zip(ps, ps[1:] + ps[:1])) / (3 * twice_area))
    centroid.append(z)
    return {"name": name, "plane_origin": [0.0, 0.0, z],
            "plane_normal": [0.0, 0.0, 1.0], "points": ps,
            "edge_vertex_ids": [list(k) for k in order],
            "face_ids": [provenance[frozenset((a, b))]
                         for a, b in zip(order, order[1:] + order[:1])],
            "centroid": centroid, "area": abs(twice_area) / 2,
            "vertex_ids": sorted({i for edge in order for i in edge}),
            "interpretation": "Exterior horizontal section; centroid is not a verified joint centre"}


def _virtual_dirichlet_graph(vertices, graph, seeds, constraints):
    """Split graph edges at exact section points; never change the cage mesh."""
    augmented = [dict(neighbors) for neighbors in graph]
    fixed = dict(seeds)
    by_edge, rows = {}, []
    for section, role in constraints:
        if len(section["points"]) != len(section["edge_vertex_ids"]):
            raise ValueError("Section point/edge provenance counts differ")
        for index, (point, edge) in enumerate(zip(section["points"], section["edge_vertex_ids"])):
            a, b = sorted(edge)
            if b not in graph[a] or a not in graph[b]:
                raise ValueError("Virtual section seed does not lie on an original graph edge")
            delta = _sub(vertices[b], vertices[a])
            parameter = _dot(_sub(point, vertices[a]), delta) / _dot(delta, delta)
            reconstructed = _add(vertices[a], _mul(delta, parameter))
            if not 0.0 < parameter < 1.0 or _norm(_sub(reconstructed, point)) > 1e-10:
                raise ValueError("Virtual Dirichlet seed is not an exact interior edge intersection")
            existing = next((row for row in rows if _norm(_sub(row["position_m"], point)) <= 1e-12), None)
            if existing is not None:
                if existing["role"] != role:
                    raise ValueError("Conflicting Dirichlet roles at the same exact section location")
                if existing["edge_vertex_ids"] != [a, b]:
                    raise ValueError("Coincident section constraints belong to different graph edges")
                existing["section_names"].append(section["name"])
                existing["source_face_ids"] = sorted(set(existing["source_face_ids"]) |
                                                     {section["face_ids"][index-1], section["face_ids"][index]})
                continue
            row = {"edge_vertex_ids": [a, b], "edge_parameter": parameter,
                   "position_m": list(point), "role": role,
                   "section_names": [section["name"]],
                   "source_face_ids": sorted({section["face_ids"][index-1], section["face_ids"][index]})}
            by_edge.setdefault((a, b), []).append(row)
            rows.append(row)
    ordered_rows = []
    for (a, b), intersections in sorted(by_edge.items()):
        original_length = graph[a][b]
        if abs(original_length-graph[b][a]) > 1e-12:
            raise ValueError("Original graph edge lengths are not symmetric")
        del augmented[a][b]
        del augmented[b][a]
        previous, previous_parameter = a, 0.0
        for row in sorted(intersections, key=lambda item: item["edge_parameter"]):
            node = len(augmented)
            augmented.append({})
            interval_length = (row["edge_parameter"]-previous_parameter)*original_length
            if interval_length <= 0.0:
                raise ValueError("Virtual graph has coincident or unordered constraints")
            augmented[previous][node] = interval_length
            augmented[node][previous] = interval_length
            fixed[node] = row["role"]
            row["virtual_graph_node_id"] = node
            ordered_rows.append(row)
            previous, previous_parameter = node, row["edge_parameter"]
        final_length = (1.0-previous_parameter)*original_length
        if final_length <= 0.0:
            raise ValueError("Virtual graph has a nonpositive final edge interval")
        augmented[previous][b] = final_length
        augmented[b][previous] = final_length
    return augmented, fixed, ordered_rows


def _harmonic_weights(graph, seeds):
    """Connected-cage Dirichlet interpolation with inverse edge-length weights.

    Closed shaft seed belts and the fixed medial thorax separate the domains.
    Adjacent surfaces across the empty axilla cannot influence one another:
    original mesh edges, subdivided at exact virtual section constraints,
    participate. No nearest-bone classification occurs.
    """
    rows = [[1.0] + [0.0] * (len(SEGMENTS) - 1) for _ in graph]
    for i, segment in seeds.items():
        rows[i] = [float(k == SEGMENTS.index(segment)) for k in range(len(SEGMENTS))]
    free = [i for i in range(len(graph)) if i not in seeds]
    stencils = {i: [(j, 1 / length) for j, length in sorted(graph[i].items())]
                for i in free}
    change = math.inf
    for iteration in range(5000):
        change = 0.0
        for i in free:
            stencil = stencils[i]
            total = sum(w for _, w in stencil)
            new = [sum(w * rows[j][k] for j, w in stencil) / total
                   for k in range(len(SEGMENTS))]
            change = max(change, max(abs(a - b) for a, b in zip(new, rows[i])))
            rows[i] = new
        if change < 1e-11:
            break
    else:
        raise ValueError("Upper cage Dirichlet weights did not converge")
    # Eliminate only solver roundoff. Exact fixed thorax and disconnected
    # contralateral domains remain exact; this is not an observed-result fit.
    for i, row in enumerate(rows):
        row = [w if w >= 1e-9 else 0.0 for w in row]
        total = sum(row)
        rows[i] = [w / total for w in row]
    return rows, {"iterations": iteration + 1, "maximum_last_update": change,
                  "tolerance": 1e-11, "roundoff_drop_threshold": 1e-9,
                  "method": "Dirichlet harmonic weights on connected inverse-edge-length cage graph"}


def compile_upper_chart(source_vertices, source_faces, cage_vertices, cage_triangles):
    """Return the complete JSON-safe, preparation-only upper chart artifact."""
    if (len(source_vertices), len(source_faces), len(cage_vertices), len(cage_triangles)) != (10582, 10590, 2012, 4020):
        raise ValueError("Upper chart requires the exact frozen reference/cage populations")
    # Fail on recipe-space or unrelated source inputs even if counts match.
    if _norm(_sub(source_vertices[9573], [0.2265657, 0.0420751, 1.5491639])) > 5e-6:
        raise ValueError("Upper chart source is not the calibrated frozen external surface")
    source_graph = _graph(source_vertices, source_faces)
    cage_graph = _graph(cage_vertices, cage_triangles)
    landmarks = {}
    for name, index in LANDMARK_IDS.items():
        point = list(source_vertices[index])
        nearest = _nearest(cage_vertices, point)
        landmarks[name] = {"source_vertex_id": index, "position": point,
                           "source_face_ids": [i for i, face in enumerate(source_faces) if index in face],
                           "nearest_cage_vertex_id": nearest,
                           "nearest_cage_distance": _norm(_sub(cage_vertices[nearest], point)),
                           "status": "Authored exterior surface marker; anatomical name is an operational hypothesis"}
    pos = {k: v["position"] for k, v in landmarks.items()}
    anchors = {"chest": _mid(pos["sternum_surface"], pos["back_midline"]),
               "neck": _mid(pos["neck_front"], pos["neck_back"])}
    sections, cage_sections, inference = {}, {}, {}
    source_domains, cage_domains = {}, {}
    for side, sign in (("L", 1), ("R", -1)):
        elbow_z = _mid(pos[f"elbow_front.{side}"], pos[f"elbow_back.{side}"])[2]
        wrist_z = _mid(pos[f"wrist_front.{side}"], pos[f"wrist_back.{side}"])[2]
        levels = {"upper-proximal": 1.34, "upper-shaft": 1.30,
                  "elbow": elbow_z, "forearm-proximal": 1.18,
                  "forearm-shaft": 1.08, "wrist": wrist_z}
        for label, z in levels.items():
            name = f"{label}.{side}"
            sections[name] = _section(source_vertices, source_faces, z, sign, name)
            cage_sections[name] = _section(cage_vertices, cage_triangles, z, sign, name)
        offset = [-sign * 0.020, 0.0, -0.035]
        anchors[f"shoulder.{side}"] = _add(pos[f"shoulder_tip.{side}"], offset)
        anchors[f"elbow.{side}"] = list(sections[f"elbow.{side}"]["centroid"])
        anchors[f"wrist.{side}"] = list(sections[f"wrist.{side}"]["centroid"])
        inference[f"shoulder.{side}"] = {
            "method": "Exterior shoulder marker plus declared inward/downward offset",
            "source_landmark": f"shoulder_tip.{side}", "offset_m": offset,
            "uncertainty": "Unmeasured; 20 mm inward and 35 mm down are geometric authoring assumptions, not anatomical estimates"}
        for joint in ("elbow", "wrist"):
            inference[f"{joint}.{side}"] = {
                "method": "Area centroid of closed exterior section at mean front/back marker height",
                "source_section": f"{joint}.{side}", "offset_m": [0.0, 0.0, 0.0],
                "uncertainty": "Unmeasured interior centre; section centroid need not coincide with joint rotation centre"}
        for vertices, graph, loops, domains in (
                (source_vertices, source_graph, sections, source_domains),
                (cage_vertices, cage_graph, cage_sections, cage_domains)):
            cut = set(loops[f"upper-proximal.{side}"]["vertex_ids"])
            witness = _nearest(vertices, anchors[f"wrist.{side}"])
            domain = _component(graph, witness, cut)
            if not domain or any(sign * vertices[i][0] < 0.15 for i in domain):
                raise ValueError(f"{side}: arm section did not separate a distal arm component")
            domains[side] = domain
    frames = {"thorax": _frame([0.0, 0.0, 0.0], [0.0, 0.0, 1.0])}
    for side in ("L", "R"):
        frames[f"shoulder_bridge.{side}"] = _frame(anchors["chest"], anchors[f"shoulder.{side}"])
        frames[f"upper_arm.{side}"] = _frame(anchors[f"shoulder.{side}"], anchors[f"elbow.{side}"])
        frames[f"forearm.{side}"] = _frame(anchors[f"elbow.{side}"], anchors[f"wrist.{side}"])
    distal = cage_domains["L"] | cage_domains["R"]
    cut_boundary = set().union(*(set(cage_sections[f"upper-proximal.{side}"]["vertex_ids"])
                                 for side in ("L", "R")))
    neck_threshold = anchors["neck"][2] - 0.015
    seeds = {i: "thorax" for i, p in enumerate(cage_vertices)
             if abs(p[0]) <= 0.13 or p[2] >= neck_threshold
             or (p[2] <= 1.34 and i not in distal and i not in cut_boundary)}
    seed_provenance = {"thorax": sorted(seeds)}
    virtual_constraints = []
    for side in ("L", "R"):
        segment = f"shoulder_bridge.{side}"
        ids = _geodesic_ball(cage_graph, landmarks[f"shoulder_tip.{side}"]["nearest_cage_vertex_id"], 0.032)
        if not ids:
            raise ValueError(f"Empty seed population: {segment}")
        for i in ids:
            if i in seeds and seeds[i] != "thorax":
                raise ValueError("Conflicting original graph seed roles")
            if cage_vertices[i][2] >= neck_threshold or abs(cage_vertices[i][0]) <= 0.13:
                raise ValueError("Bridge seed would overwrite a fixed neck/medial-thorax vertex")
            seeds[i] = segment
        seed_provenance[segment] = ids
        for role, names in ((f"upper_arm.{side}", ("upper-proximal", "upper-shaft")),
                            (f"forearm.{side}", ("forearm-proximal", "forearm-shaft"))):
            seed_provenance[role] = []  # Constraints are virtual, not cage vertex seeds.
            virtual_constraints.extend((cage_sections[f"{name}.{side}"], role) for name in names)
    seed_provenance["thorax"] = sorted(i for i, segment in seeds.items() if segment == "thorax")
    solve_graph, solve_seeds, virtual_seeds = _virtual_dirichlet_graph(
        cage_vertices, cage_graph, seeds, virtual_constraints)
    weights, solver = _harmonic_weights(solve_graph, solve_seeds)
    weights = weights[:len(cage_vertices)]
    solver.update({"original_vertex_count": len(cage_vertices),
                   "augmented_graph_node_count": len(solve_graph),
                   "virtual_dirichlet_node_count": len(virtual_seeds)})
    attachments = []
    masks = {name: [] for name in ("neck-head-fixed", "left-arm", "right-arm",
                                  "left-shoulder-collar", "right-shoulder-collar",
                                  "left-elbow-collar", "right-elbow-collar", "lower-body-fixed")}
    for i, (point, row) in enumerate(zip(cage_vertices, weights)):
        entries = []
        for segment, weight in zip(SEGMENTS, row):
            if weight == 0.0:
                continue
            frame = frames[segment]
            delta = _sub(point, frame["origin"])
            entries.append({"segment": segment, "weight": weight,
                            "material_coordinates": [_dot(delta, frame[k]) for k in ("axis", "transverse", "depth")]})
        attachments.append(entries)
        if point[2] >= neck_threshold:
            masks["neck-head-fixed"].append(i)
        if point[2] <= 1.0 and i not in distal:
            masks["lower-body-fixed"].append(i)
        for side, word, sign in (("L", "left", 1), ("R", "right", -1)):
            own = {e["segment"]: e["weight"] for e in entries}
            other = "R" if side == "L" else "L"
            if sign * point[0] > 0 and any(k.endswith(f".{other}") for k in own):
                raise ValueError("Contralateral chain weight crossed the fixed medial thorax")
            if any(k.endswith(f".{side}") for k in own):
                masks[f"{word}-arm"].append(i)
            if own.get(f"shoulder_bridge.{side}", 0) > 0 and len(own) > 1:
                masks[f"{word}-shoulder-collar"].append(i)
            if own.get(f"upper_arm.{side}", 0) > 0 and own.get(f"forearm.{side}", 0) > 0:
                masks[f"{word}-elbow-collar"].append(i)
    for name in ("neck-head-fixed", "lower-body-fixed"):
        if any(attachments[i] != [{"segment": "thorax", "weight": 1.0,
                                  "material_coordinates": [cage_vertices[i][2], cage_vertices[i][0], cage_vertices[i][1]]}]
               for i in masks[name]):
            raise ValueError(f"{name} contains a nonidentity upper attachment")
    if any(not masks[name] for name in masks):
        raise ValueError("A declared upper chart measurement/collar population is empty")
    return {
        "version": "reference-upper-chart-001", "coordinate_space": "calibrated external reference world metres; do not transform again",
        "anchors": anchors, "frames": frames, "attachments": attachments,
        "masks": masks, "landmarks": landmarks, "joint_inference": inference,
        "thorax_inference": {"chest": "Midpoint of sternum/back exterior markers",
                             "neck": "Midpoint of front/back neck markers",
                             "uncertainty": "Operational support line only; no spine or clavicle anatomy recovered"},
        "sections": sections, "cage_sections": cage_sections,
        "source_masks": {"left-arm": sorted(source_domains["L"]), "right-arm": sorted(source_domains["R"]),
                         "neck-head-fixed": [i for i, p in enumerate(source_vertices) if p[2] >= neck_threshold]},
        "collars": {"seed_vertex_ids": seed_provenance, "solver": solver,
                    "virtual_seed_nodes": virtual_seeds,
                    "unresolved_cut_boundary_vertex_ids": sorted(cut_boundary),
                    "thorax_seed_rule": "Medial/neck criteria unchanged; lower not-distal criterion excludes original upper-proximal section edge endpoints, which remain unresolved unless separately fixed or bridge-seeded",
                    "bridge_seed_geodesic_radius_m": 0.032, "neck_fixed_min_z": neck_threshold,
                    "parent_sets": {"shoulder": ["thorax", "shoulder_bridge.SIDE", "upper_arm.SIDE"],
                                    "elbow": ["upper_arm.SIDE", "forearm.SIDE"]},
                    "policy": "Original connected cage graph with exact section-intersection virtual Dirichlet nodes; original mesh and binding unchanged; fixed medial thorax; no across-air armpit assignment"},
        "query_policy": "Nearest frozen reference-cage triangle with deterministic tie break; barycentric interpolation of frozen vertex weights; never refit to a generated case",
        "girth": {"segments": ["upper_arm.L", "upper_arm.R"], "material_u_window": [0.12, 0.88],
                  "profile": "sin(pi*(u-0.12)/0.76)^2 inside window, zero outside; masked once by upper-arm attachment weight"},
        "guide_edges": [["chest", "neck"]] + [[a, b] for side in ("L", "R") for a, b in
                         (("chest", f"shoulder.{side}"), (f"shoulder.{side}", f"elbow.{side}"),
                          (f"elbow.{side}", f"wrist.{side}"))],
        "limitations": ["Reference-specific authored exterior selections, not an automatic landmark detector",
                        "Joint centres and shoulder bridge are unvalidated geometric hypotheses",
                        "Graph interpolation is geometric attachment knowledge, not muscle or scapular mechanics",
                        "Hands attach to forearms; head attaches to fixed thorax; no detailed articulation is introduced"],
    }
