"""Serial execution only through the original two-thread headless launcher."""
import argparse
import json
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]

def main():
    p = argparse.ArgumentParser(); p.add_argument('--output', required=True)
    p.add_argument('--case', choices=['human-baseline', 'anthro-baseline', 'human-combined', 'anthro-combined'])
    p.add_argument('--method', choices=['old', 'new']); p.add_argument('--no-render', action='store_true')
    p.add_argument('--skip-intersections', action='store_true')
    p.add_argument('--causal-probes', action='store_true')
    args = p.parse_args(); out = Path(args.output); out.mkdir(parents=True, exist_ok=False)
    cases = [args.case] if args.case else ['human-baseline', 'anthro-baseline', 'human-combined', 'anthro-combined']
    methods = [args.method] if args.method else ['old', 'new']; jobs = []
    for case in cases:
        for method in methods:
            cmd = ['bash', str(ROOT/'experiments/blender-construction-trial/scripts/run_blender.sh'),
                   str(HERE/'build_trial.py'), '--output', str(out/(case+'-'+method)), '--case', case, '--method', method]
            if args.no_render: cmd.append('--no-render')
            if args.skip_intersections: cmd.append('--skip-intersections')
            if args.causal_probes and case == 'human-baseline' and method == 'new': cmd.append('--causal-probes')
            started = time.monotonic()
            with (out/(case+'-'+method+'.log')).open('w') as log:
                result = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT)
            jobs.append({'case': case, 'method': method, 'exit_code': result.returncode, 'elapsed_seconds': time.monotonic()-started, 'command': cmd})
            (out/'run-receipt.json').write_text(json.dumps(jobs, indent=2))
            print(json.dumps(jobs[-1]), flush=True)
            if result.returncode: return result.returncode
    return 0

if __name__ == '__main__': raise SystemExit(main())
