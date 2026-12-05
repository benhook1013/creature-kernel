"""Once-authored pelvic cover patches coupled to explicit anatomical masses.

This candidate co-authors a covering layout with the preceding study's support
and mass abstractions. It is not independent anatomical reconstruction. The
supplied, captured anatomy module supplies support, centerline and attachment
records. This study's monotone-profile evaluator supplies both visible masses
and their material points; no live module import, surface search, fitting, union, or
projection occurs here. The supplied frame module provides structure and the
explicit outside boundary/context. Neither supplies a hidden interior skin.

Coordinates are metres, +X left, +Y posterior, +Z superior. Cover ownership,
Hermite boundary curves/tangents, local refinement, and calibration constants
are frozen before a paired neutral quality gate. A covering patch is a design
hypothesis, not a containment guarantee; preserve evaluated-skin diagnostics.
"""
from copy import deepcopy
from hashlib import sha256
import json
from math import sin, cos, pi, sqrt


VERSION = "coupled-pelvic-cover-03"
TORSO_RINGS = ("pelvic_outlet", "lower_gluteal_body", "gluteal_body",
               "iliac_crest", "lower_abdomen")
LEG_RINGS = ("subgluteal_thigh", "proximal_thigh", "thigh_body", "quadriceps")
SIDES = (("left", "L", 1.0), ("right", "R", -1.0))


def _add(a, b):
    return [a[i]+b[i] for i in range(3)]


def _sub(a, b):
    return [a[i]-b[i] for i in range(3)]


def _mul(a, scalar):
    return [v*scalar for v in a]


def _lerp(a, b, t):
    return _add(_mul(a, 1-t), _mul(b, t))


def _unit(a):
    length = sqrt(sum(v*v for v in a))
    if length < 1e-12:
        raise ValueError("Degenerate cover tangent")
    return _mul(a, 1/length)


def _digest(value):
    value = {k: v for k, v in value.items() if k != "recipe_sha256"}
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode()).hexdigest()


def default_inputs():
    return {"frame": {
                "structure": {"shoulder_spread": 0.0, "hip_spread": 0.0, "limb_length_scale": 1.0},
                "tissue": {"fullness": 1.0, "regions": {}},
                "pose": {"side": "L", "shoulder_abduction": 0.0, "elbow_flexion": 0.0,
                         "hip_flexion": 0.0, "knee_flexion": 0.0}},
            "support": {"iliac_spread": 0.0},
            "mass": {f"{kind}_fullness": 1.0 for kind in
                     ("glute_main", "glute_medius", "adductor", "hamstring")},
            "skin": {"superficial_allowance": .006}}


def _definition():
    return {
        "authoring_provenance": "shared manual co-authoring of outer material charts, anatomical mass/support records and superficial bridges; no variant fitting",
        "coordinates": "metres; +X left, +Y posterior, +Z superior",
        "profile_interpolation": "shape-preserving cubic Hermite through unchanged radius knots; harmonic interior slopes and bounded endpoint slopes",
        "mass_normal_law": "analytic station/angular derivatives of the same posed material surface used for mesh points",
        "mass_authoring_changes": {
            "glute_main_upper_centerline_depth_offset": .018,
            "glute_main_profiles": [[0., 0., 0.], [.12, .52, .36], [.30, .89, .72],
                                    [.48, 1., .98], [.68, .98, 1.], [.80, .78, .72],
                                    [.91, .39, .30], [1., 0., 0.]],
            "medius_basis": {"broad_axis": "posterior", "thin_axis": "negative_outward",
                             "cover_theta_phase": -pi/2,
                             "rationale": "orient the same broad thin fan along the lateral ilium; preserve all radii, profile knots, centerline, attachments and section area"},
            "rationale": "retain maximum dimensions while making the upper glute less dominant and the lower belly fuller; initial authored calibration, not measured anatomy"},
        "torso": {
            "mass_stations": {"glute_main": [.64, .43, .25, .10],
                              "glute_medius": [.88, .74, .30, .10]},
            "main_medial_station_slope_at_outlet": .040,
            "lateral_bridge_upper_level": 2.,
            "lateral_bridge_support_level": .75,
            "lateral_bridge_lower_level": -1.,
            "trochanter_superficial_width": .032,
            "main_theta_start": .55, "main_theta_end": 2.50,
            "main_angular_domain": [10., 14.],
            "medius_theta_per_index": .32,
            "front_domain": [0., 6.], "front_medius_bridge": [6., 8.],
            "medius_main_bridge": [8., 10.], "cleft_bridge": [14., 18.],
            "front_halfwidth_addition": [.035, .033, .030, .022],
            "front_depth": [.101, .105, .107, .100],
            "front_height_relative_hip": [-.045, .022, .065, .110],
            "outlet_front_lateral_rise": .055,
            "front_femoral_weight_at_outlet": .25,
            "context_boundary_ring": "lower_abdomen",
            "context_boundary_level": 4., "transition_start_level": 3.,
            "context_outward_neighbor_ring": "abdominal_plane"},
        "leg": {
            "mass_stations": {"hamstring": [.22, .43, .64], "adductor": [.25, .44, .59]},
            "shaft_stations": [.18, .29, .42],
            "anterior_radius": [.091, .089, .087],
            "lateral_radius": [.080, .080, .086],
            "scaffold_depth": .009,
            "hamstring_theta_start": .60, "hamstring_theta_end": 2.60,
            "hamstring_domain": [11., 15.],
            "adductor_theta_per_index": .35,
            "adductor_front_bridge": [0., 3.], "front_domain": [3., 8.],
            "lateral_hamstring_bridge": [8., 11.], "hamstring_adductor_bridge": [15., 18.],
            "context_boundary_level": 3., "transition_start_level": 2.,
            "context_boundary_ring": "quadriceps", "context_outward_neighbor_ring": "distal_thigh"},
        "junction": {"upper_level": -1., "lower_level": 1.,
                     "tangent_fraction": 1.,
                     "medial_ham_guide": {"mass_station": .25, "cover_level": 0.,
                                          "theta_fade_in": [1.70, 2.10], "theta_fade_out": [2.60, 3.10],
                                          "rationale": "the long superficial span skipped the actual proximal posteromedial ham ridge; retain that material boundary before handing off to adductor, while preserving the posterior-maximal long bridge",
                                          "limitation": "fixed authored guide, not a containment guarantee or anatomical validation"},
                     "description": "one continuous superficial bridge from the gluteal outlet/central saddle to thigh belly; the junction and first thigh row sample this same curve, avoiding exposed attachment valleys"},
        "perineum": {"posterior_offsets": [.044, -.006, -.055],
                     "height_relative_hip": [-.088, -.095, -.088], "femoral_weight": .40,
                     "saddle_law": "five-point cubic sagittal curve; rear and front outlet tangents, centered interior secants"},
        "bridges": {"law": "cubic Hermite with current boundary material points and current one-sided/central material tangents",
                    "derivative_step": .0001,
                    "containment": "not guaranteed; no nearest-mass switch or repair"},
        "refinement": {"levels": 1, "scheme": "split every frozen treatment quad into four; shared edge midpoint; insert boundary midpoint into adjacent original polygon",
                       "context_boundary_interpolation": "linear source-edge interpolation, declared outside boundary; original untreated points unchanged"},
        "scope": "pelvic belt and proximal thighs including boundary bridges; head/hands/distal details contextual",
    }


