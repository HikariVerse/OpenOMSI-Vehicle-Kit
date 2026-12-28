"""Assemble a classroom-only rolling rig in a NEW directory. No game install needed."""
import argparse
import json
from pathlib import Path
import shutil

HERE=Path(__file__).resolve().parent
EVENTS=[
    (.4,'trigger bench_arm'),(.8,'trigger bench_on'),(1.0,'trigger bench_arm'),
    (1.2,'trigger bench_request'),(2.2,'keydown Up'),(2.95,'keyup Up'),
    (3.9,'trigger bench_request'),(5.0,'keydown Up'),(6.8,'trigger bench_request'),
    (7.9,'keyup Up'),(8.95,'keydown Down'),(11.55,'keyup Down'),
    (11.9,'trigger bench_reset')]
LOGS='pose bench_power bench_ready bench_target bench_pos bench_permit bench_rejects Throttle Brake bench_want M_Wheel Axle_Brakeforce_0_L Axle_Brakeforce_1_R Velocity Velocity_Ground'.split()

def create(out,cut,isolate_speed=False):
    target=out.resolve()
    if target.is_relative_to(HERE.parents[1]):
        raise ValueError('choose a fresh directory outside the kit')
    a=(HERE/'power.osc').read_text(encoding='ascii')
    line='(L.L.bench_want) (S.L.M_Wheel)'
    if a.count(line)!=1:
        raise ValueError('output contract changed')
    if cut:
        a=a.replace(line,'0 (S.L.M_Wheel)')
    events=list(EVENTS)
    if isolate_speed:
        # Keep brake applied, throttle fully released. Compare moving vs stopped.
        events.extend([(10.05,'trigger bench_request'),(11.35,'trigger bench_request')])
    for i in range(25):
        events.extend((round(.65+.5*i,2),'log '+name) for name in LOGS)
    target.mkdir(parents=True,exist_ok=False)
    shutil.copytree(HERE.parent/'Lab',target/'lab')
    sc=target/'lab/Vehicles/Bench/Script'
    with (sc/'vars.txt').open('a',encoding='ascii',newline='\n') as h:
        h.write('\nbench_ready\nbench_permit\nbench_rejects\nbench_want\n')
    with (sc/'rates.txt').open('a',encoding='ascii',newline='\n') as h:
        h.write('\n[const]\nbench_torque\n7200\n\n[const]\nbench_corner_force\n12500\n')
    (sc/'panel.osc').write_text(a,encoding='ascii',newline='\n')
    events.sort(key=lambda v:v[0])
    (target/'sequence.json').write_text('[\n'+',\n'.join('  '+json.dumps(t) for t in events)+'\n]\n',encoding='ascii')
    print('Diagnostic rig only. Output disconnected:',cut,'queries',25*(len(LOGS)-1))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    variants=p.add_mutually_exclusive_group()
    variants.add_argument('--isolate-speed',action='store_true',help='repeat the request with no throttle while braking, moving then stopped')
    variants.add_argument('--cut-output',action='store_true',help='negative control: command torque but withhold delivery')
    a=p.parse_args()
    create(a.out,a.cut_output,a.isolate_speed)
