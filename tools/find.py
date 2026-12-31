"""Search without a server or vectors. One answer is a symptom, evidence item,
test row or heading-delimited section; no engine or Python package is required.
"""
import argparse
import csv
import json
import re
import unicodedata
from pathlib import Path

HOME=Path(__file__).resolve().parents[1]


def normal(value):
    return ' '.join(unicodedata.normalize('NFKC',value).casefold().split())


def rows(path):
    with (HOME/path).open(encoding='utf-8-sig',newline='') as h:
        return list(csv.DictReader(h))


def section(kind,code,title,path,text,tags='',line=1):
    return dict(kind=kind,code=code,title=title,path=path,line=line,tags=tags,text=text.strip())


def catalog():
    for name in ['README.md','NOTICE.md','README.en.md','LICENSING.md','LICENSE-DOCS.md','showcase/RIGHTS.md','CONTRIBUTING.md']:
        if (HOME/name).exists():
            yield from chapters(HOME/name,'start')
    for kind in ('start','agent','manual','review','examples','templates','issues','tools','evidence'):
        for f in sorted((HOME/kind).glob('*.md'), key=lambda f: (f.name.casefold(), f.name)):
            yield from chapters(f,kind)
    for i,row in enumerate(rows('issues/cases.csv'),2):
        body='\n'.join(k+'  '+row[k] for k in ('判定','适用','初判','原因或边界','如何定位','处理','如何预防','验证','来源'))
        yield section('case',row['编号'],row['现象'],'issues/cases.csv',body,row['类别']+' '+row['关键词'],i)
    for i,row in enumerate(rows('templates/acceptance.csv'),2):
        body='\n'.join(k+'  '+row[k] for k in ('验证方式','默认优先级','前提','操作','判据','证据'))
        yield section('test',row['id'],row['检查项'],'templates/acceptance.csv',body,row['类别'],i)
    if (HOME/'evidence/catalog.csv').exists():
        for i,row in enumerate(rows('evidence/catalog.csv'),2):
            yield section('source',row['id'],row['use'],'evidence/catalog.csv',
                          row['root']+'/'+row['path']+'\n'+row['locator']+'\n'+row['sha256'],
                          row['path'],i)


def chapters(f,kind):
    path=f.relative_to(HOME).as_posix()
    topics=json.loads((HOME/'issues/topics.json').read_text(encoding='utf-8')) if kind=='manual' else {}
    def relevant(title):
        return ' '.join(t for h,t in topics.items() if h in title)
    code=path.removesuffix('.md')
    local=0
    title=''
    block=[]
    start=1
    fence=False
    for i,line in enumerate(f.read_text(encoding='utf-8-sig').splitlines(),1):
        if line.startswith(chr(96)*3):
            fence=not fence
        if not fence and re.match(r'^#{1,3} ',line):
            if title:
                yield section(kind,code+'#'+str(local),title,path,'\n'.join(block),relevant(title),line=start)
            local+=1
            title=line.lstrip('# ')
            block=[]
            start=i
        else:
            block.append(line)
    if title:
        yield section(kind,code+'#'+str(local),title,path,'\n'.join(block),relevant(title),line=start)


def query_parts(query):
    q=normal(query).strip('〔〕')
    keys=list(dict.fromkeys(q.split()))
    terms=json.loads((HOME/'issues/terms.json').read_text(encoding='utf-8'))
    groups=[[normal(w) for w in group] for group in terms if any(normal(w) in q for w in group)]
    grams=set(re.findall(r'(?=([\u3400-\u9fff]{2}))',q))
    nums=set(re.findall(r'\d{2,}',q))
    return q,keys,groups,grams,nums


def rank(row,parts):
    q,keys,groups,grams,nums=parts
    if normal(row['code'])==q:
        return 10000
    title=normal(row['title'])
    label=title+' '+normal(row['tags'])
    text=label+' '+normal(row['text'])
    n=0
    for k in keys:
        if k in title: n+=34
        elif k in label: n+=23
        elif k in text: n+=11+min(6,text.count(k)-1)
    if q in label: n+=12
    for g in groups:
        if any(k in label for k in g): n+=7
        elif any(k in text for k in g): n+=2
    n+=sum(3 if g in label else 1 if g in text else 0 for g in grams)
    n+=sum(8 if g in label else 1 if g in text else 0 for g in nums)
    if normal(row['code']).startswith(q+'#'):n+=100
    return n+3 if n and row['kind']=='case' else n


def search(query,scope='all',limit=6):
    parts=query_parts(query)
    values=[]
    for row in catalog():
        if scope not in ('all',row['kind']):
            continue
        score=rank(row,parts)
        if score>0:
            values.append(row|dict(score=score))
    if any(x['score']==10000 for x in values):
        return [x for x in values if x['score']==10000]
    return sorted(values,key=lambda x:-x['score'])[:limit]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('q',nargs='+')
    p.add_argument('--scope',choices=['all','case','source','test','manual','agent','review','start','tools','examples','templates','issues','evidence'],default='all')
    p.add_argument('--limit',type=int,default=6)
    p.add_argument('--json',action='store_true')
    p.add_argument('--full',action='store_true')
    a=p.parse_args()
    q=' '.join(a.q).strip()
    if not q or not 1<=a.limit<=100:
        p.error('enter a query and a limit from 1 to 100')
    result=search(q,a.scope,a.limit)
    if a.json:
        print(json.dumps(result,ensure_ascii=False,indent=2))
    else:
        for row in result:
            print(f"[{row['code']}] {row['title']}  {row['path']}:{row['line']}")
            if row['text'] and (a.full or row['score']==10000):
                print(row['text']+'\n')
        if not result:
            print('未命中。请换较短的现象、配置字段或故障号。')
    if not result:
        raise SystemExit(1)


if __name__=='__main__':
    main()
