"""Compare matching game recordings, or inspect one isolated pulse clip. No WAV writes.
Port of K9B R06 balance.py / audio_review.py and R05-B audio_build.py.
48 kHz only. This is relative energy, NOT gated LUFS, SPL or a compliance meter.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np
import scipy.signal as sg
import soundfile as sf

FS=48000
K=np.array([[1.53512485958697,-2.69169618940638,1.19839281085285,1,-1.69065929318241,.73248077421585],
            [1,-2,1,1,-1.99004745483398,.99007225036621]])


def read_wav(path):
    info=sf.info(path)
    if info.samplerate!=FS or info.channels not in (1,2) or info.frames<=0 or info.frames>120*FS:
        raise ValueError('provide a mono/stereo 48 kHz clip up to 120 seconds')
    x,_=sf.read(path,always_2d=True)
    if not np.isfinite(x).all():
        raise ValueError('NaN or infinity in input')
    return x


def db(x):
    return 20*math.log10(max(1e-10,x))


def rms(x):
    return db(math.sqrt(float(np.square(x).mean())))


def sample(t):
    return round(t*FS)


def compare(new,ref,plan):
    if new.shape!=ref.shape or new.ndim!=2:
        raise ValueError('align recordings to the same channel count and length first')
    if not plan.get('events'):
        raise ValueError('supply start and end for each named event')
    kn=sg.sosfilt(K,new,axis=0)
    kr=sg.sosfilt(K,ref,axis=0)
    result={}
    for label,(start,end) in plan['events'].items():
        i,j=sample(start),sample(end)
        if not 0<=i<j<=len(new):
            raise ValueError('invalid window '+label)
        rows=[rms(x[i:j]) for x in (new,ref,kn,kr)]
        y=kn[i:j]
        line=dict(new_dbfs=rows[0],ref_dbfs=rows[1],delta_db=rows[0]-rows[1],delta_K_db=rows[2]-rows[3],
                  new_K=rows[2])
        if len(y)>=sample(.4):
            line['new_K_peak400']=max(rms(y[k:k+sample(.4)]) for k in range(0,len(y)-sample(.4)+1,sample(.02)))
        if len(y)>=sample(1.12):
            line['new_K_first1120']=rms(y[:sample(1.12)])
        result[label]={k:round(v,5) for k,v in line.items()}
    pairs={}
    for label,(a,b) in plan.get('pairs',{}).items():
        da,dbb=[sample(plan['events'][k][1])-sample(plan['events'][k][0]) for k in [a,b]]
        if da!=dbb:
            raise ValueError('pair requires equal durations')
        pairs[label]={k:round(result[b][k]-result[a][k],5)
                      for k in result[a] if k.startswith('new_') and k in result[b]}
    return dict(events=result,pairs_b_minus_a=pairs)


def summary(path,x):
    with path.open('rb') as h:
        sha=hashlib.file_digest(h,'sha256').hexdigest()
    return dict(file=path.name,sha256=sha,channels=x.shape[1],seconds=len(x)/FS,
                rms_dbfs=rms(x),peak_dbfs=db(np.max(np.abs(x))),near_full_scale=int((np.abs(x)>.9999).sum()),
                peak4x_estimate_db=db(np.max(np.abs(sg.resample_poly(x,4,1,axis=0)))))


def pulses(x,height=.15,gap=.31):
    if not 0<height<=1 or not math.isfinite(gap) or gap<.01:
        raise ValueError('height is linear, gap in seconds >=.01')
    mono=np.abs(x).max(axis=1)
    env=np.pad(mono,(0,-len(mono)%480)).reshape(-1,480).max(axis=1)
    peaks=sg.find_peaks(env,distance=math.ceil(gap*100),height=height)[0]
    return [int(p)/100 for p in peaks]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('clip',type=Path)
    p.add_argument('--reference',type=Path)
    p.add_argument('--windows',type=Path)
    p.add_argument('--pulses',action='store_true',help='peak candidates, use on an isolated clip only')
    p.add_argument('--height',type=float,default=.15)
    p.add_argument('--gap',type=float,default=.31)
    a=p.parse_args()
    x=read_wav(a.clip)
    report={'clip':summary(a.clip,x)}
    if a.pulses:
        report['pulse_candidates_s']=pulses(x,a.height,a.gap)
    if a.windows and a.reference:
        r=read_wav(a.reference)
        plan=json.loads(a.windows.read_text(encoding='utf-8-sig'))
        report.update(reference=summary(a.reference,r),**compare(x,r,plan))
    elif a.reference or a.windows:
        p.error('pass --reference and --windows together')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
