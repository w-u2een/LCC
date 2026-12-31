const $=s=>document.querySelector(s), esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

const host=window.lumiHost, session=host?host.viewSession:window.sessionStorage,store=host?host.viewStore:window.localStorage
let token=host?'':location.hash.slice(1)||session.lcc
const panelPass=!host&&location.hash.startsWith('#panel-')?location.hash.slice(7):''
if(!host&&location.hash){if(!panelPass)session.lcc=token;history.replaceState({},'','/')}
if(panelPass)session.compact='yes'
const flora='Nova Astra Lyra Orion Vega Sirius Celeste Altair Elara Atlas Aurora Sol Estelle Cosmo Selene Aster Iris Hazel Willow Clover Fern Ivy Olive Maple River Sky Flora Aspen Sage Rowan Cedar Dawn Aria Elio Mira Noelle Eden Vera Elise Clara Theo Luca Felix Hugo Julian Finn Ellis Leon Aether Echo Rune Zephyr Sylvie Eira Nox Lux Nyx Freya Kai Rhea Juno Cassian Althea Seren'.split(' ')
const narrow=matchMedia('(max-width:950px)')
function compact(){return narrow.matches||session.compact=='yes'}
function layout(){
 document.documentElement.classList.toggle('compact',compact())
 $('#switch').textContent=session.compact=='yes'?'自适应':'紧凑'
 if(data)render()
}
$('#switch').onclick=()=>{session.compact=session.compact=='yes'?'no':'yes';layout()}
narrow.onchange=layout
let data,job,tab=0,id,prev='',cut=null,timer,filter='',scale=1
const pages=['总览','协作关系','成果','费用与额度','历史','团队图鉴','偏好设置']
const names={evidence_missing:'执行证据不足',record_failed:'状态保存失败',blocked:'已拦截',unreported:'缺少结果',cancelled:'已取消',completed:'已完成',running:'运行中',prepared:'排队中',failed:'失败',timeout:'超时',recovered_draft:'草稿已回收',team_unverified:'待核验',route_mismatch:'路由有异',unknown:'未知',waiting:'未启动'}
const fmt=n=>typeof n=='number'?n.toLocaleString('en-US',{maximumFractionDigits:5}):'—', time=t=>new Date(t*1000).toLocaleTimeString('zh-CN',{hour12:false}),date=t=>new Date(t*1000).toLocaleDateString('zh-CN'), secs=n=>Number.isFinite(n)?(n>=60?Math.floor(n/60)+' 分 ':'')+Number((n%60).toFixed(2))+' 秒':'—'
const sum=a=>a.reduce((s,n)=>s+n,0)
function tokens(u,complete=true){
 if(!u||complete===false)return null
 const valid=n=>Number.isSafeInteger(n)&&n>=0
 if('total_tokens' in u)return valid(u.total_tokens)?u.total_tokens:null
 if(!valid(u.input)||!valid(u.output))return null
 const counts=[u.input,u.output,u.cache_read??0,u.cache_write??0]
 return counts.every(valid)?sum(counts):null
}
function teamTokens(ms){
 const counts=ms.map(m=>tokens(m.usage,m.usage_complete))
 return counts.length&&counts.every(n=>n!==null)&&ms.every(m=>!m.batch_size||m.batch_size<=ms.length)?fmt(sum(counts)):'未知'
}
async function api(url,body){if(host)return host.api(url,body);let r=await fetch(url,{headers:{Authorization:'Bearer '+token},...(body?{method:'POST',body:JSON.stringify(body)}:{})});if(!r.ok)throw Error('请求失败 '+r.status);return r.json()}
const btn=(a,t,v='',cls='')=>`<button data-a="${a}" data-v="${esc(v)}" class="${cls}">${t}</button>`
function snapshot(j,events=j.events){return j.members.map(m=>Object.assign({state:'waiting'},m,...events.filter(e=>e.id==m.id)))}
const who=(i,j=job)=>j.members.find(m=>m.id==i)?.name||'Lumi'
function metrics(vals){return '<div class="metrics">'+vals.map(([a,b,c])=>`<article><div class="sub">${a}</div><div class="metric">${b}</div><div class="sub">${c}</div></article>`).join('')+'</div>'}
function title(k,s,extra=''){return `<div class="row title"><div class="grow"><small>${esc(k)}</small><h1>${esc(s)}</h1></div>${extra}</div>`}
function tree(ms){
 function branches(p){let a=ms.filter(m=>m.parent==p);if(!a.length)return ''
 return '<div class="branch">'+a.map(m=>`<div class="twig">${btn('member',avatar(m.name,m.state=='running')+'<strong>'+esc(m.name)+'</strong><span class="sub">'+esc(m.role)+'</span>'+badge(m.state),m.id,'node')}${branches(m.id)}</div>`).join('')+'</div>'}
 return `<article class="map"><div class="row"><h2 class="grow">协作关系</h2>${btn('minus','−')}${btn('plus','＋')}</div><div class="scroll"><div class="tree" style="min-width:${Math.max(220,ms.length*114)}px;zoom:${scale}"><div class="node lead">${avatar('Lumi')}<strong>Lumi</strong><span class="sub">统筹与验收</span></div>${branches('Lumi')}</div></div></article>`
}
function changes(){
 if(!job)return ''
 const end=Math.max(job.start,...job.events.filter(e=>e.state).map(e=>e.t))
 function pair(kind){
  let list=data.meters.filter(m=>m.kind==kind&&!m.data.error)
  let a=list.find(m=>m.t<=job.start&&job.start-m.t<180),b=list.reverse().find(m=>m.t>=end&&m.t-end<180)
  if(!a||!b||a.t>=b.t||snapshot(job).some(m=>['running','prepared'].includes(m.state)))return '暂无完整的前后快照'
  const label=time(a.t)+' → '+time(b.t)+'　'
  if(kind=='Spacetime'){
    const delta=b.data.total?.actual_cost-a.data.total?.actual_cost
    return a.data.unit==b.data.unit&&delta>=0?label+fmt(delta)+' '+esc(b.data.unit):'无法比较'
  }
  return label+b.data.map(([n,k,v,t])=>{
    const old=a.data.find(x=>x[0]==n&&x[1]==k)
    return old?esc(n+' '+k+' '+old[2]+' → '+v):''
  }).filter(Boolean).join(' · ')
 }
 return '<article class="sp"><h2>'+esc(job.title)+' · 任务前后账户变化</h2><p>Spacetime　'+pair('Spacetime')+'</p><p>AGY　'+pair('AGY')+'</p><small>仅比较任务前后三分钟内最近的账户快照，可能含并发消费、额度恢复或结算延迟。</small></article>'
}
function costs(){
 const latest=k=>data.meters.find(v=>v.kind==k&&!v.data.error),b=latest('Spacetime'),a=latest('AGY'),u=b?.data||{},unit=esc(u.unit||'')
 return title('ACCOUNT  /  SNAPSHOTS','费用与额度',btn('refresh','刷新快照'))+['Spacetime','AGY'].map(k=>{
  const last=data.meters.find(v=>v.kind===k),ok=latest(k)
  return '<p class="sub">'+k+' · '+(ok?'最近成功 '+date(ok.t)+' '+time(ok.t):'暂无可用快照')+(last?.data?.error?' · 最近刷新失败，数据可能已过期':'')+'</p>'
 }).join('')+metrics([['账户余额',fmt(u.balance),unit],['今日实扣',fmt(u.today?.actual_cost),unit],['累计实扣',fmt(u.total?.actual_cost),unit],['今日请求',fmt(u.today?.requests),'Spacetime']])+changes()+
 `<div class="grid"><article><h2>Spacetime · 每日实扣</h2>${(u.daily||[]).map(d=>`<div class="row"><span class="grow">${esc(d.date)}</span>${fmt(d.actual_cost)} ${unit}</div><div class="bar" style="width:${100*d.actual_cost/Math.max(.00001,...u.daily.map(x=>x.actual_cost))}%"></div>`).join('')}<h2 class="sp">按模型汇总</h2>${(u.models||[]).map(m=>`<p>${esc(m.model)} · ${fmt(m.requests)} 次 · ${fmt(m.actual_cost)} ${unit}</p>`).join('')}</article>
 <article><h2>Antigravity · 剩余额度</h2>${(a?.data||[]).map(([n,k,v,t])=>`<div class="row sp"><span class="grow">${esc(n)} · ${k.includes('Weekly')?'周':'五小时'}</span>${esc(v)}</div><progress max="100" value="${parseFloat(v)||0}"></progress><div class="sub">${t?'刷新于 '+new Date(t).toLocaleString():'未提供恢复时间'}</div>`).join('')}</article></div><article class="sp"><h2>账户快照</h2><p>账户级数据可能包含其他任务。实际扣款仅采用服务商字段，不按成员分摊。本看板未接入 Codex 额度。</p>${data.meters.slice(0,18).map(m=>`<p>${date(m.t)} ${time(m.t)}　${esc(m.kind)}　${esc(m.data.error|| (m.kind=='AGY'?m.data.map(i=>i[2]).join(' / '):fmt(m.data.total?.actual_cost)+' '+unit))}</p>`).join('')||'暂未获取'}</article>`
}
function historyPage(){
 return title('ARCHIVE','任务历史')+'<input aria-label="搜索历史" id="search" placeholder="搜索项目、模型、名字" value="'+esc(filter)+'"><div class="grid sp">'+data.jobs.filter(j=>JSON.stringify([j.title,j.members]).toLowerCase().includes(filter.toLowerCase())).map(j=>`<article><small>${date(j.start)} · ${time(j.start)}</small><h2>${esc(j.title)}</h2>${j.members.map(m=>avatar(m.name)).join('')}<p>${j.members.map(m=>esc(m.name)).join(' · ')}</p>${btn('select','查看记录',j.id)} ${host?'':btn('remove','移除',j.id,'bad')}</article>`).join('')+'</div>'
}
function collection(){
 const all=data.jobs.flatMap(j=>j.members.map(m=>({...m,j}))),names=new Set([...all.map(m=>m.name),...data.settings.names])
 return title('COLLECTION','团队图鉴')+'<p>名字用于识别协作记录，不代表固定模型或能力。点击名字查看历次任务。</p><div class="grid">'+Array.from(names,n=>btn('portrait',`<div class="row">${avatar(n)}<span class="large grow">${esc(n)}</span><small>${all.filter(m=>m.name==n).length} 次</small></div>`,n,'card')).join('')+'</div>'
}
function settings(){
 let c=data.settings
 return title('PREFERENCES','偏好设置')+`<article><label>自动打开　<select id="launch">${Object.entries({smart:'多成员与团队',always:'每次执行',manual:'仅手动打开',silent:'静默记录'}).map(([k,v])=>`<option value="${k}" ${c.launch==k?'selected':''}>${v}</option>`).join('')}</select></label><label><input id="privacy" type="checkbox" ${c.privacy?'checked':''}> 隐私模式 · 新任务只记录统计和状态，不归档正文</label><label><input id="meters" type="checkbox" ${c.meters?'checked':''}> 刷新 Spacetime 与 AGY 账户用量（不发起推理）</label><label>刷新间隔（秒）　<input id="period" type="number" value="${+c.refresh}" min="60" max="3600"></label><label>成员名字库 · 空格分隔<textarea id="pool">${esc(c.names.join(' '))}</textarea></label>${btn('save','保存设置')}<p>仅本机访问。关闭页面不会结束调度。请勿分享带访问令牌的地址。</p></article>`
}
function docs(m){return api('/docs?'+new URLSearchParams({job:job.id,mid:m.id}))}
let pendingJob=null
const banner=document.createElement('button')
banner.hidden=true
banner.style.cssText='width:100%;margin-top:10px;text-align:left;color:var(--a);background:var(--wash);overflow-wrap:anywhere'
$('header').after(banner)
function showPending(){
 if(!pendingJob||pendingJob.id==id){pendingJob=null;banner.hidden=true;return}
 banner.textContent='新任务 · '+pendingJob.title+'　查看 →'
 banner.hidden=false
}
banner.onclick=()=>{if(pendingJob)select(pendingJob.id)}
function followLatest(previous,current,next,overview,replay,detail){
 return Boolean(previous&&next&&previous!==next&&current===previous&&overview&&!replay&&!detail)
}
$('#jobs').onchange=e=>select(e.target.value)

