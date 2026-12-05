"""Independent pelvic support, attached mass lofts, and material skin patches.

Exploratory human-anatomy abstraction in metres: +X is left, +Y posterior,
+Z superior. No reference-skin radii, output fitting, unions, contact correction,
or per-case correspondence changes occur. The frozen frame backend is supplied
by the harness and supplies skeletal frames plus contextual skin only.

The authored mass surfaces below are the actual surfaces sampled by treated
skin. A weighted interface is NOT an outer union and can pass inside a mass;
that is an observable failure, never repaired by this module. Replay is saved
arithmetic, not a portable runtime or independent deformation validation.
"""
from copy import deepcopy
from hashlib import sha256
import json
from math import cos, sin, pi, sqrt, isfinite

VERSION = "pelvic-independent-mass-01"
SIDES = (("left", "L", 1.0), ("right", "R", -1.0))
KINDS = ("glute_main", "glute_medius", "adductor", "hamstring")
IDENTITY = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]


def _add(a, b):
    return [a[i] + b[i] for i in range(3)]


def _sub(a, b):
    return [a[i] - b[i] for i in range(3)]


def _mul(a, v):
    return [x * v for x in a]


def _dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def _cross(a, b):
    return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]


def _unit(v):
    length = sqrt(_dot(v, v))
    if length < 1e-12:
        raise ValueError("Degenerate anatomical surface/frame")
    return _mul(v, 1.0 / length)


def _mv(matrix, v):
    return [_dot(row, v) for row in matrix]


def _blend(values, weights):
    return [sum(v[i] * w for v, w in zip(values, weights)) for i in range(3)]


def _lerp(a, b, t):
    return _add(_mul(a, 1.0-t), _mul(b, t))


def _smooth(t):
    t = max(0.0, min(1.0, t))
    return t*t*(3.0-2.0*t)


def _finite(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError(f"{label} must be a finite number")
    return float(value)


def _digest(value):
    value = {k: v for k, v in value.items() if k != "recipe_sha256"}
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode()).hexdigest()


def default_inputs():
    return {
        "frame": {
            "structure": {"shoulder_spread": 0.0, "hip_spread": 0.0, "limb_length_scale": 1.0},
            "tissue": {"fullness": 1.0, "regions": {}},
            "pose": {"side": "L", "shoulder_abduction": 0.0, "elbow_flexion": 0.0,
                     "hip_flexion": 0.0, "knee_flexion": 0.0}},
        "support": {"iliac_spread": 0.0},
        "mass": {f"{kind}_fullness": 1.0 for kind in KINDS},
        "skin": {"superficial_allowance": 0.006},
    }


def _inputs(value):
    defaults = default_inputs()
    if not isinstance(value, dict) or set(value) - set(defaults):
        raise ValueError("Unknown anatomy input group")
    result = deepcopy(defaults)
    # Frame validation/merging is owned by the supplied frozen backend.
    result["frame"] = deepcopy(value.get("frame", result["frame"]))
    for group in ("support", "mass", "skin"):
        supplied = value.get(group, {})
        if not isinstance(supplied, dict) or set(supplied) - set(defaults[group]):
            raise ValueError(f"Unknown {group} control")
        result[group].update(supplied)
        for key, number in result[group].items():
            result[group][key] = _finite(number, key)
    if any(v <= 0.0 for v in result["mass"].values()):
        raise ValueError("Mass fullness must be positive")
    if result["skin"]["superficial_allowance"] < 0.0:
        raise ValueError("Skin allowance must be nonnegative")
    return result


