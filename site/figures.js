'use strict';
function shot(fn,alt){
 fn=fn.replace(/\/aux$/, '/au_');
 return `<button data-img="evidence/live/${fn}.png" data-title="${esc(alt)}" class="shot" title="点击查看原图"><img src="evidence/live/${fn}.png" width="960" height="540" alt="${esc(alt)}"><span aria-hidden="true">↗</span></button>`;
}
function panelPair(k){
 const text=B.panels[k][0];
 return `<div>${shot('signals/'+k,'校准台正常面，期望 '+text)}<b>正向　·　${text}</b></div><div>${shot('reversed/'+k,'只反转字面两个三角形，未读出文字')}<b>反向　·　文字未读出</b></div>`;
}
function panelView(){
 const names=['断电','辅助','就绪','开门','关门','重开','关妥','复位'];
 return `<figure class="labview"><div class="choices">${Object.keys(B.panels).map((k,i)=>`<button data-panel="${k}" aria-pressed="${i===2}">${names[i]}</button>`).join('')}</div>
 <div class="pair" aria-live="polite">${panelPair('ready')}</div>
 <figcaption>同一自制校准台，文字读回分别通过 8 / 8 和 0 / 8，灯色一致。${src('L23')}${src('L24')}</figcaption></figure>`;
}
function pics(items,caption,code){
 return `<figure class="labview"><div class="pair">${items.map(([k,t])=>`<div>${shot(k,t)}<b>${esc(t)}</b></div>`).join('')}</div><figcaption>${caption}　${src(code)}</figcaption></figure>`;
}
function picks(){
 return pics([['picking/raw','原始投点 · 5 / 12 项吻合'],['picking/scaled','缩放校正 · 12 / 12 项吻合']],'截图只显示采样一刻，命中顺序和目标要查输入日志。','L30');
}
function beeps(){
 const picked=B.voices.filter(x=>['8','11','13'].includes(x.id)),duration=2.864;
 return `<figure class="chart"><div class="figtag">T4775　/　后门短间隔触发</div>
 <h4>第三个请求截短了第一段提示</h4>
 ${picked.map((x,i)=>{
 const t=+x.request_s,end=+(x.stop_s||x.release_s);
 return `<div class="soundrow"><div>${['开门','关门','重开'][i]} <span>${t.toFixed(2)} s</span></div><div class="track"><i style="left:${20*t}%;width:${duration*20}%"></i><b class="${i===0?'cut':''}" style="left:${20*t}%;width:${20*(end-t)}%"></b></div><span>${end.toFixed(2)} s</span></div>`}).join('')}
 <div class="soundrow scale"><span></span><div>${[0,1,2,3,4,5].map(t=>`<span>${t}</span>`).join('')}</div><span>秒</span></div>
 <figcaption>虚框为 2.864 秒素材时长。橙条在 2 秒收到停止请求，绿条画至回收时刻。读数来自混音事件，不能判断人耳实际听到几响。${src('L36')}${src('L14')}</figcaption></figure>`;
}
function drive(){
 const X=i=>45+i*29.6,Y=v=>218-v*9.6;
 const line=(k,c,dash)=>`<polyline stroke="${c}" fill="none" stroke-width="3" stroke-linejoin="round" stroke-dasharray="${dash}" points="${B.speed.map((p,i)=>[X(i),Y(+p[k])].join(',')).join(' ')}"/>`;
 return `<figure class="chart"><div class="figtag">N0490　/　直线制动　·　km/h</div><h4>同一次制动，两个速度</h4>
 <div class="legend"><b>实线　地速</b><b>虚线　车速变量</b></div>
 <svg class="timeplot" viewBox="0 0 666 260" aria-label="21 个采样点，制动时轮速和地速出现差异" role="img">
 <g font-size="15" fill="#526b70">${[0,5,10,15,20].map(n=>`<path d="M45 ${Y(n)}H637" stroke="#c5d4cf" stroke-width="1"/><text x="15" y="${Y(n)+4}">${n}</text>`).join('')}
 ${[0,4,8,12,16,20].map(i=>`<text x="${X(i)}" text-anchor="middle" y="246">${B.speed[i].cue_s}s</text>`).join('')}</g>
 ${line('Velocity_Ground','#097771','none')}${line('Velocity','#d26d32','7 4')}
 <g id="indicator"></g></svg>
 <input class="scrub" id="driveSlider" aria-label="查看某个计划采样点" type="range" min="0" max="20" step="1" value="12">
 <div id="driveValue" class="values" aria-live="polite"></div><figcaption>拖动或用方向键查看 21 个计划时刻。实际输入与记录会有帧级偏移。差值为地速减车速。${src('L11')}</figcaption></figure>`;
}
function drawDrive(){
 const i=+by('driveSlider').value,p=B.speed[i],x=45+i*29.6;
 by('indicator').innerHTML=`<path d="M${x} 10v215" stroke="#163848" stroke-dasharray="4 4"/><circle cx="${x}" cy="${218-9.6*p.Velocity_Ground}" r="5.2" stroke="white" stroke-width="2" fill="#097771"/><circle cx="${x}" cy="${218-9.6*p.Velocity}" r="4.6" stroke="white" stroke-width="1.5" fill="#d26d32"/>`;
 by('driveValue').innerHTML=[['时刻',p.cue_s+' s'],['地速',(+p.Velocity_Ground).toFixed(2)],['车速',(+p.Velocity).toFixed(2)],['差值',(p.Velocity_Ground-p.Velocity).toFixed(3)],['制动',(+p.Brake).toFixed(2)]].map(([k,v])=>`<span>${k}<b>${v}</b></span>`).join('')
}
function performancePlot(){
 const views=[...new Set(B.perf.map(p=>p.vehicle+' · '+p.scene))];
 return `<figure class="chart"><div class="figtag">R04　/　R05-B　·　实测帧时间</div>
 <h4>把两次相反的运行顺序都留下</h4>
 <select id="perfPick" aria-label="选择受测车和场景">${views.map(x=>`<option ${x==='T7041 · 客室'?'selected':''}>${x}</option>`).join('')}</select><div id="perfTable" aria-live="polite"></div>
 <figcaption>条形从零开始，长度为每帧平均毫秒数。每轮窗口为 22.5 至 32.5 秒，不含右端点。仅限本机固定场景。${src('L02')}</figcaption></figure>`;
}
function drawPerf(){
 const p=B.perf.filter(x=>x.vehicle+' · '+x.scene===by('perfPick').value),m=Math.ceil(Math.max(...p.map(x=>+x.mean_ms)));
 by('perfTable').innerHTML=`<div class="perf header"><span>轮次 / 版本</span><span>均值 ms</span><span>FPS</span><span>P99 ms</span></div>${p.map(x=>`<div class="perf"><span>${x.order}　${x.version}</span><span><i class="${x.version==='R04'?'old':''}" style="width:${100*x.mean_ms/m}%"></i>${(+x.mean_ms).toFixed(3)}</span><span>${(+x.fps).toFixed(1)}</span><span>${(+x.p99_ms).toFixed(1)}</span></div>`).join('')}
 <div class="delta">R05-B 减 R04　${['1','2'].map(i=>{
 const v=(ver)=>+p.find(x=>x.order===i&&x.version===ver).mean_ms,d=v('R05-B')-v('R04');
 return '第'+i+'轮 '+(d>0?'+':'')+d.toFixed(3)+' ms'}).join('　')}</div>`
}

