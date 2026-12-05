"""Pinned experimental tissue ownership; no canonical graph or bone-distance law."""
import math


def _sub(a, b): return [a[i]-b[i] for i in range(3)]
def _dot(a, b): return sum(a[i]*b[i] for i in range(3))
def _length(a): return math.sqrt(_dot(a, a))
def _smooth(x):
    x = min(1., max(0., x)); return x*x*(3.-2.*x)


def _route_samples(t):
    # Exact station interpolation and vertex order used by old.primitive_mesh.
    samples = []
    for i in range(len(t['points'])-1):
        for j in range(3):
            f = j/3
            p = [t['points'][i][k]*(1-f)+t['points'][i+1][k]*f for k in range(3)]
            radii = [t['radii'][i][k]*(1-f)+t['radii'][i+1][k]*f for k in range(2)]
            samples.append((p, max(radii)))
    samples.append((list(t['points'][-1]), max(t['radii'][-1])))
    return samples


def _blend(a, b, f): return {a: 1.-f, b: f}


def _law(recipe, t, point, fraction, radius):
    name = t['name']; lm = recipe['landmarks']
    side = name[-1] if name.endswith(('.L', '.R')) else None
    stem = name[6:] if name.startswith('trial.') else name
    stem = stem[:-2] if side else stem
    if name == 'axial_body':
        axis = _sub(lm['neck'], lm['root']); length = _length(axis)
        axis = [x/length for x in axis]
        q = _dot(_sub(point, lm['root']), axis)
        transition = []
        for lower, joint, upper in (('root', 'waist', 'chest'), ('waist', 'chest', 'neck'), ('chest', 'neck', 'head')):
            half = min(.6*radius, .35*_length(_sub(lm[joint], lm[lower])), .35*_length(_sub(lm[upper], lm[joint])))
            center = _dot(_sub(lm[joint], lm['root']), axis)
            transition.append(_smooth((q-center+half)/(2*half)))
        a, b, c = transition
        return {'pelvis': 1-a, 'spine': a*(1-b), 'neck': b*(1-c), 'head': c}
    if t['region'] == 'head': return {'head': 1.}
    if stem == 'shoulder_connector':
        return _blend('spine', 'clavicle.'+side, _smooth(fraction/.35))
    if stem == 'deltoid':
        axis = _sub(lm['elbow.'+side], lm['shoulder.'+side])
        q = _dot(_sub(point, lm['shoulder.'+side]), axis)/_dot(axis, axis)
        return _blend('clavicle.'+side, 'upper_arm.'+side, _smooth(q/.26))
    if stem == 'upper_arm': return {'upper_arm.'+side: 1.}
    if stem == 'forearm': return {'forearm.'+side: 1.}
    if t['region'] == 'hand.'+str(side): return {'hand.'+side: 1.}
    if stem == 'gluteal':
        return _blend('pelvis', 'thigh.'+side, _smooth(fraction))
    if stem == 'thigh':
        axis = _sub(lm['knee.'+side], lm['hip.'+side]); length = _length(axis)
        q = _dot(_sub(point, lm['hip.'+side]), axis)/length
        # Source dimensions/fullness change this transition support naturally.
        proximal = max(t['radii'][0])
        return _blend('pelvis', 'thigh.'+side, _smooth((q+.5*proximal)/(1.5*proximal)))
    if stem == 'shin': return {'shin.'+side: 1.}
    if t['region'] == 'foot.'+str(side): return {'foot.'+side: 1.}
    if stem == 'tail':
        # Original tail loft follows two source bones, each with one station span.
        route_length = sum(_length(_sub(b,a)) for a,b in zip(t['points'],t['points'][1:]))
        if route_length <= 1e-12: raise ValueError('Collapsed tail source route')
        root_band = min(.25, 2*max(t['radii'][0])/route_length)
        root = _smooth(fraction/root_band)
        distal = _smooth((fraction-.30)/.40)
        return {'pelvis':1-root, 'tail.0':root*(1-distal), 'tail.1':root*distal}
    raise ValueError('Unclassified pinned tissue '+name)


