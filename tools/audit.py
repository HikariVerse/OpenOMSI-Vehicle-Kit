"""Reference-chain and plain O3D checks for a staged, self-contained OMSI vehicle.
The engine is authoritative. This scanner deliberately does not execute vehicle scripts.
"""
from collections import Counter,defaultdict
import argparse
import json
import math
import re
import sys
import struct
from pathlib import Path
import o3d

HEADER=re.compile(r"^\[([^\]]+)\]$")
IDENT=re.compile(r'^\w[\w.$-]*$',re.UNICODE)
PICTURES={'.png','.dds','.bmp','.jpg','.tga','.jpeg'}


def lines(path, enc):
    return path.read_text(encoding=enc,errors='strict').splitlines()


def records(rows):
    """Record start line is one-based. Suitable for leaf arguments, not a full cfg grammar."""
    header=None
    for i,t in enumerate(rows,1):
        v=t.strip()
        if not v or v.startswith("'"):
            continue
        m=HEADER.fullmatch(v)
        if m:
            if header:
                yield header
            header=(m.group(1).lower(),i,[])
        elif header:
            header[2].append(v)
    if header:
        yield header


def pic(path):
    with path.open('rb') as f:
        head=f.read(64)
    if len(head)<18:
        raise ValueError('short image')
    if path.suffix.lower()=='.png':
        if len(head)<26 or head[:8]!=b'\x89PNG\r\n\x1a\n' or head[12:16]!=b'IHDR':
            raise ValueError('PNG header')
        w,h=struct.unpack('>II',head[16:24])
        fmt='png:'+str(head[25])
    elif head[:4]==b'DDS ':
        h,w=struct.unpack('<II',head[12:20])
        fmt='dds'
    elif head[:2]==b'BM':
        w,h=struct.unpack('<ii',head[18:26])
        h=abs(h)
        fmt='bmp'
    elif path.suffix.lower()=='.tga':
        w,h=struct.unpack('<HH',head[12:16])
        fmt='tga'
    else:
        return None
    if min(w,h)<=0:
        raise ValueError('image dimensions')
    return [w,h,fmt]


