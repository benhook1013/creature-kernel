"""Direct surface authoring study: an explicit, editable human control cage.

This is one static authored body, not a creature generator or anatomy solver.
Coordinates are metres: X left, Y posterior, Z up. Every section below stores
independent front/flank/rear points; no ellipse, mass envelope or old body is
sampled. Section names describe edit selections, not a dimensional body API.
The only geometric construction is reflection and shared-vertex quad stitching.
Blender's declared Catmull-Clark modifier is the sole surface fairing operation.
"""

from copy import deepcopy


VERSION = "direct-human-surface-03"


def default_definition():
    """Return the actual authored coordinates, including the branch boundaries."""
    return {
        "units": "metres",
        "axes": {"left": "+X", "posterior": "+Y", "up": "+Z"},
        "torso_half_rows": [
            {"name": "pelvic_outlet", "points": [
                [0, -.068, .925], [.056, -.085, .925], [.113, -.086, .927],
                [.167, -.039, .925], [.186, .013, .936], [.170, .079, .932],
                [.130, .119, .920], [.064, .120, .905], [0, .099, .914]]},
            # Final revision spreads this row and its neighbors vertically at
            # the flank: the previous tightly grouped rows retained a belt-like
            # ridge. Posterior fullness now turns over a broader height range.
            {"name": "lower_glute_turn", "points": [
                [0, -.084, .958], [.057, -.096, .958], [.116, -.089, .966],
                [.166, -.042, .978], [.187, .015, .981], [.176, .098, .970],
                [.128, .148, .952], [.060, .150, .950], [0, .106, .966]]},
            {"name": "glute_belly", "points": [
                [0, -.096, 1.008], [.057, -.105, 1.004], [.119, -.090, 1.006],
                [.166, -.045, 1.026], [.184, .016, 1.033], [.176, .110, 1.020],
                [.126, .160, 1.008], [.060, .164, 1.005], [0, .110, 1.020]]},
            {"name": "iliac_transition", "points": [
                [0, -.103, 1.091], [.057, -.107, 1.087], [.113, -.087, 1.088],
                [.157, -.041, 1.092], [.174, .011, 1.096], [.159, .084, 1.090],
                [.109, .133, 1.080], [.051, .139, 1.079], [0, .093, 1.090]]},
            {"name": "waist", "points": [
                [0, -.103, 1.183], [.052, -.103, 1.183], [.102, -.081, 1.187],
                [.135, -.042, 1.190], [.145, .006, 1.193], [.127, .059, 1.191],
                [.091, .085, 1.185], [.044, .085, 1.182], [0, .075, 1.184]]},
            {"name": "lower_ribcage", "points": [
                [0, -.121, 1.286], [.061, -.122, 1.286], [.117, -.104, 1.294],
                [.160, -.058, 1.302], [.173, .002, 1.310], [.156, .066, 1.308],
                [.113, .099, 1.300], [.055, .109, 1.296], [0, .105, 1.298]]},
            # A broad chest plane above the softer abdominal wall, not two
            # independently inflated pectoral lobes. The new row retains that
            # change of plane without a sharp horizontal crease.
            {"name": "lower_thoracic_plane", "points": [
                [0, -.139, 1.342], [.062, -.141, 1.342], [.125, -.119, 1.345],
                [.171, -.063, 1.350], [.179, .004, 1.352], [.163, .074, 1.357],
                [.121, .108, 1.358], [.057, .117, 1.359], [0, .110, 1.360]]},
            {"name": "axilla_chest", "points": [
                [0, -.141, 1.391], [.063, -.146, 1.392], [.134, -.119, 1.395],
                [.175, -.060, 1.390], [.176, .005, 1.390], [.167, .074, 1.395],
                [.126, .107, 1.405], [.059, .119, 1.409], [0, .112, 1.410]]},
            {"name": "clavicle_acromion", "points": [
                [0, -.062, 1.526], [.055, -.074, 1.535], [.115, -.066, 1.545],
                [.176, -.042, 1.525], [.213, .005, 1.510], [.184, .057, 1.525],
                [.120, .079, 1.535], [.055, .085, 1.550], [0, .078, 1.554]]},
            {"name": "neck_base", "points": [
                [0, -.053, 1.586], [.024, -.055, 1.588], [.045, -.044, 1.590],
                [.059, -.022, 1.588], [.064, .006, 1.587], [.056, .034, 1.589],
                [.043, .054, 1.596], [.022, .063, 1.601], [0, .064, 1.602]]},
            {"name": "neck_stub", "points": [
                [0, -.050, 1.657], [.023, -.049, 1.658], [.043, -.038, 1.659],
                [.054, -.017, 1.659], [.057, .007, 1.659], [.050, .033, 1.660],
                [.037, .052, 1.661], [.019, .060, 1.662], [0, .061, 1.662]]},
        ],
        # Back-to-front shared sagittal bridge. Both leg openings use these
        # same vertices in opposite traversal: there is no hidden overlapping
        # crotch cap. Its curved low middle gives the upper inner thighs room.
        "perineum_bridge": [
            [0, .076, .911], [0, .052, .887], [0, .027, .871],
            [0, .001, .865], [0, -.024, .873], [0, -.044, .891],
            [0, -.059, .911],
        ],
        # Explicit XY polygons, with row height and optional per-point height
        # edits. These are control vertices, not samples of a radius function.
        "left_leg_rows": [
            {"name": "upper_thigh", "height": .843, "xy": [
                [.066, -.097], [.102, -.103], [.145, -.087], [.179, -.045],
                [.186, .010], [.174, .064], [.143, .102], [.097, .105],
                [.055, .082], [.028, .051], [.017, .020], [.019, -.006],
                [.023, -.032], [.030, -.059], [.040, -.077], [.050, -.089]],
             "height_edits": {"2": .007, "3": .017, "4": .023, "5": .016,
                              "7": -.010, "8": -.011}},
            {"name": "thigh_belly", "height": .735, "xy": [
                [.081, -.105], [.118, -.108], [.153, -.084], [.180, -.044],
                [.184, .002], [.173, .047], [.143, .077], [.106, .086],
                [.070, .075], [.042, .050], [.027, .020], [.026, -.014],
                [.035, -.048], [.046, -.073], [.059, -.093], [.070, -.101]],
             "height_edits": {"2": .012, "3": .009, "8": -.010}},
            {"name": "distal_thigh", "height": .605, "xy": [
                [.090, -.079], [.119, -.084], [.146, -.068], [.165, -.035],
                [.167, .004], [.154, .040], [.133, .059], [.108, .064],
                [.084, .056], [.065, .040], [.053, .015], [.049, -.013],
                [.056, -.040], [.065, -.059], [.075, -.072], [.082, -.077]],
             "height_edits": {"2": .010, "9": -.014, "10": -.013}},
            {"name": "knee", "height": .513, "xy": [
                [.092, -.069], [.115, -.072], [.138, -.058], [.152, -.027],
                [.154, .004], [.145, .030], [.128, .043], [.108, .047],
                [.089, .043], [.072, .032], [.060, .013], [.058, -.011],
                [.064, -.034], [.073, -.053], [.083, -.064], [.088, -.068]],
             "height_edits": {"0": .004, "1": .006, "7": -.006}},
            {"name": "upper_calf", "height": .435, "xy": [
                [.090, -.044], [.113, -.046], [.138, -.031], [.155, -.003],
                [.158, .031], [.147, .061], [.126, .083], [.102, .088],
                [.078, .077], [.061, .057], [.052, .033], [.053, .009],
                [.062, -.014], [.071, -.031], [.080, -.040], [.086, -.043]],
             "height_edits": {"5": -.014, "6": -.020, "7": -.023,
                              "8": -.014}},
            {"name": "lower_calf", "height": .291, "xy": [
                [.086, -.030], [.105, -.032], [.126, -.022], [.140, -.002],
                [.144, .022], [.136, .046], [.120, .062], [.100, .067],
                [.082, .059], [.068, .044], [.061, .025], [.062, .006],
                [.068, -.012], [.075, -.024], [.080, -.028], [.083, -.030]],
             "height_edits": {}},
            {"name": "ankle", "height": .115, "xy": [
                [.086, -.022], [.101, -.024], [.118, -.016], [.128, -.003],
                [.131, .014], [.124, .029], [.111, .038], [.096, .040],
                [.083, .035], [.073, .026], [.068, .013], [.068, .001],
                [.072, -.011], [.078, -.019], [.081, -.021], [.084, -.022]],
             "height_edits": {"3": -.009, "10": .005}},
            {"name": "foot_stub", "height": .065, "xy": [
                [.084, -.039], [.102, -.041], [.121, -.031], [.132, -.015],
                [.134, .004], [.129, .023], [.115, .034], [.098, .037],
                [.082, .032], [.071, .022], [.066, .008], [.066, -.007],
                [.070, -.021], [.076, -.032], [.079, -.037], [.082, -.039]],
             "height_edits": {}},
        ],
        # Ten independent points per relaxed-arm section in a fixed authored
        # plane. u is posterior; v points outward/up in the A-pose plane.
        # Their uneven distribution follows the ten-vertex shoulder opening.
        "arm_plane_v": [.948683298050514, 0, .316227766016838],
        "left_arm_rows": [
            {"name": "deltoid", "center": [.250, .001, 1.452], "uv": [
                [-.048, -.038], [-.026, -.060], [.004, -.066], [.037, -.050],
                [.057, -.021], [.053, .043], [.029, .075], [-.002, .084],
                [-.040, .072], [-.063, .026]]},
            {"name": "upper_arm", "center": [.275, .001, 1.352], "uv": [
                [-.046, -.035], [-.024, -.055], [.004, -.059], [.032, -.045],
                [.049, -.018], [.046, .033], [.026, .057], [-.003, .066],
                [-.034, .057], [-.055, .021]]},
            {"name": "biceps_triceps", "center": [.299, .002, 1.268], "uv": [
                [-.045, -.031], [-.024, -.046], [.006, -.052], [.034, -.041],
                [.049, -.016], [.046, .027], [.023, .045], [-.005, .051],
                [-.034, .043], [-.054, .015]]},
            {"name": "elbow", "center": [.326, .005, 1.169], "uv": [
                [-.030, -.025], [-.016, -.037], [.008, -.041], [.031, -.032],
                [.041, -.011], [.034, .022], [.016, .036], [-.005, .040],
                [-.026, .032], [-.036, .010]]},
            {"name": "forearm_belly", "center": [.351, -.001, 1.086], "uv": [
                [-.035, -.027], [-.019, -.037], [.004, -.041], [.027, -.033],
                [.037, -.012], [.036, .027], [.021, .041], [-.004, .045],
                [-.030, .037], [-.046, .010]]},
            {"name": "distal_forearm", "center": [.387, -.010, .981], "uv": [
                [-.024, -.022], [-.013, -.028], [.004, -.030], [.020, -.025],
                [.027, -.010], [.026, .016], [.013, .025], [-.003, .029],
                [-.020, .024], [-.030, .007]]},
            {"name": "wrist", "center": [.403, -.014, .932], "uv": [
                [-.020, -.019], [-.010, -.024], [.004, -.025], [.017, -.020],
                [.023, -.007], [.023, .014], [.012, .022], [-.003, .025],
                [-.017, .020], [-.025, .006]]},
            {"name": "hand_stub", "center": [.417, -.018, .897], "uv": [
                [-.020, -.021], [-.010, -.028], [.004, -.029], [.017, -.024],
                [.024, -.008], [.024, .016], [.012, .026], [-.003, .029],
                [-.017, .024], [-.025, .006]]},
        ],
        "shoulder_socket": {"lower_row": "axilla_chest",
                            "upper_row": "clavicle_acromion",
                            "half_edges": [2, 3, 4, 5]},
        "sculpt_operations": [],
        "authoring_notes": [
            "Fresh static surface; dimensions jointly chosen for visible form.",
            "Lower posterior belly is fuller than upper iliac transition.",
            "Posterior midline is shallower than bilateral glute surfaces.",
            "Front chest, ribcage, abdomen and posterior lordosis edited separately.",
            "Perineum is a shared curved edge chain, not a pointed merged pole.",
            "Shoulders branch from open chest quads; no overlapping limb objects.",
            "Neutral, modestly stylized human; no sex, population or clinical claim.",
            "Revision01: two explicit torso rows retain lower-thoracic and lower-glute planes.",
            "Revision01: shallow broad chest, medial glute placement and deltoid volume edited.",
            "Revision01: knee anterior plane and proximal forearm breadth receive modest edits.",
            "Revision02: existing pelvic rows redistributed; no new topology or detail.",
            "Revision02: lateral width dip removed and tightly clustered flank heights spread.",
            "Revision02: posterior fullness broadened over height and width; lower peak softened.",
            "Revision02: posterior outlet lowered; shared perineal chain remains unchanged.",
        ],
    }


