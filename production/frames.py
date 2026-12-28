"""EVF render_compare adapted to lab capture folders, pair by case name."""
import re,json
import numpy as np
from PIL import Image
def frame(d):
    state=json.loads((d/'result.json').read_text('utf8'))
    if state['exit'] or state.get('faults') or state.get('missing'):raise ValueError(d)
    s=next((x for x in (d/'engine.log').read_text(encoding='utf8',errors='replace').splitlines() if 'rendered ' in x and 'GPU memory:' in x),'')
    mem=re.search(r'([.0-9]+) ms; GPU memory: textures (\d+) MB, meshes (\d+) MB',s)
    if not mem:
        with Image.open(d/'frame.png')as im:return np.asarray(im.convert('RGB'),dtype=np.int16),{}
    t,a,b=mem.groups()
    with Image.open(d/'frame.png')as im:x=np.asarray(im.convert('RGB'),dtype=np.int16)
    return x,dict(elapsed_ms=float(t),texture_MB=int(a),mesh_MB=int(b))

def measure(d,e):
    pairs={}
    images=lambda root:{p.parent.parent.name:p for p in root.glob('*/capture/frame.png')}
    one,two=images(d),images(e)
    if one.keys()!=two.keys():raise ValueError('unmatched shots')
    for tag,i in sorted(one.items()):
        a,b=frame(i.parent)
        c,f=frame(two[tag].parent)
        if a.shape!=c.shape:raise ValueError(tag)
        dv=np.abs(a-c)
        p=dv.max(axis=-1)
        pairs[tag]=dict(original=b,updated=f,changed_pct=round(100*np.mean(p>0),5),mae=round(float(dv.mean()),6),
            chg_over_16_pct=round(100*np.mean(p>16),5),pixel_max=int(p.max()))
    if not pairs:raise ValueError('no common cases')
    worst=max(pairs,key=lambda k:pairs[k]['mae'])
    return dict(count=len(pairs),before=d.name,after=e.name,worst=worst,pairs=pairs)
