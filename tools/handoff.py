"""Materialize a candidate's variant × acceptance ledger. Inspect records only.
No test execution, no approval of rights, quality or applicability.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from workshop import inventory, newdir, dump, HOME


def table(path, idcol=None, required=()):
    with path.open(encoding='utf-8-sig',newline='') as h:
        reader=csv.DictReader(h)
        fields=reader.fieldnames or []
        if len(set(fields))!=len(fields) or not set(required).issubset(fields) or (idcol and idcol not in fields):
            raise ValueError('Missing or repeated columns: '+str(path))
        rows=[]
        for i,row in enumerate(reader,2):
            if None in row or None in row.values():
                raise ValueError(f'{path}:{i} wrong number of columns')
            rows.append({k:v.strip() for k,v in row.items()})
    if idcol:
        result={r[idcol]:r for r in rows}
        if '' in result or len(rows)!=len(result):
            raise ValueError(f'{path} duplicate or empty {idcol}')
        return result
    return fields,rows


def save(path,fields,rows):
    with path.open('x',encoding='utf-8-sig',newline='') as h:
        w=csv.DictWriter(h,fields)
        w.writeheader()
        w.writerows(rows)


def definition(project,content=None):
    variants=table(project/'variants.csv','key',['bus'])
    tests=table(project/'acceptance.csv','id',['检查项','默认优先级','验证方式','判据'])
    if not variants or not tests:
        raise ValueError('Empty variants or tests')
    for k,row in variants.items():
        b=row['bus']
        if not b.startswith('Vehicles/') or not b.lower().endswith('.bus') or '\\' in b or '..' in b.split('/'):
            raise ValueError('Use Vehicles/.../*.bus in variants.csv: '+k)
    actual=inventory(content or project/'content',True)
    buses={f for f in actual if f.lower().endswith('.bus')}
    specified={row['bus'] for row in variants.values()}
    if buses!=specified:
        raise ValueError('Entry matrix differs from actual .bus files: '+str(sorted(buses^specified)))
    expected={(key,t) for key in variants for t in tests}
    hashed=lambda obj:hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    return tests,expected,actual,dict(content_id=hashed(actual),scope_id=hashed([variants,tests]),
                                      variants=len(variants),tests=len(tests),files=len(actual))


def plan(project,folder,previous=None,content=None):
    tests,expected,actual,stamp=definition(project,content)
    fields,_=table(project/'acceptance.csv')
    deps=['成品路径','sha256','来源ID','用途','许可范围','依据与署名','处置','替代方案']
    old=table(previous or (project/'dependencies.csv'),'成品路径',deps)
    items=[]
    for f,meta in actual.items():
        keep=old.get(f,{})
        if keep.get('sha256')!=meta['sha256']:
            keep={}
        items.append({k:keep.get(k,'') for k in deps}|{'成品路径':f,'sha256':meta['sha256']})
    rows=[]
    for key,t in sorted(expected):
        rows.append(tests[t]|{'key':key,'状态':'待测','运行编号':'','实测结论':'','限制或豁免依据':'','证据文件':''})
    folder=newdir(folder,project/'content',content or project/'content')
    save(folder/'matrix.csv',['key',*fields,'证据文件'],rows)
    save(folder/'dependencies.csv',deps,items)
    dump(folder/'stamp.json',stamp)
    print(json.dumps(stamp,ensure_ascii=False,indent=2))
    return stamp


def present(base,relative):
    base=base.resolve()
    path=Path(relative)
    if not relative or '..' in path.parts or path.drive or path.root or ':' in relative:
        return False
    target=(base/path).resolve()
    return target.is_relative_to(base) and target.is_file() and target.stat().st_size>0


def check(project,folder,public=False,content=None):
    tests,expected,actual,stamp=definition(project,content)
    recorded=json.loads((folder/'stamp.json').read_text(encoding='utf-8-sig'))
    runs=table(project/'runs.csv','id',['build_hash','engine_hash','结论'])
    refs=table(project/'sources.csv','id',['资产或事实','许可范围','权利依据'])
    deps=table(folder/'dependencies.csv','成品路径',['sha256','来源ID','用途','许可范围','依据与署名','处置'])
    _,rows=table(folder/'matrix.csv',required=['key','id','状态','运行编号','实测结论','限制或豁免依据','证据文件'])
    findings=[]
    def flag(ident,reason):
        findings.append([ident,reason])
    if recorded!=stamp:
        flag('candidate','候选内容或母表变化，重新计划并核对可继承的证据')
    for f in sorted(set(actual)^set(deps)):
        flag(f,'来源清单和实际文件集合不符')
    for f,row in deps.items():
        if actual.get(f,{}).get('sha256')!=row['sha256']:
            flag(f,'文件指纹不符')
        if row['处置'] not in (['可分发'] if public else ['仅本地','可分发']):
            flag(f,'处置待核或不符交付目标')
        if not all(row[k] for k in ['用途','许可范围','依据与署名']):
            flag(f,'用途、许可或依据缺项')
        for key in row['来源ID'].split('|'):
            info=refs.get(key.strip(),{})
            if not all(info.get(k,'') not in ('','待核','待录入') for k in ['权利依据','许可范围','资产或事实']):
                flag(f,'来源不存在或待核 '+key)
            elif public and info['许可范围'] in ('不随包','仅本地','私用','待核'):
                flag(f,'来源被标为不可随包 '+key)
    counts=Counter()
    seen=set()
    for r in rows:
        pair=(r['key'],r['id'])
        label='/'.join(pair)
        if pair in seen or pair not in expected:
            flag(label,'重复或非计划记录')
            continue
        seen.add(pair)
        test=tests[pair[1]]
        if any(r.get(k)!=v for k,v in test.items() if k not in ('状态','运行编号','实测结论','限制或豁免依据')):
            flag(label,'用例或优先级与母表不符')
        status=r['状态']
        counts[status]+=1
        if status=='不适用':
            if not r['限制或豁免依据']:
                flag(label,'不适用缺少理由')
            continue
        if status!='通过':
            flag(label,test['默认优先级']+' '+(status or '状态空缺'))
            continue
        run=runs.get(r['运行编号'],{})
        if not run.get('结论') or not run.get('build_hash') or not r['实测结论']:
            flag(label,'运行记录、指纹或结论缺失')
        if test['验证方式']=='实机' and not run.get('engine_hash'):
            flag(label,'缺少实机引擎指纹')
        if run.get('build_hash')!=stamp['content_id'] and not r['限制或豁免依据']:
            flag(label,'引用其他候选，需写明继承理由')
        if not present(project,r['证据文件']):
            flag(label,'工程内证据缺失、为空或路径错误')
    for pair in sorted(expected-seen):
        flag('/'.join(pair),'缺测，记录被移除')
    return dict(**stamp,scope='public' if public else 'local',counts=dict(counts),
                planned=len(expected),issues=len(findings),findings=findings)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='mode',required=True)
    for mode in ['plan','check']:
        p=sub.add_parser(mode)
        p.add_argument('project',type=Path)
        p.add_argument('folder',type=Path)
        p.add_argument('--content',type=Path,help='assembled candidate tree instead of project/content')
        if mode=='plan':
            p.add_argument('--reuse',type=Path,help='previous dependencies.csv, identical path+hash only')
        else:
            p.add_argument('--public',action='store_true')
            p.add_argument('--out',type=Path)
    a=parser.parse_args()
    if a.mode=='plan':
        plan(a.project,a.folder,a.reuse,a.content)
    else:
        result=check(a.project,a.folder,a.public,a.content)
        if a.out:
            if a.out.resolve().is_relative_to(HOME) or a.out.resolve().is_relative_to((a.content or a.project/'content').resolve()):
                raise ValueError('write outside the kit and the candidate')
            with a.out.open('x',encoding='utf-8') as h:
                json.dump(result,h,indent=2,ensure_ascii=False)
        print(json.dumps({**result,'findings':result['findings'][:12]},ensure_ascii=False,indent=2))
        print('First 12 issues only on console. Inspect applicability and permission text by hand.')
        if result['issues']:
            sys.exit(2)


if __name__=='__main__':
    main()
