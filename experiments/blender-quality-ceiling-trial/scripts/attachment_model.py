"""Experimental two-owner pelvic fan and fixed-material skin transfer.

This is a kinematic construction hypothesis, not a muscle model.  A broad
pelvis-owned origin and a femur-owned insertion control a cubic tissue route.
Its cross sections distinguish anterior padding, posterior belly and lateral
breadth.  Fullness scales those sections, never the attachment coordinates.

Pose transfer stores material coordinates on the REST route once.  It maps
them to the independently transformed attachment route, subtracts the fan's
OWN two-owner linear-blend reference, and adds only that nonlinear residual
to the existing skin LBS.  Skin's gross skeletal ownership remains the old
binder: this is tissue-derived correction, not fully tissue-owned binding.
No angle-based bulge, fitted pose, posed remesh, Blender dependency or fixture
branch is used.

Frames use projected linear interpolation of the two owners' lateral axes;
their posterior sign follows the owners' interpolated posterior axes.  This
is not parallel transport.  Local inverse-square-root stretch compensation
is clamped to [0.80, 1.18]; it is a volume heuristic, not volume conservation.
Nearest-route projection and this frame convention require inspection at the
declared poses.  Skin locality is geometric and cannot distinguish overlapping
skin consumers such as a tail root.  It fades to zero on the pelvic midline.
"""

from copy import deepcopy
from math import cos, isfinite, pi, sin, sqrt


MODEL_VERSION = "pelvic-attachment-fan-v2"
TRANSVERSE_COMPENSATION_BOUNDS = (0.80, 1.18)
# Blender's float32 rest-matrix inversion can leave sub-micrometre numerical
# identity residue.  Suppress that residue instead of moving the rest skin.
REST_MATRIX_TOLERANCE = 1e-6
_IDENTITY = [[float(i == j) for j in range(4)] for i in range(4)]


def _add(a, b):
    return [a[k] + b[k] for k in range(3)]


def _sub(a, b):
    return [a[k] - b[k] for k in range(3)]


def _mul(a, scalar):
    return [component * scalar for component in a]


def _dot(a, b):
    return sum(a[k] * b[k] for k in range(3))


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0]]


def _length(a):
    return sqrt(_dot(a, a))


def _unit(a):
    length = _length(a)
    if length < 1e-10:
        raise ValueError("Degenerate attachment route or frame")
    return _mul(a, 1.0 / length)


def _mix(a, b, fraction):
    return _add(_mul(a, 1.0 - fraction), _mul(b, fraction))


def _smooth(value):
    value = min(1.0, max(0.0, value))
    return value * value * (3.0 - 2.0 * value)


def _transform(matrix, point, vector=False):
    return [sum(matrix[i][j] * point[j] for j in range(3))
            + (0.0 if vector else matrix[i][3]) for i in range(3)]


def _matrix(matrices, owner):
    if matrices is None:
        return _IDENTITY
    matrix = matrices[owner]
    if (len(matrix) != 4 or any(len(row) != 4 for row in matrix)
            or not all(isfinite(value) for row in matrix for value in row)):
        raise ValueError("Expected finite row-major 4x4 rest-to-pose matrix")
    return matrix


def _curve(points, fraction):
    s = fraction
    weights = ((1 - s) ** 3, 3 * s * (1 - s) ** 2,
               3 * s * s * (1 - s), s ** 3)
    center = [sum(weights[i] * points[i][k] for i in range(4))
              for k in range(3)]
    tangent = [3 * ((1 - s) ** 2 * (points[1][k] - points[0][k])
                    + 2 * s * (1 - s) * (points[2][k] - points[1][k])
                    + s * s * (points[3][k] - points[2][k]))
               for k in range(3)]
    return center, tangent


