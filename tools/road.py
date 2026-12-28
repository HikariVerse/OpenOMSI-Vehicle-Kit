"""Extract aligned numeric probes from one lab.py session or summarize one ordered CSV.
cue_s is a scheduled wall-clock offset. It is NOT a simulation timestamp.
"""
import argparse
import csv
import json
import math
from pathlib import Path
import re


def number(x):
    x=float(x)
    if not math.isfinite(x):
        raise ValueError('not a finite number')
    return x


def data(f):
    with f.open(encoding='utf-8-sig',newline='') as h:
        r=csv.DictReader(h)
        if not r.fieldnames or len(set(r.fieldnames))!=len(r.fieldnames):
            raise ValueError('missing/duplicate header')
        rows=list(r)
    if any(None in row or None in row.values() for row in rows):
        raise ValueError('row length mismatch')
    return rows


def pivot(cues, readings, log):
    # Keep raw order. Never align a short sequence by shifting later values.
    groups={}
    pairs=re.findall(r'input script: bus at Some\(DVec3\(([^)]+)\)\) \(ground (None|Some\([^)]+\))\)',log)
    j=k=0
    for sec,cmd in cues:
        if not cmd.startswith('log ') or cmd in ('log clock','log mouse'):
            continue
        sec=number(sec)
        if sec<0 or (groups and sec<next(reversed(groups))):
            raise ValueError('negative or unordered cue')
        row=groups.setdefault(sec,{'cue_s':sec})
        name=cmd[4:]
        if name=='pose':
            if k>=len(pairs) or 'x_m' in row:
                raise ValueError('missing/duplicated pose')
            pos,ground=pairs[k]
            if ground=='None':
                raise ValueError('lost valid ground at '+str(sec))
            x,y,z=map(number,pos.split(','))
            row.update(x_m=x,y_m=y,z_m=z,ground_m=number(ground[5:-1]))
            k+=1
            continue
        if name in ('x_m','y_m','z_m','ground_m') or name in row or j>=len(readings):
            raise ValueError('repeat/reserved name or missing reading '+name)
        a=readings[j]
        if int(a['order'])!=j+1 or a['name']!=name or a['value']=='':
            raise ValueError('readings must match cues in exact order and be numeric at '+str(j+1))
        row[name]=number(a['value'])
        j+=1
    rows=list(groups.values())
    if j!=len(readings) or k!=len(pairs) or len(rows)<2 or any(set(x)!=set(rows[0]) for x in rows):
        raise ValueError('need >=2 identical sets of numeric probes, no extras or gaps')
    return rows


def metrics(rows,time_key='cue_s',ground='Velocity_Ground',wheel='Velocity',start=None,end=None):
    """Inclusive endpoints. Deliberately omit interpolated time-to-stop and jerk."""
    if start is not None:
        number(start)
    if end is not None:
        number(end)
    times=[number(r[time_key]) for r in rows]
    if any(t2<=t1 for t1,t2 in zip(times,times[1:])):
        raise ValueError('non-increasing time, split runs first')
    part=[(t,r) for t,r in zip(times,rows)
          if (start is None or t>=start) and (end is None or t<=end)]
    if len(part)<2:
        raise ValueError('need >=2 points in this window')
    if not ground and not wheel:
        raise ValueError('identify the speed channel')
    t0,a=part[0]
    t1,b=part[-1]
    dt=[v[0]-u[0] for u,v in zip(part,part[1:])]
    facts=dict(count=len(part),time_field=time_key,first_s=t0,last_s=t1,
               largest_gap_s=max(dt),ranges={},notes=[])
    if time_key=='cue_s':
        facts['notes'].append('Scheduled wall offsets only. No simulation-time rate or braking distance inferred.')
    used=[z for z in [ground,wheel] if z]
    if len(used)!=len(set(used)):
        raise ValueError('wheel and ground are different channels')
    if not ground:
        facts['notes'].append('No ground channel. A wheel reading alone is not body motion.')
    keys=used+[k for k in ('Throttle','Brake','M_Wheel','Axle_Steering_0_L','k9_net_kw') if k in a and k not in used]
    for name in keys:
        values=[number(row[name]) for _,row in part]
        facts['ranges'][name]=[min(values),max(values)]
    if wheel and ground:
        gap,t=max((abs(number(r[wheel])-number(r[ground])),t) for t,r in part)
        facts.update(max_wheel_ground_gap_kmh=gap,gap_at_s=t)
    if 'x_m' in a and 'y_m' in a:
        xy=[(number(r['x_m']),number(r['y_m'])) for _,r in part]
        facts['net_xy_displacement_m']=math.dist(xy[0],xy[-1])
        facts['sampled_xy_path_m']=sum(math.dist(u,v) for u,v in zip(xy,xy[1:]))
    return facts


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='action',required=True)
    a=sub.add_parser('extract')
    a.add_argument('run',type=Path,help='lab.py run root, one level above session')
    a.add_argument('out',type=Path)
    a=sub.add_parser('report')
    a.add_argument('csv',type=Path)
    a.add_argument('--time',default='cue_s')
    a.add_argument('--ground',default='Velocity_Ground',help='in km/h. Use - if unavailable')
    a.add_argument('--wheel',default='Velocity',help='in km/h. Use - if unavailable')
    a.add_argument('--start',type=float)
    a.add_argument('--end',type=float)
    a=p.parse_args()
    if a.action=='extract':
        s=a.run/'session'
        summary=json.loads((s/'result.json').read_text(encoding='utf8'))
        if summary['exit']!=0 or summary.get('input_faults') or summary['missing']:
            raise ValueError('invalid session, inspect result.json')
        text='\n'.join((s/f).read_text(encoding='utf-8-sig',errors='replace') for f in ['engine.log','stderr.log'])
        rows=pivot(json.loads((a.run/'cues.json').read_text(encoding='utf8')),data(s/'variables.csv'),text)
        with a.out.open('x',encoding='utf-8-sig',newline='') as h:
            w=csv.DictWriter(h,fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print(len(rows),'samples',a.out)
    else:
        info=metrics(data(a.csv),a.time,None if a.ground=='-' else a.ground,
                     None if a.wheel=='-' else a.wheel,a.start,a.end)
        print(json.dumps(info,indent=2,ensure_ascii=False))


if __name__=='__main__':
    main()