def _support_definition():
    """Independent support offsets; no authored-skin guide marker is read.

    Pelvic coordinates are [outward, posterior, superior] metres relative to
    the structural hip (sacrum uses pelvis). Femoral coordinates are normalized
    shaft station, outward metres, posterior metres in the rest femoral frame.
    """
    sites = {
        "sacrum": {"parent": "pelvis", "anchor": "pelvis", "local": [0.0, .072, .038]},
        "posterior_ilium": {"parent": "pelvis", "anchor": "hip", "local": [.005, .062, .092], "iliac_spread_weight": 1.0},
        "lateral_ilium": {"parent": "pelvis", "anchor": "hip", "local": [.048, .012, .099], "iliac_spread_weight": 1.0},
        "ischial_tuberosity": {"parent": "pelvis", "anchor": "hip", "local": [-.050, .042, -.079]},
        "pubic_ramus": {"parent": "pelvis", "anchor": "hip", "local": [-.065, -.050, -.050]},
        "femoral_head": {"parent": "femur", "local": [0.0, 0.0, 0.0]},
        "greater_trochanter": {"parent": "femur", "local": [0.0, .047, .004]},
        "gluteal_tuberosity": {"parent": "femur", "local": [.25, .010, .020]},
        "proximal_shaft": {"parent": "femur", "local": [.49, 0.0, .004]},
    }
    return {"sites": sites,
            "pelvic_edges": [["sacrum", "posterior_ilium"], ["posterior_ilium", "lateral_ilium"],
                             ["lateral_ilium", "femoral_head"], ["femoral_head", "ischial_tuberosity"],
                             ["ischial_tuberosity", "pubic_ramus"], ["pubic_ramus", "femoral_head"]],
            "femoral_edges": [["femoral_head", "greater_trochanter"],
                              ["greater_trochanter", "gluteal_tuberosity"],
                              ["gluteal_tuberosity", "proximal_shaft"]],
            "faces": [["sacrum", "posterior_ilium", "lateral_ilium"],
                      ["posterior_ilium", "ischial_tuberosity", "femoral_head", "lateral_ilium"],
                      ["ischial_tuberosity", "pubic_ramus", "femoral_head"]],
            "units": "metres; femoral first coordinate is normalized shaft station"}


def _knot(station, supports, offset):
    return {"station": station, "supports": supports, "local_offset": offset}


