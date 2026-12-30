'use strict';
const B=window.BOOK, D=B.docs, by=s=>document.getElementById(s), one=(s,r=document)=>r.querySelector(s), many=(s,r=document)=>Array.from(r.querySelectorAll(s));
const main=by('main'), menu=by('menu'), finder=by('finder'), ref=by('ref'), photo=by('photo'), Q=by('q');
const esc=s=>String(s??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
const count=o=>Object.keys(o).length, fmt=n=>Number(n).toLocaleString('en-US'), norm=s=>s.normalize('NFKC').toLowerCase().trim().replace(/\s+/g,' ');
const A=(k,t,c='')=>`<a href="#/${k}" class="${c}">${esc(t)}</a>`;
const arrow='<span aria-hidden="true" class="arrow">↗</span>';
const src=k=>`<button class="cite" data-ref="${k}" title="${esc(B.source[k].use)}">${k}</button>`;
const arrowLink=(k,t,c='')=>`<a href="#/${k}" class="${c}">${esc(t)}${arrow}</a>`;
const groupKeys=k=>Object.keys(D).filter(x=>x.startsWith(k+'/')).sort();
const paths={review:groupKeys('review'),manual:groupKeys('manual'),agent:groupKeys('agent'),start:['start/README','start/prompt','start/handoff','start/changes','start/map'],library:['evidence/evf','examples/README','tools/README','templates/README','issues/README','evidence/README','evidence/pictures','NOTICE','README','README.en','LICENSING','LICENSE-DOCS','showcase/RIGHTS','CONTRIBUTING']};
const groups={review:'开发复盘',manual:'技术手册',agent:'Agent 手册',start:'开工包',library:'工具与证据',cases:'故障库',checks:'验收清单',sources:'出处索引'};
const part=k=>Object.keys(paths).find(v=>paths[v].includes(k))||k.split('/')[0];
const labels={
 'evidence/evf':'创维证据与复算','start/prompt':'三行开工提示词','start/README':'新项目的第一小时','start/handoff':'交接演练与边界',
 'examples/README':'校准台八个练习','tools/README':'工具命令与限制','templates/README':'工程模板与记录','issues/README':'故障检索方法','evidence/pictures':'36 幅历史画面索引','evidence/README':'实测与复算','start/map':'完整阅读路线','start/changes':'生产源码对照表','README.en':'English','LICENSING':'授权范围','LICENSE-DOCS':'文档与教学授权','showcase/RIGHTS':'展示素材声明','CONTRIBUTING':'参与贡献','README':'总索引','NOTICE':'来源与使用边界'};
[['review',['立项与白车身','七车装配与返工','性能与功能回归','R06 交付与遗留','创维双批次平台','试驾问题与返修','长停、过缝与声音']],
 ['manual',['加载与运行机制','尺寸、底盘与车身','客室与驾驶台','导出、UV 与转轴','脚本与上电','门控与动画','电显与乘客','物理与驾驶','触发与混音','雨、灯与吊环','涂装与选配','测试与验收','来源与授权','存储治理与复原','独立构建与覆盖安装','曲面与零件构造','材质与增量总装','门机、客流与声源','采集与性能归因','原文、K++ 与 RD24','IBIS 设线与跟班','B7/B8 报站与退条','双雨刮、雨膜与雨声','仪表与切车重绘','动态车牌与喷字','驾驶室与两批车交付']],
 ['agent',['开工前调查','从建模到装配','定位与调试','断点恢复','发布与签收','双项目全流程']]].forEach(([k,a])=>{paths[k].forEach((x,i)=>labels[x]=String(i+1).padStart(2,'0')+'　'+a[i])});
const navLinks=[['','首页'],['review','开发复盘'],['manual','技术手册'],['agent','Agent 手册'],['cases','故障库'],['library','工具与证据']];
const tasks=[
 ['新车开工','start/prompt','复制开工提示词','用三行输入建立项目，先核车型、工具和来源。',['start/README','agent/06-workflow','templates/README','start/handoff']],
 ['模型入库','examples/README','在游戏里点亮校准台','从一个集合开始，验证坐标、材质、转轴与脚本。',['manual/02-proportions','manual/04-export','tools/README','manual/05-script']],
 ['试驾排错','cases','按症状检索','用最少的改动区分几种可能。先看一条真实的失败记录。',['agent/03-triage','manual/06-doors','manual/08-physics','manual/09-sound']],
 ['测试交付','checks','查验收条件','按车、按版本和运行编号回查证据，保留尚未验证的部分。',['manual/12-testing','manual/14-storage','manual/15-release','agent/05-release']]
];
function routePlan(n){
 const [_,k,name,desc,more]=tasks[n];
 return `<div class="planbody"><div><h3>${arrowLink(k,name)}</h3><p>${desc}</p></div><div class="miniList">${more.map(x=>arrowLink(x,labels[x].replace(/^\d+　/,''))).join('')}</div></div>`;
}
function home(){
 return `<section class="hero"><div class="contained spread">
 <div class="landing"><div class="kicker"><b></b>OPENOMSI　/　车辆 Mod 开发指南</div>
 <h1>一辆公交车，<br>从照片到<span>运营</span></h1>
 <p>从 K9B 的七种配置，到创维 NJL6108EVF 的两批车。用实测记录、对照画面和离线工具，走一遍建模、导入、试驾与交付。</p>
 <div class="actions">${arrowLink('start/changes','生产源码','solid')}${arrowLink('review','双车复盘','lined')}${arrowLink('start/prompt','新车型开工','lined')}</div>
 </div>
 <figure class="herofig">${bodyFigure()}
 <figcaption><div class="choices"><button data-layer="0" aria-pressed="true">整车</button><button data-layer="1" aria-pressed="false">四柜布局</button></div><span>纵向尺寸据 R01，轮廓示意 ${src('A10')}</span></figcaption>
 </figure></div></section>
 <section class="contained routes"><div class="routeheader"><div class="kicker"><b></b>WORKFLOW</div><h2>按任务开始</h2></div>
 <div><div class="tabs">${tasks.map(([x],i)=>`<button data-path="${i}" aria-pressed="${!i}">${x}</button>`).join('')}</div>
 <div id="plan">${routePlan(0)}</div></div></section>
 <section class="evfBand"><div class="contained evfGrid">
 <div><div class="kicker"><b></b>CASE 02　/　NJL6108EVF</div><h2>后门向后移了 750 mm</h2>
 <p>先盯住后轮，再切换两批车。门口、侧窗、翻座和扶手要一起改。看看一条中缝怎样影响整辆车。</p>
 <div class="choices"><button data-evf="0" aria-pressed="true">第一批</button><button data-evf="1" aria-pressed="false">第二批</button></div>
 <p id="evfFacts" aria-live="polite">门区靠前 · 24 个固定座</p>
 <div class="miniList">${arrowLink('agent/06-workflow','双项目开发流程')}${arrowLink('evidence/evf','创维实测与复算')}</div></div>
 <figure><button class="shot" id="evfShot" data-title="创维第一批" data-img="showcase/B1_profile.png"><img src="showcase/B1_profile.png" width="1600" height="900" alt="创维第一批右侧车身"><span>↗</span></button><figcaption>OpenOMSI 离屏画面 · 去标候选展示图</figcaption></figure></div></section>
 <section class="dark"><div class="contained demo"><div class="kicker"><b></b>FIELD TEST　/　实机对照</div>
 <h2>53 个读数都对，屏幕为什么是空的？</h2><p>两次运行只改了显示面两个三角形的绕序。换个状态，观察文字和灯色，点击画面可查看原图。</p>
 ${panelView()}<div class="actions">${arrowLink('examples/README@5','自己复做实验','ghost')}${arrowLink('cases/F61','查看 F61 定位过程','ghost')}</div></div></section>
 <section class="contained shelf"><div><div class="kicker"><b></b>FIELD GUIDE</div><h2>开发手册</h2><p>查一个具体问题，或沿一辆车的装配顺序往下读。</p>${arrowLink('README','查看总索引','uline')}</div>
 <div class="miniList">${paths.manual.map(k=>arrowLink(k,labels[k])).join('')}</div></section>
 <section class="contained infoBar">${[['cases',count(B.case)+' 条故障记录'],['checks',count(B.test)+' 项验收条件'],['sources',count(B.source)+' 条出处定位'],['start/handoff','交接演练']].map(([k,t])=>arrowLink(k,t)).join('')}</section>`;
}
function side(k){
 const g=part(k);
 return `<aside class="rail" aria-label="分册导航"><details open><summary>${groups[g]||'目录'}</summary>
 <nav>${(paths[g]||['cases','checks','sources']).map(x=>A(x,labels[x]||groups[x],x===k?'active':'')).join('')}</nav></details>
 <div class="others">${['start','review','manual','agent','library','cases','checks','sources'].filter(x=>x!==g&&(paths[g]||!['cases','checks','sources'].includes(x))).map(x=>A(x,groups[x])).join('')}</div></aside>`;
}
function directory(g){
 const more=g==='library'?['cases','checks','sources']:[], tops={review:'前四篇回看 K9B，后三篇追踪创维两批九个入口。',manual:'选择一章，从本车的证据读到跨车型的做法。',agent:'从一批参考图开始，逐步收敛到可验证的安装包。',library:'先在隔离目录试做，再用自己的素材替换。',start:'从三项输入开始，按需要读到下一个能验证的结果。'};
 return `<div class="contained board">${side(g)}<section class="listing"><div class="kicker"><b></b>OPENOMSI　/　车辆工坊</div><h1>${groups[g]}</h1><p>${tops[g]}</p>
 ${[...paths[g],...more].map((k,i)=>`<a href="#/${k}" class="directory"><span>${String(i+1).padStart(2,'0')}</span><div><b>${esc(D[k]?.title||groups[k])}</b><small>${D[k]?D[k].sections.filter(s=>s.depth===2).slice(0,3).map(s=>esc(s.title)).join('  /  '):'打开检索页'}</small></div>${arrow}</a>`).join('')}</section></div>`;
}
function textPage(key){
 const g=part(key),a=paths[g],i=a.indexOf(key),d=D[key];
 const nxt=a[i+1]||(g==='review'?'manual/01-runtime':g==='agent'?'checks':g==='manual'?'examples/README':g==='start'?'agent/01-investigate':'');
 const title=`<div class="breadcrumbs">${A(g,groups[g])}<span>/</span>${esc(labels[key])}</div>`;
 const pos=d.sections.filter(s=>s.depth===2);
 return `<div class="contained reading">${side(key)}
 <article class="content">${title}<h1 id="a1">${esc(d.title)}</h1>
 <div class="readmeta"><span>${pos.length?pos.length+' 节 · ':''}约 ${Math.ceil(d.sections.map(s=>s.html.replace(/<.*?>/g,'')).join('').length/400)} 分钟</span><a target="_blank" href="${d.path}" rel="noopener">Markdown ↗</a><button data-print>打印</button></div>
 ${d.sections.map(({n,depth,title,html})=>`<section class="piece">${n===1?'':`<h${depth} id="a${n}">${esc(title)}<a class="anchor" href="#/${key}@${n}" aria-label="本节链接">#</a></h${depth}>`}${insertFigure(key,title)}${html}</section>`).join('')}
 <div class="chapterEnd">${i>0?A(a[i-1],'← '+labels[a[i-1]]):A(g,'← '+groups[g])}${arrowLink(nxt,labels[nxt]||groups[nxt]||'首页')}</div></article>
 <aside class="toc"><div>本篇导航</div>${A(key+'@1','导读')}${pos.map(s=>A(key+'@'+s.n,s.title)).join('')}<button data-top>回顶部 ↑</button></aside></div>`;
}

const buckets={cases:'case',checks:'test',sources:'source'};
const catInfo={
 cases:['类别','现象','按症状筛选，进入条目查看初判、成因、操作和验收方法。','issues/cases.csv','issues/README'],
 checks:['类别','检查项','逐入口留证。这里展示空白判据，当前车型的状态应填写在自己的项目中。','templates/acceptance.csv','templates/README'],
 sources:['root','use','点击出处号可查看原路径、程序版本和文件指纹。只读原件未随书打包。','evidence/catalog.csv','evidence/README']
};
const kindNames={case:'故障',test:'验收',source:'出处',manual:'手册',review:'复盘',agent:'Agent',start:'开工',examples:'练习',tools:'工具',templates:'模板',issues:'故障索引',evidence:'复算'};
const index=B.index.map(([kind,code,name,tags,text,path,line])=>{
 const a=norm(name),b=a+' '+norm(tags),c=b+' '+norm(text);
 return {kind,code,name,text,path,line,a,b,c,exact:norm(code)}
});
const terms=B.terms.map(g=>g.map(norm));
function rankAll(raw,scope='all'){
 const q=norm(raw).replace(/^[〔〕]+|[〔〕]+$/g,''),ks=[...new Set(q.split(' '))];
 const gr=terms.filter(g=>g.some(k=>q.includes(k))),cn=[...new Set(Array.from(q.matchAll(/(?=([\u3400-\u9fff]{2}))/g),m=>m[1]))],num=[...new Set(q.match(/\d{2,}/g)||[])];
 if(!q)return [];
 const result=[];
 for(const doc of index){
  const {kind,exact,a,b,c}=doc;
  if(scope!=='all'&&scope!==kind)continue;
  if(q===exact)return [doc];
  let s=0;
  for(const k of ks)s+=a.includes(k)?34:b.includes(k)?23:c.includes(k)?11+Math.min(6,c.split(k).length-2):0;
  if(b.includes(q))s+=12;
  for(const g of gr)s+=g.some(k=>b.includes(k))?7:g.some(k=>c.includes(k))?2:0;
  for(const w of cn)s+=b.includes(w)?3:c.includes(w)?1:0;
  for(const w of num)s+=b.includes(w)?8:c.includes(w)?1:0;
  if(exact.startsWith(q+'#'))s+=100;
  if(s)result.push([s+(kind==='case'?3:0),doc])
 }
 return result.sort((a,b)=>b[0]-a[0]).map(a=>a[1]);
}
const filters={};
function catalog(group,id){
 const data=B[buckets[group]],g=groups[group],[filter,head,desc,csv,see]=catInfo[group];
 if(id&&data[id]) return entryPage(group,id);
 const f=filters[group]??={q:'',val:''},cats=[...new Set(Object.values(data).map(x=>x[filter]))];
 return `<div class="contained board">${side(group)}<section class="listing"><div class="kicker"><b></b>REFERENCE　/　${count(data)} 条</div><h1>${g}</h1>
 <p>${desc}　${A(see,'使用说明')}　<a href="${csv}" download>取用 CSV ↓</a></p>
 <div class="filters"><input id="filterQ" type="search" aria-label="筛选${g}" placeholder="输入症状、关键词或编号" value="${esc(f.q)}"><select id="filterOption" aria-label="筛选分组"><option value="">全部分组</option>${cats.map(x=>`<option ${x===f.val?'selected':''}>${esc(x)}</option>`).join('')}</select><button data-clear>重置</button></div><div id="listHeader" aria-live="polite"></div><div id="rows"></div></section></div>`;
}
function fill(group){
 const data=B[buckets[group]],[filter,head]=catInfo[group],f=filters[group];
 f.q=by('filterQ').value; f.val=by('filterOption').value;
 const keys=(f.q.trim()?rankAll(f.q,buckets[group]).map(k=>k.code):Object.keys(data)).filter(k=>!f.val||data[k][filter]===f.val);
 by('listHeader').textContent='匹配 '+keys.length+' / '+count(data)+' 条'+(f.q?'　·　按相关性排序':'');
 by('rows').innerHTML=keys.map(k=>{
 const x=data[k],suffix=group==='cases'?x['判定']:group==='checks'?x['默认优先级']+' · '+x['验证方式']:x['path'];
 return `<a class="record" href="#/${group}/${k}"><b>${k}</b><div><strong>${esc(x[head])}</strong><small>${esc(x[filter])}　/　${esc(suffix)}</small></div>${arrow}</a>`
 }).join('')||'<p>没有匹配条目。试着减少关键词、清除分组或搜索全书。</p>';
}
function refBody(k){
 const s=B.source[k],local=s.root==='Kit',url=s.path.split('/').map(encodeURIComponent).join('/');
 const pages=index.filter(x=>x.kind!=='source'&&(x.kind==='case'?x.text.split('来源').at(-1).split(/\s+/).includes(k):x.text.includes('〔'+k+'〕')));
 return `<div class="fields">
 <div><b>根目录　/　${s.root}</b><code>${esc(s.path)}</code><button data-copy>复制相对路径</button></div>
 <div><b>文件内定位</b>${esc(s.locator)}</div><div><b>大小与 SHA-256</b>${fmt(s.bytes)} 字节<code>${s.sha256}</code></div>
 ${s.commit?`<div><b>源码快照</b><code>${s.commit}</code><a href="${esc(s.upstream)}" target="_blank" rel="noreferrer">在上游核对 ↗</a></div>`:''}
 <div>${s.root==='OpenOMSI'?'在本机安装根查阅。':local?`<a target="_blank" rel="noopener" href="${url}">打开随书文件 ↗</a>`:`<p>原件不随公开仓库发布，此处仅作历史引用。</p>`}</div>
 ${pages.length?`<div><b>引用位置</b>${pages.map(x=>A(dest(x),x.name,'backref')).join('')}</div>`:''}</div>`;
}
function openRef(k){
 const s=B.source[k];if(!s)return;
 ref.innerHTML=`<button class="dismiss" aria-label="关闭出处" data-close>×</button><div class="kicker"><b></b>出处定位　/　${k}</div><h2 id="refTitle">${esc(s.use)}</h2>${refBody(k)}${A('sources/'+k,'独立查看该条记录','uline')}`;
 ref.showModal();ref.scrollTop=0;
}
function entryPage(group,k){
 const data=B[buckets[group]],ids=Object.keys(data),i=ids.indexOf(k),r=data[k];
 const problem=group==='cases',keys=problem?['适用','初判','原因或边界','如何定位','处理','如何预防','验证']:['验证方式','前提','操作','判据','证据'];
 const fig={F74:axleTest,F61:panelView,F63:beeps,F64:rolling,F65:aisleView,F32:drive,F62:picks,F57:performancePlot}[k];
 return `<div class="contained board">${side(group)}<article class="listing entry">
 <div class="breadcrumbs">${A(group,groups[group])} / ${esc(r[catInfo[group][0]])}</div><h1><span>${k}</span> ${esc(r[catInfo[group][1]])}</h1>
 ${group==='sources'?refBody(k):`<div class="kicker"><b></b>${esc(problem?r['判定']:r['默认优先级']+'　·　'+r['状态'])}</div>
 ${fig?fig():''}<div class="fields">${keys.map(key=>`<div><b>${key}</b>${esc(r[key])}</div>`).join('')}
 ${problem?`<div><b>出处定位</b>${r['来源'].split(' ').map(src).join(' ')}</div>`:`<div>${A('agent/05-release','如何按车号和运行编号验收')}</div>`}</div>`}
 <div class="chapterEnd">${i?A(group+'/'+ids[i-1],'← '+ids[i-1]):''}${A(group,'返回'+groups[group])}${i+1<ids.length?A(group+'/'+ids[i+1],ids[i+1]+' →'):''}</div></article></div>`;
}

let scope='all',hot=0,cur='',last='',marks=[],mark=-1,timer;
function dest({code,kind}){
 return ['case','test','source'].includes(kind)?({case:'cases',test:'checks',source:'sources'}[kind]+'/'+code):code.replace('#','@');
}
function renderHits(){
 const raw=Q.value.trim(),hs=rankAll(raw,scope);
 by('scopes').innerHTML=['all','case','manual','agent','review','test','source','tools','examples','start','templates','evidence'].map(k=>`<button data-scope="${k}" aria-pressed="${scope===k}">${kindNames[k]||'全部'}</button>`).join('');
 hot=0;
 by('found').textContent=raw?'匹配 '+hs.length+' 条'+(hs.length>45?' · 显示前 45 条':''):'按症状、主文件名或编号查找';
 by('hits').innerHTML=raw?hs.slice(0,45).map((h,i)=>{
 let snip=h.text.replace(/\s+/g,' ').replace(/[#*\x60]/g,'');
 const pos=snip.toLowerCase().indexOf(raw.toLowerCase());
 if(pos>18)snip='…'+snip.slice(pos-16);
 const label=kindNames[h.kind]+' '+(h.code.includes('#')?'':h.code);
 return `<a class="hit ${i===0?'highlight':''}" href="#/${dest(h)}"><small>${label}</small><div><b>${esc(h.name)}</b><span>${esc(snip.slice(0,91)||h.path)}</span></div></a>`;
 }).join('')||'<div class="nohits">试试相关部件、症状、文件名或切换为全部范围。</div>':
 `<div class="nohits">常用检索<div>${['车门开了人不上车','玻璃发白','方向盘','电机声69以后没了','门阀','涂装白边','RD24','IBIS 设线','长按 Q','雨刮重叠','切车第一帧','自定义号牌','乘客卡门','方向盘隐藏','F61','DOOR-01'].map(x=>`<button data-eg="${x}">${x}</button>`).join('')}</div></div>`;
 by('hits').scrollTop=0;
}
function searchOpen(){
 if(finder.open){Q.focus();Q.select();return}
 ref.close();photo.close();toggleMenu(false);scope='all';Q.value='';renderHits();finder.showModal();Q.focus()
}
function tip(t){clearTimeout(timer);by('toast').textContent=t;by('toast').classList.add('on');timer=setTimeout(()=>by('toast').classList.remove('on'),2300)}
async function copyText(btn){
 const code=one('code',btn.parentElement);
 if(!code)return;
 const value=code.textContent.trimEnd();
 try{await navigator.clipboard.writeText(value);tip('已复制');return}catch{}
 const field=document.createElement('textarea');field.value=value;
 field.style='position:fixed;top:1px;left:1px;opacity:0';btn.parentElement.append(field);field.select();
 let ok=false;
 try{ok=document.execCommand('copy')}catch{}
 field.remove();btn.focus();
 if(!ok){const range=document.createRange(),sel=getSelection();range.selectNodeContents(code);sel.removeAllRanges();sel.addRange(range)}
 tip(ok?'已复制':'已选中，请按 Ctrl+C');
}
function toggleMenu(flag){menu.classList.toggle('open',flag);by('more').setAttribute('aria-expanded',String(flag))}
function render(){
 const path=location.hash.replace(/^#\/?/,'').split('@'),k=path[0], [g,id]=k.split('/');
 if(k==='main'){main.focus();return}
 const jump=Number(path[1])||1;
 const nav=part(k);
 cur=k;toggleMenu(false);
 menu.innerHTML=navLinks.map(([a,b])=>A(a,b,(a===nav||a==='library'&&['checks','sources'].includes(nav))?'active':'')).join('');
 const known=D[k]||paths[k]||catInfo[g]||k==='';
 if(!known){location.replace('#/');return}
 const pageTitle=D[k]?.title||(id&&catInfo[g]&&B[buckets[g]][id]?id+' · '+B[buckets[g]][id][catInfo[g][1]]:groups[g]||'');
 document.title=(pageTitle?pageTitle+' · ':'')+'OpenOMSI 车辆工坊';
 main.innerHTML=k===''?home():D[k]?textPage(k):paths[k]?directory(k):catalog(g,id);
 main.focus({preventScroll:true});main.querySelectorAll('.rail details').forEach(x=>x.open=innerWidth>970);
 if(by('filterQ')){by('filterQ').oninput=by('filterOption').onchange=()=>fill(g);fill(g)}
 for(const image of many('.piece img[src^="evidence/evf/"]')){
   const b=document.createElement('button');b.className='shot evfShot';b.dataset.img=image.getAttribute('src');b.dataset.title=image.alt;
   image.replaceWith(b);b.append(image);
 }
 if(by('driveSlider'))drawDrive();
 if(by('rollPick'))drawRolling();
 if(by('aislePick'))drawAisle();
 if(by('perfPick'))drawPerf();
 if(by('doorPick'))drawDoor();
 marks=many('.toc a').map(a=>[a,by('a'+a.hash.split('@')[1])]);mark=-1;
 const anchor=D[k]&&jump>1?by('a'+jump):null;
 if(anchor)anchor.scrollIntoView({block:'start'});
 else scrollTo(0,0);
 scrollCheck();last=k
}
function scrollCheck(){
 by('progress').style.transform='scaleX('+Math.min(1,scrollY/Math.max(document.documentElement.scrollHeight-innerHeight,1))+')';
 if(!marks.length)return;
 let i=0;marks.forEach(([a,h],j)=>{if(h&&h.getBoundingClientRect().top<146)i=j});
 if(i!==mark){
 marks.forEach(([a],j)=>a.classList.toggle('now',i===j));mark=i;
 const a=marks[i][0],toc=a.parentElement;if(a.offsetTop<toc.scrollTop+24||a.offsetTop+35>toc.scrollTop+toc.clientHeight)toc.scrollTop=a.offsetTop-24
 }
}
Q.oninput=renderHits;
by('searchAct').onclick=searchOpen;
by('more').onclick=()=>toggleMenu(!menu.classList.contains('open'));
document.addEventListener('keydown',e=>{
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'||e.key==='/'&&!one('dialog[open]')&&!['INPUT','TEXTAREA','SELECT'].includes(e.target.tagName)){e.preventDefault();searchOpen();return}
 if(e.key==='Escape')toggleMenu(false);
 if(!finder.open||e.target!==Q)return;
 const hits=many('.hit');if(!hits.length)return;
 if(e.key==='Enter'&&!e.isComposing){e.preventDefault();hits[hot].click()}
 if(['ArrowUp','ArrowDown'].includes(e.key)){
 e.preventDefault();hits[hot].classList.remove('highlight');hot=(hot+(e.key==='ArrowDown'?1:-1)+hits.length)%hits.length;
 hits[hot].classList.add('highlight');hits[hot].scrollIntoView({block:'nearest'})
 }
});
document.addEventListener('click',e=>{
 const b=e.target.closest('button,a,dialog');if(!b)return;
 if(b.tagName==='DIALOG'){
 const r=b.getBoundingClientRect();
 if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)b.close();
 return}
 if(b.tagName==='A'&&b.getAttribute('href')?.startsWith('#')){
 if(b.getAttribute('href')==='#main'){e.preventDefault();main.focus();return}
 many('dialog[open]').forEach(x=>x.close());toggleMenu(false);
 if(location.hash===b.hash){e.preventDefault();render()}return}
 const d=b.dataset;
 if('close' in d)b.closest('dialog').close();
 if('top'in d)scrollTo(0,0);
 if('ref'in d)openRef(d.ref);
 if('print'in d)window.print();
 if('copy'in d)copyText(b);
 if('scope'in d){scope=d.scope;renderHits();Q.focus()}
 if('eg'in d){Q.value=d.eg;renderHits();Q.focus()}
 if('clear'in d){by('filterQ').value=by('filterOption').value='';fill(cur)}
 if('path'in d){pressed(b);by('plan').innerHTML=routePlan(+d.path)}
 if('evf'in d){
   pressed(b);const second=d.evf==='1',shot=by('evfShot'),img=one('img',shot);
   img.src=shot.dataset.img='showcase/'+(second?'B2':'B1')+'_profile.png';
   img.alt=shot.dataset.title='创维'+(second?'第二批':'第一批')+'右侧车身';
   by('evfFacts').textContent=second?'门区靠后 · 23 个固定座':'门区靠前 · 24 个固定座'
 }
 if('speedIndex'in d){pressed(b);by('axleBars').innerHTML=axleBars(+d.speedIndex)}
 if('layer'in d){pressed(b);one('.drawing').classList.toggle('inside',d.layer==='1')}
 
 if('panel'in d){pressed(b);one('.pair',b.closest('figure')).innerHTML=panelPair(d.panel)}
 if('photoSize'in d){photo.classList.toggle('full');b.setAttribute('aria-pressed',String(photo.classList.contains('full')));b.innerText=photo.classList.contains('full')?'适应窗口':'原始尺寸'}
 if('img'in d){photo.classList.remove('full');photo.innerHTML=`<button class="dismiss" data-close aria-label="关闭原图">×</button><img src="${esc(d.img)}" alt="${esc(d.title)}"><p><button data-photo-size aria-pressed="false">原始尺寸</button>　${esc(d.title)}　·　<a href="${esc(d.img)}" target="_blank" rel="noopener">原文件 ↗</a></p>`;photo.showModal()}
});
function pressed(b){many('[aria-pressed]',b.parentElement).forEach(x=>x.setAttribute('aria-pressed',String(x===b)))}
window.addEventListener('scroll',scrollCheck,{passive:true});
window.addEventListener('hashchange',()=>{many('dialog[open]').forEach(x=>x.close());render()});
window.addEventListener('input',e=>{if(e.target.id==='driveSlider')drawDrive();if(e.target.id==='rollPick')drawRolling();if(e.target.id==='aislePick')drawAisle();if(e.target.id==='perfPick')drawPerf();if(e.target.id==='doorPick')drawDoor()});
window.addEventListener('resize',()=>many('.rail details').forEach(x=>x.open=innerWidth>970));
render();
