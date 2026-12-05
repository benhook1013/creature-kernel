"""Read receipts and replay the same correction function outside Blender."""
import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT/'experiments/blender-construction-trial/scripts'))
sys.path.insert(0, str(HERE))

def replay_lbs(rest, weights, bones, matrices):
    names = [b['name'] for b in bones]
    out = []
    for p, row in zip(rest, weights):
        q = [0., 0., 0.]
        for bi, w in row:
            m = matrices[names[bi]]
            for a in range(3):
                q[a] += w*(sum(m[a][j]*p[j] for j in range(3))+m[a][3])
        out.append(q)
    return out

def inspect(directory):
    metrics = json.loads((directory/'metrics.json').read_text())
    bundle = json.loads((directory/'replay.json').read_text())
    r = json.loads((directory/'recipe.json').read_text())
    checks = {'rest_finite': metrics['rest']['finite'],
              'rest_single_component': len(metrics['rest']['components']) == 1,
              'rest_closed_edge_incidence': metrics['rest']['nonmanifold_edges'] == 0,
              'matched_voxel': metrics['voxel_m'] == .008,
              'matched_smoothing': metrics['smooth_iterations'] == 4,
              'pose_points_finite': all(s['finite'] for s in metrics['states'].values())}
    posed = {}
    for key, value in metrics['states'].items():
        posed[key] = {'degenerate_triangles': value.get('degenerate_triangle_count', 'deferred'),
                      'local_proper_crossing_pairs': value.get('local_proper_crossing_pair_count', 'deferred'),
                      'intersection_limit': value.get('intersection_limit', 'deferred')}
    maximum_error = 0.; errors = {}
    for key, state in bundle['states'].items():
        points = replay_lbs(bundle['rest_vertices'], bundle['weights'], bundle['bones'], state['matrices'])
        if key.endswith('-corrected'):
            import attachment_model
            points = attachment_model.apply_correction(r, bundle['rest_vertices'], points, state['matrices'], bundle['prepared'])
        if len(points) != len(state['expected_vertices']) or len(points) != len(bundle['rest_vertices']):
            raise ValueError('Replay changed or lost vertex correspondence')
        error = max(math.dist(p, q) for p, q in zip(points, state['expected_vertices']))
        errors[key] = error; maximum_error = max(maximum_error, error)
    checks['replay_within_2um'] = maximum_error <= 2e-6
    if metrics['method'] == 'new':
        checks['identity_correction_below_1um'] = metrics['states']['rest-corrected']['max_correction_m'] <= 1e-6
    for probe in metrics.get('final_skin_causal_counterfactuals', []):
        checks[probe['probe']+'_bones_held'] = probe['bones_held']
        checks[probe['probe']+'_fan_changed'] = any(t['vertices_changed'] for t in probe['fan_source_response'])
        checks[probe['probe']+'_skin_changed'] = any(probe[k]['count_above_0.1mm'] > 0 for k in ('final_skin_rest_to_probe', 'final_skin_probe_to_rest'))
        if probe['probe'].startswith('fullness'):
            checks['fullness_landmarks_held'] = probe['landmarks_held']
    return {'case': metrics['case'], 'method': metrics['method'],
            'integrity_and_replay_status': 'passed' if all(checks.values()) else 'failed',
            'checks': checks, 'pose_diagnostics': posed, 'replay_errors_m': errors,
            'replay_scope': 'Blender-independent execution of the SAME correction function using serialized topology, weights and per-vertex coordinates; not algorithm-independent verification',
            'runtime_portability_claim': False,
            'visual_quality_status': 'requires direct appraisal',
            'volume_status': metrics['volume_status'],
            'final_skin_causal_counterfactual_status': metrics['final_skin_causal_counterfactual_status']}

def main():
    p = argparse.ArgumentParser(); p.add_argument('--root', required=True); p.add_argument('--partial', action='store_true'); args = p.parse_args()
    root = Path(args.root); results = []
    for metrics in sorted(root.glob('*/metrics.json')):
        results.append(inspect(metrics.parent))
    expected = {case+'-'+method for case in ('human-baseline', 'anthro-baseline', 'human-combined', 'anthro-combined') for method in ('old', 'new')}
    found = {r['case']+'-'+r['method'] for r in results}
    missing, unexpected = sorted(expected-found), sorted(found-expected)
    complete = not missing and not unexpected and len(results) == 8
    integrity = bool(results) and all(r['integrity_and_replay_status'] == 'passed' for r in results)
    report = {'jobs_found': len(results), 'results': results, 'missing_jobs': missing, 'unexpected_jobs': unexpected,
              'evidence_completeness': 'complete' if complete else 'incomplete',
              'integrity_and_replay_status': 'passed' if complete and integrity else 'incomplete' if not complete else 'failed',
              'scope': 'integrity/replay separated from pose diagnostics and subjective quality; no automatic technology outcome'}
    (root/'check-trial.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    return 0 if integrity and (complete or args.partial) else 1

if __name__ == '__main__': raise SystemExit(main())
