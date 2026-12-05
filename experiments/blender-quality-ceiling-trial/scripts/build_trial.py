"""Disposable matched construction/deformation trial; original helpers unchanged."""
import argparse
import copy
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'experiments/blender-construction-trial/scripts'))
sys.path.insert(0, str(HERE))
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from mathutils.geometry import intersect_ray_tri
import build as old
import recipe
import limbs
import render_scene

CASES = {'human-baseline': ('human', 1., 1., 1.),
         'anthro-baseline': ('anthro', 1., 1., 1.),
         'human-combined': ('human', .9, 1.06, 1.15),
         'anthro-combined': ('anthro', .9, 1.06, 1.15)}
REGION = {'rest_z_m': [.66, 1.12], 'rest_abs_x_max_m': .24,
          'membership': 'triangle with any rest vertex in box; frozen across poses'}

def indexed_primitive(t):
    if t['kind'] != 'indexed_mesh':
        return ORIGINAL_PRIMITIVE(t)
    me = bpy.data.meshes.new(t['name'])
    me.from_pydata(t['vertices'], [], t['faces']); me.update()
    ob = bpy.data.objects.new(t['name'], me)
    bpy.context.collection.objects.link(ob)
    ob['source_id'] = t.get('source_id', 'trial.' + t['region'])
    return ob

ORIGINAL_PRIMITIVE = old.primitive_mesh
old.primitive_mesh = indexed_primitive

def pose(rig, angle):
    for bone in rig.pose.bones:
        bone.rotation_mode = 'XYZ'; bone.rotation_euler = (0, 0, 0)
    rig.pose.bones['thigh.L'].rotation_euler.x = math.radians(-angle)
    rig.pose.bones['shin.L'].rotation_euler.x = math.radians(angle * .7)
    bpy.context.view_layer.update()
    return {b.name: [list(row) for row in
                    b.matrix @ rig.data.bones[b.name].matrix_local.inverted()]
            for b in rig.pose.bones}

def lbs(rest, weights, names, matrices):
    out = []
    for p, row in zip(rest, weights):
        q = [0., 0., 0.]
        for bi, w in row:
            m = matrices[names[bi]]
            for a in range(3):
                q[a] += w * (sum(m[a][j] * p[j] for j in range(3)) + m[a][3])
        out.append(q)
    return out

def diagnostics(points, triangles, local_indices):
    vertices = [Vector(p) for p in points]
    degenerate = [i for i, (a, b, c) in enumerate(triangles)
                  if (vertices[b]-vertices[a]).cross(vertices[c]-vertices[a]).length * .5 <= 1e-12]
    local_tri = [triangles[i] for i in local_indices]
    tree = BVHTree.FromPolygons(vertices, local_tri, all_triangles=True, epsilon=0.)
    crossings = set(); candidates = set()
    eps = 1e-7
    # Proper edge/face crossings only. Coplanar overlap and tangency are unverified.
    for i, j in tree.overlap(tree):
        if i >= j or set(local_tri[i]) & set(local_tri[j]):
            continue
        candidates.add((i, j))
        for edge_tri, face_tri in ((local_tri[i], local_tri[j]), (local_tri[j], local_tri[i])):
            a, b, c = [vertices[v] for v in face_tri]
            normal = (b-a).cross(c-a)
            if normal.length <= 2e-12:
                continue
            normal.normalize()
            for k in range(3):
                p = vertices[edge_tri[k]]; q = vertices[edge_tri[(k+1)%3]]
                d0, d1 = (p-a).dot(normal), (q-a).dot(normal)
                if not ((d0 > eps and d1 < -eps) or (d0 < -eps and d1 > eps)):
                    continue
                hit = intersect_ray_tri(a, b, c, q-p, p, True)
                if hit is not None and eps < (hit-p).length < (q-p).length-eps:
                    crossings.add((local_indices[i], local_indices[j])); break
    return {'finite': all(math.isfinite(x) for p in points for x in p),
            'degenerate_triangle_count': len(degenerate),
            'degenerate_triangle_ids_first20': degenerate[:20],
            'local_proper_crossing_pair_count': len(crossings),
            'local_proper_crossing_pairs_first20': sorted(crossings)[:20],
            'bvh_candidate_pair_count': len(candidates),
            'intersection_scope': REGION,
            'intersection_tolerance_m': eps,
            'intersection_limit': 'nonadjacent local triangles; proper noncoplanar crossings only; tangency/coplanar/contact/outside-region unverified',
            'degenerate_area_threshold_m2': 1e-12}