def _fan(recipe, side):
    lm = recipe["landmarks"]
    sign = 1.0 if side == "L" else -1.0
    hip, knee, rim = [lm[name + "." + side]
                      for name in ("hip", "knee", "pelvic_rim")]
    root = lm["root"]
    lateral = _unit(_sub(lm["hip.L"], lm["hip.R"]))
    up = _unit(_sub(lm["waist"], root))
    posterior = _unit(_cross(up, lateral))
    femur = _sub(knee, hip)
    scale = _length(femur) / 0.42
    # The medial and lateral origin endpoints both belong to pelvis.  They
    # consume actual rim/root coordinates, including their posterior shifts.
    medial_origin = _add(_mix(root, rim, 0.13),
                         _add(_mul(up, (rim[2] - root[2]) * 0.91),
                              _mul(posterior, 0.068 * scale)))
    lateral_origin = _add(rim, _add(_mul(lateral, -sign * 0.008 * scale),
                                   _add(_mul(posterior, 0.025 * scale),
                                        _mul(up, -0.012 * scale))))
    origin = _mix(medial_origin, lateral_origin, 0.5)
    insertion = _add(_mix(hip, knee, 0.38),
                     _add(_mul(lateral, sign * 0.027 * scale),
                          _mul(posterior, 0.030 * scale)))
    proximal_control = _add(origin, _add(_mul(up, -0.075 * scale),
                                        _mul(posterior, 0.012 * scale)))
    distal_control = _add(insertion, _add(_mul(femur, -0.25),
                                         _mul(posterior, 0.018 * scale)))
    return {
        "side": side, "owners": ["pelvis", "thigh." + side],
        "origin_segment": [medial_origin, lateral_origin],
        "insertion": insertion,
        "controls": [origin, proximal_control, distal_control, insertion],
        "control_owners": ["pelvis", "pelvis", "thigh." + side,
                           "thigh." + side],
        "lateral_axis": lateral, "posterior_axis": posterior,
        "root": list(root), "scale": scale,
        "origin_half_width": _length(_sub(lateral_origin, medial_origin)) * 0.5,
        "fullness": float(recipe["controls"]["fullness"]),
        "sources": ["root", "waist", "hip.L", "hip.R",
                    "pelvic_rim." + side, "hip." + side, "knee." + side],
    }


def _section(fan, fraction):
    # A broad origin tapers continuously toward insertion.  Unlike v1's narrow
    # origin -> broad bulb, this cannot create a separate lateral shoulder in
    # the profile.  Analytic sections avoid zero-slope plateaus at each of a
    # series of stations.  The longer route distributes the belly lower.
    s = max(0.0, min(1.0, fraction))
    belly = max(0.0, sin(pi * s))
    origin_breadth = 1.20 * fan["origin_half_width"] / fan["scale"]
    values = [origin_breadth * (1 - s) + 0.020 * s + 0.009 * belly,
              0.025 + 0.018 * belly ** 2,
              0.018 + 0.065 * belly ** 1.4]
    # Fullness changes interior cross-sectional volume, preserving not only
    # source anchors but also the two attachment footprints.
    fullness = 1 + (fan["fullness"] - 1) * 4 * s * (1 - s)
    return [value * fan["scale"] * fullness for value in values]


def _pose_data(fan, matrices=None):
    owner_matrices = [_matrix(matrices, owner) for owner in fan["owners"]]
    controls = [_transform(_matrix(matrices, owner), point)
                for point, owner in zip(fan["controls"], fan["control_owners"])]
    return {"controls": controls,
            "lateral": [_transform(matrix, fan["lateral_axis"], True)
                        for matrix in owner_matrices],
            "posterior": [_transform(matrix, fan["posterior_axis"], True)
                          for matrix in owner_matrices]}


def _frame(data, fraction):
    center, derivative = _curve(data["controls"], fraction)
    tangent = _unit(derivative)
    lateral_reference = _mix(*data["lateral"], fraction)
    lateral = _unit(_sub(lateral_reference,
                         _mul(tangent, _dot(lateral_reference, tangent))))
    posterior = _unit(_cross(lateral, tangent))
    posterior_reference = _mix(*data["posterior"], fraction)
    alignment = _dot(posterior, posterior_reference)
    if abs(alignment) < 1e-6:
        raise ValueError("Attachment frame lost its posterior orientation")
    if alignment < 0:
        posterior = _mul(posterior, -1)
    return center, lateral, posterior, tangent, _length(derivative)


def _compensation(rest_speed, posed_speed):
    if posed_speed < 1e-10:
        raise ValueError("Collapsed posed attachment curve")
    lo, hi = TRANSVERSE_COMPENSATION_BOUNDS
    return max(lo, min(hi, sqrt(rest_speed / posed_speed)))


