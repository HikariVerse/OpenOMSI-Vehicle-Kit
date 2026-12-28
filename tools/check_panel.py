"""Read the supplied single-sided seven-character display in 960x540 Bench shots.
Requires Pillow. Checks both expected strokes and holes. Not a general OCR tool.
"""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image
import observe
from signals import GLYPHS, HOME

PHASES = ('off','aux','ready','opening','closing','reopen','closed','reset')


def read_frame(path, text):
    if len(text) != 7:
        raise ValueError('expected seven glyphs')
    with Image.open(path) as img:
        if img.size != (960,540):
            raise ValueError('Bench camera and 960x540 are required')
        rgb=img.convert('RGB')
        def active(x,y):
            red,green,blue=rgb.getpixel((x,y))
            return green>=160 and blue>=145 and green-red>45
        observed=[]
        errors=[]
        for i,char in enumerate(text):
            rows=[]
            for y,reference in enumerate(GLYPHS[char]):
                bits=0
                for x in range(5):
                    # Camera projection for this lab only. Interior sample per cell.
                    cx=round(410.65 + i*24.27 + x*4.20)
                    cy=round(139.80 + y*4.32)
                    count=sum(active(cx+dx,cy+dy) for dx,dy in ((0,0),(1,0),(-1,0),(0,1),(0,-1)))
                    bits=2*bits+int(count>=3)
                if bits!=reference:
                    errors.append([i,y,reference,bits])
                rows.append(bits)
            observed.append(next((c for c,v in GLYPHS.items() if v==rows),'?'))
        r,g,b=rgb.getpixel((670,155))
        lamp='green' if g>r*2 else 'red' if r>g*2 else 'unknown'
        wanted='green' if text.startswith('RUN') else 'red'
        return dict(expected=text,read=''.join(observed),lamp=lamp,expected_lamp=wanted,
                    mismatch_rows=errors,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                    ok=not errors and lamp==wanted)


def examine(directory):
    d=directory/'session' if (directory/'session').is_dir() else directory
    dispatch=json.loads((d/'result.json').read_text(encoding='utf-8'))
    if dispatch['exit']!=0 or dispatch.get('missing') or dispatch.get('input_faults'):
        raise ValueError('session is incomplete')
    tests=observe.compare(observe.load(HOME/'examples/signals/rules.csv'),observe.load(d/'variables.csv'))
    expected={t['phase']:t['expected'] for t in tests if t['name']=='bench_status'}
    frames={phase:read_frame(d/('au_.png' if phase=='aux' else phase+'.png'),expected[phase]) for phase in PHASES}
    errors=[t for t in tests if not t['ok']]
    return dict(scope='Bench signals only',samples=len(tests),failures=errors,frames=frames,
                ok=not errors and all(s['ok'] for s in frames.values()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('run',type=Path)
    p.add_argument('--out',type=Path)
    a=p.parse_args()
    results=examine(a.run)
    if a.out:
        a.out.parent.mkdir(exist_ok=True,parents=True)
        with a.out.open('x',encoding='utf-8') as f:
            json.dump(results,f,indent=2)
    for name,r in results['frames'].items():
        print(name,r['read'],r['lamp'],'OK' if r['ok'] else 'FAIL',len(r['mismatch_rows']))
    print(results['samples'],'readings,',len(results['failures']),'mismatches')
    raise SystemExit(0 if results['ok'] else 1)