function aperture(){
 return `<figure class="chart"><div class="figtag">R02　/　同一扇前门　·　mm</div><h4>门框开口能代表乘客通路吗？</h4>
 <label>选择高度　<select id="doorPick"><option>距地 466 mm</option><option>距地 916 mm</option></select></label><div id="doorBars" aria-live="polite"></div>
 <figcaption>直通宽度取沿进深各个空闲区间的交集。长度条仅用于比较宽度，未表示障碍在左右哪一侧。${src('A13')}</figcaption></figure>`;
}
function drawDoor(){
 const low=by('doorPick').selectedIndex===0;
 by('doorBars').innerHTML=[['设计开口',1220],...(low?[['最窄单断面',1006]]:[]),['直通净宽',low?941:885]].map(([a,b],i)=>`<div class="aperture"><span>${a}</span><div><i style="width:${b*100/1220}%"></i></div><b>${fmt(b)}</b></div>`).join('');
}
function fleetView(){
 return `<figure class="chart"><div class="figtag">R06　/　七个入口静态读回</div><div class="scrollbox"><table><thead><tr><th>入口</th><th>网格项</th><th>动画块</th><th>全引用三角</th><th>按文件去重</th></tr></thead><tbody>${B.fleet.slice().sort((a,b)=>b.mesh_entries-a.mesh_entries).map(x=>`<tr><td>${esc(x.entry.split('_').at(-1).split('.')[0])}</td><td>${x.mesh_entries}</td><td>${x.animation_blocks}</td><td>${fmt(x.triangles_all_entries)}</td><td>${fmt(x.triangles_unique_files)}</td></tr>`).join('')}</tbody></table></div><figcaption>按声明累加，包含互斥配置。运行时可见量要看配置与视点。${src('L18')}</figcaption></figure>`;
}
function axleBars(index){
 const names={G256:'原设定 · 停 2 秒',G257:'原设定 · 停 60 秒',G258:'调平后 · 停 60 秒'};
 return Object.entries(B.evf.wheels).map(([key,data])=>{
  const [speed,n,ticks]=data[index];
  return `<div class="axleRow"><span>${names[key]}</span><meter aria-label="${key} 最低轮载 N" min="0" max="7200" value="${n}"></meter><b>${fmt(n)} N</b><span class="${ticks?'lost':''}">零载 ${ticks} 帧</span></div>`;
 }).join('')
}
function axleTest(){
 return `<figure class="chart"><div class="figtag">G256–258　/　一批空车</div><h4>改变过缝速度，最低轮载有什么变化？</h4><div class="choices">${B.evf.wheels.G256.map(([v],i)=>`<button data-speed-index="${i}" aria-pressed="${i===1}">${v} km/h</button>`).join('')}</div><div id="axleBars" aria-live="polite">${axleBars(1)}</div><figcaption>全段最低轮载与左前轮零载帧数。试试最低和最高两档。${src('J08')}${src('J09')}</figcaption></figure>`
}
function insertFigure(k,h){
 if((k==='evidence/evf'&&h.startsWith('练习二'))||(k==='review/07-driving'&&h.startsWith('第二轮')))return axleTest();
 if(/^review\/0[567]-/.test(k)&&D[k].title===h)return '<p class="guideHint">'+arrowLink('evidence/evf','打开创维数据与复算练习')+'</p>';
 if(k==='evidence/pictures')return atlasRow(h);
 if(k==='manual/07-displays'&&h.startsWith('从入口'))return aisleView();
 if(k.startsWith('review/')&&D[k].title===h)return '<p class="guideHint">'+arrowLink('evidence/pictures','看这轮的建模预览和实机图录')+'</p>';
 if(k==='review/01-origins'&&h.startsWith('R01'))return `<figure class="chart carfig">${bodyFigure()}<figcaption>前后悬与轴距按 R01 记录，其余轮廓仅供示意。${src('A10')}</figcaption></figure>`;
 if(k==='review/01-origins'&&h.startsWith('R02'))return aperture();
 if((k==='review/03-diagnosis'&&h.startsWith('如何判断'))||(k==='manual/12-testing'&&h.startsWith('性能诊断')))return performancePlot();
 if((k==='manual/09-sound'&&h.startsWith('八声'))||(k==='review/04-release'&&h.startsWith('最终状态')))return beeps();
 if(k==='manual/08-physics'&&h.includes('起步和刹停'))return drive();
 if(k==='examples/README'&&h.startsWith('练习四')||k==='manual/04-export'&&h.startsWith('四层'))return panelView();
 if(k==='examples/README'&&h.startsWith('练习三')||k==='manual/12-testing'&&h.startsWith('用一块'))return pics([['locked','断电 · 请求被拒绝'],['half','半程 · 尚未到达'],['arrived','终点 · 指示为绿'],['reset','复位 · 退回起点']],'离屏采样，点击查看原图。','L01');
 if(k==='manual/12-testing'&&h.startsWith('点击')||k==='examples/README'&&h.startsWith('练习五'))return picks();
 if(k==='examples/README'&&h.startsWith('练习六'))return pics([['hinge','改变枢轴，绕轴转动'],['rise','改变方向，竖直移动'],['citrus','Citrus 替换'],['harbour','Harbour 替换']],'保持基准件和机位，分开改变动画与涂装。','L06');
 if(k==='examples/README'&&h.startsWith('练习八'))return rolling();
 if(k==='evidence/README'&&h.startsWith('哪些可以'))return fleetView();
 return ''
}