def _interp(values, x):
    # Linear authoring-coordinate interpolation is material correspondence,
    # not interpolation between unrelated mass surface positions.
    i = max(0, min(len(values)-2, int(x)))
    t = x-i
    return values[i]*(1-t)+values[i+1]*t


def _hermite(p, q, dp, dq, t):
    h = [2*t**3-3*t*t+1, -2*t**3+3*t*t, t**3-2*t*t+t, t**3-t*t]
    return [h[0]*p[i]+h[1]*q[i]+h[2]*dp[i]+h[3]*dq[i] for i in range(3)]


def _spatial_curve(parameters, points, value, endpoint_tangents=None):
    i = next((j for j in range(len(parameters)-1) if value <= parameters[j+1]), len(parameters)-2)
    def tangent(j):
        if endpoint_tangents and j in (0, len(points)-1):
            return endpoint_tangents[0 if j == 0 else 1]
        lo, hi = max(0, j-1), min(len(points)-1, j+1)
        return _mul(_sub(points[hi], points[lo]), 1/(parameters[hi]-parameters[lo]))
    span = parameters[i+1]-parameters[i]
    return _hermite(points[i], points[i+1], _mul(tangent(i), span),
                    _mul(tangent(i+1), span), (value-parameters[i])/span)


def _derivative(function, x, epsilon):
    return _mul(_sub(function(x+epsilon), function(x-epsilon)), 1/(2*epsilon))


def _connect(a, b, x, lo, hi, epsilon):
    span = hi-lo
    return _hermite(a(lo), b(hi), _mul(_derivative(a, lo, epsilon), span),
                    _mul(_derivative(b, hi, epsilon), span), (x-lo)/span)


def _source_descriptor(identity, index):
    words = identity.split(":")
    if len(words) == 3:
        branch, ring, angular = words
        if branch == "torso" and ring in TORSO_RINGS:
            return {"type": "torso", "level": float(TORSO_RINGS.index(ring)), "angle": float(angular)}
        if branch in ("leg.L", "leg.R") and ring in LEG_RINGS:
            return {"type": "leg", "side": "left" if branch.endswith("L") else "right",
                    "level": float(LEG_RINGS.index(ring)), "angle": float(angular)}
    if identity.startswith("perineum:"):
        return {"type": "perineum", "station": float(words[-1])-1.}
    return {"type": "context", "source_index": index}


def _interior(descriptor):
    kind = descriptor["type"]
    return (kind == "perineum" or kind == "torso" and descriptor["level"] < 4
            or kind == "leg" and descriptor["level"] < 3)


def _mean_angle(angles, period):
    origin = angles[0]
    values = [origin+((x-origin+period/2) % period-period/2) for x in angles]
    return (sum(values)/len(values)) % period