def _definition():
    """Human-informed but unmeasured authored dimensions, shared by contexts."""
    return {
        "references": [
            {"url": "https://anatomy.ttuhscep.edu/schemes/gluteal.html",
             "use": "spatial distinction of superficial gluteal and proximal posterior thigh structures"},
            {"url": "https://anatomy.ttuhscep.edu/musculoskeletal_system/gluteal_tables.html",
             "use": "gluteal origin and insertion relationships; not dimensional measurements"},
            {"url": "https://pubmed.ncbi.nlm.nih.gov/18338103/",
             "use": "infragluteal fold includes fibrous skin attachment; not identical to a muscle edge"}],
        "scope": "stylized independent human-anatomy masses; not validated wolf anatomy or biological simulation",
        "mass_resolution": {"longitudinal": 32, "angular": 48},
        "masses": {
            "glute_main": {
                "semiwidth": .070, "semidepth": .060,
                "origins": ["sacrum", "posterior_ilium"],
                "insertions": ["gluteal_tuberosity", "greater_trochanter"],
                "centerline": [
                    _knot(0.0, {"sacrum": .3, "posterior_ilium": .7}, [0.0, .004, .020]),
                    _knot(.22, {"posterior_ilium": .85, "gluteal_tuberosity": .15}, [-.012, .027, .014]),
                    _knot(.48, {"posterior_ilium": .60, "gluteal_tuberosity": .40}, [-.018, .035, .003]),
                    _knot(.73, {"posterior_ilium": .33, "gluteal_tuberosity": .67}, [-.018, .029, .005]),
                    _knot(.90, {"posterior_ilium": .10, "gluteal_tuberosity": .90}, [-.006, .010, .012]),
                    _knot(1.0, {"gluteal_tuberosity": 1.0}, [0.0, 0.0, .004])],
                "profiles": [[0.0, 0.0, 0.0], [.12, .52, .36], [.30, .89, .81],
                             [.48, 1.0, 1.0], [.68, .98, .96], [.80, .78, .72],
                             [.91, .39, .30], [1.0, 0.0, 0.0]],
                "femoral_attachment": [[0.0, 0.0], [.30, .08], [.55, .28], [.78, .70], [1.0, 1.0]],
                "interpretation": "broad sacro-iliac origin and oblique narrowing toward proximal femur; iliotibial sheet not separately modeled"},
            "glute_medius": {
                "semiwidth": .045, "semidepth": .027,
                "origins": ["lateral_ilium", "posterior_ilium"],
                "insertions": ["greater_trochanter"],
                "centerline": [
                    _knot(0.0, {"lateral_ilium": .75, "posterior_ilium": .25}, [0.0, .003, .010]),
                    _knot(.30, {"lateral_ilium": .70, "greater_trochanter": .30}, [-.004, .013, .0]),
                    _knot(.66, {"lateral_ilium": .32, "greater_trochanter": .68}, [-.008, .008, .0]),
                    _knot(1.0, {"greater_trochanter": 1.0}, [0.0, .0, -.012])],
                "profiles": [[0.0, 0.0, 0.0], [.18, .80, .65], [.38, 1.0, 1.0],
                             [.65, .76, .90], [.84, .37, .52], [1.0, 0.0, 0.0]],
                "femoral_attachment": [[0.0, 0.0], [.35, .13], [.70, .64], [1.0, 1.0]],
                "interpretation": "upper lateral fan abstraction, not a spherical buttock lobe"},
            "adductor": {
                "semiwidth": .042, "semidepth": .036,
                "origins": ["pubic_ramus", "ischial_tuberosity"],
                "insertions": ["proximal_shaft"],
                "centerline": [
                    _knot(0.0, {"pubic_ramus": .75, "ischial_tuberosity": .25}, [.009, .0, .004]),
                    _knot(.24, {"pubic_ramus": .52, "proximal_shaft": .48}, [-.003, .016, .035]),
                    _knot(.55, {"pubic_ramus": .20, "proximal_shaft": .80}, [-.018, .008, .005]),
                    _knot(1.0, {"proximal_shaft": 1.0}, [-.006, .0, -.065])],
                "profiles": [[0.0, 0.0, 0.0], [.18, .66, .68], [.38, 1.0, 1.0],
                             [.62, .88, .94], [.83, .48, .52], [1.0, 0.0, 0.0]],
                "femoral_attachment": [[0.0, 0.0], [.20, .34], [.50, .80], [.78, .97], [1.0, 1.0]],
                "interpretation": "proximal medial adductor group only, not individually resolved adductors"},
            "hamstring": {
                "semiwidth": .048, "semidepth": .041,
                "origins": ["ischial_tuberosity"],
                "insertions": ["proximal_shaft"],
                "centerline": [
                    _knot(0.0, {"ischial_tuberosity": 1.0}, [.012, .004, .020]),
                    _knot(.22, {"ischial_tuberosity": .55, "gluteal_tuberosity": .45}, [.024, .030, -.012]),
                    _knot(.52, {"gluteal_tuberosity": .55, "proximal_shaft": .45}, [-.003, .038, .003]),
                    _knot(.80, {"proximal_shaft": 1.0}, [-.001, .026, -.016]),
                    _knot(1.0, {"proximal_shaft": 1.0}, [.0, .008, -.090])],
                "profiles": [[0.0, 0.0, 0.0], [.16, .57, .55], [.36, .94, 1.0],
                             [.58, 1.0, .94], [.80, .72, .69], [.94, .26, .25], [1.0, 0.0, 0.0]],
                "femoral_attachment": [[0.0, 0.0], [.18, .38], [.42, .85], [.72, 1.0], [1.0, 1.0]],
                "interpretation": "short proximal posterior group; distal tendons/knee insertion outside treatment"},
        },
        "correspondence_policy": "frozen named ring/index patches; one primary mass except declared gluteal, midline, and hamstring-adductor interfaces",
        "skin_law": "alpha*(weighted actual mass points + allowance*normalized weighted normals) + (1-alpha)*same-input context",
        "fold_limitation": "No independent dermal tether or fibrous fold model: a lower-gluteal turn is geometric only.",
    }


