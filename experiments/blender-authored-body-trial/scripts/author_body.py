"""Authored, connected body control cage for the disposable body-form trial.

Stage 1: reusable shape knowledge, not an anatomical simulator or a skin binder.
Axes are X lateral, Y posterior, Z superior; distances are metres.  The cage is
the authored source.  Named structural points describe its intended proportions;
they do not pretend to constitute an implemented structure/tissue dependency.

Importing this module does not construct geometry.  Call build_body in Blender
only after the experiment's immutable-source / source-ready barrier.
"""

from math import cos, exp, pi, sin, sqrt


VERSION = "authored-cage-03"
N_TORSO = 32
N_ARM = 16
N_LEG = 20

# Each section carries independent anterior and posterior reach.  The narrow
# lumbar section, posterior pelvis, anterior rib cage and sloping shoulder are
# deliberately not scaled copies of a circular tube.  Local anatomical fields
# below shape paired pectoral/scapular/gluteal masses without separate solids.
# name, height, half-width, anterior reach, posterior reach, planar exponent
TORSO_SECTIONS = (
    ("pelvic_outlet", .945, .174, .091, .122, .96),
    ("lower_gluteal_body", .970, .179, .094, .139, .94),
    ("gluteal_body", 1.017, .178, .096, .128, .94),
    ("iliac_crest", 1.064, .164, .097, .101, .88),
    ("lower_abdomen", 1.116, .143, .095, .080, .94),
    ("abdominal_plane", 1.145, .139, .098, .078, .87),
    ("waist", 1.172, .138, .095, .078, .96),
    ("costal_margin", 1.232, .151, .103, .090, .93),
    ("lower_thorax", 1.293, .174, .107, .101, .88),
    ("infrapectoral_plane", 1.318, .180, .109, .104, .85),
    ("axillary_floor", 1.347, .187, .122, .102, .86),
    ("pectoral_body", 1.402, .192, .123, .100, .80),
    ("clavicular_chest", 1.449, .194, .097, .087, .87),
    ("acromial_slope", 1.480, .174, .080, .077, .92),
    ("trapezius", 1.510, .127, .064, .067, .96),
    ("neck_root", 1.551, .057, .050, .055, 1.00),
    ("neck", 1.593, .051, .047, .053, 1.00),
    ("jaw_placeholder", 1.624, .059, .061, .069, .86),
    ("head_lower", 1.665, .075, .070, .082, .90),
    ("head_upper", 1.728, .077, .072, .082, .94),
    ("cranial_dome", 1.778, .054, .051, .058, 1.00),
    ("cranial_cap", 1.795, .022, .022, .025, 1.00),
)

# An arm cross section is normal to its length, rather than a stack of vertical
# cylinders.  Radius across the arm and front/back depth are independent.
# name, lateral position, posterior position, height, across radius, depth
ARM_SECTIONS = (
    ("deltoid_root", .225, .000, 1.424, .066, .064),
    ("deltoid_body", .249, .000, 1.374, .068, .060),
    ("deltoid_insertion", .277, .001, 1.310, .057, .053),
    ("upper_arm", .303, .000, 1.246, .049, .049),
    ("supracondylar", .328, -.006, 1.185, .040, .041),
    ("elbow", .346, -.014, 1.139, .037, .040),
    ("forearm_origin", .363, -.014, 1.096, .041, .044),
    ("forearm_body", .385, -.010, 1.037, .040, .040),
    ("forearm_taper", .410, -.005, .971, .030, .030),
    ("wrist", .429, -.003, .918, .023, .022),
    ("palm_placeholder", .445, -.005, .873, .029, .017),
    ("fingers_placeholder", .461, -.007, .824, .025, .014),
    ("hand_cap", .466, -.007, .806, .014, .008),
)

