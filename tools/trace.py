"""Frame trace statistics. Window uses [start,end); no interpolation over missing samples."""
import argparse
import csv
import json
import math
from pathlib import Path
import statistics


def quantile(ordered,q):
    k=q*(len(ordered)-1)
    left=math.floor(k)
    return ordered[left]+(ordered[math.ceil(k)]-ordered[left])*(k-left)


def measure(path,start,end,profile=None):
    if not (0<=start<end and math.isfinite(end)):
        raise ValueError('bad window')
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        frame=[(float(r['t']),r) for r in csv.DictReader(f) if r['what']=='frame']
    if any(not math.isfinite(t) for t,r in frame):
        raise ValueError('non-finite timestamp')
    if any(x[0]>=y[0] for x,y in zip(frame,frame[1:])):
        raise ValueError('duplicate or decreasing timestamp; inspect the run before combining')
    frame=[(t,r) for t,r in frame if start<=t<end]
    if len(frame)<3:
        raise ValueError('no useful frame sequence')
    times=[t for t,r in frame]
    secs=times[-1]-times[0]
    deltas=sorted(1000*(b-a) for a,b in zip(times,times[1:]))
    n=len(deltas)
    review=[]
    if secs<.98*(end-start):
        review.append('window coverage below 98%')
    if n<500:
        review.append('short trace; tail metrics omitted')
    if deltas[-1]>250:
        review.append('at least one frame gap > 250 ms; no outlier removed')
    for col in ['cam_yaw','cam_pitch']:
        pos={r.get(col,'') for _,r in frame}
        if len(pos)>1:
            review.append(col+' changes in the selected window')
    row=dict(start=start,end_exclusive=end,observed_s=secs,intervals=n,fps=n/secs,
             mean_ms=statistics.fmean(deltas),sd_ms=statistics.pstdev(deltas),
             median_ms=quantile(deltas,.5),p95_ms=quantile(deltas,.95),
             p99_ms=quantile(deltas,.99) if n>=500 else None,
             low1_fps=1000/statistics.fmean(deltas[-math.ceil(n/100):]) if n>=500 else None,
             worst_ms=deltas[-1],over_16_667_ms=sum(t>16.667 for t in deltas),
             yaw=frame[-1][1].get('cam_yaw'),pitch=frame[-1][1].get('cam_pitch'),review=review)
    if profile:
        p=json.loads(Path(profile).read_text(encoding='utf-8-sig'))
        x=p.get('summary') or {}
        row['engine_separate_window']=dict(build=p.get('build'),device=p.get('adapter'),
            measured_s=x.get('measured_seconds'),frames=x.get('frames'),fps=x.get('average_fps'),
            cpu_ms=x.get('cpu_ms_per_frame'),gpu_ms=(x.get('gpu_pass_ms') or {}).get('(all passes)'))
        if not x:
            review.append('engine summary missing')
    return row


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('frames',type=Path)
    p.add_argument('start',type=float)
    p.add_argument('end',type=float)
    p.add_argument('--profile',type=Path)
    a=p.parse_args()
    print(json.dumps(measure(a.frames,a.start,a.end,a.profile),ensure_ascii=False,indent=2))