def author_body(definition=None):
    """Materialize only this explicit control cage; do not run subdivision here."""
    definition = deepcopy(default_definition() if definition is None else definition)
    vertices, vertex_ids, faces, face_ids, regions = [], [], [], [], []
    landmarks = {}

    def vertex(name, point, role):
        index = len(vertices)
        vertices.append([float(v) for v in point])
        vertex_ids.append(name)
        landmarks[name] = {"vertex_id": name, "position": vertices[-1][:],
                           "role": role}
        return index

    def face(indices, region):
        faces.append(list(indices))
        face_ids.append("surface:%05d" % (len(faces) - 1))
        regions.append(region)

    def stitch(a, b, region, reverse=False):
        if len(a) != len(b):
            raise ValueError("Authored edge loops must have equal vertex counts")
        for j in range(len(a)):
            k = (j + 1) % len(a)
            quad = [a[j], a[k], b[k], b[j]]
            face(quad[::-1] if reverse else quad, region)

    torso = []
    for row in definition["torso_half_rows"]:
        half = row["points"]
        if len(half) != 9 or half[0][0] != 0 or half[-1][0] != 0:
            raise ValueError("Torso rows require nine points, with two sagittal ends")
        full = half + [[-p[0], p[1], p[2]] for p in half[-2:0:-1]]
        torso.append([vertex("torso:%s:%02d" % (row["name"], j), point,
                             row["name"]) for j, point in enumerate(full)])

    row_names = [row["name"] for row in definition["torso_half_rows"]]
    socket = definition["shoulder_socket"]
    shoulder_row = row_names.index(socket["lower_row"])
    if row_names[shoulder_row + 1] != socket["upper_row"]:
        raise ValueError("Shoulder socket rows must be adjacent")
    omitted = set(socket["half_edges"])
    omitted.update(15 - j for j in socket["half_edges"])
    for r in range(len(torso) - 1):
        for j in range(16):
            if r == shoulder_row and j in omitted:
                continue
            k = (j + 1) % 16
            face([torso[r][j], torso[r][k], torso[r + 1][k], torso[r + 1][j]],
                 "torso:" + row_names[r])
    face(torso[-1], "deferred:neck_cap")

    bridge = [vertex("perineum:%02d" % j, point, "perineal_bridge")
              for j, point in enumerate(definition["perineum_bridge"])]
    if len(bridge) != 7:
        raise ValueError("The authored pelvic split requires seven shared bridge points")

    for side, sign in (("left", 1), ("right", -1)):
        # Both loops correspond anatomically front -> outer -> back -> inner.
        # Reflection reverses winding, so right-side faces reverse once.
        root = ([torso[0][j] for j in range(9)] if sign == 1 else
                [torso[0][(-j) % 16] for j in range(9)]) + bridge
        previous = root
        for row in definition["left_leg_rows"]:
            if len(row["xy"]) != 16:
                raise ValueError("Each leg row needs sixteen authored control points")
            current = []
            for j, (x, y) in enumerate(row["xy"]):
                z = row["height"] + row["height_edits"].get(str(j), 0)
                current.append(vertex("%s_leg:%s:%02d" % (side, row["name"], j),
                                      [sign * x, y, z], row["name"]))
            # The leg loops face upward while the branch proceeds downward.
            stitch(previous, current, side + ":" + row["name"], reverse=sign == 1)
            previous = current
        face(previous[::-1] if sign == 1 else previous, side + ":deferred_foot_cap")

        j0, j1 = min(socket["half_edges"]), max(socket["half_edges"]) + 1
        indices = list(range(j0, j1 + 1))
        map_j = (lambda j: j) if sign == 1 else (lambda j: (-j) % 16)
        previous = ([torso[shoulder_row][map_j(j)] for j in indices] +
                    [torso[shoulder_row + 1][map_j(j)] for j in indices[::-1]])
        for row in definition["left_arm_rows"]:
            if len(row["uv"]) != len(previous):
                raise ValueError("Arm row must match the authored shoulder boundary")
            center, v_axis = row["center"], definition["arm_plane_v"]
            current = []
            for j, (u, v) in enumerate(row["uv"]):
                point = [sign * (center[0] + v * v_axis[0]),
                         center[1] + u, center[2] + v * v_axis[2]]
                current.append(vertex("%s_arm:%s:%02d" % (side, row["name"], j),
                                      point, row["name"]))
            stitch(previous, current, side + ":" + row["name"], reverse=sign == -1)
            previous = current
        face(previous if sign == 1 else previous[::-1], side + ":deferred_hand_cap")

    if definition["sculpt_operations"]:
        raise ValueError("This study records direct coordinate edits only; no brush evaluator")
    return {
        "version": VERSION, "vertices": vertices, "faces": faces,
        "vertex_ids": vertex_ids, "face_ids": face_ids, "face_regions": regions,
        "landmarks": landmarks,
        "display": {"subdivision_levels": 2, "render_subdivision_levels": 2,
                    "shade_smooth": True},
        "provenance": {
            "definition": definition,
            "method": "Explicit authored polygon cage; bilateral reflection; welded branches",
            "topology": "16-sided torso and legs, 10-sided shoulder/arm branches; shared perineum",
            "surface_evaluation": "Blender Catmull-Clark level2, smooth shading; no other modifiers",
            "external_geometry": None, "old_generator_dependency": None,
            "revision": "second and final visible revision after candidate002 four-view and cage appraisal",
        },
        "limitations": [
            "Static neutral human authoring diagnostic, not a hands-off creature generator.",
            "Unvalidated shape; subjective paired image appraisal is required.",
            "No frame, independent tissue, material binding, pose or anthropomorphic transfer.",
            "Head, hands and feet are deliberately deferred terminal stubs.",
            "No claim of clinical anatomy, population representation or production topology.",
        ],
    }