def _sample(side, kind, station, theta, weight=1.0):
    return {"mass": f"{side}_{kind}", "station": station, "theta": theta, "weight": weight}


def _torso_mapping(ring, index):
    # Index 8 is left lateral, 16 posterior midline, 24 right lateral.
    if not 7 <= index <= 25:
        return 0.0, [], "untreated"
    side = "left" if index <= 16 else "right"
    j = index if index <= 16 else 32-index
    posterior = min(1.0, max(0.0, (j-7)/3.0))
    ring_alpha = {"pelvic_outlet": 1.0, "lower_gluteal_body": 1.0,
                  "gluteal_body": .60, "iliac_crest": .18}[ring]
    alpha = ring_alpha * posterior
    theta = pi * (max(8, j)-8) / 8.0
    if ring == "pelvic_outlet":
        station = [.47, .50, .52, .54, .57, .65, .72, .78, .81][max(8, j)-8]
    else:
        station = {"lower_gluteal_body": .43, "gluteal_body": .26, "iliac_crest": .10}[ring]
    samples = [_sample(side, "glute_main", station, theta)]
    interface = "primary_glute_main"
    if j <= 9:
        # Fixed upper/lateral interface, not nearest mass or automatic union.
        medius_weight = .75 if j <= 8 else .35
        medius_s = {"pelvic_outlet": .83, "lower_gluteal_body": .76,
                    "gluteal_body": .35, "iliac_crest": .14}[ring]
        samples[0]["weight"] = 1.0-medius_weight
        samples.append(_sample(side, "glute_medius", medius_s, max(0.0, theta), medius_weight))
        interface = "lateral_glute_main_medius_interface"
    if index == 16:
        samples = [_sample("left", "glute_main", station, pi, .5),
                   _sample("right", "glute_main", station, pi, .5)]
        interface = "posterior_midline_interface"
    return alpha, samples if alpha else [], interface if alpha else "untreated"


def _leg_mapping(side, ring, index):
    # Authored ring starts anteromedially and winds via lateral, posterior,
    # then medial. Only patch correspondence is inherited, never its radius.
    angular_alpha = {0: .45, 1: .15, 7: .15, 8: .40, 9: .75}
    alpha = 1.0 if 10 <= index <= 19 else angular_alpha.get(index, 0.0)
    alpha *= {"subgluteal_thigh": 1.0, "proximal_thigh": 1.0, "thigh_body": .40}[ring]
    if alpha == 0.0:
        return 0.0, [], "untreated"
    ham_s = {"subgluteal_thigh": .18, "proximal_thigh": .42, "thigh_body": .74}[ring]
    adductor_s = {"subgluteal_thigh": .23, "proximal_thigh": .47, "thigh_body": .73}[ring]
    ham_theta = (index-8) * pi/10.0
    if index <= 1:
        adductor_theta = pi + (index+2)*pi/8.0
        return alpha, [_sample(side, "adductor", adductor_s, adductor_theta)], "primary_adductor"
    if index >= 18:
        theta = pi + (index-18)*pi/8.0
        return alpha, [_sample(side, "adductor", adductor_s, theta)], "primary_adductor"
    if index >= 15:
        adductor_weight = {15: .15, 16: .45, 17: .80}[index]
        return alpha, [_sample(side, "hamstring", ham_s, ham_theta, 1.0-adductor_weight),
                       _sample(side, "adductor", adductor_s, pi*(index-12)/6.0, adductor_weight)], "hamstring_adductor_interface"
    if ring == "subgluteal_thigh":
        # Explicit proximal interface spans the narrowing lower gluteal mass
        # and the emerging posterior thigh; there is no pose-triggered switch.
        theta = max(0.0, (index-8)*pi/8.0)
        return alpha, [_sample(side, "glute_main", .76, theta, .70),
                       _sample(side, "hamstring", ham_s, ham_theta, .30)], "glute_main_hamstring_interface"
    return alpha, [_sample(side, "hamstring", ham_s, ham_theta)], "primary_hamstring"