# Shared thigh/calf/ankle/foot stations.  The posterior offset of calf and heel
# is distinct from anterior knee/quadriceps shaping.  Species configuration
# alters the lower-leg station frame, not mesh topology or per-fixture patches.
# name, height, lateral centre, posterior centre, transverse radius, depth
LEG_SECTIONS = (
    ("subgluteal_thigh", .868, .100, .014, .086, .101),
    ("proximal_thigh", .822, .101, .009, .083, .096),
    ("thigh_body", .755, .106, .008, .083, .091),
    ("quadriceps", .669, .109, .002, .073, .077),
    ("distal_thigh", .582, .111, -.008, .057, .061),
    ("knee_upper", .523, .111, -.014, .048, .050),
    ("knee", .486, .110, -.013, .047, .049),
    ("tibial_head", .442, .108, -.003, .047, .049),
    ("calf_body", .371, .106, .017, .057, .064),
    ("calf_lower", .294, .105, .023, .052, .062),
    ("achilles", .213, .104, .020, .038, .046),
    ("ankle", .132, .104, .009, .030, .036),
    ("metatarsal", .106, .104, .006, .031, .038),
    ("heel_root", .086, .104, .002, .032, .041),
    ("foot_upper", .061, .104, -.045, .045, .114),
    ("sole", .027, .104, -.048, .045, .119),
)

# Directly authored pelvis control net, replacing the earlier radial pelvis
# fields.  These are reference-frame modelling coordinates, not fitted runtime
# rules.  Each half-section has nine anatomical control points from midline to
# lateral hip; subdivision interpolates the actual connected cage between rows.
# Distances are metres in the frame whose hip centre is REFERENCE_HIP.  Different
# anterior/posterior heights prevent a circumferential "underwear" crease.
REFERENCE_HIP = (.095, .009, .949)
PELVIC_LATERAL_FRACTIONS = (0.0, .14, .28, .44, .61, .77, .89, .97, 1.0)
PELVIC_CONTROL_NET = {
    "iliac_crest": {
        "width": .164,
        "front_y": (-.098, -.098, -.094, -.086, -.073, -.056, -.037, -.018, 0.0),
        "front_z": (1.058, 1.058, 1.060, 1.064, 1.069, 1.073, 1.075, 1.075, 1.074),
        "back_y": (.099, .105, .112, .115, .108, .088, .063, .032, 0.0),
        "back_z": (1.064, 1.064, 1.065, 1.067, 1.069, 1.071, 1.073, 1.074, 1.074),
    },
    "gluteal_body": {
        "width": .177,
        "front_y": (-.098, -.099, -.097, -.091, -.079, -.061, -.040, -.020, 0.0),
        "front_z": (1.016, 1.016, 1.016, 1.016, 1.017, 1.018, 1.018, 1.018, 1.018),
        "back_y": (.112, .126, .138, .142, .133, .112, .079, .041, 0.0),
        "back_z": (1.021, 1.019, 1.017, 1.015, 1.015, 1.016, 1.017, 1.018, 1.018),
    },
    "lower_gluteal_body": {
        "width": .179,
        "front_y": (-.095, -.096, -.094, -.087, -.073, -.055, -.036, -.017, 0.0),
        "front_z": (.976, .976, .975, .974, .972, .970, .969, .968, .968),
        "back_y": (.118, .136, .152, .160, .153, .130, .091, .047, 0.0),
        "back_z": (.976, .975, .973, .970, .968, .967, .968, .968, .968),
    },
    "pelvic_outlet": {
        "width": .178,
        "front_y": (-.089, -.089, -.087, -.083, -.071, -.055, -.037, -.018, 0.0),
        "front_z": (.885, .892, .906, .920, .932, .945, .953, .958, .960),
        "back_y": (.112, .132, .152, .162, .156, .135, .097, .050, 0.0),
        "back_z": (.888, .900, .917, .932, .940, .946, .953, .958, .960),
    },
}

