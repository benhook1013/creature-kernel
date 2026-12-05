"""Reconstruct sparse skin ownership from unchanged emitted tissue surfaces.

Nearest-source projection is an experimental provenance approximation after
voxel union, not recovered exact lineage. No signed-volume interpretation is
made; ambiguous incompatible support is retained as a diagnostic. Blender
imports occur only in preparation; serialized LBS replay is standard Python.
"""
import math
import time
from ownership_rules import vertex_ownership, junction_neighbors, law_description, declared_owners, law_landmarks

VERSION = 'source-surface-binding-v1'


def _bbox_distance(p, bounds):
    return math.sqrt(sum(max(bounds[k][0]-p[k], 0., p[k]-bounds[k][1])**2 for k in range(3)))


def _barycentric(p, a, b, c):
    v0 = [b[k]-a[k] for k in range(3)]; v1 = [c[k]-a[k] for k in range(3)]
    v2 = [p[k]-a[k] for k in range(3)]
    dot = lambda x, y: sum(x[k]*y[k] for k in range(3))
    d00, d01, d11, d20, d21 = dot(v0,v0), dot(v0,v1), dot(v1,v1), dot(v2,v0), dot(v2,v1)
    den = d00*d11-d01*d01
    if abs(den) < 1e-24: raise ValueError('Degenerate source triangle selected')
    v, w = (d11*d20-d01*d21)/den, (d00*d21-d01*d20)/den
    row = [max(0., min(1., x)) for x in (1-v-w, v, w)]
    total = sum(row)
    return [x/total for x in row]


def _surface_sample(source, hit, triangle_index, distance):
    tri = source['triangles'][triangle_index]
    bary = _barycentric(hit, *[source['vertices'][i] for i in tri])
    owners = {}; radius = 0.
    for i, f in zip(tri, bary):
        radius += f*source['radii'][i]
        for owner, weight in source['owner_rows'][i].items():
            owners[owner] = owners.get(owner, 0.)+f*weight
    return {'source': source['name'], 'distance_m': distance,
            'triangle': triangle_index, 'barycentric': bary,
            'owners': owners, 'radius_m': radius}