def _mean_descriptor(descriptors):
    if len(descriptors) == 1:
        return deepcopy(descriptors[0])
    kinds = {d["type"] for d in descriptors}
    if kinds == {"torso"} or kinds == {"leg"}:
        result = deepcopy(descriptors[0])
        if result["type"] == "leg" and len({d["side"] for d in descriptors}) != 1:
            raise ValueError("Unexpected crossed leg material face")
        result["level"] = sum(d["level"] for d in descriptors)/len(descriptors)
        result["angle"] = _mean_angle([d["angle"] for d in descriptors], 32 if kinds == {"torso"} else 20)
        return result
    legs = [d for d in descriptors if d["type"] == "leg"]
    upper = [d for d in descriptors if d["type"] != "leg"]
    if legs and upper and all(d["type"] in ("torso", "perineum") for d in upper):
        return {"type": "junction", "upper": _mean_descriptor(upper),
                "lower": _mean_descriptor(legs), "station": len(legs)/len(descriptors)}
    if kinds == {"perineum"}:
        return {"type": "perineum", "station": sum(d["station"] for d in descriptors)/len(descriptors)}
    if kinds <= {"torso", "perineum"} and len(descriptors) == 2:
        return {"type": "perineal_edge", "ends": deepcopy(descriptors), "station": .5}
    raise ValueError(f"Unexpected cover refinement material combination: {sorted(kinds)}")


def compile_cover(frame_recipe, anatomy_backend, definition=None):
    if frame_recipe.get("version") != "frame-envelope-02" or frame_recipe.get("recipe_sha256") != _digest(frame_recipe):
        raise ValueError("Frozen corrected context identity mismatch")
    definition = deepcopy(_definition() if definition is None else definition)
    anatomy_definition = anatomy_backend._definition()
    changes = definition["mass_authoring_changes"]
    anatomy_definition["masses"]["glute_main"]["centerline"][1]["local_offset"][1] = changes["glute_main_upper_centerline_depth_offset"]
    anatomy_definition["masses"]["glute_main"]["profiles"] = deepcopy(changes["glute_main_profiles"])
    originals = [_source_descriptor(identity, i) for i, identity in enumerate(frame_recipe["vertex_ids"])]
    nodes = [{"id": identity, "coordinate": deepcopy(descriptor), "source_index": i}
             for i, (identity, descriptor) in enumerate(zip(frame_recipe["vertex_ids"], originals))]
    refined = [i for i, face in enumerate(frame_recipe["faces"]) if any(_interior(originals[v]) for v in face)]
    if any(len(frame_recipe["faces"][i]) != 4 for i in refined):
        raise ValueError("Frozen cover refinement requires quadrilateral treatment faces")
    refined_set, edge_nodes = set(refined), {}
    for fi in refined:
        face = frame_recipe["faces"][fi]
        for a, b in zip(face, face[1:]+face[:1]):
            edge = tuple(sorted((a, b)))
            if edge not in edge_nodes:
                edge_nodes[edge] = len(nodes)
                nodes.append({"id": f"cover:edge:{edge[0]}:{edge[1]}",
                              "coordinate": _mean_descriptor([originals[v] for v in edge]),
                              "source_edge": list(edge)})
    faces, face_ids, face_regions, patch_coordinates, authored_faces, authored_regions = [], [], [], [], [], []
    for fi, face in enumerate(frame_recipe["faces"]):
        if fi in refined_set:
            center = len(nodes)
            nodes.append({"id": f"cover:face:{fi}", "coordinate": _mean_descriptor([originals[v] for v in face]),
                          "source_face": fi})
            mids = [edge_nodes[tuple(sorted((a, b)))] for a, b in zip(face, face[1:]+face[:1])]
            children = [[face[j], mids[j], center, mids[(j-1)%4]] for j in range(4)]
        else:
            stitched = []
            for a, b in zip(face, face[1:]+face[:1]):
                stitched.append(a)
                edge = tuple(sorted((a, b)))
                if edge in edge_nodes:
                    stitched.append(edge_nodes[edge])
            children = [stitched]
        for child_index, child in enumerate(children):
            faces.append(child)
            face_ids.append(f"{frame_recipe['face_ids'][fi]}:cover:{child_index}")
            face_regions.append(frame_recipe["face_regions"][fi])
            patch_coordinates.append({"source_face": fi, "source_patch": deepcopy(frame_recipe["face_patch_coordinates"][fi]),
                                      "child": child_index, "refined": fi in refined_set})
            authored_faces.append(frame_recipe["source_attributes"]["authored_face"][fi])
            authored_regions.append(frame_recipe["source_attributes"]["authored_region"][fi])
    recipe = {"version": VERSION, "reference_recipe_sha256": frame_recipe["recipe_sha256"],
              "definition": definition, "anatomy_definition": anatomy_definition,
              "support_definition": anatomy_backend._support_definition(), "nodes": nodes,
              "faces": faces, "vertex_ids": [node["id"] for node in nodes], "face_ids": face_ids,
              "face_regions": face_regions, "region_names": deepcopy(frame_recipe["region_names"]),
              "face_patch_coordinates": patch_coordinates,
              "source_attributes": {"authored_vertex": list(frame_recipe["source_attributes"]["authored_vertex"])+[-1]*(len(nodes)-len(originals)),
                                    "authored_face": authored_faces, "authored_region": authored_regions},
              "refined_source_faces": refined, "original_vertex_count": len(originals),
              "coverage": {"torso": list(TORSO_RINGS), "legs": list(LEG_RINGS),
                           "context_boundaries": ["torso:lower_abdomen", "leg.*:quadriceps"],
                           "policy": "entire belt circumference plus perineum; four mass groups and anterior support patches; no inherited alpha mask"}}
    recipe["recipe_sha256"] = _digest(recipe)
    return recipe


