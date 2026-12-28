"""Closed-course, script-to-rigid-body teaching example. Never a road qualification.
Compare two isolated lab.py *session* outputs directly. Read only.
"""
from pathlib import Path
import argparse
import json
import sys
import math
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
import road

def must(x,reason):
    if not x:
        raise ValueError(reason)

def read(root):
    load=lambda f:json.loads((root/f).read_text(encoding='utf-8-sig'))
    source=load('inputs.json')
    cues=load('cues.json')
    result=load('session/result.json')
    must(result['exit']==0 and result['variables_observed']==result['variables_expected']==350 and
         not result['input_faults'] and not result['missing'],'incomplete recording')
    sub=root/'session'
    log='\n'.join((sub/f).read_text(encoding='utf-8-sig',errors='replace') for f in ('engine.log','stderr.log'))
    rows=road.pivot(cues,road.data(sub/'variables.csv'),log)
    must(len(rows)==25 and all(abs(row['cue_s']-(.65+i*.5))<1e-6 for i,row in enumerate(rows)),'unexpected sampling')
    must(all(math.isfinite(z) for row in rows for z in row.values()),'non-finite values')
    return source,cues,rows

def compare(on,off,speed=None):
    a,ca,ra=read(on)
    b,cb,rb=read(off)
    must(ca==cb and a['exe_sha256']==b['exe_sha256'] and a['bus']==b['bus'],'different inputs or program')
    must(a['files'].keys()==b['files'].keys() and
         [k for k,v in a['files'].items() if b['files'][k]!=v]==['Vehicles/Bench/Script/panel.osc'],'expected a single script difference')
    pair={}
    for mode,rows in [('connected',ra),('cut',rb)]:
        def some(t0,t1,test):
            return any(test(r) for r in rows if t0<=r['cue_s']<=t1)
        must(rows[0]['bench_ready']==0 and rows[0]['bench_rejects']==1,'power guard')
        must(some(2.4,3.3,lambda r:r['Throttle']>.5 and r['bench_pos']>.99 and r['bench_permit']==0
                  and r['bench_want']==0 and r['M_Wheel']==0 and abs(r['Velocity_Ground'])<.15
                  and r['Axle_Brakeforce_0_L']>4000),'hatch interlock')
        must(some(5.6,7.9,lambda r:r['Throttle']>.7 and r['bench_permit']==1
                  and r['bench_want']>4800 and abs(r['bench_want']-r['Throttle']*7200)<2),'missing demand')
        must(some(7.0,7.9,lambda r:r['bench_rejects']==2 and r['bench_target']==0),'request while accelerator down')
        must(some(9.4,11.4,lambda r:r['Brake']>.5 and r['Axle_Brakeforce_1_R']>6000 and r['M_Wheel']==0),'brake force')
        must(all(r['bench_power']==0 and r['bench_permit']==0 and abs(r['Velocity_Ground'])<.15 for r in rows[-2:]),'stationary reset')
        vmax=max(abs(r['Velocity_Ground']) for r in rows)
        torque=max(abs(r['M_Wheel']) for r in rows)
        delta=rows[-1]['y_m']-rows[0]['y_m']
        if mode=='connected':
            must(vmax>5 and torque>4800 and delta>3 and all(abs(r['bench_want']-r['M_Wheel'])<.1 for r in rows),'drive missing')
        else:
            must(torque<.1 and vmax<.15 and abs(delta)<.1,'disconnected negative control moved')
        pair[mode]=dict(dy_m=round(delta,5),sample_peak_ground_kmh=vmax,
                        max_demand_Nm=max(r['bench_want'] for r in rows),max_delivered_Nm=torque)
    if speed:
        s,events,values=read(speed)
        extra=[[10.05,'trigger bench_request'],[11.35,'trigger bench_request']]
        must(s['files']==a['files'] and s['exe_sha256']==a['exe_sha256'] and
             events==sorted(ca+extra,key=lambda e:e[0]),'unexpected guard inputs')
        before,moving,idle,stopped=(values[q] for q in (18,19,21,22))
        must(before['bench_rejects']==2 and all(v['bench_ready']==1 and v['Throttle']==0 and
             v['Brake']>=.95 and v['bench_rejects']==3 for v in (moving,idle,stopped)),'check pedal and timing')
        must(moving['Velocity_Ground']>.5 and moving['bench_target']==0 and moving['bench_pos']<.001
             and moving['bench_permit']==1,'guard did not block while moving, or sample too late')
        must(abs(idle['Velocity_Ground'])<.15 and idle['bench_target']==0 and
             abs(stopped['Velocity_Ground'])<.15 and stopped['bench_target']==1
             and stopped['bench_pos']>.02 and stopped['bench_permit']==0,'stationary command failed')
        pair['speed']=dict(moving_kmh=moving['Velocity_Ground'],stopped_pos=stopped['bench_pos'],
                           rejects=stopped['bench_rejects'])
    return pair

if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('connected',type=Path)
    arg.add_argument('cut',type=Path)
    arg.add_argument('--speed',type=Path,help='optional third session with two additional requests')
    args=arg.parse_args()
    print(json.dumps(compare(args.connected,args.cut,args.speed),indent=2))