def render_region(path, view, r):
    target = Vector((0, -.015, .89 + (r['landmarks']['hip.L'][2]-.94)))
    dirs = {'side': (1, 0, 0), 'rear': (0, 1, 0), 'threequarter': (1, 1, 0)}
    data = bpy.data.cameras.new('RegionCamera'); camera = bpy.data.objects.new('RegionCamera', data)
    bpy.context.collection.objects.link(camera)
    camera.location = target + Vector(dirs[view]).normalized()*4.5
    camera.rotation_euler = (target-camera.location).to_track_quat('-Z', 'Y').to_euler()
    data.type = 'ORTHO'; data.ortho_scale = .85
    scene = bpy.context.scene; scene.camera = camera
    scene.render.resolution_x = 480; scene.render.resolution_y = 480
    scene.render.filepath = str(path); bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(camera, do_unlink=True); bpy.data.cameras.remove(data)

def causal_probes(r, rest, model):
    """Sampled construction counterfactuals, not admitted morphology or pose."""
    reports = []
    reference = model.make_candidate_tissues(r, recipe.make_core_tissues(r)+limbs.make_tissues(r))
    reference_fans = {t['name']: t for t in reference if t['kind'] == 'indexed_mesh'}
    for name in ('left_pelvic_rim_posterior_20mm', 'fullness_1.15'):
        changed = copy.deepcopy(r)
        if name.startswith('left'):
            point = list(changed['landmarks']['pelvic_rim.L']); point[1] += .02
            changed['landmarks']['pelvic_rim.L'] = point
        else:
            changed['controls']['fullness'] = 1.15
        baseline = recipe.make_core_tissues(changed)+limbs.make_tissues(changed)
        ts = model.make_candidate_tissues(changed, baseline)
        ob, cleanup = old.make_skin(ts, .008)
        points = [list(v.co) for v in ob.data.vertices]
        def nearest_summary(a, b):
            # No correspondence is assumed across independent rest remeshes.
            tree = KDTree(len(b))
            for i, p in enumerate(b): tree.insert(Vector(p), i)
            tree.balance()
            sample = [p for p in a if .66 <= p[2] <= 1.12 and abs(p[0]) <= .24][::4]
            distances = [tree.find(Vector(p))[2] for p in sample]
            return {'sample_count': len(sample), 'mean_m': sum(distances)/len(distances),
                    'max_m': max(distances), 'count_above_0.1mm': sum(d > .0001 for d in distances)}
        reports.append({'probe': name, 'construction_only': True,
                        'controls_held': name.startswith('left'),
                        'bones_held': changed['bones'] == r['bones'],
                        'landmarks_held': changed['landmarks'] == r['landmarks'],
                        'final_skin_rest_to_probe': nearest_summary(rest, points),
                        'final_skin_probe_to_rest': nearest_summary(points, rest),
                        'fan_source_response': [{'name': t['name'],
                            'vertices_changed': t['vertices'] != reference_fans[t['name']]['vertices'],
                            'before_attachment_model': reference_fans[t['name']]['attachment_model'],
                            'after_attachment_model': t['attachment_model']}
                            for t in ts if t['kind'] == 'indexed_mesh'],
                        'interpretation': 'sampled nearest-vertex geometric response; not directional anatomical accuracy or all-body causal proof'})
        mesh = ob.data; bpy.data.objects.remove(ob, do_unlink=True); bpy.data.meshes.remove(mesh)
    return reports