def compile_anatomy(frame_recipe, definition=None):
    """Author fixed material correspondence using topology IDs, not positions."""
    if frame_recipe.get("version") != "frame-envelope-02" or frame_recipe.get("recipe_sha256") != _digest(frame_recipe):
        raise ValueError("Frozen corrected reference recipe version/digest mismatch")
    definition = deepcopy(_definition() if definition is None else definition)
    if set(definition["masses"]) != set(KINDS):
        raise ValueError("This study requires the four declared mass kinds")
    nodes = []
    for identity in frame_recipe["vertex_ids"]:
        tokens = identity.split(":")
        alpha, samples, patch = 0.0, [], "untreated"
        if len(tokens) == 3:
            branch, ring, cell = tokens
            index = int(cell)
            if branch == "torso" and ring in ("pelvic_outlet", "lower_gluteal_body", "gluteal_body", "iliac_crest"):
                alpha, samples, patch = _torso_mapping(ring, index)
            elif branch in ("leg.L", "leg.R") and ring in ("subgluteal_thigh", "proximal_thigh", "thigh_body"):
                alpha, samples, patch = _leg_mapping("left" if branch == "leg.L" else "right", ring, index)
        node_class = "interior" if alpha == 1.0 else "collar" if alpha > 0.0 else "untreated"
        nodes.append({"id": identity, "alpha": alpha, "class": node_class,
                      "patch": patch, "samples": samples})
    recipe = {"version": VERSION, "reference_recipe_sha256": frame_recipe["recipe_sha256"],
              "definition": definition, "support_definition": _support_definition(), "nodes": nodes,
              "interior_ids": [n["id"] for n in nodes if n["class"] == "interior"],
              "collar_ids": [n["id"] for n in nodes if n["class"] == "collar"],
              "untreated_ids": [n["id"] for n in nodes if n["class"] == "untreated"]}
    if not recipe["interior_ids"]:
        raise ValueError("No frozen treatment interior")
    recipe["recipe_sha256"] = _digest(recipe)
    return recipe


def _rigid(point, rest, posed):
    # Frame rotations are supplied by the same frozen skeletal pose used by
    # context. Rest orientation is already represented in the rest point.
    return _add(posed["origin"], _mv(posed["rotation"], _sub(point, rest["origin"])))


def _support(structure, support_definition, controls):
    rest_sites, posed_sites, attachments, edges, faces = {}, {}, {}, [], []
    rest_frames, posed_frames = structure["rest_frames"], structure["posed_frames"]
    for side, code, sign in SIDES:
        for name, record in support_definition["sites"].items():
            site_id = f"{side}_{name}"
            coordinates = list(record["local"])
            if record["parent"] == "pelvis":
                coordinates[0] += controls["iliac_spread"] * record.get("iliac_spread_weight", 0.0)
                anchor = "pelvis" if record["anchor"] == "pelvis" else f"hip.{code}"
                origin = structure["rest_anchors"][anchor]
                point = _add(origin, [sign*coordinates[0], coordinates[1], coordinates[2]])
                parent = "trunk_lower"
            else:
                parent = f"thigh.{code}"
                frame = rest_frames[parent]
                t, outward, depth = coordinates
                point = _add(frame["origin"], _add(_mul(frame["axis"], t*frame["length"]),
                        _add(_mul(frame["transverse"], -sign*outward), _mul(frame["depth"], depth))))
            rest_sites[site_id] = point
            posed_sites[site_id] = _rigid(point, rest_frames[parent], posed_frames[parent])
            attachments[site_id] = {"parent": parent, "local_coordinates": coordinates,
                                    "authored_record": deepcopy(record),
                                    "rest_frame": deepcopy(rest_frames[parent]),
                                    "posed_frame": deepcopy(posed_frames[parent]), "weight": 1.0}
        for pair in support_definition["pelvic_edges"] + support_definition["femoral_edges"]:
            edges.append([f"{side}_{name}" for name in pair])
        for face in support_definition["faces"]:
            ids = [f"{side}_{name}" for name in face]
            faces.append(ids if sign > 0 else list(reversed(ids)))
    return {"rest_sites": rest_sites, "posed_sites": posed_sites, "attachments": attachments,
            "edges": edges, "faces": faces}


