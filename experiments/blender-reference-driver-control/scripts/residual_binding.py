"""Frozen nearest-triangle residual binding for a reference-control diagnostic.

This module defines a small pure-Python correspondence calculation. The caller
owns mesh construction, BVH queries, tie handling, regional labels, and all
visual or experimental interpretation.
"""

import hashlib
import json
import math


VERSION = "reference-driver-residual-01"
RESIDUAL_FRACTIONS = (0.0, 0.5, 1.0)
_DEGENERATE_RELATIVE_EPSILON = 1e-12
_CLOSEST_POINT_TOLERANCE_M = 1e-6
_BARYCENTRIC_BOUND_TOLERANCE = 1e-4
_BARYCENTRIC_SUM_TOLERANCE = 1e-8


def _vector(value, label):
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise ValueError(f"{label} must be a three-component vector")
    result = [float(component) for component in value]
    if not all(math.isfinite(component) for component in result):
        raise ValueError(f"{label} contains a non-finite component")
    return result


def _dot(left, right):
    return sum(a * b for a, b in zip(left, right))


def _sub(left, right):
    return [a - b for a, b in zip(left, right)]


def _add(left, right):
    return [a + b for a, b in zip(left, right)]


def _scale(vector, amount):
    return [component * amount for component in vector]


def _cross(left, right):
    return [left[1] * right[2] - left[2] * right[1],
            left[2] * right[0] - left[0] * right[2],
            left[0] * right[1] - left[1] * right[0]]


def _length(vector):
    return math.sqrt(_dot(vector, vector))


def _unit(vector, label):
    length = _length(vector)
    if not math.isfinite(length) or length <= 0.0:
        raise ValueError(f"{label} has zero or invalid length")
    return _scale(vector, 1.0 / length)


def _vertices(values, label):
    if not isinstance(values, (list, tuple)) or not values:
        raise ValueError(f"{label} must be a non-empty vertex sequence")
    return [_vector(point, f"{label}[{index}]")
            for index, point in enumerate(values)]


def _triangles(values, vertex_count, label):
    if not isinstance(values, (list, tuple)) or not values:
        raise ValueError(f"{label} must be a non-empty triangle sequence")
    triangles = []
    for triangle_index, triangle in enumerate(values):
        if not isinstance(triangle, (list, tuple)) or len(triangle) != 3:
            raise ValueError(f"{label}[{triangle_index}] must contain three indices")
        if any(not isinstance(index, int) or isinstance(index, bool)
               for index in triangle):
            raise ValueError(f"{label}[{triangle_index}] has a non-integer index")
        if any(index < 0 or index >= vertex_count for index in triangle):
            raise ValueError(f"{label}[{triangle_index}] has an out-of-range index")
        if len(set(triangle)) != 3:
            raise ValueError(f"{label}[{triangle_index}] repeats a vertex index")
        triangles.append([int(index) for index in triangle])
    return triangles


def _frame(vertices, triangle, label):
    a, b, c = (vertices[index] for index in triangle)
    ab = _sub(b, a)
    ac = _sub(c, a)
    bc = _sub(c, b)
    max_edge_sq = max(_dot(ab, ab), _dot(ac, ac), _dot(bc, bc))
    normal_vector = _cross(ab, ac)
    area_twice = _length(normal_vector)
    if (not math.isfinite(max_edge_sq) or max_edge_sq <= 0.0
            or not math.isfinite(area_twice)
            or area_twice <= _DEGENERATE_RELATIVE_EPSILON * max_edge_sq):
        raise ValueError(f"{label} is degenerate or numerically unstable")
    u = _unit(ab, f"{label} first edge")
    n = _unit(normal_vector, f"{label} normal")
    v = _cross(n, u)
    return a, u, v, n


def _barycentric(point, vertices, triangle, label):
    a, u, v, _ = _frame(vertices, triangle, label)
    edge_b = _sub(vertices[triangle[1]], a)
    edge_c = _sub(vertices[triangle[2]], a)
    point_offset = _sub(point, a)
    x_b = _dot(edge_b, u)
    x_c = _dot(edge_c, u)
    y_c = _dot(edge_c, v)
    p_x = _dot(point_offset, u)
    p_y = _dot(point_offset, v)
    if (not all(math.isfinite(value) for value in (x_b, x_c, y_c, p_x, p_y))
            or x_b <= 0.0 or y_c <= 0.0):
        raise ValueError(f"{label} cannot produce stable barycentric weights")
    weight_c = p_y / y_c
    weight_b = (p_x - weight_c * x_c) / x_b
    weights = [1.0 - weight_b - weight_c, weight_b, weight_c]
    if not all(math.isfinite(weight) for weight in weights):
        raise ValueError(f"{label} produced non-finite barycentric weights")
    return weights