function rolling(){
 return `<figure class="chart"><div class="figtag">BENCH　/　相同踏板，三组实测</div>
 <h4>扭矩在哪一步消失了？</h4>
 <label>计划时刻　<select id="rollPick" aria-label="选择低速实验取样">
 ${B.rolling.connected.map(({cue_s},i)=>`<option value="${i}" ${i===13?'selected':''}>${cue_s} s　${({0:'未上电',4:'开板踩踏板',8:'已归位',13:'加速请求',19:'制动中',22:'已停稳',24:'断电复位'})[i]||''}</option>`).join('')}
 </select></label>
 <div id="rollVal" aria-live="polite"></div>
 <figcaption>正常与断开两组只改轮端写入。第三组恢复正常脚本，并在 10.05 与 11.35 秒多按一次。整段均为教学实验。${src('L44')}${src('L45')}${src('L47')}</figcaption></figure>`
}
function drawRolling(){
 const n=Number(by('rollPick').value),keys=['connected','cut','speed'],rows=keys.map(k=>B.rolling[k][n]);
 const fields=[['油门 / 制动',r=>(+r.Throttle).toFixed(2)+' / '+(+r.Brake).toFixed(2)],['滑板 / 许可',r=>(+r.bench_pos).toFixed(2)+' / '+(+r.bench_permit)],['拒绝累计',r=>+r.bench_rejects],['请求 N·m',r=>Math.round(+r.bench_want)],['交付 N·m',r=>Math.round(+r.M_Wheel)],['地速 km/h',r=>(+r.Velocity_Ground).toFixed(2)],['位移 m',r=>(+r.y_m-150).toFixed(2)]];
 by('rollVal').innerHTML=`<div class="rollgrid"><div class="row"><b>观测点</b><b>正常</b><b>断开</b><b>加按</b></div>${fields.map(([k,f])=>{
 const nums=rows.map(f);
 return `<div class="row"><span>${k}</span>${nums.map(v=>`<span class="${v!==nums[0]?'differ':''}">${v}</span>`).join('')}</div>`}).join('')}</div>`
}