# Paired upper-leg patches are authored as a coherent continuation of the
# pelvic outlet.  Order is the existing twenty-vertex branch correspondence.
# The posterior lower-glute turn projects behind the proximal hamstring; the
# anterior inguinal/adductor turn is independently placed and stays quieter.
# These reference positions transform through the same hip frame in both bodies.
UPPER_LEG_CONTROL_NET = {
    "subgluteal_thigh": (
        (.039, -.054, .850), (.061, -.075, .864), (.084, -.087, .876),
        (.111, -.086, .886), (.135, -.077, .895), (.154, -.061, .901),
        (.169, -.039, .904), (.180, -.014, .906), (.185, .013, .906),
        (.181, .054, .907), (.170, .089, .905), (.154, .115, .897),
        (.130, .136, .885), (.109, .145, .878), (.083, .143, .872),
        (.058, .129, .859), (.039, .106, .853), (.022, .076, .848),
        (.014, .024, .842), (.021, -.023, .844),
    ),
    "proximal_thigh": (
        (.042, -.056, .820), (.063, -.078, .822), (.085, -.090, .824),
        (.111, -.094, .826), (.135, -.090, .829), (.155, -.074, .831),
        (.171, -.050, .833), (.180, -.023, .834), (.182, .009, .834),
        (.174, .040, .832), (.160, .065, .829), (.141, .084, .825),
        (.118, .097, .821), (.095, .100, .817), (.073, .093, .813),
        (.052, .080, .810), (.035, .063, .808), (.022, .036, .807),
        (.018, .006, .806), (.025, -.028, .811),
    ),
}

# Broad chest planes use directly placed profile controls rather than adding
# hemispherical masses.  Rows are continuous with the retained shoulder opening.
CHEST_FRONT_PLANES = {
    "infrapectoral_plane": (-.106, -.108, -.108, -.100, -.087, -.069, -.045, -.023, 0.0),
    "axillary_floor": (-.110, -.124, -.132, -.132, -.119, -.091, -.051, -.024, 0.0),
    "pectoral_body": (-.119, -.135, -.143, -.144, -.133, -.105, -.058, -.030, 0.0),
    "clavicular_chest": (-.103, -.108, -.112, -.105, -.087, -.064, -.043, -.022, 0.0),
}


def _hip_frame(context):
    width_scale = .965 if context == "anthro" else 1.0
    return (REFERENCE_HIP[0] * width_scale, REFERENCE_HIP[1], REFERENCE_HIP[2]), width_scale


def _from_reference_hip(point, context):
    """Place common authored coordinates relative to the current hip frame."""
    origin, width_scale = _hip_frame(context)
    delta = [point[i] - REFERENCE_HIP[i] for i in range(3)]
    return (origin[0] + delta[0] * width_scale,
            origin[1] + delta[1], origin[2] + delta[2])


def _quarter_control(angular_index):
    if angular_index <= 8:
        return "front", angular_index, 1
    if angular_index <= 16:
        return "back", 16 - angular_index, 1
    if angular_index <= 24:
        return "back", angular_index - 16, -1
    return "front", 32 - angular_index, -1


def _pelvic_control_point(name, angular_index, context):
    half, j, sign = _quarter_control(angular_index)
    net = PELVIC_CONTROL_NET[name]
    point = (net["width"] * PELVIC_LATERAL_FRACTIONS[j],
             net[f"{half}_y"][j], net[f"{half}_z"][j])
    x, y, z = _from_reference_hip(point, context)
    return (sign * x, y, z)


def _gauss(value, centre, width):
    return exp(-((value - centre) / width) ** 2)


def _signed_power(value, exponent):
    return (1.0 if value >= 0.0 else -1.0) * abs(value) ** exponent


def _torso_station(name):
    return next(i for i, section in enumerate(TORSO_SECTIONS) if section[0] == name)


