"""Checks for the bundled Bench fixture ONLY. No training/reference vehicle thresholds."""
from pathlib import Path
import argparse
import csv
import json
import math
import struct
from PIL import Image


def expect(ok, msg):
    if not ok:
        raise ValueError(msg)


def shot(f):
    with Image.open(f) as im:
        expect(im.size==(960,540),f'{f.name}: expected 960x540')
        pixels=im.convert('RGB')
        def red(x,y):
            r,g,b=pixels.getpixel((x,y))
            return r>1.7*g and r>1.5*b and r>45
        xs=[x for x in range(214,745) if sum(red(x,y) for y in [184,185,186])>=2]
        expect(180<=len(xs)<=230,f'slide mask in {f}')
        lamp=pixels.getpixel((670,155))
        state='green' if lamp[1]>lamp[0]*2 else 'red' if lamp[0]>lamp[1]*2 else 'unknown'
        return {'slide_center':(min(xs)+max(xs))/2,'lamp':state,'rgb':lamp}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('bench',type=Path)
    p.add_argument('--window',type=Path)
    args=p.parse_args()
    root=args.bench
    data=json.loads((root/'check/report.json').read_text(encoding='utf8'))
    expect(data['ok'] and data['errors']==0,'engine check failed')
    for key,value in [('textures_missing',0),('triangles',288),('meshes',4),('textures',1)]:
        expect(data['summary'][key]==value,key)
    glb=(root/'preview/readback.glb').read_bytes()
    expect(glb[:4]==b'glTF' and struct.unpack_from('<II',glb,4)==(2,len(glb)),'bad GLB')
    meta=json.loads(glb[20:20+struct.unpack_from('<I',glb,12)[0]])
    primitives=[p for m in meta['meshes'] for p in m['primitives']]
    expect(len(primitives)==3 and len(meta['images'])==1,'hidden lamp or texture mismatch')
    expect(all({'POSITION','NORMAL','TEXCOORD_0'}<=set(q['attributes']) for q in primitives),'geometry attributes')
    labels=['locked','half','arrived','reset']
    signals={k:shot(root/k/'frame.png') for k in labels}
    a,b,c,d=[signals[k]['slide_center'] for k in labels]
    expect(330<a<380 and 580<c<625 and .32<(b-a)/(c-a)<.68 and abs(a-d)<3,'wrong displacement')
    expect([signals[k]['lamp'] for k in labels]==['red','red','green','red'],'wrong lamps')
    result={'scope':'Bench fixture only','primitives':len(primitives),'states':signals}
    if args.window:
        w=args.window/'session'
        expect(json.loads((w/'result.json').read_text(encoding='utf8'))['exit']==0,'window exit')
        with (w/'variables.csv').open(encoding='utf-8-sig') as f:
            rows=list(csv.DictReader(f))
        expected=['bench_target','bench_pos','bench_arrived','bench_power','bench_pos','bench_arrived']
        expect([r['name'] for r in rows]==expected,'window logs')
        values=[float(r['value']) for r in rows]
        expect(all(math.isfinite(i) for i in values) and .05<values[1]<.95 and
               [values[0],*values[2:]]==[0,1,0,0,0],'invalid position or lamp in window')
        result['window_values']=values
        for label in ['locked','arrived','reset']:
            expect((w/(label+'.png')).is_file(),'missing session image')
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
