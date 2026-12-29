"""Regenerate the file:// reader from local, reviewed content (Python-Markdown 3.8)."""
from pathlib import Path
import html
import json
import posixpath
import re
import shutil
import subprocess
import sys

import markdown

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'tools'))
from find import catalog, rows


def read_json(f):
    return json.loads((ROOT/f).read_text(encoding='utf-8-sig'))

def make():
    blocks=list(catalog())
    docs={}
    sources={row['id']:row for row in rows('evidence/catalog.csv')}
    cases={row['编号']:row for row in rows('issues/cases.csv')}
    tests={row['id']:row for row in rows('templates/acceptance.csv')}
    for block in blocks:
        if not block['path'].endswith('.md'):
            continue
        key,num=block['code'].rsplit('#',1)
        parent=posixpath.dirname(block['path'])
        content=block['text']
        if key not in docs:
            docs[key]=dict(title=block['title'],path=block['path'],kind=block['kind'],sections=[])
        def fixref(m):
            url=html.unescape(m[1])
            if url.startswith('https://'):
                return 'href="'+m[1]+'" target="_blank" rel="noreferrer"'
            url=posixpath.normpath(posixpath.join(parent,url))
            if url=='index.html':
                return 'href="#/"'
            if not (ROOT/url).is_file() or not (ROOT/url).resolve().is_relative_to(ROOT):
                raise ValueError((key,url))
            if url.endswith('.md'):
                return 'href="#/'+url[:-3]+'"'
            return 'href="'+html.escape(url,quote=True)+'" target="_blank" rel="noopener"'
        # Link sources outside fenced code. Markdown inputs must be trusted local files.
        h=markdown.markdown(content,extensions=['fenced_code','tables','sane_lists'])
        h=re.sub(r'href="([^"]+)"',fixref,h)
        def picture(m):
            url=posixpath.normpath(posixpath.join(parent,html.unescape(m[1])))
            image=ROOT/url
            if (not image.is_file() or not image.resolve().is_relative_to(ROOT)
                or image.suffix.lower() not in {'.png','.jpg','.webp','.jpeg'}):
                raise ValueError((key,url))
            return 'src="'+html.escape(url,quote=True)+'" loading="lazy"'
        h=re.sub(r'src="([^"]+)"',picture,h)
        def enrich(text):
            def cite(m):
                k=m[1]; assert k in sources, (key,k)
                return '<button type="button" data-ref="'+k+'" class="cite" title="'+html.escape(sources[k]['use'],quote=True)+'">'+k+'</button>'
            def case(m):
                k=m[0]
                return ('<a class="casecode" href="#/cases/'+k+'">'+k+'</a>') if k in cases else k
            text=re.sub(r'(?<![A-Za-z0-9_.])F\d\d(?![A-Za-z0-9.])',case,text)
            return re.sub(r'〔([A-Z]\d{2})〕',cite,text)
        h=''.join(s if j%2 else enrich(s) for j,s in enumerate(re.split(r'(<pre>.*?</pre>|<code>.*?</code>|<a .*?</a>|<[^>]+>)',h,flags=re.S)))
        h=h.replace('<table>', '<div class="scrollbox" tabindex="0"><table>').replace('</table>', '</table></div>')
        h=re.sub(r'<pre><code(.*?)>(.*?)</code></pre>',r'<div class="snippet"><button class="copy" data-copy>复制</button><pre tabindex="0"><code\1>\2</code></pre></div>',h,flags=re.S)
        line=(ROOT/block['path']).read_text(encoding='utf-8-sig').splitlines()[block['line']-1]
        assert line.startswith('#') and '## ' not in h[:3], (key,line)
        docs[key]['sections'].append(dict(n=int(num),depth=min(3,len(line)-len(line.lstrip('#'))),title=block['title'],html=h))
    proof=read_json('evidence/live/signals/check.json')
    counter=read_json('evidence/live/reversed/check.json')
    for key,doc in docs.items():
        assert [s['n'] for s in doc['sections']]==list(range(1,len(doc['sections'])+1)), key
        for a in doc['sections']:
            for link in re.findall('href="#/([^"]+)"',a['html']):
                assert link in docs or link.split('/')[-1] in cases,link
    data=dict(evf=read_json('evidence/evf-view.json'),docs=docs,source=sources,case=cases,test=tests,terms=read_json('issues/terms.json'),
        index=[[s[x] for x in ['kind','code','title','tags','text','path','line']] for s in blocks],
        aisle=read_json('evidence/aisle-demo.json'),
        rolling={k:rows('evidence/live/rolling/'+k+'/read.csv') for k in ['connected','cut','speed']},
        speed=rows('evidence/live/drive.csv'),perf=rows('evidence/frame-recheck.csv'),
        voices=rows('evidence/live/audio/short.csv'),fleet=rows('evidence/fleet-recheck.csv'),
        panels={k:[v['expected'],counter['frames'][k]['read']] for k,v in proof['frames'].items()})
    t='window.BOOK='+json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</script','<\\/script')+';\n'
    (HERE/'data.js').write_text(t,encoding='utf8',newline='\n')
    # An invalid figure helper breaks every chapter, even with a valid index.
    node=shutil.which('node')
    if node:
        for script in sorted(HERE.glob('*.js')):
            subprocess.run([node,'--check',str(script)],check=True)
        print('reader JavaScript syntax OK')
    else:
        print('Node.js unavailable, reader JavaScript syntax not checked')
    print(len(docs),'documents,',len(blocks),'searchable items,',len(t.encode()),'bytes')
if __name__=='__main__':
    make()