class _Cage:
    """Small explicit patch assembler; no proximity-based welding or union."""

    def __init__(self):
        self.vertices = []
        self.vertex_ids = []
        self.faces = []
        self.face_ids = []
        self.regions = []
        self.patch_coordinates = []

    def vertex(self, position, identity):
        index = len(self.vertices)
        self.vertices.append(tuple(float(v) for v in position))
        self.vertex_ids.append(identity)
        return index

    def face(self, indices, identity, region, patch_coordinate):
        self.faces.append(tuple(indices))
        self.face_ids.append(identity)
        self.regions.append(region)
        self.patch_coordinates.append(patch_coordinate)

    def bridge(self, a, b, name, region):
        assert len(a) == len(b)
        for j in range(len(a)):
            k = (j + 1) % len(a)
            self.face((a[j], a[k], b[k], b[j]), f"{name}:{j:02d}",
                      region, {"patch": name, "cell": j,
                               "corner_uv": [[0, 0], [1, 0], [1, 1], [0, 1]]})

    def cap(self, ring, centre, name, region):
        """Even-sided quad fan; poles confined to deferred head/hand/sole caps."""
        pole = self.vertex(centre, f"{name}:pole")
        for j in range(0, len(ring), 2):
            self.face((ring[j], ring[(j + 1) % len(ring)],
                       ring[(j + 2) % len(ring)], pole),
                      f"{name}:{j // 2:02d}", region,
                      {"patch": name, "cell": j // 2,
                       "corner_uv": [[0, 0], [1, 0], [1, 1], [0, 1]]})

    def compact(self):
        # Shoulder holes omit their interior lattice vertices.  Compact in
        # authored order so identities and indices remain stable in both bodies.
        used = {v for face in self.faces for v in face}
        kept = [i for i in range(len(self.vertices)) if i in used]
        remap = {old: new for new, old in enumerate(kept)}
        self.vertices = [self.vertices[i] for i in kept]
        self.vertex_ids = [self.vertex_ids[i] for i in kept]
        self.faces = [tuple(remap[v] for v in f) for f in self.faces]


def _torso_point(section, angular_index, context):
    name, z, width, anterior, posterior, exponent = section
    if name in PELVIC_CONTROL_NET:
        return _pelvic_control_point(name, angular_index, context)
    angle = 2.0 * pi * angular_index / N_TORSO
    lateral, front = sin(angle), cos(angle)
    x = width * _signed_power(lateral, exponent)
    depth = anterior if front >= 0.0 else posterior
    y = -depth * _signed_power(front, exponent)
    ax = abs(x)

    if z < 1.56:
        if front > 0.0:
            facing = front ** 1.6
            # A broad, slightly planar pectoral mass has a sloping inferior
            # boundary.  It is not a hemisphere placed on an elliptical chest.
            pectoral_plane = exp(-((ax - .080) / .068) ** 4)
            pectoral_height = 1.375 + .075 * ax
            y -= .026 * pectoral_plane * _gauss(z, pectoral_height, .064) * facing
            y += .005 * _gauss(ax, 0.0, .024) * _gauss(z, 1.38, .13) * facing
            # Clavicular plane supplies a restrained upper chest change of
            # direction; no separate bone object or etched surface crease.
            clavicle_z = 1.449 + .012 * sin(pi * min(ax / .18, 1.0))
            y -= .006 * _gauss(z, clavicle_z, .022) * _gauss(ax, .085, .085) * facing
            # Rectus is a broad quiet plane, with lower abdominal convexity and
            # the oblique plane turning into the side.  No six-pack grooves.
            rectus_plane = exp(-(ax / .067) ** 4)
            y -= .009 * rectus_plane * _gauss(z, 1.195, .135) * facing
            y -= .007 * _gauss(ax, 0.0, .085) * _gauss(z, 1.115, .075) * facing
            y += .005 * _gauss(ax, .087, .028) * _gauss(z, 1.185, .105) * facing
            # Oblique/inguinal transition is diagonal and deliberately shallow;
            # it changes a plane rather than drawing a circumferential belt.
            inguinal_height = 1.015 + .29 * ax
            y += .004 * _gauss(z, inguinal_height, .029) * facing
        else:
            facing = (-front) ** 1.6
            scapular_plane = exp(-((ax - .092) / .057) ** 4)
            y += .017 * scapular_plane * _gauss(z, 1.405, .075) * facing
            y -= .006 * _gauss(ax, 0.0, .025) * _gauss(z, 1.30, .18) * facing
            y += .006 * _gauss(ax, .039, .026) * _gauss(z, 1.170, .106) * facing

    if name == "costal_margin":
        z += .016 * max(front, 0.0) - .011 * abs(lateral)
    elif name == "axillary_floor":
        z -= .015 * abs(lateral) ** 4
    elif name == "trapezius":
        z -= .024 * abs(lateral) ** 1.2
    elif name == "clavicular_chest":
        z += .005 * abs(lateral)

    if name in CHEST_FRONT_PLANES and front >= 0.0:
        _, control, _ = _quarter_control(angular_index)
        y = CHEST_FRONT_PLANES[name][control]

    if context == "anthro":
        # Shared humanoid body knowledge; only proportion/frame differences here.
        upper = _gauss(z, 1.42, .18)
        lower = _gauss(z, 1.01, .16)
        x *= 1.0 + .055 * upper - .035 * lower
        y *= 1.0 + .035 * upper
        if z > 1.55:
            x *= 1.035
            y *= 1.04
    return (x, y, z)