def _profile_slopes(profiles, component):
    h = [b[0]-a[0] for a, b in zip(profiles, profiles[1:])]
    secants = [(b[component]-a[component])/step for a, b, step in zip(profiles, profiles[1:], h)]
    slopes = [0.]*len(profiles)
    for i in range(1, len(profiles)-1):
        left, right = secants[i-1], secants[i]
        if left*right > 0:
            w1, w2 = 2*h[i]+h[i-1], h[i]+2*h[i-1]
            slopes[i] = (w1+w2)/(w1/left+w2/right)
    for index, h0, h1, d0, d1 in ((0, h[0], h[1], secants[0], secants[1]),
                                 (-1, h[-1], h[-2], secants[-1], secants[-2])):
        slope = ((2*h0+h1)*d0-h0*d1)/(h0+h1)
        if slope*d0 <= 0:
            slope = 0.
        elif d0*d1 < 0 and abs(slope) > 3*abs(d0):
            slope = 3*d0
        slopes[index] = slope
    return slopes


def _profile_value(state, station, component):
    profiles = state["profiles"]
    index = next((i for i in range(len(profiles)-1) if station <= profiles[i+1][0]), len(profiles)-2)
    a, b = profiles[index:index+2]
    h = b[0]-a[0]
    t = (station-a[0])/h
    m, n = state["profile_slopes"][component-1][index:index+2]
    value = ((2*t**3-3*t*t+1)*a[component]+(-2*t**3+3*t*t)*b[component]
             +(t**3-2*t*t+t)*h*m+(t**3-t*t)*h*n)
    derivative = ((6*t*t-6*t)*a[component]+(-6*t*t+6*t)*b[component])/h
    derivative += (3*t*t-4*t+1)*m+(3*t*t-2*t)*n
    return value, derivative


def _centerline_derivative(knots, station):
    index = next((i for i in range(len(knots)-1) if station <= knots[i+1]["station"]), len(knots)-2)
    a, b = knots[index:index+2]
    h = b["station"]-a["station"]
    t = (station-a["station"])/h
    def tangent(i):
        lo, hi = max(0, i-1), min(len(knots)-1, i+1)
        return _mul(_sub(knots[hi]["point"], knots[lo]["point"]), 1/(knots[hi]["station"]-knots[lo]["station"]))
    da, db = tangent(index), tangent(index+1)
    return [(6*t*t-6*t)*(a["point"][i]-b["point"][i])/h
            +(3*t*t-4*t+1)*da[i]+(3*t*t-2*t)*db[i] for i in range(3)]


def _mass_material(state, anatomy, station, theta, posed):
    if not 0 <= station <= 1:
        raise ValueError("Cover mass station outside [0,1]")
    width, dw = _profile_value(state, station, 1)
    depth, dd = _profile_value(state, station, 2)
    width, dw = width*state["semiwidth"], dw*state["semiwidth"]
    depth, dd = depth*state["semidepth"], dd*state["semidepth"]
    center = anatomy._curve(state["centerline"], station)
    ds = _centerline_derivative(state["centerline"], station)
    point = _add(center, _add(_mul(state["eu"], width*cos(theta)), _mul(state["ev"], depth*sin(theta))))
    ds = _add(ds, _add(_mul(state["eu"], dw*cos(theta)), _mul(state["ev"], dd*sin(theta))))
    dt = _add(_mul(state["eu"], -width*sin(theta)), _mul(state["ev"], depth*cos(theta)))
    if not posed:
        return point, ds, dt
    a = anatomy._attachment_weight(state, station)
    lo, hi, t = anatomy._interval(state["femoral_attachment"], station)
    da = (hi[1]-lo[1])*6*t*(1-t)/(hi[0]-lo[0])
    rest, target = state["rest_frames"], state["posed_frames"]
    p = anatomy._rigid(point, rest["pelvis"], target["pelvis"])
    f = anatomy._rigid(point, rest["femur"], target["femur"])
    ds = _add(_lerp(anatomy._mv(target["pelvis"]["rotation"], ds), anatomy._mv(target["femur"]["rotation"], ds), a), _mul(_sub(f, p), da))
    dt = _lerp(anatomy._mv(target["pelvis"]["rotation"], dt), anatomy._mv(target["femur"]["rotation"], dt), a)
    return _lerp(p, f, a), ds, dt


def _mass_sample(state, anatomy, station, theta, posed):
    point, ds, dt = _mass_material(state, anatomy, station, theta, posed)
    normal = _unit(_mul(anatomy._cross(ds, dt), state["sign"]))
    return point, normal


