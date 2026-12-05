"""Landmark-derived tissue envelopes for the disposable Blender trial.

This module emits geometry descriptions only: no Blender dependency, mesh edits,
fixture identities or independent attachment coordinates.  The recipe owns all
structural anchors; fullness scales transverse envelopes after placement.
"""

from math import sqrt


def _add(a, b):
    return [a[i] + b[i] for i in range(3)]


def _sub(a, b):
    return [a[i] - b[i] for i in range(3)]


def _mul(a, scale):
    return [value * scale for value in a]


def _mix(a, b, t):
    return _add(_mul(a, 1.0 - t), _mul(b, t))


def _norm(a):
    return sqrt(sum(value * value for value in a))


def _unit(a):
    length = _norm(a)
    if length < 1e-9:
        raise ValueError("Coincident limb anchors cannot define a tissue route")
    return _mul(a, 1.0 / length)


def _metadata(name, region, sources, attachments, bone_hints):
    return {
        "name": "trial." + name,
        "region": region,
        "source_id": "trial." + region,
        "sources": list(sources),
        "attachments": list(attachments),
        "bone_hints": list(bone_hints),
    }


def _loft(name, region, points, radii, fullness, sources, bones):
    record = _metadata(name, region, sources, (sources[0], sources[-1]), bones)
    record.update(
        kind="loft",
        points=[list(point) for point in points],
        radii=[[lateral * fullness, depth * fullness] for lateral, depth in radii],
    )
    return record


def _ellipsoid(name, region, center, radii, fullness, sources, bones):
    record = _metadata(name, region, sources, sources, bones)
    record.update(kind="ellipsoid", center=list(center),
                  radii=[radius * fullness for radius in radii])
    return record


def _segment(name, region, start, end, stations, profile, fullness, sources,
             bones, bow=(0.0, 0.0, 0.0)):
    # A smooth bow of tissue centers does not move structural endpoint anchors.
    points = [_add(_mix(start, end, t), _mul(bow, 4.0 * t * (1.0 - t)))
              for t in stations]
    return _loft(name, region, points, profile, fullness, sources, bones)


def _bone_names(recipe, side, terms):
    """Prefer actual recipe bone names; hints never control tissue placement."""
    return [bone["name"] for bone in recipe.get("bones", ())
            if bone["name"].endswith("." + side)
            and any(term in bone["name"] for term in terms)]


def _hand(recipe, side, wrist, elbow, scale, fullness):
    axis = _unit(_sub(wrist, elbow))
    palm_end = list(recipe["landmarks"]["hand." + side])
    palm_mid = _mix(wrist, palm_end, 0.48)
    sources = ["elbow." + side, "wrist." + side, "hand." + side]
    bones = _bone_names(recipe, side, ("hand", "forearm", "lower_arm"))
    tissues = [_loft("hand." + side, "hand." + side,
                     [wrist, palm_mid, palm_end],
                     [(0.025 * scale, 0.022 * scale),
                      (0.040 * scale, 0.025 * scale),
                      (0.036 * scale, 0.021 * scale)], fullness, sources, bones)]
    # Four short fingers and a thumb are deliberately coarse but independently
    # recognizable. Lateral spread is reflected with the skeleton, not fullness.
    sign = 1.0 if side == "L" else -1.0
    for index, (spread, length) in enumerate(((-0.027, 0.047), (-0.009, 0.061),
                                            (0.009, 0.057), (0.027, 0.044))):
        base = _add(palm_end, [sign * spread * scale, 0.0, 0.0])
        tip = _add(base, _mul(axis, length * scale))
        tissues.append(_loft("finger%d.%s" % (index + 1, side), "hand." + side,
                             [base, _mix(base, tip, 0.65), tip],
                             [(0.010 * scale, 0.012 * scale),
                              (0.009 * scale, 0.010 * scale),
                              (0.006 * scale, 0.007 * scale)],
                             fullness, sources, bones))
    thumb_base = _add(palm_mid, [-sign * 0.030 * scale, 0.0, 0.0])
    thumb_tip = _add(thumb_base, _add(_mul(axis, 0.040 * scale),
                                   [-sign * 0.025 * scale, -0.003 * scale, 0.0]))
    tissues.append(_loft("thumb." + side, "hand." + side,
                         [thumb_base, _mix(thumb_base, thumb_tip, 0.55), thumb_tip],
                         [(0.015 * scale, 0.015 * scale),
                          (0.012 * scale, 0.012 * scale),
                          (0.007 * scale, 0.009 * scale)],
                         fullness, sources, bones))
    return tissues


