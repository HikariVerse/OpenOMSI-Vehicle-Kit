"""Read-only verification of a published copy of the guide. CPython 3.11+.
Default scope is this folder. Optional roots only read catalogued files.
Use an independently obtained archive checksum for trust decisions.
"""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

BASE=Path(__file__).resolve().parents[1]

def expect(value, message):
    if not value:
        raise ValueError(message)

def child(root, relative):
    root=root.resolve(strict=True)
    f=(root/relative).resolve(strict=True)
    expect(f.is_relative_to(root) and f.is_file() and not Path(relative).is_absolute(),
           'unexpected relative file '+relative)
    return f

def load(rel):
    return json.loads((BASE/rel).read_text(encoding='utf-8-sig'))

def records(rel):
    with (BASE/rel).open(encoding='utf-8-sig',newline='') as h:
        rows=list(csv.DictReader(h))
    expect(all(None not in r and None not in r.values() for r in rows),'malformed table: '+rel)
    return rows

def stamp(f):
    with f.open('rb') as h:
        return f.stat().st_size,hashlib.file_digest(h,'sha256').hexdigest()

def manifest():
    m=load('manifest.json')
    expect(m.get('format')=='vehicle-kit.files.1','manifest format')
    recorded=m['files']
    actual={f.relative_to(BASE).as_posix() for f in BASE.rglob('*')
            if f.is_file() and f!=BASE/'manifest.json' and not {'.git','__pycache__'}.intersection(f.relative_to(BASE).parts)}
    expect(set(recorded)==actual,'unexpected or missing files '+str(sorted(actual^set(recorded))[:12]))
    fails=[name for name,row in recorded.items() if stamp(child(BASE,name))!=(row['bytes'],row['sha256'])]
    expect(not fails,'modified: '+str(fails[:12]))
    print('files',len(recorded),'OK (excludes manifest.json and __pycache__)')
    return m

def sources(project=None,engine=None):
    catalog=records('evidence/catalog.csv')
    roots={'Kit':BASE,'Project-K9B':project,'OpenOMSI':engine}
    counted,skipped=Counter(),Counter()
    cache={}
    fails=[]
    ids=set()
    for s in catalog:
        k=s['id']
        expect(k not in ids and re.fullmatch('[A-Z][0-9]{2,}',k),'bad source ID '+k)
        ids.add(k)
        key=s['root']
        if roots[key] is None:
            skipped[key]+=1
            continue
        try:
            f=child(roots[key],s['path'])
            if f not in cache:
                cache[f]=stamp(f)
            if (int(s['bytes']),s['sha256'])!=cache[f]:
                fails.append(k+' file changed')
            counted[key]+=1
        except (OSError,ValueError) as e:
            fails.append(k+' '+str(e))
    expect(not fails,'catalog mismatch '+repr(fails[:12]))
    print('catalog rows checked',dict(counted),'external skipped',dict(skipped))
    return ids

def validate_links(ids):
    listed=records('issues/cases.csv')
    tests=records('templates/acceptance.csv')
    for rows,k in [(listed,'编号'),(tests,'id')]:
        expect(len(rows)==len({r[k] for r in rows})>0,'IDs in '+k)
    for x in listed:
        expect(all(v.strip() for v in x.values()),'empty case '+x['编号'])
        expect(set(x['来源'].split())<=ids,'unknown source in '+x['编号'])
    docs={f.relative_to(BASE).as_posix() for f in BASE.rglob('*.md') if '.git' not in f.relative_to(BASE).parts}
    for name in docs:
        t=(BASE/name).read_text(encoding='utf8')
        expect(set(re.findall('〔([A-Z][0-9]+)〕',t))<=ids,'citation '+name)
        for loc in re.findall(r'\]\(([^)\n]+)\)',t):
            if not loc.startswith(('https://','http://','#')):
                child(BASE,(Path(name).parent/loc.split('#',1)[0]).as_posix())
    text=(BASE/'site/data.js').read_text(encoding='utf8')
    expect(text.startswith('window.BOOK=') and text.endswith(';\n'),'site payload')
    site=json.loads(text[12:-2])
    expect(set(site['docs'])=={f[:-3] for f in docs if not f.startswith('templates/project/')},'site chapters')
    expect(site['case']=={r['编号']:r for r in listed} and site['test']=={r['id']:r for r in tests},'site cases')
    expect(site['source']=={r['id']:r for r in records('evidence/catalog.csv')},'site evidence')
    print('documents',len(site['docs']),'cases',len(listed),'acceptance rows',len(tests),'OK')
    return site