def prepare_source_binding(recipe, tissues, rest_vertices, rest_triangles,
                           primitive_factory, voxel_m=.008):
    """Project source ownership without changing or remeshing the rest skin."""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    started = time.monotonic()
    if voxel_m <= 0 or not math.isfinite(voxel_m): raise ValueError('Invalid voxel scale')
    bone_names = [b['name'] for b in recipe['bones']]; bone_indices = {n:i for i,n in enumerate(bone_names)}
    neighbors = junction_neighbors(tissues); sources = []
    for tissue in tissues:
        ob = primitive_factory(tissue); mesh = ob.data
        try:
            bpy.context.view_layer.update()
            vertices = [list(ob.matrix_world @ v.co) for v in mesh.vertices]
            mesh.calc_loop_triangles(); triangles = [list(t.vertices) for t in mesh.loop_triangles]
            owner_rows, radii = vertex_ownership(recipe, tissue, vertices)
            permitted = declared_owners(tissue)
            if not set(permitted) <= set(bone_names): raise ValueError('Declared owner absent from skeleton')
            if any(not set(row) <= set(permitted) for row in owner_rows):
                raise ValueError('Source ownership exceeds its independently declared owner set')
            bounds = [[min(p[k] for p in vertices), max(p[k] for p in vertices)] for k in range(3)]
            tree = BVHTree.FromPolygons([Vector(p) for p in vertices], triangles, all_triangles=True, epsilon=0.)
            sources.append({'name': tissue['name'], 'vertices': vertices, 'triangles': triangles,
                            'owner_rows': owner_rows, 'radii': radii, 'max_radius': max(radii), 'bounds': bounds, 'tree': tree,
                            'law':law_description(tissue), 'permitted':permitted,
                            'source_id':tissue.get('source_id','experimental.unattributed.'+tissue['name']),
                            'source_id_defaulted': 'source_id' not in tissue,
                            'source_landmarks':list(tissue.get('sources',tissue.get('attachments',[]))),
                            'source_landmarks_defaulted': 'sources' not in tissue,
                            'law_landmarks':law_landmarks(tissue)})
        finally:
            # Only these exact temporary source objects belong to this function.
            bpy.data.objects.remove(ob, do_unlink=True)
            if mesh.users == 0: bpy.data.meshes.remove(mesh)
    weights = []; contributions = []; eligible = []
    uncovered = []; incompatible = []; winner_distances = []; query_count = 0; junction_count = 0
    source_counts = {s['name']: 0 for s in sources}
    sources_by_name = {s['name']:s for s in sources}
    global_max_band = max(2*voxel_m, .18*max(s['max_radius'] for s in sources))
    for vi, point in enumerate(rest_vertices):
        ordering = sorted((_bbox_distance(point, s['bounds']), index) for index,s in enumerate(sources))
        hits = []; best = float('inf'); vec = Vector(point)
        for lower, si in ordering:
            if lower > best+global_max_band: break
            source = sources[si]; query_count += 1
            nearest, normal, ti, distance = source['tree'].find_nearest(vec)
            if nearest is None: continue
            sample = _surface_sample(source, list(nearest), ti, distance)
            sample['nearest_face_side_m'] = (vec-nearest).dot(normal)
            hits.append(sample); best = min(best, distance)
        if not hits:
            uncovered.append(vi); weights.append([]); contributions.append([]); eligible.append([]); continue
        hits.sort(key=lambda h:(h['distance_m'],h['source']))
        winner = hits[0]; winner_distances.append(winner['distance_m']); source_counts[winner['source']] += 1
        # Beyond this source-relative support radius, classify rather than invent
        # a global-bone-distance fallback. Smoothed union surfaces usually stay
        # within a few voxel samples of an emitted envelope.
        if winner['distance_m'] > max(4*voxel_m, .5*winner['radius_m']):
            uncovered.append(vi); weights.append([]); contributions.append([]); eligible.append([]); continue
        active = []; rejected = []
        for h in hits:
            difference = h['distance_m']-winner['distance_m']
            # Each source retains its own continuous local support width. The
            # minimum surface-distance reference is continuous at winner ties;
            # declared junction-domain switches remain an experimental risk.
            band = max(2*voxel_m, .18*h['radius_m'])
            if difference >= band: continue
            if h['source'] not in neighbors[winner['source']]:
                rejected.append({'source':h['source'], 'distance_m':h['distance_m']}); continue
            x = difference/band
            strength = (1-x*x)**2
            active.append((h,strength))
        total = sum(strength for h,strength in active)
        row = {}; records = []
        for h,strength in active:
            alpha = strength/total
            records.append({'source':h['source'], 'contribution':alpha,
                            'triangle':h['triangle'], 'barycentric':h['barycentric'],
                            'distance_m':h['distance_m'], 'local_radius_m':h['radius_m'],
                            'nearest_face_side_m':h['nearest_face_side_m'],
                            'owner_weights':h['owners']})
            for name,w in h['owners'].items(): row[name] = row.get(name,0.)+alpha*w
        if len(active)>1: junction_count += 1
        if rejected: incompatible.append({'vertex':vi, 'winner':winner['source'], 'rejected':rejected})
        # Eligible sets are exact provenance sets. Tiny rounding weights are
        # dropped then renormalized; no unrestricted graph smoothing follows.
        row = {name:w for name,w in row.items() if w>1e-12}; norm = sum(row.values())
        weights.append([[bone_indices[name],w/norm] for name,w in sorted(row.items(),key=lambda x:bone_indices[x[0]])])
        allowed = {name for h,strength in active for name in sources_by_name[h['source']]['permitted']}
        if not set(row) <= allowed: raise ValueError('Skin row exceeds active source owner declarations')
        eligible.append(sorted(bone_indices[name] for name in allowed)); contributions.append(records)
    source_laws = [{'name':s['name'], 'owner_names':sorted({n for row in s['owner_rows'] for n in row}),
                    'permitted_owner_names':s['permitted'],
                    'source_id':s['source_id'], 'source_id_defaulted':s['source_id_defaulted'],
                    'source_landmarks':s['source_landmarks'], 'source_landmarks_defaulted_to_attachments':s['source_landmarks_defaulted'],
                    'law_landmarks':s['law_landmarks'],
                    'law':s['law'],
                    'junction_neighbors':neighbors[s['name']], 'source_vertex_count':len(s['vertices']),
                    'source_triangle_count':len(s['triangles']), 'support_radius_min_max_m':[min(s['radii']),max(s['radii'])]}
                   for s in sources]
    return {'format':VERSION, 'bone_names':bone_names, 'vertex_count':len(rest_vertices),
            'bone_sources':[{k:b.get(k) for k in ('name','source_id','head_landmark','tail_landmark','parent')} for b in recipe['bones']],
            'rest_triangle_count':len(rest_triangles), 'weights':weights,
            'sourcecontributions':contributions, 'eligible_bone_indices':eligible, 'ownerlaws':source_laws,
            'coverageambiguitydiagnostics':{'status':'covered' if not uncovered else 'uncovered',
                'uncovered_vertex_count':len(uncovered), 'uncovered_vertex_indices':uncovered,
                'incompatible_nearby_source_count':len(incompatible), 'incompatible_nearby_sources':incompatible,
                'junction_blended_vertex_count':junction_count, 'dominant_source_counts':source_counts,
                'nearest_source_distance_max_m':max(winner_distances,default=None),
                'bvh_query_count':query_count, 'elapsed_seconds':time.monotonic()-started,
                'support_rule':'closest actual emitted source surface; each contribution band=max(2voxels,.18 own localradius); coverage=max(4voxels,.5 winner localradius)',
                'seam_risk':'winner-dependent declared junction eligibility can switch third-source support; per-source blend radii avoid a winner-radius jump',
                'signed_volume_or_exact_lineage_claim':False,
                'nearest_face_side_limit':'oriented nearest-face halfspace diagnostic only; not signed distance or inside/outside proof for union',
                'ambiguity_policy':'lexical source-name tie break; incompatible sources excluded and reported; no global-bone fallback',
                'post_weight_smoothing':'none'},
            'voxel_m':voxel_m}


def source_lbs(rest_vertices, pose_matrices, prepared):
    """Pure standard-library replay of frozen source-projected LBS weights."""
    if len(rest_vertices) != prepared['vertex_count'] or len(prepared['weights']) != len(rest_vertices):
        raise ValueError('Binding vertex correspondence mismatch')
    if prepared['coverageambiguitydiagnostics']['uncovered_vertex_count']:
        raise ValueError('Cannot replay uncovered source binding')
    names = prepared['bone_names']; matrices = [pose_matrices[name] for name in names]
    if any(len(m)!=4 or any(len(row)!=4 for row in m) or any(not math.isfinite(x) for row in m for x in row) for m in matrices):
        raise ValueError('Invalid rest-to-pose matrices')
    points = []
    for vertex,row in zip(rest_vertices,prepared['weights']):
        point = [0.,0.,0.]
        for bi,w in row:
            m = matrices[bi]
            for a in range(3): point[a] += w*(sum(m[a][k]*vertex[k] for k in range(3))+m[a][3])
        points.append(point)
    return points