def _mass_mesh(state, anatomy, resolution):
    # Reuse only topology, material coordinates and attachment metadata. Replace
    # both point arrays with this study's identical mesh/cover material law.
    mesh = anatomy._mass_mesh(state, resolution)
    for key, posed in (("rest_vertices", False), ("vertices", True)):
        mesh[key] = [_mass_material(state, anatomy, s, theta, posed)[0]
                     for s, theta in mesh["material_coordinates"]]
    mesh["dimensions"]["profile_interpolation"] = "monotone cubic Hermite"
    mesh["dimensions"]["transverse_basis"] = {"eu": list(state["eu"]), "ev": list(state["ev"])}
    return mesh


def _offset_mass(binding, anatomy, side, kind, station, theta, posed):
    point, normal = _mass_sample(binding["mass_state"][f"{side}_{kind}"], anatomy, station, theta, posed)
    return _add(point, _mul(normal, binding["allowance"]))


def _context_ring(binding, branch, ring, angle, posed):
    values = binding["context_rings"][f"{branch}:{ring}"]["posed" if posed else "rest"]
    j = angle % len(values)
    lo = int(j)
    return _lerp(values[lo], values[(lo+1)%len(values)], j-lo)


def _pose_support_point(binding, anatomy, point, side, femoral_weight, posed):
    if not posed:
        return point
    code = "L" if side == "left" else "R"
    rest, target = binding["structure"]["rest_frames"], binding["structure"]["posed_frames"]
    p = anatomy._rigid(point, rest["trunk_lower"], target["trunk_lower"])
    f = anatomy._rigid(point, rest[f"thigh.{code}"], target[f"thigh.{code}"])
    return _lerp(p, f, femoral_weight)


def _torso_front(binding, anatomy, side, level, angle, posed):
    d = binding["definition"]["torso"]
    sign = 1. if side == "left" else -1.
    code = "L" if side == "left" else "R"
    hip = binding["structure"]["rest_anchors"][f"hip.{code}"]
    ilium = binding["support"]["rest_sites"][f"{side}_lateral_ilium"]
    phi = angle*pi/16
    width = sign*ilium[0]+_interp(d["front_halfwidth_addition"], level)
    depth = _interp(d["front_depth"], level)
    z = hip[2]+_interp(d["front_height_relative_hip"], level)
    if level < 1:
        z += (1-level)*d["outlet_front_lateral_rise"]*sin(phi)
    point = [sign*width*sin(phi), hip[1]-depth*cos(phi), z]
    femoral_weight = max(0., 1-level)*d["front_femoral_weight_at_outlet"]
    return _pose_support_point(binding, anatomy, point, side, femoral_weight, posed)


def _torso_main(binding, anatomy, side, level, angle, posed):
    d = binding["definition"]["torso"]
    base = _interp(d["mass_stations"]["glute_main"], level)
    station = base+min(1., max(0., 1-level))*d["main_medial_station_slope_at_outlet"]*(angle-10)
    lo, hi = d["main_angular_domain"]
    theta = d["main_theta_start"]+(angle-lo)/(hi-lo)*(d["main_theta_end"]-d["main_theta_start"])
    return _offset_mass(binding, anatomy, side, "glute_main", station, theta, posed)


def _torso_medius_raw(binding, anatomy, side, level, angle, posed):
    d = binding["definition"]["torso"]
    station = _interp(d["mass_stations"]["glute_medius"], level)
    phase = binding["definition"]["mass_authoring_changes"]["medius_basis"]["cover_theta_phase"]
    return _offset_mass(binding, anatomy, side, "glute_medius", station,
                        (angle-8)*d["medius_theta_per_index"]+phase, posed)


def _torso_medius(binding, anatomy, side, level, angle, posed):
    d = binding["definition"]["torso"]
    upper = d["lateral_bridge_upper_level"]
    if level >= upper:
        return _torso_medius_raw(binding, anatomy, side, level, angle, posed)
    sign = 1. if side == "left" else -1.
    theta = (angle-8)*d["medius_theta_per_index"]
    leg_angle = 8+theta*10/pi
    top = _torso_medius_raw(binding, anatomy, side, upper, angle, posed)
    base = _leg_scaffold(binding, anatomy, side, 0., leg_angle, posed)
    support = binding["support"]["rest_sites"][f"{side}_greater_trochanter"]
    thickness = d["trochanter_superficial_width"]
    guide = _add(support, [sign*thickness*cos(theta), thickness*sin(theta), 0.])
    guide = _pose_support_point(binding, anatomy, guide, side, 1., posed)
    eps = binding["definition"]["bridges"]["derivative_step"]
    top_tangent = _derivative(lambda l: _torso_medius_raw(binding, anatomy, side, l, angle, posed), upper, eps)
    base_tangent = _mul(_derivative(lambda l: _leg_scaffold(binding, anatomy, side, l, leg_angle, posed), 0., eps), -1.)
    return _spatial_curve([d["lateral_bridge_lower_level"], d["lateral_bridge_support_level"], upper],
                          [base, guide, top], level, [base_tangent, top_tangent])


