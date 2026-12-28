"""Manifest-first batch merge. No in-place writes to a previous batch or player tree."""
import hashlib, json, shutil, re
from pathlib import Path
from .config import model
from tools.o3d import scan

def audit_owners(files,shared=None,prefix="kit_"):
    """shared maps register to allowed file stems. String registers use $. prefix."""
    shared=shared or {}
    seen={}
    for fname,code in files.items():
        body='\n'.join(l for l in code.splitlines() if not l.strip().startswith("'"))
        for kind,var in re.findall(r'\(S\.([L$])\.(\w+)\)',body,re.I):
            if var.casefold().startswith(prefix.casefold()):
                key=('$.' if kind.upper()=='$' else '')+var.casefold()
                seen.setdefault(key,set()).add(str(fname))
    unknown={k:sorted(v) for k,v in seen.items() if len(v)>1 and not {Path(x).stem for x in v}<=set(shared.get(k,()))}
    if unknown:raise ValueError('Multiple OSC writers: '+str(unknown))
    return seen

def fingerprint(files,parameters):
    """Include generator sources, texture inputs, Blender version, sag and variant dependencies."""
    h=hashlib.sha256()
    for name,path in sorted(files.items()):
        h.update(name.encode()+b'\0'+bytes.fromhex(digest(path)))
    h.update(json.dumps(parameters,sort_keys=True,allow_nan=False,separators=(',',':')).encode())
    return h.hexdigest()

def digest(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def merge(plan,out,styles=None,links=lambda r:''):
    """Each row is (batch_dir, record, expected_input_fingerprint).
    A stamped record includes the input fingerprint at export. Reuse only exact matches.
    Returns CFG; write that separately into the authored tree before mount."""
    out=Path(out).resolve()
    rows=[];records=[];files={};versions=set()
    cache={}
    for root,r,expected in plan:
        root=Path(root).resolve(strict=True)
        if out.is_relative_to(root):raise ValueError('overlapping outputs')
        name=r['name']
        if not re.fullmatch('[A-Za-z][A-Za-z0-9_-]*',name) or not expected or r['input']!=expected:raise ValueError(name)
        if root not in cache:
            data=json.loads((root/'batch.json').read_text(encoding='utf-8-sig'))
            versions.add(data['blender'])
            cache[root]={i['name']:i for i in data['objects']}
        row=cache[root][name]
        src=root/'Model'/(name+'.o3d')
        if not src.resolve().is_relative_to(root) or digest(src)!=row['sha256']:raise ValueError(name)
        info=scan(src)
        if info['nonunit_normals'] or info['repeated_corner_faces'] or info['materials']!=row['materials']:raise ValueError(name)
        key='Model/'+src.name
        if key.lower() in files:raise ValueError('duplicate '+key)
        files[key.lower()]=(key,src,row['sha256'])
        for mat in info['materials']:
            tex=mat['texture']
            if not re.fullmatch(r'[\w.-]+\.(png|dds|bmp|jpg|tga)',tex,re.I):raise ValueError(tex)
            path=root/'Texture'/tex
            if not path.resolve().is_relative_to(root):raise ValueError(tex)
            key='Texture/'+tex;sha=digest(path)
            other=files.setdefault(key.lower(),(key,path,sha))
            if (key,sha)!=(other[0],other[2]):raise ValueError('texture collision '+tex)
        records.append(r);rows.append(row)
    if len(versions)!=1:raise ValueError('require one Blender version')
    batch=dict(blender=versions.pop(),objects=rows)
    text=model(records,batch,styles,links=links)
    out.mkdir(parents=True,exist_ok=False)
    for key,path,sha in files.values():
        dest=out/key;dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(path,dest)
        if digest(dest)!=sha:raise ValueError('copy changed '+key)
    (out/'meshes.txt').write_text(''.join('[mesh]\n'+r['name']+'.o3d\n\n' for r in rows),encoding='ascii')
    (out/'batch.json').write_text(json.dumps(batch,indent=2),encoding='utf8')
    return text
