"""Project offline openOMSI audio trace v1 events onto its 48 kHz capture clock.
No audio decode or dependency. Wall-clock game sessions are intentionally rejected.
"""
import argparse
import csv
from pathlib import Path
import re

FIELDS=['id','file','request_s','stop_s','release_s','pitch','gain','loop','start_sample','updates']


def voices(path):
    with path.open(encoding='utf-8-sig') as h:
        if h.readline().strip()!='# openomsi audio trace 1':
            raise ValueError('expected openomsi audio trace 1')
        result=[]
        active={}
        frames=0
        engines=[]
        for n,line in enumerate(h,2):
            op,_,arg=line.rstrip().partition(' ')
            if op=='E':
                engines.append(arg)
            elif op=='M':
                size=int(arg)
                if size<=0:
                    raise ValueError(f'{n}: nonpositive block')
                frames+=size
            elif op in ('+','~','-','x'):
                ident,_,rest=arg.partition(' ')
                t=round(frames/48000,6)
                if op=='+':
                    parsed=re.fullmatch(r'(.+) g=(\S+) p=(\S+) loop=([01]) .+ from=(\S+)',rest)
                    if not parsed or ident in active:
                        raise ValueError(f'{n}: unsupported/overlapping voice')
                    name,gain,pitch,loop,start=parsed.groups()
                    row=dict(id=ident,file=name.replace('\\','/').split('/')[-1],request_s=t,
                             stop_s='',release_s='',pitch=float(pitch),gain=float(gain),
                             loop=int(loop),start_sample=int(start),updates=0)
                    active[ident]=row
                    result.append(row)
                elif ident not in active:
                    raise ValueError(f'{n}: unknown voice id {ident}')
                elif op=='~':
                    active[ident]['updates']+=1
                elif op=='-':
                    active[ident]['stop_s']=t
                else:
                    active.pop(ident)['release_s']=t
    if engines!=['capture'] or not frames:
        raise ValueError('need exactly one E capture engine and M blocks')
    return frames,result


def export(source,out):
    frames,rows=voices(source)
    with out.open('x',encoding='utf-8-sig',newline='') as h:
        w=csv.DictWriter(h,fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    return dict(frames=frames,starts=len(rows),seconds=frames/48000,
                open_ended=sum(r['release_s']=='' for r in rows))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('input',type=Path)
    ap.add_argument('output',type=Path)
    a=ap.parse_args()
    print(export(a.input,a.output))
