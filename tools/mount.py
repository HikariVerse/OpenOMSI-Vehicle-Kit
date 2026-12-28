"""Mount one verified Blender batch onto a source tree, writing a new product and provenance.
Base contains Vehicles/ and optional Fonts/ and Languages/. Marked test labs may also carry maps.
Only exact replacements with a matching prior SHA in --replace are allowed.
"""
import argparse
import json
from pathlib import Path
import re
import shutil
from workshop import inventory,newdir,dump,hashfile
from o3d import scan


def mount(base,batch,vehicle,out,replace=None):
    base=base.resolve(strict=True)
    batch=batch.resolve(strict=True)
    if base.is_relative_to(batch) or batch.is_relative_to(base):
        raise ValueError('keep batch and authored input separate')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',vehicle):
        raise ValueError('use a simple vehicle directory')
    lab=(base/'.workshop-lab').is_file()
    original=inventory(base,not lab)
    prefix=f'Vehicles/{vehicle}/'
    if not any(n.startswith(prefix) and n.lower().endswith('.bus') for n in original):
        raise ValueError('expected authored .bus in '+prefix)
    expected=json.loads(replace.read_text(encoding='utf-8-sig')) if replace else {}
    if not isinstance(expected,dict):
        raise ValueError('replace file must be a JSON mapping of path to OLD sha256')
    batchfiles=inventory(batch)
    data=json.loads((batch/'batch.json').read_text(encoding='utf-8-sig'))
    keys=set()
    texture=set()
    for row in data['objects']:
        name=row['name']
        if not re.fullmatch('[A-Za-z0-9_-][A-Za-z0-9_.-]*',name) or name in keys:
            raise ValueError('invalid or duplicated object '+str(name))
        keys.add(name)
        n=f'Model/{name}.o3d'
        if n not in batchfiles or row.get('sha256')!=batchfiles[n]['sha256']:
            raise ValueError('use a current, unmodified Blender export: '+n)
        payload=json.loads(json.dumps(scan(batch/n)))
        if any(row.get(k)!=v for k,v in payload.items()):
            raise ValueError('mesh metadata drift '+n)
        texture.update(m['texture'] for m in payload['materials'] if m['texture'])
    meshes={'Model/'+n+'.o3d' for n in keys}
    if not meshes or meshes!={n for n in batchfiles if n.startswith('Model/')}:
        raise ValueError('empty or extra model files')
    if any(not re.fullmatch(r'[A-Za-z0-9_.-]+\.(png|bmp|jpg|tga|dds)',t,re.I) for t in texture):
        raise ValueError('simple base textures required')
    images={'Texture/'+t for t in texture}
    emitted={n for n in batchfiles if n.startswith('Texture/')}
    if emitted-images:
        raise ValueError('unreferenced batch images '+str(sorted(emitted-images)))
    for n in images-emitted:
        if prefix+n not in original:
            raise ValueError('provide authored final texture: '+prefix+n)
    overlay={prefix+n:batchfiles[n] for n in sorted(meshes|emitted)}
    collision={n:original[n]['sha256'] for n in overlay if n in original}
    if collision!=expected:
        raise ValueError('review all collisions before writing --replace: '+json.dumps(collision,indent=2))
    target=original|overlay
    if len({k.casefold() for k in target})!=len(target):
        raise ValueError('case collision')
    folder=newdir(out,base,batch)
    tree=folder/'tree'
    for n in sorted(target):
        src=batch/n[len(prefix):] if n in overlay else base/n
        dest=tree/n
        dest.parent.mkdir(parents=True,exist_ok=True)
        with src.open('rb') as origin,dest.open('xb') as finish:
            shutil.copyfileobj(origin,finish)
    if inventory(tree,not lab)!=target:
        raise ValueError('unexpected output bytes')
    record=dict(vehicle=vehicle,lab=lab,blender=data['blender'],batch_sha256=batchfiles['batch.json']['sha256'],
                replaced=collision,from_export=overlay,required_images=sorted(images),
                files=target,meshes=len(keys),triangles=sum(m['triangles'] for m in data['objects']))
    dump(folder/'assembly.json',record)
    print('Mounted',record['meshes'],'objects,',record['triangles'],'triangles. Check the CFG and run audit:',tree)
    return record


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('base','batch','vehicle','out'):
        parser.add_argument(k,type=str if k=='vehicle' else Path)
    parser.add_argument('--replace',type=Path)
    a=parser.parse_args()
    mount(a.base,a.batch,a.vehicle,a.out,a.replace)