def _interval(knots, s, index=0):
    if not 0.0 <= s <= 1.0:
        raise ValueError("Mass station outside [0,1]")
    for a, b in zip(knots, knots[1:]):
        if s <= b[index]:
            return a, b, (s-a[index])/(b[index]-a[index])
    return knots[-2], knots[-1], 1.0


def _curve(knots, s):
    """Cubic Hermite centerline through authored support-attached knots.

    Endpoint one-sided and interior centered secants are fixed material laws.
    The input is independent support positions plus fixed anatomical offsets.
    """
    pairs = [[k["station"], k["point"]] for k in knots]
    index = next((i for i in range(len(pairs)-1) if s <= pairs[i+1][0]), len(pairs)-2)
    a, b = pairs[index:index+2]
    h = b[0]-a[0]
    t = (s-a[0])/h
    def tangent(i):
        lo, hi = max(0, i-1), min(len(pairs)-1, i+1)
        return _mul(_sub(pairs[hi][1], pairs[lo][1]), 1.0/(pairs[hi][0]-pairs[lo][0]))
    m0, m1 = tangent(index), tangent(index+1)
    weights = [2*t**3-3*t*t+1, (t**3-2*t*t+t)*h, -2*t**3+3*t*t, (t**3-t*t)*h]
    return _blend([a[1], m0, b[1], m1], weights)


def _profile(profiles, station):
    # Smoothstep between independently authored nonuniform cross sections.
    a, b, t = _interval(profiles, station)
    t = _smooth(t)
    return [a[i]*(1-t)+b[i]*t for i in (1, 2)]


def _attachment_weight(state, station):
    a, b, t = _interval(state["femoral_attachment"], station)
    return a[1]*(1.0-_smooth(t))+b[1]*_smooth(t)


def _mass_point(state, station, theta, posed):
    center = _curve(state["centerline"], station)
    width, depth = _profile(state["profiles"], station)
    p = _add(center, _add(_mul(state["eu"], state["semiwidth"]*width*cos(theta)),
                         _mul(state["ev"], state["semidepth"]*depth*sin(theta))))
    if not posed:
        return p
    a = _attachment_weight(state, station)
    pelvis = _rigid(p, state["rest_frames"]["pelvis"], state["posed_frames"]["pelvis"])
    femur = _rigid(p, state["rest_frames"]["femur"], state["posed_frames"]["femur"])
    return _lerp(pelvis, femur, a)


def _mass_sample(state, station, theta, posed):
    point = _mass_point(state, station, theta, posed)
    epsilon = 1e-5
    s_lo, s_hi = max(0.0, station-epsilon), min(1.0, station+epsilon)
    # Use parameter derivatives so the degeneracy check does not scale with epsilon squared.
    ds = _mul(_sub(_mass_point(state, s_hi, theta, posed),
                   _mass_point(state, s_lo, theta, posed)), 1.0/(s_hi-s_lo))
    dt = _mul(_sub(_mass_point(state, station, theta+epsilon, posed),
                   _mass_point(state, station, theta-epsilon, posed)), 1.0/(2.0*epsilon))
    normal = _unit(_mul(_cross(ds, dt), state["sign"]))
    return point, normal