class Audit:
    def __init__(self,root,bus,encoding='utf-8-sig',prefix='',decode=False):
        self.root=root.resolve()
        self.bus=bus.resolve(strict=True)
        self.bus.relative_to(self.root)
        self.folder=self.bus.parent
        self.encoding=encoding
        self.prefix=prefix.lower()
        self.decode=decode
        self.findings=[]
        self.codes=set()
        self.scope=defaultdict(list)
        self.edges=[]
        self.meshes={}
        self.meshrefs=Counter()
        self.images={}
        self.files=set()
        self.refs=defaultdict(dict)
        self.defs=defaultdict(set)
        self.blocks=Counter()
        self.summary=Counter()

    def key(self,p):
        return p.relative_to(self.root).as_posix()

    def note(self,severity,code,f,n,msg):
        row=(severity,code,self.key(f),n,str(msg))
        if row not in self.codes:
            self.codes.add(row)
            self.findings.append(dict(zip(['severity','code','source','line','message'],row)))

    def relative(self,f,n,base,rel,kind,optional=False):
        rel=rel.strip().replace('\\','/')
        if not rel or rel.startswith('/') or ':' in rel:
            self.note('ERROR','PATH',f,n,rel)
            return
        p=(base/rel).resolve()
        if not p.is_relative_to(self.root):
            self.note('REVIEW','OUTSIDE',f,n,rel)
            return
        self.edges.append([self.key(f),n,kind,self.key(p)])
        if not p.exists():
            self.note('REVIEW' if optional else 'ERROR','MISSING_'+kind.upper(),f,n,rel)
            return
        if not p.is_file() and kind!='ctc':
            self.note('ERROR','NOT_FILE',f,n,rel)
            return
        if p.is_file():
            self.files.add(p)
        return p

    def rows(self,f):
        try:
            return lines(f,self.encoding)
        except UnicodeError as e:
            self.note('ERROR','ENCODING',f,0,str(e))
            return []

    def need(self,args,count,f,n,tag):
        if len(args)<count:
            self.note('ERROR','ARGS',f,n,f'[{tag}] needs {count}, has {len(args)}')
            return False
        return True

    def img(self,f,n,base,rel,kind='texture',optional=False):
        p=self.relative(f,n,base,rel,kind,optional)
        if not p:
            return
        k=self.key(p)
        if k not in self.images:
            try:
                self.images[k]=pic(p)
                if self.decode:
                    from PIL import Image
                    with Image.open(p) as im:
                        im.load()
                        self.images[k]=[im.width,im.height,im.mode]
            except (OSError,ValueError,struct.error) as e:
                self.note('ERROR','IMAGE',p,0,str(e))
                self.images[k]=None
        return self.images.get(k)

    def ref(self,kind,name,f,n):
        if not name or name.lstrip('-').replace('.','',1).isdigit():
            return
        self.refs[kind].setdefault(name.lower(),(f,n))

    def entry(self):
        self.files.add(self.bus)
        listtags={'script','varnamelist','stringvarnamelist','constfile'}
        single={'model','number','sound','sound_ai','paths','passengercabin','model_ai'}
        for tag,n,a in records(self.rows(self.bus)):
            if tag in ('couple_front','couple_back','couple_front_open','couple_back_open'):
                self.note('REVIEW','COUPLING',self.bus,n,'inspect connected parts separately')
            if tag not in listtags|single:
                continue
            if not self.need(a,1,self.bus,n,tag):
                continue
            if tag in listtags:
                if not a[0].isdigit() or int(a[0])!=len(a)-1:
                    self.note('ERROR','COUNT',self.bus,n,f'{tag} {a[0]} vs {len(a)-1}')
                a=a[1:]
            else:
                a=a[:1]
            for item in a:
                path=self.relative(self.bus,n,self.folder,item,tag)
                if path:
                    self.scope[tag].append(path)
        if not self.scope['model']:
            self.note('ERROR','NO_MODEL',self.bus,0,'no model entry')
        if self.scope['model_ai']:
            self.note('REVIEW','AI',self.bus,0,'AI model variants not included in passenger totals')

    def scripts(self):
        for tag,typ in [('varnamelist','num'),('stringvarnamelist','str')]:
            for p in self.scope[tag]:
                for i,t in enumerate(self.rows(p),1):
                    name=t.strip().lower()
                    if not name or name.startswith("'"):
                        continue
                    if name in self.defs[typ]:
                        self.note('REVIEW','REDECLARED',p,i,name)
                    self.defs[typ].add(name)
        for p in self.scope['constfile']:
            for tag,n,a in records(self.rows(p)):
                if tag in ('const','newcurve'):
                    if self.need(a,2 if tag=='const' else 1,p,n,tag):
                        key=a[0].lower()
                        if key in self.defs[tag]:
                            self.note('REVIEW','CONST_ORDER',p,n,key)
                        self.defs[tag].add(key)
        var_types={'l.l':'num','s.l':'num','l.$':'str','s.$':'str','c.l':'const',
                   'f.l':'newcurve','m.l':'macro','t.l':'audio','m.v':'vm','l.s':'system'}
        for p in self.scope['script']:
            current=''
            stack=[]
            for i,t in enumerate(self.rows(p),1):
                code=re.sub(r'"[^"]*"','""',t).split("'")[0].lower()
                for tok in re.findall(r'\{([^}]+)\}',code):
                    tag,_,name=tok.partition(':')
                    if tag in ('macro','trigger','frame','init','frame_ai','init_ai'):
                        if current:
                            self.note('ERROR','UNCLOSED',p,i,current)
                        current=tok
                        self.blocks[tag]+=1
                        if tag in ('macro','trigger'):
                            if name in self.defs[tag]:
                                self.note('REVIEW','DUP_BLOCK',p,i,tok)
                            self.defs[tag].add(name)
                    elif tag=='if':
                        stack.append(False)
                    elif tag=='else':
                        if not stack or stack[-1]:
                            self.note('ERROR','ELSE',p,i,'orphan/duplicate else')
                        else:
                            stack[-1]=True
                    elif tag=='endif':
                        if stack:
                            stack.pop()
                        else:
                            self.note('ERROR','ENDIF',p,i,'orphan endif')
                    elif tag=='end':
                        if not current or stack:
                            self.note('ERROR','NESTING',p,i,current or 'orphan end')
                        current=''
                        stack.clear()
                for op,name in re.findall(r'\(([lsmcft]\.[ls$v])\.([^()]+)\)',code):
                    if op in var_types:
                        self.ref(var_types[op],name,p,i)
            if current or stack:
                self.note('ERROR','EOF_BLOCK',p,i,current or 'if')
        for t in ('frame','init','frame_ai','init_ai'):
            if self.blocks[t]>1:
                self.note('REVIEW','MULTIPLE_ENTRY',self.bus,0,t)

    def mesh(self,f,n,name):
        path=self.relative(f,n,f.parent,name,'mesh')
        if not path:
            return []
        key=self.key(path)
        self.meshrefs[key]+=1
        if path.suffix.lower()!='.o3d':
            self.note('REVIEW','FORMAT',f,n,name)
            return []
        if key not in self.meshes:
            try:
                info=o3d.scan(path)
                self.meshes[key]=info
            except o3d.Unsupported as e:
                self.note('REVIEW','O3D_PROFILE',path,0,str(e))
                return []
            except (ValueError,struct.error) as e:
                self.note('ERROR','O3D',path,0,str(e))
                return []
            for field in ['nonunit_normals','repeated_corner_faces','bones']:
                if info[field]:
                    self.note('REVIEW',field.upper(),path,0,info[field])
            if not info['materials']:
                self.note('REVIEW','NO_MATERIAL',path,0,'no slot data')
            for i,m in enumerate(info['materials']):
                t=m['texture']
                if i in info['used_slots'] and t:
                    self.img(path,0,self.folder/'Texture',t)
        return [m['texture'].lower() for m in self.meshes[key]['materials']]

    def model(self,f):
        rows=list(records(self.rows(f)))
        total_text=sum(t in ('texttexture','texttexture_enh') for t,n,a in rows)
        self.summary['text_slots']+=total_text
        tex=self.folder/'Texture'
        mats=[]
        binds={}
        ctcs=[]
        for tag,n,a in rows:
            if tag not in ('mesh','visible','mouseevent','texttexture','texttexture_enh',
                           'usetexttexture','matl','newanim','ctc','ctctexture','matl_freetex',
                           'matl_lightmap','matl_nightmap','matl_envmap','matl_bumpmap','interiorlight',
                           'spotlight_2','alphascale'):
                continue
            if not self.need(a,1,f,n,tag):
                continue
            if tag=='mesh':
                self.summary['mesh_entries']+=1
                mats=self.mesh(f,n,a[0])
            elif tag=='matl' and self.need(a,2,f,n,tag):
                if mats and (not a[1].isdigit() or mats.count(a[0].lower())<=int(a[1])):
                    self.note('REVIEW','MATL_MATCH',f,n,a[:2])
            elif tag=='spotlight_2' and self.need(a,13,f,n,tag):
                self.ref('num',a[12],f,n)
            elif tag in ('visible','interiorlight','mouseevent','alphascale'):
                self.ref('trigger' if tag=='mouseevent' else 'num',a[0],f,n)
            elif tag.startswith('texttexture') and self.need(a,2,f,n,tag):
                self.ref('str',a[0],f,n)
                self.ref('font',a[1],f,n)
            elif tag=='usetexttexture' and (not a[0].isdigit() or int(a[0])>=total_text):
                self.note('ERROR','TEXT_INDEX',f,n,f'{a[0]} vs {total_text}')
            elif tag=='newanim':
                self.summary['animation_blocks']+=1
                found=False
                for j,arg in enumerate(a):
                    if arg.lower() in ('anim_rot','anim_trans'):
                        found=True
                        if self.need(a,j+3,f,n,tag):
                            self.ref('num',a[j+1],f,n)
                if not found:
                    self.note('REVIEW','ANIM',f,n,'unrecognised animation')
            elif tag=='ctc' and self.need(a,2,f,n,tag):
                folder=self.relative(f,n,self.folder,a[1],'ctc')
                if folder:
                    ctcs.append(folder)
            elif tag=='ctctexture' and self.need(a,2,f,n,tag):
                if a[0] in binds:
                    self.note('REVIEW','CTC_REPEAT',f,n,a[0])
                binds[a[0]]=(a[1],self.img(f,n,tex,a[1]))
            elif tag=='matl_freetex' and self.need(a,2,f,n,tag):
                self.ref('str',a[1],f,n)
            elif tag in ('matl_lightmap','matl_nightmap','matl_envmap','matl_bumpmap'):
                if a[0].lower()!='[none]':
                    self.img(f,n,tex,a[0],tag,optional=tag=='matl_envmap')
                if tag=='matl_lightmap' and len(a)>1:
                    self.ref('num',a[1],f,n)
        used={m['materials'][i]['texture'].lower() for m in self.meshes.values() if m['materials'] for i in m['used_slots']}
        for slot,(name,_) in binds.items():
            if name.lower() not in used:
                self.note('REVIEW','UNUSED_BIND',f,0,slot)
        self.summary['ctc_slots']+=len(binds)
        for folder in ctcs:
            seen=set()
            names=[]
            settings=set()
            ascii_map=str.maketrans('ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz')
            if not folder.is_dir():
                self.note('ERROR','CTC_NOT_FOLDER',f,0,self.key(folder))
                continue
            for p in sorted(z for z in folder.iterdir() if z.suffix.lower()=='.cti' and z.is_file()):
                if not p.resolve().is_relative_to(self.root):
                    self.note('ERROR','PATH',f,0,'external cti')
                    continue
                self.files.add(p)
                current=None
                for tag,n,a in records(self.rows(p)):
                    if tag=='setvar' and self.need(a,2,p,n,tag):
                        self.summary['paint_settings']+=1
                        if not names or current!=names[-1]:
                            self.note('REVIEW','CTI_SET_ORDER',p,n,
                                      'setvar binds to last CREATED scheme, not a re-opened one')
                        self.ref('num',a[0],p,n)
                        try:
                            v=float(a[1].replace(',','.'))
                        except ValueError:
                            v=math.nan
                        if not math.isfinite(v):
                            self.note('ERROR','CTI_SET_VALUE',p,n,a[:2])
                        if names:
                            target=(names[-1],a[0].lower())
                            if target in settings:
                                self.note('REVIEW','CTI_SET_REPEAT',p,n,target)
                            settings.add(target)
                    if tag=='item' and self.need(a,3,p,n,tag):
                        current=a[0].translate(ascii_map)
                        if current not in names:
                            names.append(current)
                        pair=(current,a[1])
                        if pair in seen:
                            self.note('REVIEW','CTI_REPEAT',p,n,pair)
                        seen.add(pair)
                        if a[1] not in binds:
                            self.note('REVIEW','CTI_SLOT',p,n,a[1])
                        new=self.img(p,n,p.parent,a[2],'replacement')
                        old=binds.get(a[1],(None,None))[1]
                        if new and old and new!=old:
                            self.note('REVIEW','SIZE_OR_ALPHA',p,n,str([old,new,a[2]]))
            self.summary['cti_schemes']+=len({i[0] for i in seen})
            self.summary['cti_items']+=len(seen)

    def fonts(self):
        folder=self.root/'Fonts'
        pending=dict(self.refs['font'])
        if not pending:
            return
        for p in sorted(folder.glob('*')):
            if not p.is_file() or p.suffix.lower()!='.oft' or not p.resolve().is_relative_to(self.root):
                continue
            content=p.read_bytes()
            try:
                rows=content.decode(self.encoding).splitlines()
            except UnicodeError:
                rows=content.decode('cp1252',errors='replace').splitlines()
            for tag,n,a in records(rows):
                if tag=='newfont' and a and a[0].lower() in pending:
                    name=a[0].lower()
                    ff,nn=pending.pop(name)
                    self.edges.append([self.key(ff),nn,'font',self.key(p)])
                    self.files.add(p)
                    if self.need(a,3,p,n,tag):
                        for z in set(a[1:3]):
                            if Path(z).suffix.lower() in PICTURES:
                                self.img(p,n,folder,z,'font_page')
        for name,(ff,nn) in pending.items():
            self.note('REVIEW','FONT_DEPENDENCY',ff,nn,name)

    def audio(self):
        for f in self.scope['sound']+self.scope['sound_ai']:
            for tag,n,a in records(self.rows(f)):
                if not a:
                    continue
                if tag in ('sound','loopsound'):
                    self.summary['sound_entries']+=1
                    self.relative(f,n,f.parent,a[0],'audio')
                    if tag=='loopsound' and len(a)>2:
                        self.ref('num',a[2],f,n)
                elif tag in ('volcurve','conditionsingle','pitchcurve'):
                    self.ref('num',a[0],f,n)
                elif tag=='trigger':
                    self.defs['audio'].add(a[0].lower())

    def paths(self):
        points=0
        edges=[]
        ports=[]
        for f in self.scope['paths']+self.scope['passengercabin']:
            for tag,n,a in records(self.rows(f)):
                if tag=='pathpnt':
                    points+=1
                if tag=='passpos':
                    self.summary['passpos']+=1
                if tag in ('entry','exit','pathlink'):
                    count=2 if tag=='pathlink' else 1
                    if self.need(a,count,f,n,tag):
                        try:
                            (edges if count==2 else ports).append((f,n,[int(x) for x in a[:count]]))
                        except ValueError:
                            self.note('REVIEW','PATH_FORMAT',f,n,a[:count])
        self.summary['path_points']=points
        graph=defaultdict(set)
        for f,n,p in edges+ports:
            if min(p)<0 or max(p)>=points:
                self.note('ERROR','PATH_INDEX',f,n,f'{p} vs {points}')
            elif len(p)==2:
                u,z=p
                graph[u].add(z)
                graph[z].add(u)
        if ports:
            reachable=set()
            todo=ports[0][2][:]
            while todo:
                node=todo.pop()
                if node not in reachable:
                    reachable.add(node)
                    todo.extend(graph[node])
            for f,n,p in ports[1:]:
                if p[0] not in reachable:
                    self.note('REVIEW','DISCONNECTED',f,n,p)

    def run(self):
        self.entry()
        self.scripts()
        for f in self.scope['model']:
            self.model(f)
        self.fonts()
        self.audio()
        self.paths()
        for typ in ['num','str','trigger','macro','const','newcurve','audio']:
            for key,(f,n) in self.refs[typ].items():
                if key in self.defs[typ]:
                    continue
                if typ in ('num','str') and not (self.prefix and key.startswith(self.prefix)):
                    continue
                severity='ERROR' if typ in ('macro','const','newcurve','num','str') else 'REVIEW'
                self.note(severity,'UNRESOLVED_'+typ.upper(),f,n,key)
        self.summary.update({'model_files_read':len(self.meshes),'image_files':len(self.images),
            'triangles_all_entries':sum(self.meshrefs[k]*m['triangles'] for k,m in self.meshes.items()),
            'triangles_unique_files':sum(m['triangles'] for m in self.meshes.values()),
            'vertices_all_entries':sum(self.meshrefs[k]*m['vertices'] for k,m in self.meshes.items()),
            'material_slots_all_entries':sum(self.meshrefs[k]*m['material_slots'] for k,m in self.meshes.items()),
            'referenced_bytes_seen':sum(f.stat().st_size for f in self.files),
            'referenced_files_seen':len(self.files)})
        counts=Counter(z['severity'] for z in self.findings)
        external={k:sorted(set(self.refs[k])-self.defs[k]) for k in ['num','str','vm','system']}
        return dict(entry=self.key(self.bus),encoding=self.encoding,errors=counts['ERROR'],review=counts['REVIEW'],
                    summary=dict(self.summary),findings=self.findings,blocks=dict(self.blocks),
                    external_candidates=external,edges=self.edges,images=self.images,mesh_occurrences=self.meshrefs,
                    meshes=self.meshes,reference_origin='line 1-based, 0=file. Entries include exclusive states and LODs.')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root',type=Path,help='content root containing Vehicles and optionally Fonts')
    ap.add_argument('--bus',help='path from the content root. Default: Vehicles/*/*.bus')
    ap.add_argument('--encoding',default='utf-8-sig')
    ap.add_argument('--prefix',default='',help='fail on missing project variables, e.g. bench_')
    ap.add_argument('--decode',action='store_true',help='also decode images with Pillow')
    ap.add_argument('--out',type=Path,required=True,help='new directory only')
    args=ap.parse_args()
    root=args.root.resolve()
    output=args.out.resolve()
    if output.is_relative_to(root):
        ap.error('write audit outside the content tree')
    buses=[root/args.bus] if args.bus else sorted(f for f in (root/'Vehicles').glob('*/*') if f.suffix.lower()=='.bus')
    if not buses:
        ap.error('no bus found')
    output.mkdir(exist_ok=False,parents=True)
    summary=[]
    for i,bus in enumerate(buses,1):
        data=Audit(root,bus,args.encoding,args.prefix,args.decode).run()
        name=f'{i:03d}.json'
        (output/name).write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf-8')
        row={k:data[k] for k in ['entry','errors','review','summary','blocks']}
        row['report']=name
        summary.append(row)
        print(name,row['entry'],row['errors'],'errors',row['review'],'review',row['summary']['triangles_all_entries'],'triangles',flush=True)
    (output/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    if any(row['errors'] for row in summary):
        return 1
    return 2 if any(row['review'] for row in summary) else 0


if __name__=='__main__':
    sys.exit(main())
