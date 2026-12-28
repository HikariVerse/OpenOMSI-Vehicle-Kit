"""Translate one right-handed authoring axis into explicit CFG origins and sample a witness.
No Blender, no engine, no collisions. Geometry and sign checks only. See manual/04-export.md.
"""
import argparse
import csv
import json
from pathlib import Path
import math
import re


def vec(seq):
    if not isinstance(seq,(list,tuple)) or len(seq)!=3 or not all(math.isfinite(x) for x in seq):
        raise ValueError("expected three finite values")
    return tuple(float(x) for x in seq)


def add(a,b,k=1):
    return tuple(x+k*y for x,y in zip(a,b))


def unit(v):
    n=math.hypot(*v)
    if n < 1e-10:
        raise ValueError("axis has zero length")
    return tuple(x/n for x in v)


def cross(a,b):
    x,y,z=a
    u,v,w=b
    return (y*w-z*v,z*u-x*w,x*v-y*u)


def coord(a):
    # local +X after Ry and Rz in the authoring frame
    x,y,z=unit(vec(a))
    xz=math.hypot(x,z)
    return (0.,math.degrees(math.atan2(-z,x)) if xz>1e-10 else 0.,
            math.degrees(math.atan2(y,xz)))


def rotate(point,origin,n,deg):
    d=add(point,origin,-1)
    k=math.radians(deg)
    projected=sum(x*y for x,y in zip(n,d))
    q=add(add(origin,d,math.cos(k)),cross(n,d),math.sin(k))
    return add(q,n,projected*(1-math.cos(k)))


def render(job):
    # A lever's pivot and point in the same vehicle space. Input gain uses SI / degrees
    # and a right-handed positive rotation. Only convert at this file boundary.
    mode=job['kind']
    if mode not in ('rot','trans') or not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',job['variable']):
        raise ValueError("use rot or trans and one plain variable identifier")
    p=vec(job['pivot_m'])
    n=unit(vec(job['axis']))
    pt=vec(job['point_m'])
    factor=float(job['gain'])
    if not math.isfinite(factor) or not factor:
        raise ValueError("expected nonzero finite gain")
    samples=job['samples']
    if not isinstance(samples,list) or not 1<=len(samples)<=50000 or not all(map(math.isfinite,samples)):
        raise ValueError('expected finite samples')
    rows=[]
    for v in samples:
        amount=factor*v
        moved=rotate(pt,p,n,amount) if mode=='rot' else add(pt,n,amount)
        rows.append([v,amount,*moved,math.dist(moved,p)])
    def fmt(z):
        return '0' if abs(z)<5e-11 else f'{z:.10f}'.rstrip('0').rstrip('.')
    block=['[newanim]','origin_trans',*map(fmt,p)]
    for suffix,angle in zip('xyz',coord(n)):
        block += ['origin_rot_'+suffix,fmt(-angle)]
    block += ['anim_'+mode,job['variable'],fmt(-factor if mode=='rot' else factor)]
    return '\n'.join(block)+'\n',rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    job=json.loads(args.job.read_text(encoding='utf-8-sig'))
    cfg,rows=render(job)
    args.out.mkdir(exist_ok=False,parents=True)
    (args.out/'motion.cfg').write_text(cfg,encoding='ascii')
    with (args.out/'witness.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['input','degrees' if job['kind']=='rot' else 'metres','x_m','y_m','z_m','distance_to_pivot_m'])
        w.writerows(rows)
    print(cfg)
    print(len(rows),'witness points, not a collision test')


if __name__=='__main__':
    main()