def _mass_state(side, code, sign, kind, definition, support, structure, fullness):
    knots = []
    for knot in definition["centerline"]:
        names = list(knot["supports"])
        weights = [knot["supports"][name] for name in names]
        if min(weights) < 0.0 or abs(sum(weights)-1.0) > 1e-12:
            raise ValueError("Support centerline weights must be nonnegative and normalized")
        center = _blend([support["rest_sites"][f"{side}_{name}"] for name in names], weights)
        offset = knot["local_offset"]
        center = _add(center, [sign*offset[0], offset[1], offset[2]])
        knots.append({"station": knot["station"], "point": center,
                      "supports": {f"{side}_{name}": knot["supports"][name] for name in names},
                      "local_offset": deepcopy(offset)})
    return {"id": f"{side}_{kind}", "kind": kind, "side": side, "sign": sign,
            "centerline": knots, "profiles": deepcopy(definition["profiles"]),
            "semiwidth": definition["semiwidth"]*fullness,
            "semidepth": definition["semidepth"]*fullness,
            "eu": [sign, 0.0, 0.0], "ev": [0.0, 1.0, 0.0],
            "femoral_attachment": deepcopy(definition["femoral_attachment"]),
            "rest_frames": {"pelvis": deepcopy(structure["rest_frames"]["trunk_lower"]),
                            "femur": deepcopy(structure["rest_frames"][f"thigh.{code}"])},
            "posed_frames": {"pelvis": deepcopy(structure["posed_frames"]["trunk_lower"]),
                             "femur": deepcopy(structure["posed_frames"][f"thigh.{code}"])},
            "origins": [f"{side}_{name}" for name in definition["origins"]],
            "insertions": [f"{side}_{name}" for name in definition["insertions"]],
            "fullness": fullness}


def _mass_mesh(state, resolution):
    longitudinal, angular = resolution["longitudinal"], resolution["angular"]
    coordinates = [[0.0, 0.0]]
    coordinates.extend([i/longitudinal, 2*pi*j/angular]
                       for i in range(1, longitudinal) for j in range(angular))
    coordinates.append([1.0, 0.0])
    last = len(coordinates)-1
    faces = [[0, 1+j, 1+(j+1)%angular] for j in range(angular)]
    for i in range(longitudinal-2):
        for j in range(angular):
            a, b = 1+i*angular+j, 1+i*angular+(j+1)%angular
            faces.append([a, a+angular, b+angular, b])
    base = 1+(longitudinal-2)*angular
    faces.extend([base+j, last, base+(j+1)%angular] for j in range(angular))
    if state["sign"] < 0:
        faces = [list(reversed(face)) for face in faces]
    return {"id": state["id"], "kind": state["kind"], "side": state["side"],
            "rest_vertices": [_mass_point(state, s, t, False) for s, t in coordinates],
            "vertices": [_mass_point(state, s, t, True) for s, t in coordinates],
            "faces": faces, "material_coordinates": coordinates,
            "attachments": {"origins": state["origins"], "insertions": state["insertions"],
                            "centerline_knots": deepcopy(state["centerline"]),
                            "material_femoral_weights": [_attachment_weight(state, s) for s, _ in coordinates],
                            "femoral_weight_law": deepcopy(state["femoral_attachment"]),
                            "rest_frames": deepcopy(state["rest_frames"]),
                            "posed_frames": deepcopy(state["posed_frames"])},
            "dimensions": {"semiwidth": state["semiwidth"], "semidepth": state["semidepth"],
                           "profiles": deepcopy(state["profiles"]), "fullness": state["fullness"]}}


def _skin_node(binding, node, posed):
    alpha = node["alpha"]
    if alpha == 0.0:
        return list(node["contextual_posed" if posed else "contextual_rest"]), []
    records, weights = [], []
    for sample in node["samples"]:
        point, normal = _mass_sample(binding["mass_state"][sample["mass"]],
                                     sample["station"], sample["theta"], posed)
        records.append({**deepcopy(sample), "point": point, "normal": normal})
        weights.append(sample["weight"])
    if min(weights) < 0.0 or abs(sum(weights)-1.0) > 1e-12:
        raise ValueError("Skin weights must be nonnegative and normalized")
    point = _blend([record["point"] for record in records], weights)
    normal = _unit(_blend([record["normal"] for record in records], weights))
    point = _add(point, _mul(normal, binding["superficial_allowance"]))
    if alpha < 1.0:
        point = _lerp(node["contextual_posed" if posed else "contextual_rest"], point, alpha)
    return point, records