const dialog=$('#modal'), scheme=matchMedia('(prefers-color-scheme:dark)')
let tone=store.theme||(store.paper?'light':'auto'),pane=0,detail=null,loading=false,lastPage='',toastId
const icons=['M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z','M9 3h6v5H9zM3 16h6v5H3zM15 16h6v5h-6zM12 8v4H6v4m6-4h6v4','M5 3h10l4 4v14H5zM9 11h6M9 15h4','M3 21V11m6 10V4m6 17v-7m6 7V8','M3 5v5h5M3 10a9 9 0 1 1 1 7m8-10v6l3 2','M2 20v-2q0-5 6-5t6 5v2M8 4a3 3 0 1 0 .01 0M16 4a3 3 0 1 1 0 6m1 3q5 0 5 6','M3 7h4m5 0h9M3 17h10m5 0h3M7 7a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0M13 17a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0','M12 2a10 10 0 1 0 .01 0M12 2v20a10 10 0 0 0 0-20']
function icon(i){return '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.65" aria-hidden="true"><path d="'+icons[i]+'"/></svg>'}
function theme(){
 document.documentElement.dataset.theme=tone==='auto'?document.documentElement.dataset.host||(scheme.matches?'dark':'light'):tone
 $('#theme').innerHTML=icon(7)
 $('#theme').ariaLabel=$('#theme').title='主题 · '+({auto:'跟随系统',dark:'深色',light:'浅色'})[tone]+'，点击切换'
}
theme();scheme.onchange=theme;addEventListener('hosttheme',theme)
$('#theme').onclick=()=>{tone=store.theme=({auto:'light',light:'dark',dark:'auto'})[tone];theme();notify($('#theme').title.split('，')[0])}
$('#web').hidden=!host;$('#web').dataset.a='web';$('#switch').hidden=!!host
function notify(msg){clearTimeout(toastId);$('#toast').textContent=msg;toastId=setTimeout(()=>$('#toast').textContent='',2600)}
const canonical=new Map(flora.map((n,i)=>[n.toLowerCase(),(i*37+11)%64]))
let ids=new Map()
function assign(){
 ids=new Map(canonical)
 const used=new Set(canonical.values())
 for(const k of [...new Set([...data.settings.names,...data.jobs.flatMap(j=>j.members.map(m=>m.name))].map(n=>n.toLowerCase()))].sort()){
  if(ids.has(k))continue
  let i=64+seed(k);while(used.has(i))i++
  ids.set(k,i);used.add(i)
 }
}
function seed(n){return Array.from(n).reduce((x,y)=>(x*31+y.codePointAt(0))%2048,19)}
const gardenIndex=new Map(flora.map((m,i)=>[m.toLowerCase(),i]))
function avatar(n){
  const gKey=String(n??'').toLowerCase(),gIdx=gardenIndex.get(gKey)
  if(gKey==='lumi')return '<span aria-hidden="true" class="avatar glass star"></span>'
  if(gIdx!==undefined)return `<span aria-hidden="true" class="avatar glass" style="background-position:${(gIdx%8)*100/7}% ${Math.floor(gIdx/8)*100/7}%"></span>`
 const k=n.toLowerCase(),s=ids.get(k)??seed(k),p=4+(s%5),shape=Math.floor(s/5)%4,rot=Math.floor(s/20)%4*70/p+Math.floor(s/1280)*.73
 const paths=['M0 -2C-8 -5 -5 -13 0 -13S8 -5 0 -2Z','M0 -2Q-7 -7 0 -14Q7 -7 0 -2Z','M0 -2C-2 -7 -8 -9 -3 -13Q1 -15 2 -10Q3 -5 0 -2Z','M0 -2C-5 -5 -7 -14 0 -11C7 -14 5 -5 0 -2Z']
 const hue=[262,155,211,333,38,15,183,288][(s*3+Math.floor(s/8))%8]
 let petals=Array.from({length:p},(_,i)=>'<path transform="rotate('+(i*360/p+rot)+') scale('+(p>6?.74:.92)+' 1)" d="'+paths[shape]+'"/>').join('')
 return '<svg aria-hidden="true" class="avatar" style="--h:'+hue+'" viewBox="-19 -19 38 38"><g stroke="currentColor" stroke-width="1.45" fill="currentColor" fill-opacity="'+(.07+Math.floor(s/80)%4*.12)+'">'+petals+'</g><circle r="'+(2+Math.floor(s/320)%4*.45)+'" fill="currentColor"/></svg>'
}
$('#logo').innerHTML=avatar('Lumi')
const pending=s=>['waiting','prepared','running'].includes(s), issue=m=>!pending(m.state)&&m.state!='completed'
const badge=s=>'<span class="status '+(s=='completed'?'good':s=='running'?'accent':pending(s)?'sub':'bad')+'">'+(s=='completed'?'✓ ':s=='running'?'● ':pending(s)?'○ ':'! ')+esc(names[s]||s)+'</span>'
const events=()=>job.events.slice(0,cut??undefined)
function clock(n){if(!Number.isFinite(n))return '—';n=Math.floor(Math.max(0,n));return [Math.floor(n/3600)||null,Math.floor(n/60)%60,n%60].filter(x=>x!==null).map(x=>String(x).padStart(2,'0')).join(':')}
function elapsed(t){return cut!=null?clock(events().at(-1)?.t-t):'<span data-start="'+Number(t)+'"></span>'}
function duration(m){return m.started&&m.state=='running'?elapsed(m.started):clock(m.seconds??m.wall_seconds)}
function tick(){document.querySelectorAll('[data-start]').forEach(el=>{const t=clock(Date.now()/1000-Number(el.dataset.start));if(el.textContent!==t)el.textContent=t})}
function action(e){
 if(e.decision)return esc(e.decision+' · '+e.note)
 if(e.board)return '同步任务板 · '+esc(Object.values(e.board).join(' / '))
 if(e.state=='completed')return '已提交成果'
 if(e.state!='running'&&!e.phase)return esc(names[e.state]||'更新状态')
 if(e.tool||e.last_tool&&!e.phase)return '调用 '+esc(e.tool||e.last_tool)
 return esc(({turn_start:'开始处理',turn_end:'整理回复',step_start:'开始下一步',step_end:'完成当前步骤',thinking:'正在分析',reasoning:'正在分析',text:'撰写回复',tool_call:'调用工具',running:'执行中'})[e.phase]||(/^[a-z_]+$/i.test(e.phase||'')?'执行中':e.phase||'开始任务'))
}
function logs(es,raw=true){
 const groups=[]
 for(const e of es){
  const line=action(e),prev=groups.at(-1)
  if(prev&&prev.e.id===e.id&&prev.line===line&&!e.decision){prev.n++;prev.e=e}
  else groups.push({e,line,n:1})
 }
 if(!groups.length)return '<p class="muted">暂无记录</p>'
 const rows=groups.reverse().map(({e,line,n})=>'<div class="event"><time>'+time(e.t)+'</time><div><strong>'+esc(who(e.id))+'</strong>　'+line+(n>1?' × '+n:'')+'</div></div>')
 return rows.slice(0,6).join('')+(rows.length>6?'<details><summary>更早的 '+(rows.length-6)+' 条</summary>'+rows.slice(6).join('')+'</details>':'')+(raw?'<details><summary>技术记录 · '+es.length+'</summary><pre>'+esc(es.map(e=>time(e.t)+' '+[e.id,e.state,e.phase,e.tool,...(e.tools||[]),...(e.diagnostics||[])].filter(Boolean).join(' · ')).join('\n'))+'</pre></details>':'')
}
function note(mid='Lumi',label='添加记录'){
 return cut!=null?'':job.private||data.settings.privacy?'<small>隐私模式</small>':btn('note',label,mid,'accent')
}
function readyForReview(ms,mid='Lumi'){
 const group=mid==='Lumi'?ms:ms.filter(m=>m.id===mid||m.parent===mid)
 const roots=ms.filter(m=>m.parent==='Lumi').length
 return group.length>0&&group.every(m=>m.state==='completed'&&
  (mid!=='Lumi'||!m.batch_size||m.batch_size<=roots)&&
  (m.mode!=='swarm'||m.parent!=='Lumi'||m.usage_complete&&m.members>0&&m.members===ms.filter(x=>x.parent===m.id).length))
}
function verdict(es){
 const v=es.filter(e=>e.id==='Lumi'&&['采纳','修正','保留争议','待复核'].includes(e.decision)).at(-1)
 if(v&&snapshot(job,es).some(m=>pending(m.state)))return '待验收'
 if(v?.decision==='采纳'&&!readyForReview(snapshot(job,es)))return '待复核'
 if(v&&es.slice(es.indexOf(v)+1).some(e=>e.state||e.decision&&e.id!=='Lumi'))return '待复核'
 return v?.decision==='采纳'?'已验收':v?.decision||'待验收'
}
function overview(){
 const es=events(),ms=snapshot(job,es),done=ms.filter(m=>m.state==='completed').length,live=ms.some(m=>pending(m.state)),bad=ms.filter(issue),all=ms.filter(m=>m.parent==='Lumi'),sign=verdict(es)
 const span=live?elapsed(job.start):clock(es.filter(e=>e.state).at(-1)?.t-job.start)
 const goal=job.goal||job.members.find(m=>m.goal)?.goal||es.find(e=>e.goal)?.goal
 const replay=cut!=null
 const missing=all.some(m=>m.batch_size>all.length)
 const top='<div class="summary"><div class="row"><strong class="grow '+(bad.length?'bad':'')+'">'+(missing?'成员缺报':bad.length?bad.length+' 项需关注':live?'协作中':'执行完成')+'</strong><span class="muted">'+done+' / '+ms.length+' 已提交　'+span+'</span></div><progress aria-label="已提交成员" max="'+Math.max(1,ms.length)+'" value="'+done+'"></progress>'+
 '<div class="row review">'+avatar('Lumi')+'<span class="grow">Lumi · '+sign+'</span>'+(replay?'回放中':bad.length?btn('member','查看异常 →',bad[0].id,'accent'):btn('nav','查看成果 →',2,'accent'))+'</div></div>'
 const crew=ms.map(m=>btn('member',avatar(m.name)+'<span class="grow"><span><strong>'+esc(m.name)+'</strong> <span class="role">'+esc(m.role)+'</span></span><span class="sub">'+esc(String(m.model||'未知模型').replace(/^gpt-(\d[\d.]*)-astra$/i,'GPT-$1').replace(/^gemini-.*neon.*/i,'Neon').replace(/^gemini-.*helium.*/i,'Helium'))+' · '+esc(m.effort||'默认')+'</span>'+(m.state==='running'?'<span class="sub">'+action(es.filter(e=>e.id===m.id&&e.state).at(-1))+'</span>':'')+'</span><span class="right">'+badge(m.state)+'<span class="sub">'+duration(m)+'</span></span>',m.id,'crew')).join('')
 const controls=(job.events.length?btn('play',timer?'暂停':replay?'播放':'▷ 回放'):'')+(replay?btn('exit','退出'):'')
 const scrub=replay?'<input type="range" aria-label="事件回放" id="scrub" min="1" max="'+job.events.length+'" value="'+cut+'">':''
 const activity='<section class="activity"><div class="row"><h2 class="grow">活动时间线</h2>'+controls+'</div>'+scrub+logs(es)+'</section>'
 const team='<section><div class="row"><h2 class="grow">团队成员</h2>'+(replay?'':btn('nav',teamTokens(all)+' tokens ↗',3,'muted'))+'</div>'+crew+'</section>'
 return (goal&&goal!==job.title?'<p>'+esc(goal)+'</p>':'')+top+'<div class="split"><div>'+team+(!compact()?tree(ms):'')+'</div>'+activity+'</div>'+deliveryStats(ms)+(!compact()?table(ms):'')+'<div class="row"><h2 class="grow">验收记录</h2>'+note()+'</div>'+logs(es.filter(e=>e.decision),false)
}
function deliveryStats(ms){
 const stats=data?.guard?.runs?.[job?.id]
 const counts=stats&&Number.isInteger(stats.waits)?'<p class="muted">LCC 等待调用（不含宿主） '+Number(stats.waits)+' 次 · 主控续约 '+Number(stats.beats)+' 次</p>':''
 const labels={strict:'严格监督',bounded:'限时执行',away:'无人值守'}
 const rows=ms.filter(m=>m.protection).map(m=>{
  const items=[labels[m.protection]||'保护状态未知']
  if(m.changed!=null)items.push((m.delivery==='copy'?'副本改动 ':'已写回 ')+Number(m.changed)+' 个文件')
  if(m.source_changed)items.push('源文件已更新，请重新核对')
  if(m.stream_warnings)items.push('流提示 '+Number(m.stream_warnings)+' 条')
  if(m.diagnostics?.includes('quota_refresh_required'))items.push('待更新主控额度快照，仅重排未启动项')
  if(m.round)items.push('续接 '+Number(m.round)+' 次')
  if(m.sample_window?.start&&m.sample_window?.end)items.push('采样 '+time(m.sample_window.start)+'–'+time(m.sample_window.end))
  if(m.host?.cached_input_tokens!=null)items.push('缓存读取 '+fmt(m.host.cached_input_tokens))
  items.push('主控会话增量 '+(m.host?.total_tokens!=null?fmt(m.host.total_tokens)+' tokens':m.sample_window?.fresh===false?'无新样本':'未知'))
  return '<div class="row"><strong>'+esc(m.name)+'</strong><span class="sub">'+esc(items.join(' · '))+'</span></div>'
 })
 return rows.length?'<article><h2>执行与交付</h2>'+counts+rows.join('')+'<p class="muted">按执行期间的会话日志估算，可能含其他工作。并发记录不可相加。</p></article>':''
}
function table(ms){return '<article><h2>成员明细</h2><div class="scroll"><table><thead><tr><th>成员</th><th>任务</th><th>模型 · 档位</th><th>状态</th><th>耗时</th><th>Token</th></tr></thead><tbody>'+ms.map(m=>'<tr><td>'+btn('member',esc(m.name),m.id)+'</td><td>'+esc(m.role)+'</td><td>'+esc(m.model)+' · '+esc(m.effort)+'</td><td>'+badge(m.state)+'</td><td>'+duration(m)+'</td><td>'+fmt(tokens(m.usage,m.usage_complete))+'</td></tr>').join('')+'</tbody></table></div></article>'}