def _shoulder_boundary(rings, side):
    # A 4-by-4 opening gives a 16-edge perimeter.  Traversal starts at the
    # anterior/inferior corner, proceeds behind the arm, then returns anteriorly.
    def index(j):
        return j if side > 0 else (-j) % N_TORSO

    bottom = _torso_station("axillary_floor")
    top = _torso_station("trapezius")
    assert top - bottom == 4
    return ([rings[bottom][index(j)] for j in range(6, 11)]
            + [rings[r][index(10)] for r in range(bottom + 1, top + 1)]
            + [rings[top][index(j)] for j in range(9, 5, -1)]
            + [rings[r][index(6)] for r in range(top - 1, bottom, -1)])


def _make_torso(cage, context):
    rings = []
    for section in TORSO_SECTIONS:
        rings.append([cage.vertex(_torso_point(section, j, context),
                                  f"torso:{section[0]}:{j:02d}")
                      for j in range(N_TORSO)])
    shoulder_bottom = _torso_station("axillary_floor")
    shoulder_top = _torso_station("trapezius")
    for r in range(len(rings) - 1):
        for j in range(N_TORSO):
            if shoulder_bottom <= r < shoulder_top and (6 <= j < 10 or 22 <= j < 26):
                continue
            k = (j + 1) % N_TORSO
            name = f"torso:{TORSO_SECTIONS[r][0]}"
            z = TORSO_SECTIONS[r][1]
            region = ("pelvis" if z < 1.10 else "abdomen" if z < 1.23 else
                      "thorax" if z < 1.51 else "neck" if z < 1.624 else "head_placeholder")
            cage.face((rings[r][j], rings[r][k], rings[r + 1][k], rings[r + 1][j]),
                      f"{name}:{j:02d}", region,
                      {"patch": name, "cell": j,
                       "corner_uv": [[0, 0], [1, 0], [1, 1], [0, 1]]})
    cage.cap(rings[-1], (0.0, .001, 1.801), "cranial_cap", "head_placeholder")
    return rings


def _make_arm(cage, torso, side, context):
    label = "L" if side > 0 else "R"
    previous = _shoulder_boundary(torso, side)
    # Common local frame for the relaxed-A upper limb (approximately 22 degrees).
    # Across-axis points superolaterally; depth axis is anterior/posterior.
    across = (.9285, 0.0, .3714)
    for r, section in enumerate(ARM_SECTIONS):
        name, cx, cy, cz, radius, depth = section
        if context == "anthro":
            cx += .011
            radius *= 1.025
            depth *= 1.025
        ring = []
        for j in range(N_ARM):
            angle = pi / 4.0 + 2.0 * pi * j / N_ARM
            a = -radius * sin(angle)
            b = -depth * cos(angle)
            # Triceps and biceps asymmetry comes from one smooth cross section.
            if 1 <= r <= 4:
                b += .003 * max(-cos(angle), 0.0)
                b -= .003 * max(cos(angle), 0.0) * _gauss(cz, 1.27, .075)
            point = (side * (cx + across[0] * a), cy + b, cz + across[2] * a)
            ring.append(cage.vertex(point, f"arm.{label}:{name}:{j:02d}"))
        region = (f"shoulder.{label}" if r < 2 else f"upper_arm.{label}" if r < 6 else
                  f"forearm.{label}" if r < 10 else f"hand_placeholder.{label}")
        bridge = f"shoulder_junction.{label}" if r == 0 else f"arm.{label}:{name}"
        cage.bridge(previous, ring, bridge, region)
        previous = ring
    end_x = .470 + (.011 if context == "anthro" else 0.0)
    cage.cap(previous, (side * end_x, -.007, .798), f"hand_cap.{label}",
             f"hand_placeholder.{label}")


