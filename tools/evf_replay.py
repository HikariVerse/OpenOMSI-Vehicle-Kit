"""Recompute the worked examples from portable tables, without the game or either bus."""
from collections import Counter
from pathlib import Path
import csv
import json
import re

EVF=Path(__file__).resolve().parents[1]/'evidence/evf'
def data(name):
    return json.loads((EVF/name).read_text(encoding='utf-8-sig'))
def rows(name):
    with (EVF/name).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def check(condition,where):
    if not condition:
        raise ValueError('Fixture mismatch: '+where)

def compute():
    groups=data('G223.json')
    check(len(groups)==14 and all(v['checked'] and all(v['checked'].values()) for v in groups.values()),'G223')
    pax={}
    for body in ('B1','B2'):
        for name,expected in [('idle',(0,0)),('blank',(0,0)),('select',(6,6)),('duty',(6,6)),('reset',(6,0))]:
            k=body+'_platform_'+name
            v=groups[k]
            check(v['waiting']==6 and v['last']['PAX_Entry0_Open']==1 and (v['approach'],v['board'])==expected,k)
            pax[k]=[v['initial']['target_index_int'],v['last']['target_index_int'],v['approach'],v['board']]
    roads={}
    keys=['jointslow','joint','jointfast']
    for group in ('G256','G257'):
        a={r['场景']:r for r in rows('G256-G257.csv') if r['组别']==group and r['车辆']=='B1' and r['车内人数']=='0'}
        roads[group]=[[float(a[k]['左前过缝_kmh']),float(a[k]['全段最低轮载_N']),int(a[k]['左前零轮载帧'])] for k in keys]
    corrected=data('G258.json')['results']['B1']['joint']['detail']
    roads['G258']=[]
    for k in keys:
        row=corrected[k]
        fl=next(w for w in row['wheels'] if w['wheel']=='FL')
        roads['G258'].append([fl['speed_kmh'],row['min_wheel_N'],fl['off_ticks']])
    for group,expected in zip(roads,([0,0,0],[1,0,4],[0,0,0]),strict=True):
        check([v[0] for v in roads[group]]==[12.2,18.6,29.2] and [v[2] for v in roads[group]]==expected,group)
    sfx=rows('sfx-reproduction-rc1.csv')
    check(len({x['WAV'] for x in sfx})==len(sfx)==169,'SFX count')
    for x in sfx:
        h=x['rebuilt_sha256']
        check(re.fullmatch('[0-9a-f]{64}',h) and h==x['Player_zip_sha256_per_file']==x['Personal_zip_sha256_per_file'],x['WAV'])
    sound=Counter(r['generation'] for r in sfx)
    check(sorted(sound.values())==[3,13,153],'SFX generators')
    proof=data('copy-proof.json')
    check(sum(proof['patch_install'].values())==60 and proof['installation_files']==2111,'package inventory')
    for row in data('build-proof.json')['identical_to_player']:
        check(row['manifest']==proof['public_manifest'],'public content')
    for edition,tests in data('common-behavior.json').items():
        for batch in ['B1','B2']:
            x=tests[batch+'_mute']
            check(x['resume']>x['cut']==2.25 and set(x['warnings'])=={'door_f_tone.wav','door_r_tone.wav'},edition+batch)
    return dict(passengers=pax,wheels=roads,sfx=dict(sound),shared_install_files=proof['installation_files']-sum(proof['patch_install'].values()))

if __name__=='__main__':
    print(json.dumps(compute(),ensure_ascii=False))