def _indexed_fan(fan, matrices=None):
    rest_data = _pose_data(fan)
    posed_data = _pose_data(fan, matrices)
    rings, around = 25, 32
    vertices = []
    for ring in range(rings):
        fraction = ring / (rings - 1)
        center, lateral, posterior, _, speed = _frame(posed_data, fraction)
        rest_speed = _frame(rest_data, fraction)[4]
        compensation = _compensation(rest_speed, speed)
        breadth, anterior_depth, posterior_depth = _section(fan, fraction)
        for column in range(around):
            angle = 2 * pi * column / around
            depth = posterior_depth if sin(angle) >= 0 else anterior_depth
            vertices.append(_add(center,
                _add(_mul(lateral, breadth * cos(angle) * compensation),
                     _mul(posterior, depth * sin(angle) * compensation))))
    faces = []
    for ring in range(rings - 1):
        for column in range(around):
            a = ring * around + column
            b = ring * around + (column + 1) % around
            faces.append([a, b, b + around, a + around])
    faces.append(list(reversed(range(around))))
    faces.append([(rings - 1) * around + column for column in range(around)])
    _, lateral, posterior, tangent, _ = _frame(rest_data, 0.5)
    if _dot(_cross(lateral, posterior), tangent) < 0:
        faces = [list(reversed(face)) for face in faces]
    side = fan["side"]
    return {"kind": "indexed_mesh", "name": "trial.gluteal." + side,
            "region": "thigh." + side, "source_id": "trial.thigh." + side,
            "vertices": vertices, "faces": faces,
            "sources": list(fan["sources"]),
            "attachments": ["pelvic_rim." + side, "hip." + side,
                            "knee." + side],
            "bone_hints": list(fan["owners"]),
            "attachment_model": deepcopy(fan), "model_version": MODEL_VERSION}


def make_candidate_tissues(recipe, baseline_tissues):
    """Replace bilateral glutes and adjust only proximal thigh overlap.

    Other tissue records are deep-copied without changes.  The three depth
    adjustments keep the old thigh envelope from swallowing the fan's distal
    taper; they are shared source-relative rules, not individual-body repairs.
    """
    fans = {"trial.gluteal." + side: _fan(recipe, side) for side in ("L", "R")}
    result, replaced = [], set()
    for tissue in baseline_tissues:
        name = tissue["name"]
        if name in fans:
            result.append(_indexed_fan(fans[name]))
            replaced.add(name)
        else:
            copied = deepcopy(tissue)
            if name in ("trial.thigh.L", "trial.thigh.R"):
                if copied["kind"] != "loft" or len(copied["radii"]) != 7:
                    raise ValueError("Unexpected pinned proximal-thigh representation")
                copied["radii"] = [list(radius) for radius in copied["radii"]]
                for index, factor in ((1, 0.95), (2, 0.89), (3, 0.97)):
                    copied["radii"][index][1] *= factor
                copied["quality_ceiling_overlap_rule"] = "shared-proximal-depth-v1"
            result.append(copied)
    if replaced != set(fans):
        raise ValueError("Expected both pinned baseline gluteal tissues")
    return result


def posed_tissue_meshes(recipe, pose_matrices):
    """Return the two closed posed fan envelopes, for diagnostic inspection.

    These meshes are diagnostic targets, never remeshed into the posed skin.
    Their varying volume exposes the limitation of local stretch compensation.
    """
    return [_indexed_fan(_fan(recipe, side), pose_matrices)
            for side in ("L", "R")]


def _nearest_fraction(point, controls):
    # Pick the best of 33 coarse samples, then minimize distance in that local
    # interval.  Only the pinned simple monotone rest routes are supported;
    # this is not a global closest-point solution for arbitrary cubic curves.
    def distance2(fraction):
        delta = _sub(point, _curve(controls, fraction)[0])
        return _dot(delta, delta)
    steps = 32
    best = min(range(steps + 1), key=lambda i: distance2(i / steps))
    lo, hi = max(0, best - 1) / steps, min(steps, best + 1) / steps
    for _ in range(15):
        a, b = lo + (hi - lo) / 3, hi - (hi - lo) / 3
        if distance2(a) <= distance2(b):
            hi = b
        else:
            lo = a
    return min((0.0, 1.0, (lo + hi) * 0.5), key=distance2)