def _torso_core(binding, anatomy, level, angle, posed):
    angle %= 32
    eps = binding["definition"]["bridges"]["derivative_step"]
    d = binding["definition"]["torso"]
    if 14 <= angle <= 18:
        left = lambda j: _torso_main(binding, anatomy, "left", level, j, posed)
        right = lambda j: _torso_main(binding, anatomy, "right", level, 32-j, posed)
        return _connect(left, right, angle, *d["cleft_bridge"], eps)
    side = "left" if angle < 16 else "right"
    j = angle if side == "left" else 32-angle
    front = lambda x: _torso_front(binding, anatomy, side, level, x, posed)
    medius = lambda x: _torso_medius(binding, anatomy, side, level, x, posed)
    main = lambda x: _torso_main(binding, anatomy, side, level, x, posed)
    if j <= 6:
        return front(j)
    if j <= 8:
        return _connect(front, medius, j, *d["front_medius_bridge"], eps)
    if j <= 10:
        return _connect(medius, main, j, *d["medius_main_bridge"], eps)
    return main(j)


def _torso(binding, anatomy, level, angle, posed):
    if level <= 3:
        return _torso_core(binding, anatomy, level, angle, posed)
    d = binding["definition"]["torso"]
    q = _context_ring(binding, "torso", d["context_boundary_ring"], angle, posed)
    if level >= 4:
        return q
    p = _torso_core(binding, anatomy, 3., angle, posed)
    eps = binding["definition"]["bridges"]["derivative_step"]
    dp = _derivative(lambda l: _torso_core(binding, anatomy, l, angle, posed), 3., eps)
    dq = _sub(_context_ring(binding, "torso", d["context_outward_neighbor_ring"], angle, posed), q)
    return _hermite(p, q, dp, dq, level-3)


def _leg_scaffold(binding, anatomy, side, level, angle, posed):
    d = binding["definition"]["leg"]
    sign = 1. if side == "left" else -1.
    code = "L" if side == "left" else "R"
    frame = binding["structure"]["rest_frames"][f"thigh.{code}"]
    phi = (angle-8)*pi/10
    point = _add(frame["origin"], _mul(frame["axis"], _interp(d["shaft_stations"], level)*frame["length"]))
    point = _add(point, _mul(frame["transverse"], -sign*_interp(d["lateral_radius"], level)*cos(phi)))
    point = _add(point, _mul(frame["depth"], d["scaffold_depth"]+_interp(d["anterior_radius"], level)*sin(phi)))
    return _pose_support_point(binding, anatomy, point, side, 1., posed)


def _leg_mass(binding, anatomy, side, level, angle, kind, posed):
    d = binding["definition"]["leg"]
    station = _interp(d["mass_stations"][kind], level)
    if kind == "hamstring":
        theta = d["hamstring_theta_start"]+(angle-11)/4*(d["hamstring_theta_end"]-d["hamstring_theta_start"])
    else:
        theta = pi+(angle-18)*d["adductor_theta_per_index"]
    return _offset_mass(binding, anatomy, side, kind, station, theta, posed)


def _smooth_interval(value, interval):
    t = min(1., max(0., (value-interval[0])/(interval[1]-interval[0])))
    return t*t*(3-2*t)


def _leg_core_raw(binding, anatomy, side, level, angle, posed):
    angle %= 20
    d = binding["definition"]["leg"]
    eps = binding["definition"]["bridges"]["derivative_step"]
    scaffold = lambda j: _leg_scaffold(binding, anatomy, side, level, j, posed)
    ham = lambda j: _leg_mass(binding, anatomy, side, level, j, "hamstring", posed)
    add = lambda j: _leg_mass(binding, anatomy, side, level, j if j >= 15 else j+20, "adductor", posed)
    if angle <= 3:
        return _connect(add, scaffold, angle, *d["adductor_front_bridge"], eps)
    if angle <= 8:
        return scaffold(angle)
    if angle <= 11:
        return _connect(scaffold, ham, angle, *d["lateral_hamstring_bridge"], eps)
    if angle <= 15:
        return ham(angle)
    if angle <= 18:
        return _connect(ham, add, angle, *d["hamstring_adductor_bridge"], eps)
    return add(angle)


def _top_of_leg(binding, anatomy, side, angle, posed):
    angle %= 20
    if angle <= 16:
        return _torso_core(binding, anatomy, 0., angle if side == "left" else 32-angle, posed)
    return _saddle(binding, anatomy, angle-16, posed)