def main():
    p = argparse.ArgumentParser(); p.add_argument('--output', required=True)
    p.add_argument('--case', choices=CASES, required=True); p.add_argument('--method', choices=['old', 'new'], required=True)
    p.add_argument('--no-render', action='store_true'); p.add_argument('--skip-intersections', action='store_true')
    p.add_argument('--causal-probes', action='store_true')
    args = p.parse_args(sys.argv[sys.argv.index('--')+1:]); out = Path(args.output); out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic(); bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    context, width, length, fullness = CASES[args.case]
    r = recipe.make_recipe(context, width, length, fullness)
    baseline = recipe.make_core_tissues(r)+limbs.make_tissues(r)
    model = None
    if args.method == 'new':
        import attachment_model as model
        tissues = model.make_candidate_tissues(r, baseline)
    else:
        tissues = baseline
    skin, cleanup = old.make_skin(tissues, .008)
    rig, weights, regions = old.bind(skin, r)
    rest_report = old.geometry_report(skin)
    rest = [list(v.co) for v in skin.data.vertices]
    skin.data.calc_loop_triangles(); triangles = [list(t.vertices) for t in skin.data.loop_triangles]
    local_indices = [i for i, tri in enumerate(triangles)
                     if any(.66 <= rest[v][2] <= 1.12 and abs(rest[v][0]) <= .24 for v in tri)]
    prepared = model.prepare_correction(r, rest) if model else None
    probe_results = causal_probes(r, rest, model) if args.causal_probes and model and args.case == 'human-baseline' else []
    # Evaluate numerically outside the armature modifier, keeping this exact rest topology.
    for mod in list(skin.modifiers):
        skin.modifiers.remove(mod)
    render_scene.configure_scene()
    names = [b['name'] for b in r['bones']]; states = {}; replay = {}
    for angle in (0., 17.5, 35., 52.5, 70.):
        matrices = pose(rig, angle); base_points = lbs(rest, weights, names, matrices)
        corrected = model.apply_correction(r, rest, base_points, matrices, prepared) if model else base_points
        if len(corrected) != len(rest):
            raise ValueError('Correction changed vertex correspondence')
        state_name = 'rest' if angle == 0 else 'hip'+str(angle).replace('.0', '')
        for operation, points in [('lbs', base_points)] + ([('corrected', corrected)] if model else []):
            key = state_name+'-'+operation
            if args.skip_intersections:
                states[key] = {'finite': all(math.isfinite(x) for q in points for x in q), 'intersection_status': 'deferred', 'degenerate_status': 'deferred'}
            else:
                states[key] = diagnostics(points, triangles, local_indices)
            delta = max((Vector(q)-Vector(b)).length for q, b in zip(points, base_points))
            states[key]['max_correction_m'] = delta
            if angle in (0., 35., 70.):
                replay[key] = {'matrices': matrices, 'expected_vertices': points}
            # Main rest/corrected comparison plus one LBS-only high-angle regional view.
            primary = operation == ('corrected' if model else 'lbs')
            if not args.no_render and (primary and angle in (0., 35., 70.) or model and operation == 'lbs' and angle == 70.):
                for v, q in zip(skin.data.vertices, points): v.co = q
                skin.data.update()
                for view in (('side', 'rear', 'threequarter') if primary and angle in (0., 70.) else ('side',)):
                    render_region(out/(key+'-region-'+view+'.png'), view, r)
                if primary and angle in (0., 70.):
                    render_scene.render_view(str(out/(key+'-whole-side.png')), 'side', width=540, height=720)
    for v, q in zip(skin.data.vertices, rest): v.co = q
    pose(rig, 0); bpy.ops.wm.save_as_mainfile(filepath=str(out/'body.blend'))
    report = {'case': args.case, 'method': args.method, 'voxel_m': .008, 'smooth_iterations': 4,
              'rest': rest_report, 'cleanup': cleanup, 'states': states,
              'sampled_hip_angles_deg': [0, 17.5, 35, 52.5, 70], 'knee_angle_factor': .7,
              'pose_scope': 'left thigh local X negative; left shin local X positive; all other local transforms identity',
              'elapsed_seconds': time.monotonic()-started, 'blender_version': bpy.app.version_string,
              'volume_status': 'not measured: open regional skin patch has no defined volume',
              'final_skin_causal_counterfactual_status': 'sampled human-baseline construction only' if probe_results else 'deferred',
              'final_skin_causal_counterfactuals': probe_results, 'runtime_portability_status': 'unverified'}
    for name, data in [('metrics.json', report), ('recipe.json', r), ('tissues.json', tissues),
                       ('replay.json', {'rest_vertices': rest, 'triangles': triangles, 'bones': r['bones'],
                                        'weights': weights, 'prepared': prepared, 'states': replay})]:
        (out/name).write_text(json.dumps(data, separators=(',', ':')))
    print('QUALITY_TRIAL_REPORT '+json.dumps(report), flush=True)

if __name__ == '__main__': main()
