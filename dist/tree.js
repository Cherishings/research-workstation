// Layout by leaf count. SVG viewBox keeps HTML cards and edges in the same space.
let camera=null, filterState='',focusId='',expanded=false;
function graph(r){
 const index=new Map(r.map(x=>[x.id,x])),children=new Map(),seen=new Set(),nodes=[],edges=[];
 for(const x of r){if(!children.has(x.parent))children.set(x.parent,[]);children.get(x.parent).push(x)}
 let leaf=0,maxDepth=0;
 function walk(x,depth){
  if(seen.has(x.id))return null;
  seen.add(x.id);maxDepth=Math.max(depth,maxDepth);
  const kids=(children.get(x.id)||[]).map(c=>walk(c,depth+1)).filter(Boolean);
  const cx=kids.length?(kids[0].cx+kids.at(-1).cx)/2:leaf++*306+153;
  const n={cx,y:depth*222+20,x};nodes.push(n);
  for(const k of kids)edges.push('M'+cx+' '+(n.y+162)+' C'+cx+' '+(n.y+195)+' '+k.cx+' '+(k.y-33)+' '+k.cx+' '+k.y);
  return n
 }
 r.filter(x=>!index.has(x.parent)).forEach(x=>walk(x,0));r.forEach(x=>walk(x,0));
 const width=Math.max(1,leaf)*306,height=maxDepth*222+204;
 const cards=nodes.map(({cx,y,x})=>{
  const state=x.status==='Done'?'good':x.status==='Failed'?'bad':'wait';
  const elapsed=Math.max(0,((x.ended||Date.now())-x.started)/1000);
  const dur=elapsed<60?elapsed.toFixed(1)+' s':Math.floor(elapsed/60)+'m '+Math.floor(elapsed%60)+'s';
  return '<foreignObject x="'+(cx-137)+'" y="'+y+'" width="274" height="162"><div xmlns="http://www.w3.org/1999/xhtml" class="node '+(focusId===x.id?'selected':'')+'"><div class="row"><small>EXPERIMENT · '+esc(x.id.slice(0,6))+'</small><span class="'+state+'">● '+esc(x.status)+'</span></div><button data-run="'+esc(x.id)+'" class="name">'+esc(x.name)+'</button><div class="goal">'+esc(x.tags.objective||x.config.model)+'</div><div class="row stats"><span>lr '+Number(x.config.lr).toPrecision(3)+'</span><span>loss '+Number(x.metrics.loss??NaN).toPrecision(3)+'</span><span>◷ '+dur+'</span></div><div class="tools">'+['Logs','Code','对比'].map(a=>'<button data-'+(a==='对比'?'pick':'run')+'="'+esc(x.id)+'" data-action="'+a+'">'+(a==='对比'&&selected.includes(x.id)?'已选':a)+'</button>').join('')+'</div></div></foreignObject>'
 }).join('');
 return '<div class="paper"><svg id="graph" data-w="'+width+'" data-h="'+height+'" aria-label="实验谱系树"><g fill="none" stroke="#627297" stroke-width="1.6">'+edges.map(p=>'<path d="'+p+'"/>').join('')+'</g>'+cards+'</svg><div class="zoom"><button id="smaller" aria-label="缩小">−</button><button id="fit">适应画布</button><button id="larger" aria-label="放大">+</button></div></div>'
}
function workspace(r,list){
 const shown=r.filter(x=>!filterState||x.status===filterState);
 const controls='<div class="row bar"><select id="filter" aria-label="按状态筛选"><option value="">全部状态</option>'+[...new Set(r.map(x=>x.status))].map(s=>'<option '+(filterState===s?'selected':'')+'>'+esc(s)+'</option>').join('')+'</select><div><button id="tableMode" class="'+(!tree?'on':'')+'">Table</button><button id="treeMode" class="'+(tree?'on':'')+'">Tree</button><button id="expand">'+(expanded?'收起':'⛶ 展开')+'</button></div></div>';
 return '<div class="workspace '+(expanded?'expanded':'')+'">'+controls+(shown.length?(tree?graph(shown):list):'<p>暂无匹配实验。运行 rw experiment --rounds 2 后刷新。</p>')+'</div>'
}
function wireGraph(){
 const svg=$('#graph');if(!svg)return;
 const w=+svg.dataset.w,h=+svg.dataset.h;
 const draw=()=>{const {x,y,k}=camera;svg.setAttribute('viewBox',[x,y,svg.clientWidth/k,svg.clientHeight/k].join(' '))};
 const fit=()=>{const k=Math.min(1.12,svg.clientWidth/w,svg.clientHeight/h);camera={x:(w-svg.clientWidth/k)/2,y:(h-svg.clientHeight/k)/2,k};draw()};
 function zoom(f,u=svg.clientWidth/2,v=svg.clientHeight/2){
  const k=Math.min(2.5,Math.max(.04,camera.k*f));camera.x+=u*(1/camera.k-1/k);camera.y+=v*(1/camera.k-1/k);camera.k=k;draw()
 }
 if(!camera)fit();else draw();
 $('#larger').onclick=()=>zoom(1.25);$('#smaller').onclick=()=>zoom(.8);$('#fit').onclick=fit;
 svg.onwheel=e=>{e.preventDefault();const b=svg.getBoundingClientRect();zoom(e.deltaY>0?.9:1.1,e.clientX-b.left,e.clientY-b.top)};
 let drag;
 svg.onpointerdown=e=>{if(e.target.closest('button'))return;drag=[e.clientX,e.clientY,camera.x,camera.y];svg.setPointerCapture(e.pointerId)};
 svg.onpointermove=e=>{if(!drag)return;camera.x=drag[2]-(e.clientX-drag[0])/camera.k;camera.y=drag[3]-(e.clientY-drag[1])/camera.k;draw()};
 svg.onpointerup=svg.onpointercancel=()=>drag=null;
}
document.addEventListener('change',e=>{if(e.target.id==='filter'){filterState=e.target.value;camera=null;render()}});
window.addEventListener('resize',()=>{if($('#graph')){camera=null;wireGraph()}});