def _leg_core(binding, anatomy, side, level, angle, posed):
    d = binding["definition"]["junction"]
    if level >= d["lower_level"]:
        return _leg_core_raw(binding, anatomy, side, level, angle, posed)
    p = _top_of_leg(binding, anatomy, side, angle, posed)
    q = _leg_core_raw(binding, anatomy, side, d["lower_level"], angle, posed)
    chord = _sub(q, p)
    length = sqrt(sum(v*v for v in chord))*d["tangent_fraction"]
    eps = binding["definition"]["bridges"]["derivative_step"]
    if angle % 20 <= 16:
        torso_angle = angle % 20 if side == "left" else 32-angle % 20
        direction = _mul(_derivative(lambda l: _torso_core(binding, anatomy, l, torso_angle, posed), 0., eps), -1.)
    else:
        direction = chord
    dp = _mul(_unit(direction), length)
    dq = _mul(_unit(_derivative(lambda l: _leg_core_raw(binding, anatomy, side, l, angle, posed), d["lower_level"], eps)), length)
    span = d["lower_level"]-d["upper_level"]
    t = (level-d["upper_level"])/span
    cover = _hermite(p, q, dp, dq, t)
    guide_definition = d["medial_ham_guide"]
    leg = binding["definition"]["leg"]
    theta = leg["hamstring_theta_start"]+(angle % 20-11)/4*(leg["hamstring_theta_end"]-leg["hamstring_theta_start"])
    weight = (_smooth_interval(theta, guide_definition["theta_fade_in"])
              *(1-_smooth_interval(theta, guide_definition["theta_fade_out"])))
    if weight == 0:
        return cover
    guide = _offset_mass(binding, anatomy, side, "hamstring", guide_definition["mass_station"], theta, posed)
    guided = _spatial_curve([d["upper_level"], guide_definition["cover_level"], d["lower_level"]],
                            [p, guide, q], level, [_mul(dp, 1/span), _mul(dq, 1/span)])
    # This is a fixed material-region transition between two declared cover
    # curves. It neither searches output geometry nor changes the mass surface.
    return _lerp(cover, guided, weight)


def _leg(binding, anatomy, side, level, angle, posed):
    if level <= 2:
        return _leg_core(binding, anatomy, side, level, angle, posed)
    branch = "leg.L" if side == "left" else "leg.R"
    d = binding["definition"]["leg"]
    q = _context_ring(binding, branch, d["context_boundary_ring"], angle, posed)
    if level >= 3:
        return q
    p = _leg_core(binding, anatomy, side, 2., angle, posed)
    eps = binding["definition"]["bridges"]["derivative_step"]
    dp = _derivative(lambda l: _leg_core(binding, anatomy, side, l, angle, posed), 2., eps)
    dq = _sub(_context_ring(binding, branch, d["context_outward_neighbor_ring"], angle, posed), q)
    return _hermite(p, q, dp, dq, level-2)


def _perineal_support(binding, anatomy, station, posed):
    d = binding["definition"]["perineum"]
    hip = binding["structure"]["rest_anchors"]["hip.L"]
    point = [0., hip[1]+_interp(d["posterior_offsets"], station),
             hip[2]+_interp(d["height_relative_hip"], station)]
    left = _pose_support_point(binding, anatomy, point, "left", d["femoral_weight"], posed)
    right = _pose_support_point(binding, anatomy, point, "right", d["femoral_weight"], posed)
    return _lerp(left, right, .5)


def _saddle(binding, anatomy, station, posed):
    # One sagittal boundary serves perineal vertices AND adjoining edge/junction
    # samples. Its endpoints are the actual cover outlets, not new target skin.
    rear = _torso_core(binding, anatomy, 0., 16., posed)
    front = _torso_core(binding, anatomy, 0., 0., posed)
    points = [rear]+[_perineal_support(binding, anatomy, i, posed) for i in range(3)]+[front]
    eps = binding["definition"]["bridges"]["derivative_step"]
    rear_dir = _mul(_derivative(lambda l: _torso_core(binding, anatomy, l, 16., posed), 0., eps), -1.)
    front_dir = _derivative(lambda l: _torso_core(binding, anatomy, l, 0., posed), 0., eps)
    rear_span = sqrt(sum(v*v for v in _sub(points[1], rear)))
    front_span = sqrt(sum(v*v for v in _sub(front, points[-2])))
    return _spatial_curve([0., 1., 2., 3., 4.], points, station,
                          [_mul(_unit(rear_dir), rear_span), _mul(_unit(front_dir), front_span)])


def _evaluate(binding, anatomy, desc, posed):
    kind = desc["type"]
    if kind == "context":
        return list(binding["context_points"][str(desc["source_index"])]["posed" if posed else "rest"])
    if kind == "torso":
        return _torso(binding, anatomy, desc["level"], desc["angle"], posed)
    if kind == "leg":
        return _leg(binding, anatomy, desc["side"], desc["level"], desc["angle"], posed)
    if kind == "perineum":
        return _saddle(binding, anatomy, desc["station"]+1, posed)
    if kind == "perineal_edge":
        parameters = [end["station"]+1 if end["type"] == "perineum"
                      else 0. if end["angle"] == 16 else 4. for end in desc["ends"]]
        t = parameters[0]*(1-desc["station"])+parameters[1]*desc["station"]
        return _saddle(binding, anatomy, t, posed)
    if kind == "junction":
        lower = desc["lower"]
        return _leg_core(binding, anatomy, lower["side"], -1.+desc["station"], lower["angle"], posed)
    raise ValueError(f"Unknown cover material coordinate {kind}")