def _topology_sha256(vertex_count, triangles):
    identity = {"driver_vertex_count": vertex_count, "triangles": triangles}
    encoded = json.dumps(identity, separators=(",", ":"), sort_keys=True).encode("ascii")
    return hashlib.sha256(encoded).hexdigest()


def _anchor(vertices, triangle, weights):
    result = [0.0, 0.0, 0.0]
    for index, weight in zip(triangle, weights):
        result = _add(result, _scale(vertices[index], weight))
    return result


def _distance(left, right):
    return _length(_sub(left, right))


def _residual_summary(rows, region_labels):
    all_values = []
    groups = {}
    for index, row in enumerate(rows):
        magnitude = _length(row["residual_local_m"])
        all_values.append(magnitude)
        if region_labels is not None:
            groups.setdefault(region_labels[index], []).append(magnitude)
    summarize = lambda values: {"count": len(values), "mean_m": sum(values) / len(values),
                                "max_m": max(values)}
    return {"all": summarize(all_values),
            "regions": {name: summarize(values)
                        for name, values in sorted(groups.items())}}


def bind_reference(reference_vertices, driver_vertices, driver_triangles,
                   nearest_query, nearest_tie_policy, region_labels=None):
    """Bind each reference vertex to one caller-selected closest driver triangle.

    ``nearest_query(point, vertex_index)`` returns
    ``(triangle_index, closest_point)``. Its deterministic tie policy is
    caller-defined and recorded verbatim. Residual components are stored in
    metres in the selected triangle's orthonormal frame; this binding is never
    refit during transport.
    """
    reference = _vertices(reference_vertices, "reference_vertices")
    driver = _vertices(driver_vertices, "driver_vertices")
    triangles = _triangles(driver_triangles, len(driver), "driver_triangles")
    if not callable(nearest_query):
        raise TypeError("nearest_query must be callable")
    if not isinstance(nearest_tie_policy, str) or not nearest_tie_policy.strip():
        raise ValueError("nearest_tie_policy must describe the caller's tie rule")
    if region_labels is not None:
        if (not isinstance(region_labels, (list, tuple))
                or len(region_labels) != len(reference)
                or any(not isinstance(label, str) or not label for label in region_labels)):
            raise ValueError("region_labels must provide one non-empty label per reference vertex")
        region_labels = list(region_labels)

    # Validate every source triangle, including triangles not chosen by the query.
    for index, triangle in enumerate(triangles):
        _frame(driver, triangle, f"driver_triangles[{index}]")

    rows = []
    zero_anchor_error = 0.0
    full_residual_error = 0.0
    for vertex_index, point in enumerate(reference):
        result = nearest_query(list(point), vertex_index)
        if not isinstance(result, (list, tuple)) or len(result) != 2:
            raise ValueError("nearest_query must return (triangle_index, closest_point)")
        triangle_index, closest_point = result
        if (not isinstance(triangle_index, int) or isinstance(triangle_index, bool)
                or triangle_index < 0 or triangle_index >= len(triangles)):
            raise ValueError(f"nearest_query returned invalid triangle index at vertex {vertex_index}")
        closest = _vector(closest_point, f"nearest_query closest_point[{vertex_index}]")
        triangle = triangles[triangle_index]
        weights = _barycentric(closest, driver, triangle,
                               f"driver_triangles[{triangle_index}]")
        if any(weight < -_BARYCENTRIC_BOUND_TOLERANCE
               or weight > 1.0 + _BARYCENTRIC_BOUND_TOLERANCE
               for weight in weights):
            raise ValueError(f"nearest_query returned out-of-triangle weights at vertex {vertex_index}")
        anchor = _anchor(driver, triangle, weights)
        if _distance(closest, anchor) > _CLOSEST_POINT_TOLERANCE_M:
            raise ValueError(f"nearest_query closest point disagrees with its triangle at vertex {vertex_index}")
        a, u, v, n = _frame(driver, triangle, f"driver_triangles[{triangle_index}]")
        offset = _sub(point, anchor)
        residual = [_dot(offset, u), _dot(offset, v), _dot(offset, n)]
        rebuilt = _add(anchor, _add(_add(_scale(u, residual[0]),
                                         _scale(v, residual[1])),
                                    _scale(n, residual[2])))
        zero_anchor_error = max(zero_anchor_error, _distance(point, anchor))
        full_residual_error = max(full_residual_error, _distance(point, rebuilt))
        rows.append({"triangle_index": triangle_index,
                     "triangle_vertices": list(triangle),
                     "barycentric_weights": weights,
                     "residual_local_m": residual})

    return {
        "version": VERSION,
        "driver_vertex_count": len(driver),
        "driver_triangle_count": len(triangles),
        "driver_triangles_sha256": _topology_sha256(len(driver), triangles),
        "reference_vertex_count": len(reference),
        "nearest_tie_policy": nearest_tie_policy,
        "query_validation_tolerances": {
            "closest_point_to_barycentric_anchor_m": _CLOSEST_POINT_TOLERANCE_M,
            "barycentric_weight_bounds": [-_BARYCENTRIC_BOUND_TOLERANCE,
                                          1.0 + _BARYCENTRIC_BOUND_TOLERANCE],
            "transport_barycentric_sum": _BARYCENTRIC_SUM_TOLERANCE,
            "basis": "bounds tolerate Blender BVH float32 query error; values are never clamped",
        },
        "correspondence": rows,
        "residual_magnitude_summary": _residual_summary(rows, region_labels),
        "rest_diagnostics": {
            "zero_residual_anchor_max_distance_from_reference_m": zero_anchor_error,
            "full_residual_reconstruction_max_error_m": full_residual_error,
        },
    }