def prepare_correction(recipe, rest_vertices):
    """JSON-compatible sparse skin material coordinates, fixed before posing."""
    fans = [_fan(recipe, side) for side in ("L", "R")]
    entries = []
    for fan_index, fan in enumerate(fans):
        rest_data = _pose_data(fan)
        controls = fan["controls"]
        reach = 0.17 * fan["scale"] * fan["fullness"]
        low = [min(point[k] for point in controls) - reach for k in range(3)]
        high = [max(point[k] for point in controls) + reach for k in range(3)]
        for index, point in enumerate(rest_vertices):
            if any(point[k] < low[k] or point[k] > high[k] for k in range(3)):
                continue
            fraction = _nearest_fraction(point, controls)
            center, lateral, posterior, tangent, speed = _frame(rest_data, fraction)
            delta = _sub(point, center)
            coordinates = [_dot(delta, axis) for axis in (lateral, posterior, tangent)]
            breadth, _, posterior_depth = _section(fan, fraction)
            radial = sqrt((coordinates[0] / breadth) ** 2
                          + (coordinates[1] / posterior_depth) ** 2)
            # The nonlinear residual vanishes at each owner endpoint.  Do not
            # impose v1's short longitudinal blend boundary, which fought the
            # skin binder and reversed nearby vertices' order.  Radial and
            # posterior support use broader, smooth source-relative fades.
            weight = ((1 - _smooth((radial - 1.0) / 1.0))
                      * _smooth((coordinates[1] / posterior_depth + 0.25) / 0.85))
            midline_distance = abs(_dot(_sub(point, fan["root"]), fan["lateral_axis"]))
            weight *= _smooth(midline_distance / (0.050 * fan["scale"]))
            if weight > 1e-8:
                entries.append({"vertex": index, "fan": fan_index,
                                "fraction": fraction, "coordinates": coordinates,
                                "rest_speed": speed, "weight": weight,
                                "owner_blend": 3 * fraction ** 2 - 2 * fraction ** 3})
    return {"model_version": MODEL_VERSION, "vertex_count": len(rest_vertices),
            "fans": fans, "entries": entries,
            "compensation_bounds": list(TRANSVERSE_COMPENSATION_BOUNDS),
            "frame_convention": "projected-interpolated-owner-lateral-axes",
            "transfer": "skin_lbs + locality * (fan_target - fan_two_owner_lbs)",
            "binding_limit": "gross skin ownership remains the original binder"}


def apply_correction(recipe, rest_vertices, lbs_vertices, pose_matrices, prepared):
    """Add the fan's nonlinear material residual to LBS, retaining indices.

    Outside the sparse material region output equals input LBS exactly.  At
    rest it equals input LBS exactly everywhere, rather than reprojecting skin.
    The recipe is checked against the prepared source so stale coordinates
    cannot silently be applied to a different morphology.
    """
    if (prepared["model_version"] != MODEL_VERSION
            or len(rest_vertices) != prepared["vertex_count"]
            or len(lbs_vertices) != len(rest_vertices)):
        raise ValueError("Prepared material coordinates do not match the skin")
    if prepared["fans"] != [_fan(recipe, side) for side in ("L", "R")]:
        raise ValueError("Prepared correction does not match the recipe attachments")
    fans = prepared["fans"]
    owners = {owner for fan in fans for owner in fan["owners"]}
    if all(max(abs(_matrix(pose_matrices, owner)[i][j] - _IDENTITY[i][j])
               for i in range(4) for j in range(4)) <= REST_MATRIX_TOLERANCE
           for owner in owners):
        return [list(point) for point in lbs_vertices]
    posed_data = [_pose_data(fan, pose_matrices) for fan in fans]
    accumulated = {}
    for entry in prepared["entries"]:
        index, fan_index = entry["vertex"], entry["fan"]
        center, lateral, posterior, tangent, speed = _frame(
            posed_data[fan_index], entry["fraction"])
        compensation = _compensation(entry["rest_speed"], speed)
        x, y, z = entry["coordinates"]
        target = _add(center,
            _add(_add(_mul(lateral, x * compensation),
                      _mul(posterior, y * compensation)),
                 _mul(tangent, z * speed / entry["rest_speed"])))
        # The last two cubic controls belong to femur. Their Bernstein weights
        # sum to beta = 3s^2 - 2s^3.  This is the fan's own reference deformation,
        # not the unrelated distance-based skin binder. Subtracting the latter
        # in v1 replaced gross skin motion and folded the localized boundary.
        fan = fans[fan_index]
        pelvis_point = _transform(_matrix(pose_matrices, fan["owners"][0]),
                                  rest_vertices[index])
        femur_point = _transform(_matrix(pose_matrices, fan["owners"][1]),
                                 rest_vertices[index])
        reference = _mix(pelvis_point, femur_point, entry["owner_blend"])
        weight = entry["weight"]
        delta = _mul(_sub(target, reference), weight)
        row = accumulated.setdefault(index, [0.0, [0.0, 0.0, 0.0]])
        row[0] += weight
        row[1] = _add(row[1], delta)
    result = [list(point) for point in lbs_vertices]
    for index, (weight, delta) in accumulated.items():
        result[index] = _add(result[index], _mul(delta, 1.0 / max(1.0, weight)))
        if not all(isfinite(value) for value in result[index]):
            raise ValueError("Non-finite attachment correction")
    return result
