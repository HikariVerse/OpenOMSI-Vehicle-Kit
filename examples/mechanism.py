"""Fictional dimensions in a local door plane. No vehicle-specific layout."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from production.motion import Linkage
from production.doors import calibration,script
from production.interior import bindings
import json,csv

def make():
    rig=Linkage(shaft=(.0,.54),pin=(.045,.27),guide=(.01,.06),degrees_open=84,
                lower_shaft=(.0,.55),roller=.05,lever=.20,plug=.11,travel=.45,
                stroke=[(0,0),(.06,.46),(.13,1),(1,1)])
    front=([(0,0),(.32,.12),(.94,.74),(1.5,1)],[(0,1),(.49,.72),(.95,.21),(1.39,0)])
    rear=([(0,0),(.4,.13),(1.52,.67),(2.7,1)],[(0,1),(1.6,.13),(2,0)])
    return rig,script(rig),calibration(rig,front,rear)

def main(dest):
    rig,osc,curves=make()
    dest.mkdir(parents=True,exist_ok=False)
    (dest/'step.osc').write_text(osc,encoding='utf8')
    (dest/'constants.txt').write_text(curves,encoding='utf8')
    (dest/'bindings.json').write_text(json.dumps(bindings(osc),indent=2),encoding='utf8')
    with (dest/'witness.csv').open('x',newline='') as f:
        out=csv.writer(f)
        out.writerow(['travel',*rig.residual(0,0)])
        for i in range(513):
            q=i/512
            out.writerow([q,*rig.residual(q,q).values()])

if __name__=='__main__':main(Path(sys.argv[1]))