function atlasRow(h){
 if (!h.startsWith('两轮整车')) return '';
 return `<figure class="chart"><div class="figtag">K9B / 公开候选展示 · 非下文历史编号原图</div><div class="photos">`+
 [['boarding','上客'],['aisle','过道'],['cab','驾驶位']].map(([k,v])=>{
 const url='showcase/k9b-'+k+(k==='cab'?'.png':'.jpg');
 return `<button class="shot" data-img="${url}" data-title="${v}"><img loading="lazy" src="${url}" alt="${v}"></button>`
 }).join('')+'</div></figure>'
}
function aisleView(){
 return `<figure class="chart aisle"><div class="figtag">WALK　/　五点客流样例</div>
 <h4>中间这条路，允许往哪边走？</h4>
 <label>单向连接　<select id="aislePick"><option value="flow">2 → 3　向车尾</option><option value="trap">3 → 2　改为向车头</option></select></label>
 <div id="aisleVal" aria-live="polite"></div>
 <figcaption>俯视示意，车头在右。虚线表示客位选点，实线表示路径。按配置声明方向检查，实际选路和身体净空需在游戏中另验。${src('L49')}${src('L50')}</figcaption></figure>`
}
function drawAisle(){
 const key=by('aislePick').value,data=B.aisle[key],bad=key==='trap';
 const pos=([x,y])=>[260+87*y,102+74*x],p=data.points.map(pos);
 const sea='#006b64',warn='#ae4215',ink='#132f3b';
 const label=(x,y,t,c=ink,size=16)=>`<text x="${x}" y="${y}" font-size="${size}" fill="${c}">${t}</text>`;
 const nodes=p.map(([x,y],i)=>`<circle cx="${x}" cy="${y}" r="16" fill="${ink}"/>${label(x,y+5,i,'#fff')}`).join('');
 const links=data.links.map(({start,end,one_way},i)=>{
   const [x,y]=p[start], [dx,dy]=[p[end][0]-x,p[end][1]-y], d=Math.hypot(dx,dy),theta=Math.atan2(dy,dx)*180/Math.PI;
   const c=i===2&&bad?warn:sea;
   return `<g transform="translate(${x} ${y}) rotate(${theta})" fill="${c}"><rect x="0" y="-2" width="${d}" height="4"/>
   <path transform="translate(${d-20} 0)" d="M0 0 L-13 -7 L-13 7 Z"/>${one_way?'':'<path d="M20 0 L33 -7 L33 7 Z"/>'}</g>`
 }).join('');
 const rows=data.places.map(r=>{
   const [x,y]=p[r.point], col=r.kind==='seat'?'座':'站';
   const a=!!r.entry_indices.length,b=!!r.exit_indices.length,clr=a&&b?sea:warn;
   return {pin:`<path stroke="#7f948d" stroke-width="2" stroke-dasharray="5 4" d="M${x} 46V${y}"/><rect x="${x-48}" y="18" width="96" height="34" rx="6" fill="#fff" stroke="${clr}"/>${label(x,41,col+'位 '+r.file_index,clr)}`,
   entry:`<div><b>${col}位 ${r.file_index}</b><span ${a?'':'class="blocked"'}>${a?'可到达':'走不到'}</span><span ${b?'':'class="blocked"'}>${b?'可到达':'走不到'}</span></div>`}
 });
 by('aisleVal').innerHTML=`<svg role="img" aria-label="入口 0 到走道 1，1 和 2 双向，${bad?'3 到 2':'2 到 3'}，3 到出口 4" viewBox="0 0 520 214" text-anchor="middle" font-weight="600">
 <rect x="12" y="4" width="496" height="165" rx="23" fill="#f9fbfa" stroke="#b9cdc4" stroke-width="2"/>
 <path d="M18 157 H69 M103 157H417 M451 157H502" stroke="#d3e4dc" stroke-width="2"/>
 ${rows.map(x=>x.pin).join('')}${links}${nodes}${label(145,189,'出口')}${label(374,189,'入口')}
 ${label(260,144,bad?'3 → 2':'2 → 3',bad?warn:sea)}</svg>
 <div class="aisleGrid"><div><b>客位编号</b><b>从入口到客位</b><b>从客位到出口</b></div>${rows.map(x=>x.entry).join('')}</div>`
}