def replay_anatomy(binding, posed=True):
    """Evaluate saved independent masses/material coordinates and context only."""
    if binding.get("version") != VERSION:
        raise ValueError("Unsupported saved anatomy binding")
    return [_skin_node(binding, node, posed)[0] for node in binding["nodes"]]


def generate_anatomy(frame_recipe, anatomy_recipe, inputs, frame_backend):
    if anatomy_recipe.get("version") != VERSION or anatomy_recipe.get("recipe_sha256") != _digest(anatomy_recipe):
        raise ValueError("Anatomy recipe version/digest mismatch")
    if anatomy_recipe["reference_recipe_sha256"] != frame_recipe.get("recipe_sha256"):
        raise ValueError("Anatomy/reference identity mismatch")
    if [n["id"] for n in anatomy_recipe["nodes"]] != frame_recipe["vertex_ids"]:
        raise ValueError("Frozen source-node correspondence mismatch")
    inputs = _inputs(inputs)
    context = frame_backend.generate_envelope(frame_recipe, inputs["frame"])
    inputs["frame"] = deepcopy(context["inputs"])
    structure = context["structure"]
    support = _support(structure, anatomy_recipe["support_definition"], inputs["support"])
    states, masses = {}, []
    for side, code, sign in SIDES:
        for kind in KINDS:
            state = _mass_state(side, code, sign, kind, anatomy_recipe["definition"]["masses"][kind],
                                support, structure, inputs["mass"][f"{kind}_fullness"])
            states[state["id"]] = state
            masses.append(_mass_mesh(state, anatomy_recipe["definition"]["mass_resolution"]))
    nodes = deepcopy(anatomy_recipe["nodes"])
    for i, node in enumerate(nodes):
        # Alpha-one nodes contain no contextual position, radius, or binding.
        if node["alpha"] < 1.0:
            node["contextual_rest"] = list(context["rest_envelope"][i])
            node["contextual_posed"] = list(context["posed_envelope"][i])
    binding = {"version": VERSION, "recipe_sha256": anatomy_recipe["recipe_sha256"],
               "scope": "source-cage saved arithmetic; no runtime portability or evaluated-skin guarantee",
               "mass_state": states, "nodes": nodes,
               "superficial_allowance": inputs["skin"]["superficial_allowance"]}
    rest, posed, evidence = [], [], []
    for node in nodes:
        r, rs = _skin_node(binding, node, False)
        p, ps = _skin_node(binding, node, True)
        rest.append(r)
        posed.append(p)
        evidence.append({"id": node["id"], "alpha": node["alpha"], "class": node["class"],
                         "patch": node["patch"], "samples": deepcopy(node["samples"]),
                         "rest_samples": rs, "posed_samples": ps,
                         "reference_position_weight": 1.0-node["alpha"]})
    skin = {"rest_vertices": rest, "vertices": posed}
    for key in ("faces", "vertex_ids", "face_ids", "face_regions", "region_names",
                "face_patch_coordinates", "source_attributes"):
        skin[key] = deepcopy(frame_recipe[key])
    return {"version": VERSION, "context": frame_recipe["context"],
            "recipe_sha256": anatomy_recipe["recipe_sha256"],
            "skin": skin, "support": support, "masses": masses,
            "node_evidence": evidence, "inputs": inputs, "binding": binding,
            "limitations": [
                "Stylized unmeasured human anatomical masses; upright-anthro is shared contextual transfer, not validated species anatomy.",
                "Four closed abstract groups per side; no individual muscle fibres, physical contraction, fascia or biological simulation.",
                "No independent dermal attachment/fold model; lower-gluteal turn is geometric only.",
                "Weighted mass interfaces can pass through overlapping masses; no union, nearest winner, projection or contact repair.",
                "0.006 m default allowance applies to source material samples; evaluated subdivision may cross or protrude.",
                "Same-law replay is arithmetic consistency only; frame binding does not replay replaced skin.",
                "Fixed collars blend into coarse same-input contextual skin; upper body and distal limbs are not anatomy treatment."]}