def transport(binding, driver_vertices, driver_triangles, residual_fraction):
    """Transport a frozen binding onto a new driver mesh without refitting."""
    if (isinstance(residual_fraction, bool)
            or residual_fraction not in RESIDUAL_FRACTIONS):
        raise ValueError(f"residual_fraction must be one of {RESIDUAL_FRACTIONS}")
    driver = _vertices(driver_vertices, "driver_vertices")
    triangles = _triangles(driver_triangles, len(driver), "driver_triangles")
    if len(driver) != binding.get("driver_vertex_count"):
        raise ValueError("driver vertex count drifted from the frozen binding")
    if len(triangles) != binding.get("driver_triangle_count"):
        raise ValueError("driver triangle count drifted from the frozen binding")
    if _topology_sha256(len(driver), triangles) != binding.get("driver_triangles_sha256"):
        raise ValueError("driver triangle topology drifted from the frozen binding")
    for index, triangle in enumerate(triangles):
        _frame(driver, triangle, f"driver_triangles[{index}]")
    rows = binding.get("correspondence")
    if (not isinstance(rows, list)
            or len(rows) != binding.get("reference_vertex_count")):
        raise ValueError("frozen correspondence count is invalid")

    output = []
    for vertex_index, row in enumerate(rows):
        triangle_index = row.get("triangle_index")
        triangle = row.get("triangle_vertices")
        if (not isinstance(triangle_index, int) or isinstance(triangle_index, bool)
                or triangle_index < 0 or triangle_index >= len(triangles)
                or triangle != triangles[triangle_index]):
            raise ValueError(f"frozen triangle correspondence drifted at vertex {vertex_index}")
        weights = row.get("barycentric_weights")
        residual = row.get("residual_local_m")
        if not isinstance(weights, list) or len(weights) != 3:
            raise ValueError(f"invalid frozen barycentric weights at vertex {vertex_index}")
        weights = [float(value) for value in weights]
        if not all(math.isfinite(value) for value in weights):
            raise ValueError(f"non-finite frozen barycentric weights at vertex {vertex_index}")
        if (any(value < -_BARYCENTRIC_BOUND_TOLERANCE
                or value > 1.0 + _BARYCENTRIC_BOUND_TOLERANCE for value in weights)
                or abs(sum(weights) - 1.0) > _BARYCENTRIC_SUM_TOLERANCE):
            raise ValueError(f"invalid frozen barycentric weights at vertex {vertex_index}")
        residual = _vector(residual, f"frozen residual[{vertex_index}]")
        a, u, v, n = _frame(driver, triangle, f"driver_triangles[{triangle_index}]")
        anchor = _anchor(driver, triangle, weights)
        transported = _add(_add(_add(anchor, _scale(u, residual_fraction * residual[0])),
                                _scale(v, residual_fraction * residual[1])),
                           _scale(n, residual_fraction * residual[2]))
        output.append(transported)
    return output