def verify_aisles(site, project=None):
    import walk
    sample = BASE/'examples/aisle'
    demo = {k:walk.check(sample/(k+'.cfg'),sample/'people.cfg') for k in ('flow','trap')}
    expect(demo==site['aisle']==load('evidence/aisle-demo.json'), 'aisle data')
    normal = demo['flow']
    reverse = demo['trap']
    expect(not normal['review'] and reverse['summary']['no_entry']==1
           and reverse['summary']['no_exit']==2,'aisle controls')
    expect(normal['points']==reverse['points'] and [i for i,(a,b) in
           enumerate(zip(normal['links'],reverse['links'],strict=True)) if a!=b]==[2],
           'aisle link difference')
    rows = records('evidence/aisle-fleet.csv')
    cars = {Path(x['entry']).name:x for x in site['fleet']}
    expect(set(cars)=={r['bus'] for r in rows} and len(rows)==7,'fleet scope')
    for r in rows:
        car = cars[r['bus']]
        expect(car['sha256']==r['bus_sha256'] and car['path_points']==r['points'] and
               int(car['passpos'])==int(r['seated'])+int(r['standing']),r['bus']+' passenger total')
        if project is not None:
            bus=child(project,'R06/Package/'+car['entry'])
            lines=bus.read_text(encoding='utf-8-sig').splitlines()
            paths,cabin=[lines[lines.index('['+k+']')+1].replace('\\','/') for k in ['paths','passengercabin']]
            expect((paths,cabin)==(r['paths'],r['cabin']) and stamp(bus)[1]==r['bus_sha256'],
                   r['bus']+' passenger sources')
            roots=project/'R06/Package'
            paths,cabin=[child(roots,(bus.parent.relative_to(roots.resolve())/k).as_posix()) for k in (paths,cabin)]
            result=walk.check(paths,cabin)
            ids='|'.join(str(x['file_index']) for x in result['places'] if x['variables'])
            expect(ids==r['switched_files'] and all(r[key]==result[key] for key in ['paths_sha256','cabin_sha256'])
                   and all(str(v)==r[k] for k,v in result['summary'].items()),'passenger scan '+r['bus'])
    print('aisle direction and passenger totals OK,', '7 external scans' if project else 'inputs archived only')


