"""Serial pinned fixture suite. Outputs never overwrite an earlier candidate."""
import argparse,json,subprocess,time
from pathlib import Path

HERE=Path(__file__).resolve().parent

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    jobs=[]
    for context in ['human','anthro']:
        jobs.append(('baseline-'+context,['--context',context,'--export','--layers']))
        jobs.append(('repeat-'+context,['--context',context,'--no-render']))
        for name,param,value in [('width','width','1.1'),('length','length','1.06'),('fullness','fullness','1.15')]:
            jobs.append((context+'-'+name,['--context',context,'--'+param,value,'--views','front','--render-poses','rest']))
        jobs.append((context+'-combined',['--context',context,'--width','.9','--length','1.06','--fullness','1.15']))
        for landmark in ['shoulder.L','pelvic_rim.L']:
            jobs.append((context+'-probe-'+landmark,['--context',context,'--no-render','--probe-landmark',landmark]))
    results=[]
    for name,extra in jobs:
        started=time.monotonic()
        with (args.output/(name+'.log')).open('w') as log:
            result=subprocess.run(['bash',str(HERE/'run_blender.sh'),str(HERE/'build.py'),'--output',str(args.output/name),*extra],stdout=log,stderr=subprocess.STDOUT,timeout=180)
        record=dict(job=name,exit_code=result.returncode,elapsed_seconds=time.monotonic()-started);results.append(record);print(json.dumps(record),flush=True)
        (args.output/'suite.json').write_text(json.dumps(results,indent=2))
        if result.returncode:raise SystemExit(result.returncode)

if __name__=='__main__':main()