def _leg_angle(j):
    # The external pelvis half maps to 270 degrees of a thigh; the four-edge
    # perineal bridge maps to its medial 90 degrees.  This preserves useful
    # spacing around both sides without a mass of edges converging at the crotch.
    if j <= 16:
        return -pi / 4.0 + (3.0 * pi / 2.0) * j / 16.0
    return 5.0 * pi / 4.0 + (pi / 2.0) * (j - 16) / 4.0


def _leg_section(section, context):
    name, z, cx, cy, radius, depth = section
    if context == "anthro":
        # Upright digitigrade hindlimb: knee slightly higher, hock posterior and
        # elevated, elongated metatarsal region to the ground.  Same station IDs.
        digitigrade_frames = {
            "subgluteal_thigh": (.875, .014),
            "proximal_thigh": (.822, .009), "thigh_body": (.770, .002),
            "quadriceps": (.699, -.010), "distal_thigh": (.632, -.030),
            "knee_upper": (.585, -.041), "knee": (.550, -.041),
            "tibial_head": (.513, -.020), "calf_body": (.442, .035),
            "calf_lower": (.365, .083), "achilles": (.291, .110),
            "ankle": (.228, .118), "metatarsal": (.166, .071),
            "heel_root": (.105, .008),
            "foot_upper": (.063, -.049), "sole": (.027, -.052),
        }
        z, cy = digitigrade_frames[name]
        cx *= .97
        if name in ("achilles", "ankle", "metatarsal", "heel_root"):
            radius *= .90
            depth *= .82
        if name == "achilles":
            depth = .027
            radius = .028
        elif name == "ankle":
            depth = .036
        elif name == "metatarsal":
            depth = .027
            radius = .024
    return name, z, cx, cy, radius, depth


def _make_legs(cage, torso, context):
    front = cage.vertices[torso[0][0]]
    back = cage.vertices[torso[0][16]]
    bridge = []
    for j in range(1, 4):
        t = j / 4.0
        bridge.append(cage.vertex((0.0, back[1] * (1 - t) + front[1] * t,
                                   .849 + .014 * abs(2 * t - 1)),
                                  f"perineum:{j}"))
    for side in (1, -1):
        label = "L" if side > 0 else "R"
        previous = [torso[0][(side * j) % N_TORSO] for j in range(17)] + bridge
        for r, raw_section in enumerate(LEG_SECTIONS):
            name, z, cx, cy, radius, depth = _leg_section(raw_section, context)
            ring = []
            for j in range(N_LEG):
                if name in UPPER_LEG_CONTROL_NET:
                    x, y, vertex_z = _from_reference_hip(UPPER_LEG_CONTROL_NET[name][j], context)
                    ring.append(cage.vertex((side * x, y, vertex_z), f"leg.{label}:{name}:{j:02d}"))
                    continue
                angle = _leg_angle(j)
                lateral, anterior = sin(angle), cos(angle)
                x = cx + radius * lateral
                y = cy - depth * anterior
                # Coefficients belong to semantic stations, so human and anthro
                # receive the same muscle-plane interpretation in their own
                # structural frames, never at an unrelated fixed world height.
                thigh_form = {
                    "thigh_body": (.011, .007, .003),
                    "quadriceps": (.011, .006, .005),
                    "distal_thigh": (.006, .002, .009),
                    "knee_upper": (.002, .001, .005),
                }.get(name, (0.0, 0.0, 0.0))
                front_mass, lateral_mass, medial_mass = thigh_form
                y -= front_mass * max(anterior, 0.0) ** 2
                x += lateral_mass * max(lateral, 0.0) ** 2
                x -= medial_mass * max(-lateral, 0.0) ** 2
                if name in ("knee_upper", "knee"):
                    y -= .006 * max(anterior, 0.0) ** 4
                if name in ("foot_upper", "sole"):
                    # Toes are a quiet broad placeholder; heel is narrower.
                    x = cx + radius * lateral * (.88 + .12 * max(anterior, 0.0))
                vertex_z = z
                ring.append(cage.vertex((side * x, y, vertex_z), f"leg.{label}:{name}:{j:02d}"))
            region = (f"hip.{label}" if name == "subgluteal_thigh" else
                      f"thigh.{label}" if name in ("proximal_thigh", "thigh_body", "quadriceps", "distal_thigh") else
                      f"knee.{label}" if name in ("knee_upper", "knee", "tibial_head") else
                      f"calf.{label}" if name in ("calf_body", "calf_lower", "achilles") else
                      f"ankle.{label}" if name in ("ankle", "metatarsal", "heel_root") else
                      f"foot_placeholder.{label}")
            patch = f"pelvic_junction.{label}" if r == 0 else f"leg.{label}:{name}"
            cage.bridge(previous, ring, patch, region)
            previous = ring
        _, _, cx, cy, _, _ = _leg_section(LEG_SECTIONS[-1], context)
        cage.cap(previous, (side * cx, cy, .023), f"sole_cap.{label}",
                 f"foot_placeholder.{label}")