def vertex_ownership(recipe, tissue, world_vertices):
    """Return owner-name weights and local support radii in exact source order."""
    kind = tissue['kind']; count = len(world_vertices)
    if kind == 'loft':
        samples = _route_samples(tissue)
        if count != len(samples)*24:
            raise ValueError('Unexpected old loft source vertex order: '+tissue['name'])
        rows, radii = [], []
        for index in range(count):
            ring = index//24; p, radius = samples[ring]
            rows.append(_law(recipe, tissue, p, ring/(len(samples)-1), radius)); radii.append(radius)
    elif kind == 'indexed_mesh':
        if not tissue['name'].startswith('trial.gluteal.') or count != 25*32:
            raise ValueError('Unclassified indexed source topology: '+tissue['name'])
        rows, radii = [], []
        for ring in range(25):
            points = world_vertices[ring*32:(ring+1)*32]
            center = [sum(p[k] for p in points)/32 for k in range(3)]
            radius = max(_length(_sub(p, center)) for p in points)
            law = _law(recipe, tissue, center, ring/24, radius)
            rows.extend([dict(law) for _ in range(32)]); radii.extend([radius]*32)
    elif kind == 'ellipsoid':
        radius = max(tissue['radii'])
        rows = [_law(recipe, tissue, p, .5, radius) for p in world_vertices]
        radii = [radius]*count
    else:
        raise ValueError('Unclassified source primitive '+str(kind))
    actual = {b['name'] for b in recipe['bones']}
    cleaned = []
    for row in rows:
        if not set(row) <= actual: raise ValueError('Ownership references a missing bone')
        row = {name: value for name, value in row.items() if value > 1e-12}
        total = sum(row.values())
        if not total or any(not math.isfinite(w) or w < 0 for w in row.values()):
            raise ValueError('Invalid tissue ownership distribution')
        cleaned.append({name: value/total for name, value in row.items()})
    return cleaned, radii


def junction_neighbors(tissues):
    """Explicit pinned construction junctions; no skeleton-distance expansion."""
    names = {t['name'] for t in tissues}; groups = []
    head = {t['name'] for t in tissues if t['region'] == 'head'}
    groups.append(head | {'axial_body'})
    for side in ('L', 'R'):
        s = lambda stem: 'trial.'+stem+'.'+side
        hand = {t['name'] for t in tissues if t['region'] == 'hand.'+side}
        foot = {t['name'] for t in tissues if t['region'] == 'foot.'+side}
        groups.extend([{'axial_body', s('shoulder_connector'), s('deltoid')},
                       {s('shoulder_connector'), s('deltoid'), s('upper_arm')},
                       {s('upper_arm'), s('forearm')}, {s('forearm')} | hand,
                       {'axial_body', s('gluteal'), s('thigh')},
                       {s('thigh'), s('shin')}, {s('shin')} | foot])
    # Preserve each terminal module's own union support without coupling it to
    # nearby hips, opposite limbs or other terminal modules.
    if 'trial.tail' in names:
        groups.append({'axial_body', 'trial.tail'})
    result = {name: {name} for name in names}
    for group in groups:
        group &= names
        for name in group: result[name].update(group)
    return {name: sorted(neighbors) for name, neighbors in result.items()}


def law_description(tissue):
    name = tissue['name']
    if name == 'axial_body':
        return 'pelvis/spine/neck/head transitions projected on root-to-neck source axis at waist/chest/neck; source-radius and adjacent-source-segment widths'
    if tissue['region'] == 'head': return 'rigid head owner'
    if 'shoulder_connector' in name: return 'spine-to-clavicle smoothstep over first35percent source loft route'
    if 'deltoid' in name: return 'clavicle-to-upperarm smoothstep over source humeral projection0to.26'
    if 'gluteal' in name: return 'pelvis-to-thigh beta=3s^2-2s^3 from fixed25ring source fan fraction'
    if name.startswith('trial.thigh.'):
        return 'pelvis-to-thigh smoothstep over hip-centered femur-axis distance [-.5,+1] times proximal source radius'
    if name == 'trial.tail': return 'pelvis-to-tail.0 root smoothstep over source fraction min(.25,2 proximalradius/routelength), then tail.0-to-tail.1 over source fraction.30to.70'
    return 'rigid declared part owner; adjacent tissue surfaces supply joint handoff'


def declared_owners(tissue):
    """Independent permitted sets, including owners currently at zero weight."""
    name = tissue['name']; side = name[-1] if name.endswith(('.L','.R')) else None
    if name == 'axial_body': return ['pelvis','spine','neck','head']
    if tissue['region'] == 'head': return ['head']
    if 'shoulder_connector' in name: return ['spine','clavicle.'+side]
    if 'deltoid' in name: return ['clavicle.'+side,'upper_arm.'+side]
    if 'gluteal' in name or name.startswith('trial.thigh.'):
        return ['pelvis','thigh.'+side]
    if tissue['region'] == 'hand.'+str(side): return ['hand.'+side]
    if tissue['region'] == 'foot.'+str(side): return ['foot.'+side]
    if name.startswith('trial.upper_arm.'): return ['upper_arm.'+side]
    if name.startswith('trial.forearm.'): return ['forearm.'+side]
    if name.startswith('trial.shin.'): return ['shin.'+side]
    if name == 'trial.tail': return ['pelvis','tail.0','tail.1']
    raise ValueError('Missing independent owner declaration '+name)


def law_landmarks(tissue):
    """Additional source references consumed by these pinned ownership laws."""
    name = tissue['name']; side = name[-1] if name.endswith(('.L','.R')) else None
    if name == 'axial_body': return ['root','waist','chest','neck','head']
    if 'deltoid' in name: return ['shoulder.'+side,'elbow.'+side]
    if name.startswith('trial.thigh.'): return ['hip.'+side,'knee.'+side]
    return []
