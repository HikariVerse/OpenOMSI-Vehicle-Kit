"""R05-A matched bracketing controls for repeated launches. Times in seconds, costs in ms."""
import math,statistics
from collections import defaultdict
from statistics import median
from datetime import datetime as dt
COLS='ms gpu_ms cpu_core_ms fps p99_ms'.split()
CRIT=[None,12.706,4.303,3.182,2.776,2.571,2.447,2.365,2.306,2.262,2.228,2.201,2.179,2.160,2.145,2.131,2.120,2.110,2.101,2.093,2.086]
def groups(rows,keys):
    gr=defaultdict(list)
    for r in rows:gr[tuple(r[k]for k in keys)].append(r)
    for vals,sub in gr.items():yield dict(zip(keys,vals)),sub

def avg(xs):
    xs=[z for z in xs if z is not None]
    return statistics.fmean(xs) if xs else None

def sd(values):return statistics.stdev(values) if len(values)>1 else None
def average_ranks(xs):
    return [1+sum(y<x for y in xs)+.5*(sum(y==x for y in xs)-1)for x in xs]

def correlation(x,y):
    if len(x)<4 or len(set(x))<2 or len(set(y))<2:return None
    return statistics.correlation(average_ranks(x),average_ranks(y))
def midpoint(r):return dt.fromisoformat(r['start']).timestamp()+r['duration']-r['seconds']/2

def delta(a,b,fields):
    z={}
    for k in fields:
        if a.get(k) is None or b.get(k)is None:continue
        z['base_'+k]=a[k];z['test_'+k]=b[k]
        z['d_'+k]=b[k]-a[k]
    z.update(saved_ms=a['ms']-b['ms'],saved_pct=100*(1-b['ms']/a['ms']),gain_pct=100*(b['fps']/a['fps']-1))
    if 'd_gpu_ms'in z:z['saved_gpu_ms']=-z['d_gpu_ms']
    if 'd_cpu_core_ms'in z:z['saved_cpu_core_ms']=-z['d_cpu_core_ms']
    return z

def uncertainty(a,name):
    n=len(a)
    half=(CRIT[min(n-1,20)]*sd(a)/math.sqrt(n))if n>=2 else None
    return {name+'_'+k:v for k,v in dict(lo95=avg(a)-half if half!=None else None,hi95=avg(a)+half if half!=None else None,sd=sd(a),min=min(a),max=max(a),median=median(a),positive=sum(x>0 for x in a)).items()}
def brackets(rows,skip_unmatched=False):
    for by,sub in groups([r for r in rows if r['group']in ('experiment','repeat')],['vehicle','view','group','block']):
        sub.sort(key=midpoint)
        controls=[q for q in sub if q['variant']=='full']
        for r in sub:
            case=r['variant']
            wt=(midpoint(r)-midpoint(left))/(midpoint(right)-midpoint(left))
            base={k:left[k]*(1-wt)+right[k]*wt for k in COLS if left.get(k)!=None and right.get(k)!=None}
            # Interpolate in time per frame, then convert to the equivalent throughput.
            base['fps']=1000/base['ms']
            res=dict(**by,variant=case,test=r['name'],before=left['name'],after=right['name'],wt_after=wt,
                     span_seconds=midpoint(right)-midpoint(left),control_swing_ms=right['ms']-left['ms'],
                     **delta(base,r,COLS),flags='|'.join([x['flags']for x in [left,right,r]if x.get('flags')]))
            yield res

def paired(rows):
    rows=[dict(r,fps=1000/r['ms']) for r in rows]
    for r in rows:
        if r['ms']<=0 or r['seconds']<=0 or r['duration']<r['seconds']:raise ValueError(r['name'])
    for key,items in groups(list(brackets(rows)),['vehicle','view','group','variant']):
        if len({r['block'] for r in items})!=len(items):raise ValueError("repeated condition in block")
        v=[r['saved_ms'] for r in items]
        yield dict(**key,blocks=len(v),mean_saved=avg(v),**uncertainty(v,'saved'),records=items)
