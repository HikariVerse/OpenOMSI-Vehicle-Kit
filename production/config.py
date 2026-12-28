"""Compose model fragments from part metadata and actual exported material slots."""
import json
from tools import jig
def fmt(v): return (f'{v:.7f}'.rstrip('0').rstrip('.') or '0') if isinstance(v,float) else str(v)

def blk(k,*vals): return '['+k+']\n'+'\n'.join(map(fmt,vals))+'\n\n'

def record(part,sag=0.):
    return dict(name=part.key,sag=sag,meta=part.meta)

def from_object(ob):
    return dict(name=ob.name,sag=float(ob['kit_sag']),meta=json.loads(ob['kit_meta']))

def material(img,occurrence,*,alpha=0,env=None,mask=None,metal=None,rough=None,normal=None,emit=None,text=None,clean=False):
    """env=(bmp,amount), emit=(driver,power,mask_image), text=zero-based text texture index."""
    a=blk('matl',img,occurrence)
    if text is not None:alpha=2;clean=True
    if alpha:a+=blk('matl_alpha',alpha)
    if alpha==2:a+='[matl_noZwrite]\n\n'
    if env:a+=blk('matl_envmap',*env)
    if mask:a+=blk('matl_envmap_mask',mask)
    for key,val in [('metallic',metal),('roughness',rough),('normal_strength',normal)]:
        if val is not None:a+=blk('matl_'+key,val)
    if emit:
        variable,power,lens=emit
        a+=blk('matl_emissive',1,1,1,power,variable)+blk('matl_emissive_texture',lens)
    if clean:a+='[matl_nodirt]\n\n'
    if text is not None:a+=blk('useTextTexture',text)
    return a

def axes(record):
    m=record['meta']
    for kind,key,gain,axis,pivot in m['anim']:
        x,y,z=pivot
        if not m['unsprung'] and kind=='rot':z+=record['sag']
        yield kind,key,gain,axis,(x,y,z)

def model(records,batch,styles=None,*,links=lambda r:''):
    """records sets drawing order, batch is parsed batch.json. Prepend your own text/light headers."""
    records=list(records);styles=styles or {}
    objs={o['name']:o for o in batch['objects']}
    if len(objs)!=len(batch['objects']) or len(records)!=len(objs) or {r['name'] for r in records}!=set(objs):
        raise ValueError('duplicate or missing mesh binding')
    out=[]
    for r in records:
        m=r['meta'];name=r['name']
        txt=blk('mesh',name+'.o3d')+links(r)
        if m['shadow']:txt+='[shadow]\n\n'
        if m['show']:txt+=blk('visible',*m['show'])
        if m['event']:txt+=blk('mouseevent',m['event'])
        if m['tip']:txt+=blk('tooltip',m['tip'])
        slots={}
        for mat in objs[name]['materials']:
            img=mat['texture']
            i=slots.get(img.lower(),0);slots[img.lower()]=i+1
            rule=styles.get((name,img,i),styles.get(img))
            if rule:txt+=material(img,i,**rule)
        if m['extra']:txt+=m['extra']+'\n\n'
        for mode,v,g,n,p in axes(r):
            text,_=jig.render(dict(kind=mode,variable=v,gain=g,axis=n,pivot_m=p,point_m=(1,1,1),samples=[0,1]))
            txt+=text+'\n'
        out.append(txt)
    return ''.join(out)