function patch(parent,html){
 const tmpl=document.createElement('template');tmpl.innerHTML=html
 function sync(a,b){
  if(a.nodeType!==b.nodeType||a.nodeName!==b.nodeName||a.nodeType===1&&['data-a','data-v','id'].some(k=>a.getAttribute(k)!==b.getAttribute(k))){a.replaceWith(b);return}
  if(a.nodeType!==1){if(a.data!==b.data)a.data=b.data;return}
  if(a.matches('[data-doc],#search,textarea'))return
  for(const k of a.getAttributeNames())if(!b.hasAttribute(k)&&k!=='open')a.removeAttribute(k)
  for(const {name,value} of b.attributes)if(a.getAttribute(name)!==value)a.setAttribute(name,value)
  if(a.id==='scrub')a.value=cut
  if(!a.hasAttribute('data-start'))children(a,b)
 }
 function children(a,b){
  const list=[...b.childNodes]
  list.forEach((node,i)=>a.childNodes[i]?sync(a.childNodes[i],node):a.append(node))
  while(a.childNodes.length>list.length)a.lastChild.remove()
 }
 children(parent,tmpl.content)
}
function hydrate(){
 for(const el of document.querySelectorAll('[data-doc]')){
  const m=snapshot(job).find(m=>m.id===el.dataset.doc)
  if(!m)continue
  const key=job.id+'|'+m.id+'|'+m.state+'|'+(pending(m.state)?Math.floor(m.t/5):m.t)+'|'+pane
  if(key===el._key)continue
  el._key=key
  const jid=job.id,section=detail?pane:null
  docs(m).then(obj=>{
   if(!el.isConnected||el._key!==key)return
   const sig=JSON.stringify(obj)
   if(el._sig===sig)return
   el._sig=sig
   const blocks=[]
   for(const [k,v] of Object.entries(obj)){
    if(section!==null&&((section===0)!==(k==='prompt')))continue
    const block=document.createElement('details'),h=document.createElement('summary')
    h.textContent=k==='prompt'?'任务指令':k;block.append(h);block.open=k!=='prompt'||section===0
    if(!host&&/\.html$/.test(k)){
     const f=document.createElement('iframe');f.title=k;f.setAttribute('sandbox','allow-scripts');block.append(f)
     api('/ticket',{job:jid,mid:m.id,kind:k}).then(r=>f.src=r.path).catch(()=>block.append('无法预览'))
    }else{const pre=document.createElement('pre');pre.textContent=v;block.append(pre)}
    blocks.push(block)
   }
   el.replaceChildren(...(blocks.length?blocks:[pending(m.state)?'等待提交':'未归档正文']))
  }).catch(()=>{el.textContent='读取失败，重新进入可再试';el._key=null})
 }
}
function docblock(m){return cut!=null?'<p>退出回放后查看归档</p>':'<div data-doc="'+esc(m.id)+'">读取中…</div>'}
function gallery(){
 return '<div class="row"><h2 class="grow">团队 · '+verdict(events())+'</h2>'+note('Lumi','团队验收')+'</div>'+logs(events().filter(e=>e.decision),false)+'<div id="gallery" class="grid">'+snapshot(job).map(m=>'<article><div class="row">'+avatar(m.name)+btn('member',esc(m.name),m.id,'grow')+note(m.id,'验收')+'</div><p>'+esc(m.role)+' · '+badge(m.state)+'</p>'+docblock(m)+'</article>').join('')+'</div>'
}
let returnY=0,originButton
function member(){
 const m=snapshot(job,events()).find(m=>m.id===detail)
 if(!m)return btn('back','← 返回')
 const es=events().filter(e=>e.id===detail)
 return '<div class="row">'+btn('back','← 返回')+'<span class="grow"></span>'+note(m.id,'成员验收')+'</div><div class="row profile">'+avatar(m.name)+'<h1 class="grow">'+esc(m.name)+'</h1>'+badge(m.state)+'</div><p>'+esc(m.role)+'</p><div class="muted">'+esc([m.platform,m.model,m.effort,m.mode].filter(Boolean).join(' · '))+' · '+duration(m)+'</div><div class="tabs">'+['任务','回复','活动','用量'].map((n,i)=>btn('pane',n,i,i===pane?'active':'')).join('')+'</div>'+
 (pane<2?docblock(m):pane===2?logs(es):'<h2>'+fmt(tokens(m.usage,m.usage_complete))+' tokens</h2>'+Object.entries(m.usage||{}).map(([k,v])=>'<p>'+esc(({input:'输入',output:'输出',cache_read:'缓存读取',cache_write:'缓存写入',total_tokens:'总计'})[k]||k)+'　'+fmt(v)+'</p>').join('')+'<small>仅显示已上报的用量，团队合计只统计直属成员。</small>')
}
function render(){
 if(!data)return
 job=data.jobs.find(j=>j.id===id)||data.jobs[0]
 if(id&&job?.id!==id){stop();detail=null;dialog.close()}
 id=job?.id;safety(data.guard);assign();showPending()
 const small=compact(),menu=[0,2,4,7],proj=tab<3&&job
 patch($('nav'),(small?menu:[0,1,2,3,4,5,6]).map(i=>btn('nav',(small?'':icon(i))+(pages[i]||'更多'),i,i===tab||i===7&&!menu.includes(tab)?'active':'')).join(''))
 for(const node of document.querySelectorAll('nav button'))node.setAttribute('aria-current',node.classList.contains('active')?'page':'false')
 patch($('#recent'),'<small>最近任务</small>'+data.jobs.slice(0,6).map(j=>btn('select',esc(j.title),j.id,j===job?'active':'')).join(''))
 $('#jobs').hidden=!proj;$('#export').hidden=!!host||!proj||cut!=null
 $('#crumb').textContent=proj?date(job.start)+'　·　'+[...new Set(job.members.map(m=>m.platform))].join(' + '):'Lumi　/　'+(pages[tab]||'更多')
 const opts=data.jobs.map(j=>'<option value="'+esc(j.id)+'">'+esc(j.title)+'</option>').join('')
 if($('#jobs')._opts!==opts){$('#jobs').innerHTML=opts;$('#jobs')._opts=opts}
 if(id&&$('#jobs').value!==id)$('#jobs').value=id
 const page=[tab<3?id:'',tab,detail,pane,tab===0&&!detail?small:''].join('/'),view=$('#view')
 if(tab===6&&view.querySelector('#pool'))return
 const signed=view.querySelector('.review')?.textContent.includes('已验收')
 const markup=!job&&tab<3?title('Lumi','等待第一项协作任务'):detail?member():[overview,()=>tree(snapshot(job))+(small?'':table(snapshot(job)))+logs(job.events),gallery,costs,historyPage,collection,settings,()=>'<div class="more">'+[1,3,5,6].map(i=>btn('nav',icon(i)+pages[i],i)).join('')+'</div>'][tab]()
 if(page!==lastPage){view.innerHTML=markup;lastPage=page;view.getAnimations().forEach(a=>a.cancel());if(!matchMedia('(prefers-reduced-motion:reduce)').matches)view.animate([{opacity:.64,transform:'translateY(2px)'},{opacity:1,transform:'none'}],{duration:155})}
 else patch(view,markup)
 if(!signed&&cut==null&&view.querySelector('.review')?.textContent.includes('已验收')&&!matchMedia('(prefers-reduced-motion:reduce)').matches)view.querySelector('.review .star').animate([{transform:'rotate(-18deg) scale(.84)'},{transform:'none'}],{duration:210})
 if(cut==null&&(detail||tab===2))hydrate()
 tick()
}
function pause(){clearInterval(timer);timer=null}
function stop(){pause();cut=null}
function select(v){stop();scale=1;detail=null;tab=pane=0;id=v;render();scrollTo(0,0)}
function modal(t){dialog.innerHTML='<div class="row"><div class="grow"></div>'+btn('close','关闭 ×')+'</div>'+t;dialog.showModal()}
function scrub(e){pause();cut=+e.target.value;render()}
document.oninput=e=>{if(e.target.id==='search'){filter=e.target.value;render()}if(e.target.id==='scrub')scrub(e)}
function safety(g){
 const runs=Object.values(g?.runs||{}), live=runs.filter(r=>r.active||r.waiting)
 const r=g?.runs?.[id], action=g?.action||'unknown'
 const label=({stop:'已全局急停',pause:'已暂停派发',unknown:'保护状态未知'})[action]||
 (live.some(v=>v.away===1&&!v.reason)?'含无人值守':live.some(v=>v.away===2&&!v.reason)?'限时执行':live.some(v=>!v.reason)?'监督中':'默认监督')
 const reason=({launch_failed:'启动失败',lost_controller:'主控失联',deadline:'授权到期',clock_changed:'时钟异常',quota_exhausted:'额度耗尽',quota_unknown:'额度未知',quota_stale:'额度过期',cancelled:'已取消',emergency:'急停'})[r?.reason]
 const awaiting=sum(runs.map(x=>x.exit_pending||0))
 const note=action==='unknown'?'请重新打开新版服务，必要时用本地急停命令':action==='stop'?'已禁止新派发，远端仍可能计费'+(g?.unavailable?' · 退出状态未知':''):action==='pause'?'队列已冻结，在途任务仍受时限约束':r?.reason?'本批 · '+(reason||'许可失效'):r&&(r.active||r.waiting)?(r.away?(r.away===2?'限时执行':'无人值守')+' · 截止 '+time(r.expires):'上次主控心跳 '+time(r.beat)):''
 patch($('#safety'),'<div class="row"><strong class="grow">'+label+'</strong>'+(action==='open'?btn('guard','暂停派发','pause'):'')+(action!=='stop'?btn('guard','全局急停','stop','bad'):'')+'</div>'+(live.length?'<small>全局 · '+sum(live.map(x=>x.active))+' 条执行记录 · '+sum(live.map(x=>x.waiting))+' 待启动</small>':'')+(note||awaiting?'<small role="status">'+note+(awaiting?' · '+awaiting+' 项退出待确认':'')+'</small>':''))
}
async function refresh(force=false){
 if(loading){loading='again';return}
 loading=true
 try{
  const d=await api('/state'),prior=data?.jobs[0]?.id,next=d.jobs[0],sig=JSON.stringify(d)
  if(pendingJob&&!d.jobs.some(j=>j.id===pendingJob.id))pendingJob=null
  if(data&&next&&next.id!==prior&&!data.jobs.some(j=>j.id===next.id)){
   if(followLatest(prior,id,next.id,tab===0,cut!=null,dialog.open||detail||scrollY>10||document.activeElement=== $('#jobs')))id=next.id
   else pendingJob=next
  }
  data=d;$('#connection').classList.remove('lost');$('#connection').textContent='已连接'
  if(force||sig!==prev){render();prev=sig}
 }catch(e){$('#connection').classList.add('lost');$('#connection').textContent='正在重连';console.warn(e.name)}
 finally{const repeat=loading==='again';loading=false;if(repeat)refresh(true)}
}
document.onclick=async e=>{
 const b=e.target.closest('button[data-a]');if(!b)return
 const {a,v}=b.dataset
 try{
 if(a==='guard'){
  if(v==='stop'){modal('<h2>停止全部受管任务？</h2><p>撤销所有待派发许可，终止本地执行。远端可能继续计费。解锁不会自动恢复。</p>'+btn('halt','确认全局急停','stop','bad'));return}
  await api('/guard',{action:'pause'});await refresh(true);return
 }
 if(a==='halt'){await api('/guard',{action:'stop'});dialog.close();await refresh(true);return}
 if(a==='nav'){stop();tab=+v;detail=null;render();scrollTo(0,0);if(!b.isConnected)$('nav .active')?.focus({preventScroll:true})}
 if(a==='select'){dialog.close();select(v)}
 if(a==='member'){pause();returnY=scrollY;originButton=b;detail=v;pane=0;render();scrollTo(0,0);$('[data-a=back]').focus()}
 if(a==='back'){const detailOld=detail;detail=null;render();[...document.querySelectorAll('[data-a=member]')].find(el=>el.dataset.v===detailOld&&el.className===originButton.className)?.focus({preventScroll:true});scrollTo(0,returnY)}
 if(a==='pane'){pane=+v;render();$('.tabs .active').focus({preventScroll:true})}
 if(a==='portrait')modal(title('TEAM',v)+(data.jobs.flatMap(j=>j.members.filter(m=>m.name===v).map(m=>btn('select',esc(j.title+' · '+m.role+' · '+m.model),j.id))).join(' ')||'暂无协作记录'))
 if(a==='close')dialog.close()
 if(a==='plus'||a==='minus'){scale=Math.min(2,Math.max(.6,scale+(a==='plus'?.2:-.2)));render()}
 if(a==='play'){
  if(timer)pause()
  else{
   if(!cut||cut>=job.events.length)cut=1
   timer=setInterval(()=>{if(cut<job.events.length)cut++;if(cut>=job.events.length)pause();render()},900)
  }render()
 }
 if(a==='exit'){stop();render()}
 if(a==='web')await api('/web',{})
 if(a==='refresh'){const reply=await api('/refresh',{});notify(reply?.disabled?'计量已关闭，请先在偏好设置启用':'已请求刷新两个账户快照')}
 if(a==='remove'&&!host&&confirm('只移除这条本地看板记录和归档正文？不会改动原始文件。')){await api('/delete',{job:v});await refresh(true)}
 if(a==='save'){await api('/settings',{launch:$('#launch').value,privacy:$('#privacy').checked,meters:$('#meters').checked,refresh:$('#period').value,names:$('#pool').value});await refresh(true);notify('设置已保存')}
 if(a==='note'&&cut==null){dialog.dataset.job=id;modal('<h2>'+esc(v==='Lumi'?'Lumi · 团队验收':who(v))+'</h2><select aria-label="决定" id="decision">'+['待复核','采纳','修正','保留争议','评分','主控记录','实扣'].map(x=>'<option>'+x+'</option>').join('')+'</select><textarea aria-label="验收记录" class="sp" maxlength="1500" placeholder="写下依据或反馈"></textarea>'+btn('submit','保存记录',v))}
 if(a==='submit'&&cut==null&&dialog.dataset.job===job.id){
  const field=$('#modal textarea'),text=field.value.trim()
  if(!text){field.focus();return}
  if($('#decision').value==='采纳'&&!readyForReview(snapshot(job),v)){field.placeholder='请先核实所有结果';$('#modal h2').textContent='结果未齐或待核验，暂不能采纳';return}
  await api('/note',{job:id,mid:v,decision:$('#decision').value,text});dialog.close();await refresh(true)
 }
 }catch(err){if(dialog.open)$('#modal h2').textContent='操作失败，请检查连接或使用本地急停';else notify('操作未完成，请检查输入、连接和隐私设置')}
}

