"""New project / local comparison / isolated staging / deterministic content ZIP.
No command writes into an existing project, player installation or archive.
"""
from pathlib import Path
import argparse
import difflib
import hashlib
import importlib.util
import json
import os
import platform
import re
import shutil
import sys
import unicodedata
import zipfile
from lab import safe_files, hashfile, dump, HOME

TEXT={'.txt','.bus','.org','.cfg','.osc','.hof','.cti','.json','.oft','.var','.olf'}
EXTRA={'.log','.bak','.blend','.blend1','.glb','.zip','.py','.pyc','.tmp','.psd','.kra','.7z','.rar'}


def newdir(path,*sources):
    path=path.resolve()
    if path.is_relative_to(HOME) or any(path.is_relative_to(s.resolve()) for s in sources):
        raise ValueError('new output must be outside toolkit and input directories')
    path.mkdir(exist_ok=False,parents=True)
    return path


def release_name(n):
    parts=n.split('/')
    if (len(parts)<2 or parts[0] not in ('Vehicles','Fonts','Languages')
        or (parts[0]=='Languages' and (len(parts)!=2 or not n.lower().endswith('.olf')))
        or any(not x or x.startswith('.') or x.endswith(('.',' ')) or '\\' in x or ':' in x or
               re.fullmatch(r'(?i)(con|prn|nul|aux|com\d|lpt\d)', x.split('.')[0]) for x in parts)
        or parts[-1].lower().startswith(('qa_','user_','thumbs.db','desktop.ini'))
        or Path(n).suffix.lower() in EXTRA|{'.exe','.dll','.cmd','.bat','.com','.ps1','.lnk','.vbs','.js','.msi'}):
        raise ValueError('unexpected release file '+n)


def inventory(root, release=False):
    if root.is_symlink() or getattr(root,'is_junction',lambda:False)():
        raise ValueError('choose an unlinked directory')
    root=root.resolve(strict=True)
    found={}
    seen={}
    if not root.is_dir():
        raise ValueError('expected directory')
    for f in sorted(safe_files(root)):
        n=f.relative_to(root).as_posix()
        key=unicodedata.normalize('NFC',n).casefold()
        if key in seen:
            raise ValueError('case/Unicode collision '+seen[key]+' / '+n)
        seen[key]=n
        if release:
            release_name(n)
        found[n]=dict(bytes=f.stat().st_size,sha256=hashfile(f))
    if release and not any(n.startswith('Vehicles/') and n.lower().endswith('.bus') for n in found):
        raise ValueError('missing Vehicles/.../*.bus')
    return found


def compare(a,b,folder,encoding):
    aa=inventory(a)
    bb=inventory(b)
    add=sorted(bb.keys()-aa.keys())
    remove=sorted(aa.keys()-bb.keys())
    changed=sorted(k for k in aa.keys()&bb.keys() if aa[k]!=bb[k])
    skip=[]
    out=newdir(folder,a,b)
    with (out/'changes.diff').open('w',encoding='utf-8',newline='\n') as f:
        for k in changed:
            if Path(k).suffix.lower() not in TEXT:
                continue
            try:
                before=(a/k).read_text(encoding=encoding).splitlines()
                after=(b/k).read_text(encoding=encoding).splitlines()
            except UnicodeError:
                skip.append(k)
                continue
            diff=list(difflib.unified_diff(before,after,'a/'+k,'b/'+k,n=3,lineterm=''))
            if not diff:
                diff=['# Byte-only change (newline, BOM, etc): '+k]
            f.write('\n'.join(diff)+'\n')
    dump(out/'changes.json',dict(added=add,removed=remove,changed=changed,text_skipped=skip,before=aa,after=bb))
    print(f'+{len(add)} -{len(remove)} changed={len(changed)} text_skipped={len(skip)}')


def identify(args):
    facts={'os':platform.platform(),'python':platform.python_version(),'python_path':sys.executable,
           'optional':{k:bool(importlib.util.find_spec(k)) for k in ('PIL','win32service','numpy','soundfile','scipy','markdown','playwright')},
           'files':{}}
    for name in ['engine','blender']:
        f=getattr(args,name)
        if f:
            facts['files'][name]=dict(path=str(f.resolve()),present=f.is_file(),sha256=hashfile(f) if f.is_file() else None)
    print(json.dumps(facts,ensure_ascii=False,indent=2))
    if any(not f['present'] for f in facts['files'].values()):
        raise ValueError('specified tool not found')