def _foot(recipe, side, ankle, toe, scale, fullness, anthro):
    sources = ["ankle." + side, "pad." + side, "toe." + side]
    bones = _bone_names(recipe, side, ("foot", "paw", "ankle"))
    # The ankle-to-toe route is structural: in the anthro recipe it includes the
    # hock descent. A separate broad terminal paw follows this route near ground.
    if anthro:
        ground = list(recipe["landmarks"]["pad." + side])
        heel = ground
        tissues = [_loft("ankle_route." + side, "foot." + side,
                         [ankle, _mix(ankle, ground, 0.45), heel],
                         [(0.034 * scale, 0.034 * scale),
                          (0.029 * scale, 0.034 * scale),
                          (0.042 * scale, 0.039 * scale)],
                         fullness, sources, bones)]
        back = _add(ground, [0.0, 0.025 * scale, -0.020 * scale])
        front = list(toe)
        tissues.append(_loft("paw." + side, "foot." + side,
                             [back, ground, front],
                             [(0.048 * scale, 0.032 * scale),
                              (0.069 * scale, 0.035 * scale),
                              (0.052 * scale, 0.024 * scale)],
                             fullness, sources, bones))
        # Three blunt lobes keep the paw distinct from the human foot.
        for index, spread in enumerate((-0.041, 0.0, 0.041)):
            base = _add(front, [spread * scale, 0.022 * scale, 0.0])
            tip = _add(base, [0.0, -0.041 * scale, 0.0])
            tissues.append(_loft("paw_digit%d.%s" % (index + 1, side),
                                 "foot." + side, [base, tip],
                                 [(0.024 * scale, 0.023 * scale),
                                  (0.017 * scale, 0.018 * scale)],
                                 fullness, sources, bones))
        return tissues
    heel = _add(ankle, [0.0, 0.035 * scale, -0.047 * scale])
    instep = _mix(heel, toe, 0.43)
    return [_loft("foot." + side, "foot." + side,
                  [heel, instep, toe, _add(toe, [0.0, -0.027 * scale, 0.0])],
                  [(0.035 * scale, 0.038 * scale),
                   (0.046 * scale, 0.039 * scale),
                   (0.052 * scale, 0.026 * scale),
                   (0.038 * scale, 0.020 * scale)], fullness, sources, bones),
            _ellipsoid("ankle_bridge." + side, "foot." + side,
                       _mix(ankle, heel, 0.38),
                       (0.034 * scale, 0.040 * scale, 0.056 * scale),
                       fullness, sources, bones)]