def replay(site, project=None):
    # Imports occur only on request, from the already-checked tools folder.
    sys.path.insert(0,str(BASE/'tools'))
    import find,observe,road,mix,o3d,trace
    import evf_replay
    expect(evf_replay.compute()==site['evf'],'NJL6108EVF offline replay')
    print('NJL6108EVF archived passenger, axle, audio and release checks OK')
    verify_aisles(site,project)
    queries=records('issues/queries.csv')
    for row in queries:
        hits=find.search(row['query'],row['scope'],1)
        expect(hits and hits[0]['code'].startswith(row['expected_prefix']),'search '+row['query'])
    fields='kind code title tags text path line'.split()
    expect([[r[k] for k in fields] for r in find.catalog()]==site['index'],'site text index out of sync')
    print('search',len(queries),'OK')
    rig=BASE/'examples/Lab'
    for key,digest in load('examples/bench-replace.json').items():
        expect(stamp(child(rig,key))[1]==digest,'old digest '+key)
    pieces=[o3d.scan(p) for p in sorted((rig/'Vehicles/Bench/Model').glob('*.o3d'))]
    expect(len(pieces)==4 and sum(s['triangles'] for s in pieces)==288,'fixture')
    observed=0
    for f,r,n in [('n0490.csv','k9b-r06-rules',164),('signals/variables.csv','signals/rules',53),
                  ('reversed/variables.csv','signals/rules',53)]:
        got=observe.compare(records('examples/'+r+'.csv'),records('evidence/live/'+f))
        expect(len(got)==n and all(x['ok'] for x in got),'ranges '+f)
        observed+=n
    a,b=[load('evidence/live/'+k+'/check.json') for k in ['signals','reversed']]
    fa,fb=[s['input']['files'] for s in [a,b]]
    expect(fa.keys()==fb.keys() and [k for k in fa if fa[k]!=fb[k]]==['Vehicles/Bench/Model/Indicator.o3d'],'signal variants')
    for suffix,r,want in [('signals',a,True),('reversed',b,False)]:
        expect(len(r['frames'])==8 and r['ok'] is want,suffix)
        for key,row in r['frames'].items():
            path=BASE/'evidence/live'/suffix/('au_.png' if key=='aux' else key+'.png')
            expect(row['ok'] is want and stamp(path)[1]==row['sha256'] and row['lamp']==row['expected_lamp'],key+' lamp/shape')
    print('states and text',observed,'OK, 16 screenshot digests match archived positive/negative decisions (no pixel decode)')
    live='evidence/live/'
    path=live+'straight/session/'
    text='\n'.join((BASE/path/name).read_text(encoding='utf8') for name in ['engine.log','stderr.log'])
    got=road.pivot(load(live+'straight/cues.json'),road.data(BASE/path/'variables.csv'),text)
    def tostring(rows):
        return [{k:str(v) for k,v in r.items()} for r in rows]
    expect(tostring(got)==records(live+'drive.csv')==site['speed'],'drive')
    for key in ['doors','short']:
        fname=live+'audio/'+key
        frames,voices=mix.voices(BASE/(fname+'.txt'))
        expect(tostring(voices)==records(fname+'.csv'),'voices '+key)
        expect(frames==load(live+'audio/results.json')[key]['outcome']['wav']['frames'],'sample count '+key)
    rolling=BASE/live/'rolling'
    sys.path.insert(0,str(BASE/'examples/rolling'))
    from check import compare,read
    compare(rolling/'connected',rolling/'cut',rolling/'speed')
    for run in ['connected','cut','speed']:
        raw=read(rolling/run)[2]
        expect(tostring(raw)==site['rolling'][run]==records(live+'rolling/'+run+'/read.csv'),run+' sample mismatch')
    expect(site['voices']==records(live+'audio/short.csv') and site['perf']==records('evidence/frame-recheck.csv')
           and site['fleet']==records('evidence/fleet-recheck.csv'),'site evidence out of sync')
    print('rolling fixture: 3 runs, 75 batches, delivery and guard OK')
    env=trace.measure(BASE/'evidence/perf01-timestamps.csv',22.5,32.5)
    x=site['perf'][0]
    expect((env['intervals'],round(env['fps'],3),round(env['p99_ms'],3))==
           (int(x['intervals']),float(x['fps']),float(x['p99_ms'])),'frame timing')
    print('drive samples',len(got),'two mixer timelines and perf01 OK')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--project',type=Path,help='optional Project-K9B root')
    ap.add_argument('--engine-root',type=Path,help='optional installation root, checks listed license')
    ap.add_argument('--replay',action='store_true',help='also check searchable items and recompute archived samples')
    args=ap.parse_args()
    try:
        manifest()
        book=validate_links(sources(args.project,args.engine_root))
        if args.replay:
            replay(book,args.project)
    except (OSError,ValueError,KeyError,TypeError,IndexError,ImportError) as ex:
        print('NOT VERIFIED:',ex,file=sys.stderr)
        sys.exit(2)