def _landmarks(context):
    result = {
        "pelvis": [0.0, .015, .987], "chest": [0.0, .005, 1.365],
        "neck": [0.0, .005, 1.553], "head": [0.0, .008, 1.713],
        "sternum": [0.0, -.115, 1.39], "sacrum": [0.0, .102, 1.03],
    }
    for side, label in ((1, "L"), (-1, "R")):
        extra = .011 if context == "anthro" else 0.0
        result[f"shoulder.{label}"] = [side * (.182 + extra), .0, 1.439]
        result[f"elbow.{label}"] = [side * (.346 + extra), -.014, 1.139]
        result[f"wrist.{label}"] = [side * (.429 + extra), -.003, .918]
        hip_origin, _ = _hip_frame(context)
        result[f"hip.{label}"] = [side * hip_origin[0], hip_origin[1], hip_origin[2]]
        for role, reference in {
            "greater_trochanter": (.175, .013, .955),
            "gluteal_maximum": (.078, .160, .936),
            "inferior_gluteal_turn": (.109, .145, .878),
            "inguinal_turn": (.078, -.083, .920),
            "adductor_root": (.021, -.023, .844),
            "proximal_hamstring": (.095, .100, .817),
        }.items():
            x, y, z = _from_reference_hip(reference, context)
            result[f"{role}.{label}"] = [side * x, y, z]
        for station, role in (("knee", "knee"), ("ankle", "ankle")):
            raw = next(s for s in LEG_SECTIONS if s[0] == station)
            _, z, x, y, _, _ = _leg_section(raw, context)
            result[f"{role}.{label}"] = [side * x, y, z]
    return result