def make_tissues(recipe):
    """Return shared limb envelopes plus declared anthro feet/tail modules.

    The recipe interface and meter coordinates are pinned in the trial README.
    Extra source/bone fields are attribution hints for the main integration.
    No geometry is generated from a fixture name or the skin representation.
    """
    landmarks = recipe["landmarks"]
    controls = recipe["controls"]
    fullness = float(controls.get("fullness", 1.0))
    anthro = recipe["context"] == "anthro"
    tissues = []
    for side in ("L", "R"):
        shoulder, elbow, wrist = [landmarks[key + "." + side]
                                  for key in ("shoulder", "elbow", "wrist")]
        hip, knee, ankle, toe = [landmarks[key + "." + side]
                                for key in ("hip", "knee", "ankle", "toe")]
        clavicle = landmarks["clavicle." + side]
        rim = landmarks["pelvic_rim." + side]
        # Local lengths respond to the structural limb-length control. They are
        # independent of fullness; thorax/pelvis width already moved the roots.
        arm_scale = _norm(_sub(elbow, shoulder)) / 0.33
        leg_scale = _norm(_sub(knee, hip)) / 0.42
        arm_sources = ["clavicle." + side, "shoulder." + side, "elbow." + side]
        arm_bones = _bone_names(recipe, side, ("upper_arm", "humerus", "clavicle"))
        tissues.append(_loft("shoulder_connector." + side, "shoulder." + side,
                             [clavicle, _mix(clavicle, shoulder, 0.55), shoulder],
                             [(0.032 * arm_scale, 0.047 * arm_scale),
                              (0.035 * arm_scale, 0.052 * arm_scale),
                              (0.030 * arm_scale, 0.051 * arm_scale)],
                             fullness, ["clavicle." + side, "shoulder." + side],
                             arm_bones))
        # A shoulder cap runs into the humeral envelope rather than adding a
        # separate round lobe. Its buried upper end consumes the clavicle span;
        # its lower end follows the actual upper-arm axis and tapers inside it.
        arm_axis = _unit(_sub(elbow, shoulder))
        cap_top = _add(_mix(clavicle, shoulder, 0.76),
                       _mul(arm_axis, 0.012 * arm_scale))
        tissues.append(_loft("deltoid." + side, "shoulder." + side,
                             [cap_top, _mix(shoulder, elbow, 0.12),
                              _mix(shoulder, elbow, 0.24),
                              _mix(shoulder, elbow, 0.38),
                              _mix(shoulder, elbow, 0.52)],
                             [(0.023 * arm_scale, 0.045 * arm_scale),
                              (0.059 * arm_scale, 0.064 * arm_scale),
                              (0.063 * arm_scale, 0.068 * arm_scale),
                              (0.054 * arm_scale, 0.060 * arm_scale),
                              (0.033 * arm_scale, 0.039 * arm_scale)],
                             fullness, arm_sources, arm_bones))
        tissues.append(_segment("upper_arm." + side, "upper_arm." + side,
                                shoulder, elbow, (0.0, 0.20, 0.46, 0.76, 1.0),
                                [(0.052 * arm_scale, 0.056 * arm_scale),
                                 (0.061 * arm_scale, 0.066 * arm_scale),
                                 (0.058 * arm_scale, 0.069 * arm_scale),
                                 (0.048 * arm_scale, 0.052 * arm_scale),
                                 (0.038 * arm_scale, 0.039 * arm_scale)],
                                fullness, arm_sources, arm_bones,
                                bow=(0.0, -0.006 * arm_scale, 0.0)))
        tissues.append(_segment("forearm." + side, "forearm." + side,
                                elbow, wrist, (0.0, 0.20, 0.45, 0.77, 1.0),
                                [(0.039 * arm_scale, 0.039 * arm_scale),
                                 (0.053 * arm_scale, 0.050 * arm_scale),
                                 (0.049 * arm_scale, 0.044 * arm_scale),
                                 (0.031 * arm_scale, 0.029 * arm_scale),
                                 (0.025 * arm_scale, 0.023 * arm_scale)], fullness,
                                ["elbow." + side, "wrist." + side],
                                _bone_names(recipe, side, ("forearm", "lower_arm"))))
        tissues.extend(_hand(recipe, side, wrist, elbow, arm_scale, fullness))
        hip_sources = ["pelvic_rim." + side, "hip." + side, "knee." + side]
        leg_bones = _bone_names(recipe, side, ("thigh", "femur", "hip"))
        # Seat the femoral envelope close to the joint, inside the pelvic skin.
        # A vertically spread posterior ellipsoid avoids the corners made by
        # a sharply bowed loft. Its center follows rim/hip/proximal thigh;
        # the upper and lower poles lie inside the pelvic and thigh envelopes.
        # Fullness scales its radii only, preserving source-derived placement.
        root = _mix(rim, hip, 0.45)
        glute_center = _add(_mix(_mix(rim, hip, 0.75), knee, 0.075),
                            [0.0, 0.036 * leg_scale, 0.0])
        glute_height = (rim[2] - _mix(hip, knee, 0.32)[2]) * 0.60
        glute = _ellipsoid("gluteal." + side, "thigh." + side,
                           glute_center,
                           (0.066 * leg_scale, 0.084 * leg_scale, glute_height),
                           fullness, hip_sources, leg_bones)
        glute["attachments"] = [hip_sources[0], hip_sources[-1]]
        tissues.append(glute)
        # Proximal posterior support hands off to the anterior mid-thigh; the
        # changing section ratio avoids a single cylindrical tube silhouette.
        thigh_points = [_add(_mix(root, knee, t), [0.0, offset * leg_scale, 0.0])
                        for t, offset in ((0.0, 0.0), (0.14, 0.005),
                                          (0.30, -0.004), (0.49, -0.012),
                                          (0.70, -0.010), (0.86, -0.004),
                                          (1.0, 0.0))]
        tissues.append(_loft("thigh." + side, "thigh." + side,
                             thigh_points,
                             [(0.031 * leg_scale, 0.050 * leg_scale),
                              (0.063 * leg_scale, 0.084 * leg_scale),
                              (0.086 * leg_scale, 0.101 * leg_scale),
                              (0.084 * leg_scale, 0.098 * leg_scale),
                              (0.066 * leg_scale, 0.076 * leg_scale),
                              (0.057 * leg_scale, 0.061 * leg_scale),
                              (0.049 * leg_scale, 0.052 * leg_scale)],
                             fullness, hip_sources, leg_bones))
        tissues.append(_segment("shin." + side, "shin." + side,
                                knee, ankle, (0.0, 0.22, 0.43, 0.73, 1.0),
                                [(0.049 * leg_scale, 0.052 * leg_scale),
                                 (0.063 * leg_scale, 0.074 * leg_scale),
                                 (0.057 * leg_scale, 0.069 * leg_scale),
                                 (0.035 * leg_scale, 0.038 * leg_scale),
                                 (0.028 * leg_scale, 0.031 * leg_scale)], fullness,
                                ["knee." + side, "ankle." + side],
                                _bone_names(recipe, side, ("shin", "lower_leg", "calf")),
                                bow=(0.0, 0.014 * leg_scale, 0.0)))
        tissues.extend(_foot(recipe, side, ankle, toe, leg_scale, fullness, anthro))
    if anthro:
        tail_bones = [bone for bone in recipe.get("bones", ())
                      if "tail" in bone["name"]]
        if tail_bones:
            points = [tail_bones[0]["head"]] + [bone["tail"] for bone in tail_bones]
            count = len(points)
            radii = [(0.060 * (0.15 + 0.85 * (1.0 - i / (count - 1)) ** 0.85),
                      0.060 * (0.15 + 0.85 * (1.0 - i / (count - 1)) ** 0.85)) for i in range(count)]
            tissues.append(_loft("tail", "tail", points, radii, fullness,
                                 [bone["name"] for bone in tail_bones],
                                 [bone["name"] for bone in tail_bones]))
        else:
            points = [landmarks[key] for key in ("tail_base", "tail_mid", "tail_tip")]
            tissues.append(_loft("tail", "tail", points,
                                 [(0.062, 0.062), (0.045, 0.045), (0.012, 0.012)],
                                 fullness, ["tail_base", "tail_mid", "tail_tip"], []))
    return tissues