def replay_cover(binding, anatomy_backend, posed=True):
    if binding.get("version") != VERSION:
        raise ValueError("Unsupported cover binding")
    return [_evaluate(binding, anatomy_backend, n["coordinate"], posed) for n in binding["nodes"]]


def generate_cover(frame_recipe, cover_recipe, inputs, frame_backend, anatomy_backend):
    if cover_recipe.get("version") != VERSION or cover_recipe.get("recipe_sha256") != _digest(cover_recipe):
        raise ValueError("Cover recipe version/digest mismatch")
    if cover_recipe["reference_recipe_sha256"] != frame_recipe.get("recipe_sha256"):
        raise ValueError("Cover/context recipe mismatch")
    inputs = anatomy_backend._inputs(inputs)
    context = frame_backend.generate_envelope(frame_recipe, inputs["frame"])
    inputs["frame"] = deepcopy(context["inputs"])
    structure = context["structure"]
    support = anatomy_backend._support(structure, cover_recipe["support_definition"], inputs["support"])
    states, masses = {}, []
    for side, code, sign in SIDES:
        for kind in anatomy_backend.KINDS:
            state = anatomy_backend._mass_state(side, code, sign, kind, cover_recipe["anatomy_definition"]["masses"][kind],
                                                 support, structure, inputs["mass"][f"{kind}_fullness"])
            if kind == "glute_medius":
                # A proper transverse rotation preserves orientation, volume
                # and normal handedness. Cover phase keeps its lateral seam.
                state["eu"], state["ev"] = [0., 1., 0.], [-sign, 0., 0.]
            state["profile_slopes"] = [_profile_slopes(state["profiles"], component) for component in (1, 2)]
            states[state["id"]] = state
            masses.append(_mass_mesh(state, anatomy_backend, cover_recipe["anatomy_definition"]["mass_resolution"]))
    context_rings, context_points = {}, {}
    for node in cover_recipe["nodes"]:
        desc = node["coordinate"]
        if desc["type"] == "context":
            i = desc["source_index"]
            context_points[str(i)] = {"rest": context["rest_envelope"][i], "posed": context["posed_envelope"][i]}
    ring_names = ["torso:lower_abdomen", "torso:abdominal_plane",
                  "leg.L:quadriceps", "leg.L:distal_thigh", "leg.R:quadriceps", "leg.R:distal_thigh"]
    for ring in ring_names:
        indices = [i for i, identity in enumerate(frame_recipe["vertex_ids"]) if identity.rsplit(":", 1)[0] == ring]
        if not indices:
            raise ValueError(f"Missing authored boundary ring {ring}")
        context_rings[ring] = {"rest": [context["rest_envelope"][i] for i in indices],
                               "posed": [context["posed_envelope"][i] for i in indices]}
    binding = {"version": VERSION, "recipe_sha256": cover_recipe["recipe_sha256"],
               "nodes": deepcopy(cover_recipe["nodes"]), "definition": deepcopy(cover_recipe["definition"]),
               "mass_state": states, "support": support,
               "structure": {key: deepcopy(structure[key]) for key in ("rest_anchors", "rest_frames", "posed_frames")},
               "context_points": context_points, "context_rings": context_rings,
               "allowance": inputs["skin"]["superficial_allowance"],
               "scope": "saved cover/material arithmetic with captured anatomy records and study-local evaluator; not independent replay or runtime portability"}
    rest = replay_cover(binding, anatomy_backend, False)
    posed = replay_cover(binding, anatomy_backend, True)
    skin = {"rest_vertices": rest, "vertices": posed}
    for key in ("faces", "vertex_ids", "face_ids", "face_regions", "region_names", "face_patch_coordinates", "source_attributes"):
        skin[key] = deepcopy(cover_recipe[key])
    evidence = []
    for node in cover_recipe["nodes"]:
        desc = node["coordinate"]
        context_only = desc["type"] == "context"
        boundary = desc["type"] == "torso" and desc["level"] > 3 or desc["type"] == "leg" and desc["level"] > 2
        evidence.append({"id": node["id"], "class": "untreated" if context_only else "boundary" if boundary else "interior",
                         "patch": desc["type"], "cover_coordinate": deepcopy(desc),
                         "reference_position_weight": 1. if context_only else None if boundary else 0.,
                         "source_index": node.get("source_index")})
    return {"version": VERSION, "context": frame_recipe["context"], "recipe_sha256": cover_recipe["recipe_sha256"],
            "skin": skin, "support": support, "masses": masses, "node_evidence": evidence,
            "inputs": inputs, "binding": binding,
            "limitations": ["Once-authored anatomical covering hypothesis, not independent anatomy reconstruction.",
                            "Four abstract mass groups plus support-owned anterior and perineal cover; no fascia or muscle physics.",
                            "Hermite bridges and source allowance do not guarantee evaluated-skin enclosure or nonintersection.",
                            "Fixed narrow mesh refinement and material topology; no per-variant fitting, union or projection.",
                            "Cleft and inferior turn are authored geometric forms, not a validated fibrous dermal attachment model.",
                            "Human-derived anatomy transferred to upright-anthro context; no species-validity claim.",
                            "Upper body and distal details are coarse context; a pelvic improvement does not establish finished-body quality."]}