def build_body(context="human"):
    """Build and return the frozen Stage 1 body API; caller owns scene/output."""
    if context not in ("human", "anthro"):
        raise ValueError("context must be 'human' or 'anthro'")
    import bpy
    import bmesh

    cage = _Cage()
    torso = _make_torso(cage, context)
    _make_arm(cage, torso, 1, context)
    _make_arm(cage, torso, -1, context)
    _make_legs(cage, torso, context)
    cage.compact()

    mesh = bpy.data.meshes.new(f"AuthoredCage_{context}")
    # Store source identities before orientation repair.  BMesh is free to
    # reorder faces/vertices and reverse face corners; metadata follows these
    # explicit identities, never an assumed enumeration after conversion.
    bm = bmesh.new()
    vertex_identity = bm.verts.layers.int.new("authored_vertex")
    face_identity = bm.faces.layers.int.new("authored_face")
    source_vertices = []
    for i, point in enumerate(cage.vertices):
        vertex = bm.verts.new(point)
        vertex[vertex_identity] = i
        source_vertices.append(vertex)
    for i, indices in enumerate(cage.faces):
        face = bm.faces.new([source_vertices[j] for j in indices])
        face[face_identity] = i
    # Patch windings differ under reflection.  Recalculate across the already
    # connected manifold; this changes orientation only, never topology/shape.
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    vertex_sources = [item.value for item in mesh.attributes["authored_vertex"].data]
    face_sources = [item.value for item in mesh.attributes["authored_face"].data]
    if sorted(vertex_sources) != list(range(len(cage.vertices))):
        raise RuntimeError("BMesh did not preserve one-to-one source vertex identities")
    if sorted(face_sources) != list(range(len(cage.faces))):
        raise RuntimeError("BMesh did not preserve one-to-one source face identities")
    final_patch_coordinates = []
    for polygon, source_index in zip(mesh.polygons, face_sources):
        original = cage.faces[source_index]
        final_sources = [vertex_sources[j] for j in polygon.vertices]
        if len(final_sources) != len(original) or set(final_sources) != set(original):
            raise RuntimeError("Orientation repair changed a source face's vertex membership")
        patch = dict(cage.patch_coordinates[source_index])
        uv_for_vertex = dict(zip(original, patch["corner_uv"]))
        patch["corner_uv"] = [uv_for_vertex[j] for j in final_sources]
        final_patch_coordinates.append(patch)
    body = bpy.data.objects.new(f"AuthoredBody_{context}", mesh)
    bpy.context.scene.collection.objects.link(body)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    subdivision = body.modifiers.new("Authored cage subdivision", "SUBSURF")
    subdivision.subdivision_type = "CATMULL_CLARK"
    subdivision.levels = 2
    subdivision.render_levels = 2
    subdivision.show_only_control_edges = True

    material = bpy.data.materials.new(f"Plain clay {context}")
    material.diffuse_color = (.57, .60, .63, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (.57, .60, .63, 1.0)
    shader.inputs["Roughness"].default_value = .78
    body.data.materials.append(material)

    landmarks = _landmarks(context)
    guides = bpy.data.collections.new(f"StructuralGuides_{context}")
    bpy.context.scene.collection.children.link(guides)
    guides.hide_render = True
    for name, location in landmarks.items():
        guide = bpy.data.objects.new(f"guide:{name}", None)
        guide.empty_display_type = "SPHERE"
        guide.empty_display_size = .012
        guide.location = location
        guide.hide_render = True
        guides.objects.link(guide)

    region_names = sorted(set(cage.regions))
    region_attribute = mesh.attributes.new("authored_region", "INT", "FACE")
    for i, source_index in enumerate(face_sources):
        region_attribute.data[i].value = region_names.index(cage.regions[source_index])
    body["authoring_version"] = VERSION
    body["stage"] = "rest-form-only"
    metadata = {
        "version": VERSION, "context": context, "units": "metres",
        "axes": {"lateral": "+X", "posterior": "+Y", "superior": "+Z"},
        "method": "single connected authored quad cage with explicit limb junctions",
        "counts": {"source_vertices": len(cage.vertices), "source_faces": len(cage.faces)},
        "subdivision": {"type": "CATMULL_CLARK", "levels": 2, "render_levels": 2},
        "vertex_ids": [cage.vertex_ids[i] for i in vertex_sources],
        "face_ids": [cage.face_ids[i] for i in face_sources],
        "face_regions": [cage.regions[i] for i in face_sources],
        "region_names": region_names,
        "face_patch_coordinates": final_patch_coordinates,
        "source_faces": [list(p.vertices) for p in mesh.polygons],
        "coordinate_scope": "source cage faces only; no evaluated-surface lineage or binding claim",
        "landmark_scope": "authoring frame guides; not an implemented causal tissue layer",
        "controls": {
            "torso_sections": "height, half-width, independent anterior/posterior reach, planar exponent",
            "pelvic_control_net": "explicit anterior/posterior/lateral control points and paired upper-leg patches in shared hip frame",
            "chest_planes": "direct anterior chest profile controls at named anatomical stations",
            "limb_sections": "structural frame, transverse radius, depth",
            "junctions": "persistent shoulder and pelvis face identities; no nearest-owner reconstruction",
            "context": "shared topology and form rules; anthro uses an authored digitigrade frame",
        },
        "limitations": [
            "Rest-form expression only; tissue integration, rigging and deformation are not implemented.",
            "Head, hands and feet are deliberately quiet placeholders; species detail and tail are deferred.",
            "Two authored contexts do not prove arbitrary morphology, held-out variants or artist-level quality.",
            "Guide landmarks describe intended proportions and do not independently generate the cage yet.",
        ],
    }
    return {"body": body, "guides": guides, "landmarks": landmarks, "metadata": metadata}