$('#export').onclick=()=>{if(!job||host||cut!=null)return;let a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['# '+job.title+'\n\n'+snapshot(job).map(m=>[m.name,m.model,m.role,m.state,secs(m.seconds??m.wall_seconds),fmt(tokens(m.usage,m.usage_complete))+' tokens'].join(' · ')).join('\n\n')+'\n\n'+job.events.map(e=>time(e.t)+' '+who(e.id)+' '+action(e)).join('\n\n')],{type:'text/markdown'}));a.download='Lumi-'+job.id+'.md';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}
async function connect(){
 layout()
 if(host){
  await host.startBridge()
  const sync=()=>{if(!document.hidden)refresh()}
  sync();setInterval(sync,2800);document.addEventListener('visibilitychange',sync);return
 }
 if(panelPass){
  const res=await fetch('/redeem',{method:'POST',headers:{'X-Lumi-Pass':panelPass}})
  if(!res.ok){$('#connection').textContent='入口过期，请重新打开';return}
  token=session.lcc=(await res.json()).token
 }
 await refresh(true)
 let streaming=false
 setInterval(()=>{if(!streaming&&!document.hidden)refresh()},2200)
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh(true)})
 setInterval(()=>{if(streaming&&!document.hidden)refresh()},60000)
 for(;;){
  try{
    const r=await fetch('/events',{headers:{Authorization:'Bearer '+token}})
    if(!r.ok)throw Error()
    const reader=r.body.getReader()
    streaming=true
    for(;;){
     let {done,value}=await reader.read()
     if(done)break
     if(!document.hidden&&new TextDecoder().decode(value).includes('data:'))await refresh()
    }
  }catch{}
  streaming=false
  await new Promise(r=>setTimeout(r,2000))
 }
}
setInterval(tick,500)
connect().catch(()=>$('#connection').textContent='连接中断')