def init(args):
    key=args.key
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{1,39}',key) or re.fullmatch(r'(?i)(con|prn|nul|aux|com\d|lpt\d)',key):
        raise ValueError('2–40 ASCII letters, digits, hyphen or underscore, start with a letter')
    out=newdir(args.out)
    for f in (HOME/'templates/project').glob('*'):
        if f.is_file():
            (out/f.name).write_text(f.read_text(encoding='utf8').replace('{{KEY}}',key),encoding='utf-8-sig' if f.suffix=='.csv' else 'utf-8',newline='\n')
    for d in ['refs','authoring','generators','content/Fonts','content/Languages','runs','change','release','lab/maps']:
        (out/d).mkdir(exist_ok=True,parents=True)
    for d in ['Model','Texture','Script','Sound']:
        (out/'content/Vehicles'/key/d).mkdir(parents=True)
    for f in ['acceptance.csv','issues.csv']:
        shutil.copyfile(HOME/'templates'/f,out/f)
    (out/'lab/.workshop-lab').write_text('Isolated stage\n',encoding='ascii')
    print(out,'created with empty content. The test rig is not the vehicle.')


def stage(content,folder,lab):
    files=inventory(content,True)
    other={}
    if lab:
        if not (lab/'.workshop-lab').is_file() or (lab/'openomsi.exe').exists():
            raise ValueError('base must be a marked isolated lab')
        other=inventory(lab)
        old={n.casefold() for n in other}
        for name in files:
            if name.casefold() in old and other.get(name)!=files[name]:
                raise ValueError('base would shadow a different file: '+name)
    out=newdir(folder,content,*([lab] if lab else []))
    for original,names in [(lab,other),(content,files)]:
        for n in names:
            dest=out/n
            if dest.exists():
                continue
            dest.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(original/n,dest)
            if hashfile(dest)!=names[n]['sha256']:
                raise ValueError('copy mismatch '+n)
    if not (out/'.workshop-lab').exists():
        (out/'.workshop-lab').write_text('Isolated stage\n',encoding='ascii')
    print('stage',len(files),'content files and',len(other),'base files')


def pack(root,folder):
    files=inventory(root,True)
    out=newdir(folder,root)
    zip_path=out/'content.zip'
    with zipfile.ZipFile(zip_path,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for n in sorted(files):
            info=zipfile.ZipInfo(n,(2000,1,1,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED
            info.create_system=3
            info.external_attr=0o100644<<16
            with z.open(info,'w',force_zip64=True) as dst,(root/n).open('rb') as src:
                shutil.copyfileobj(src,dst)
    dump(out/'manifest.json',files)
    (out/'content.zip.sha256').write_text(hashfile(zip_path)+'  content.zip\n',encoding='ascii')
    verify(out,root)


def verify(folder,root=None):
    archive=folder/'content.zip'
    ref=json.loads((folder/'manifest.json').read_text(encoding='utf-8-sig'))
    recorded=(folder/'content.zip.sha256').read_text(encoding='ascii').split()[0]
    if hashfile(archive)!=recorded:
        raise ValueError('whole ZIP digest differs')
    if root and ref!=inventory(root,True):
        raise ValueError('current content differs from the manifest')
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        if len(set(s.casefold() for s in names))!=len(names) or sorted(names)!=sorted(ref):
            raise ValueError('archive list differs')
        for item in z.infolist():
            n=item.filename
            release_name(n)
            with z.open(item) as h:
                if item.file_size!=ref[n]['bytes'] or hashlib.file_digest(h,'sha256').hexdigest()!=ref[n]['sha256']:
                    raise ValueError('payload mismatch '+n)
    print('Verified',len(ref),'entries',recorded)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest='mode',required=True)
    c=s.add_parser('doctor')
    c.add_argument('--engine',type=Path)
    c.add_argument('--blender',type=Path)
    c.set_defaults(run=identify)
    c=s.add_parser('init')
    c.add_argument('key')
    c.add_argument('out',type=Path)
    c.set_defaults(run=init)
    c=s.add_parser('diff')
    c.add_argument('a',type=Path)
    c.add_argument('b',type=Path)
    c.add_argument('out',type=Path)
    c.add_argument('--encoding',default='utf-8-sig')
    c.set_defaults(run=lambda a:compare(a.a,a.b,a.out,a.encoding))
    c=s.add_parser('stage')
    c.add_argument('content',type=Path)
    c.add_argument('out',type=Path)
    c.add_argument('--base',type=Path)
    c.set_defaults(run=lambda a:stage(a.content,a.out,a.base))
    c=s.add_parser('pack')
    c.add_argument('content',type=Path)
    c.add_argument('out',type=Path)
    c.set_defaults(run=lambda a:pack(a.content,a.out))
    c=s.add_parser('verify')
    c.add_argument('folder',type=Path)
    c.add_argument('--content',type=Path)
    c.set_defaults(run=lambda a:verify(a.folder,a.content))
    args=p.parse_args()
    args.run(args)


if __name__=='__main__':
    main()
