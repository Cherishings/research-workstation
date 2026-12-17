// Keep the draft mounted during dashboard polling and navigation.
const swarmView=(()=>{
 const labels={codex:['Codex','主持与构思','◇'],claudeAgent:['Claude Code','独立审核','✳'],rw_deepseek:['DeepSeek','按清单执行','≈']};
 let cat,loading=false,busy=false;
 const el=id=>document.getElementById('sw-'+id);
 const opt=(value,text)=>'<option value="'+esc(value)+'">'+esc(text)+'</option>';
 const field=(id,title,items)=>'<label>'+title+'<select id="sw-'+id+'">'+items+'</select></label>';
 async function api(suffix='',body){
  const r=await fetch('/api/swarm'+suffix,body?{method:'POST',headers:{'Content-Type':'application/json','X-RW-CSRF':cat.csrf},body:JSON.stringify(body)}:{});
  const x=await r.json().catch(()=>({error:'请在本机使用同一用户打开研究站，重新加载页面。'}));
  if(!r.ok)throw Error(x.error);
  return x;
 }
 function config(){
  return {project:el('project').value,mode:el('mode').value,roles:Object.fromEntries(cat.agents.map(({id})=>
   [id,{model:el(id).value,effort:el(id+'-level').value,duty:el(id+'-duty').value}]))};
 }
 function levels(a,chosen){
  const m=a.models.find(x=>x.id===el(a.id).value),s=el(a.id+'-level');
  s.disabled=!m?.efforts.length;
  s.innerHTML=s.disabled?opt('','模型默认'):m.efforts.map(v=>opt(v.id,v.name)).join('');
  if(!s.disabled)s.value=chosen??m.efforts.find(v=>v.id===a.level)?.id??m.efforts[0].id;
 }
 function sync(){
  const p=cat.projects.find(x=>x.id===el('project').value);
  el('path').textContent=p?p.path+(p.git?'':'  ·  非 Git 目录，执行写入前需准备隔离副本'):'选择 T3 中已登记的项目';
  el('extra').hidden=el('mode').value!=='parallel';
  const unavailable=cat.agents.filter(a=>!a.models.length).map(a=>labels[a.id][0]);
  const ready=p&&cat.agents.every(a=>el(a.id).value&&el(a.id+'-level').selectedIndex>=0&&el(a.id+'-duty').value.trim());
  el('warning').textContent=unavailable.length?'请先在 T3 配置或启用 '+unavailable.join('、'):(!cat.supervised||p?.supervised===false)?'请将 T3 默认权限和项目权限设为 Supervised。':p&&!ready?'请补全分工并重新选择不可用的模型或档位。':'';
  el('save').disabled=busy||!ready;
  el('start').disabled=busy||!ready||!cat.supervised||!p?.supervised||!el('task').value.trim()||(!el('extra').hidden&&!el('steps').value.trim());
 }
 async function send(launch){
  if(busy)return;
  busy=true;sync();
  el('message').textContent=launch?'正在创建 T3 主会话…':'正在保存…';
  try{
   const body={config:config()};
   if(launch)Object.assign(body,{task:el('task').value,steps:el('steps').value,requestId:crypto.randomUUID()});
   await api(launch?'/start':'/save',body);
   el('message').textContent=launch?'主会话已创建。请在下方进入 T3 查看委派与审批。':'配置已保存到本机。';
  }catch(e){el('message').textContent=e.message+(launch?' 重试前请先检查 T3 会话。':'')}
  finally{busy=false;sync();if(launch)records()}
 }
 async function records(){
  const box=el('history');
  if(!box)return;
  const state={waiting:'等待审批或输入',running:'运行中',completed:'已完成',failed:'失败',interrupted:'已中断',starting:'等待运行',cancelled:'已取消'};
  const row=x=>'<div class="sw-run"><div>'+esc(x.title)+'<br><span>'+esc([x.model,x.effort].filter(Boolean).join(' · '))+'</span></div><em>'+esc(state[x.status]||x.status)+'</em>'+link(3773,'进入 T3',esc(x.route))+'</div>';
  try{
   const items=await api('/history');
   box.innerHTML=items.map(r=>'<section><small>'+new Date(r.time*1000).toLocaleString()+'</small>'+(r.leader?row(r.leader):esc(r.title)+' · 请到 T3 核实')+r.children.map(row).join('')+'</section>').join('')||'还没有从这里启动的会话。子任务实际创建后会显示在这里。';
  }catch(e){box.textContent=e.message}
 }
 function mount(c,draft){
  const cfg=draft?.config||c.config;
  const cards=c.agents.map(a=>{
   const [name,role,icon]=labels[a.id];
   return '<article><div class="sw-name"><i>'+icon+'</i><div><b>'+name+'</b><br><span>'+role+'</span></div></div>'+
    field(a.id,'模型',a.models.map(m=>opt(m.id,m.name)).join('')||opt('','未就绪'))+
    field(a.id+'-level','推理强度','')+'<label>具体分工<textarea id="sw-'+a.id+'-duty" maxlength="400" rows="4">'+esc(cfg?.roles[a.id]?.duty??a.duty)+'</textarea></label></article>';
  }).join('');
  $('#swarm').innerHTML=`<article><div class="row"><b>T3 蜂群</b><span>${c.supervised?'● Supervised · 监督模式':'请检查审批设置'}</span></div>
   <div class="sw-grid sw-pair">${field('project','项目',opt('','选择项目')+c.projects.map(p=>opt(p.id,p.name)).join(''))}
   ${field('mode','协作流程',opt('staged','分阶段 · 提案 → 审核 → 修订 → 确认后执行')+opt('parallel','并行只读 · 审核 + 指定核算'))}</div><div id="sw-path"></div></article>
   <div class="sw-grid">${cards}</div>
   <article><label>本轮任务<textarea rows="3" maxlength="6000" id="sw-task" placeholder="写下目标、已有证据和验收条件。新会话不会自动读取之前的对话。"></textarea></label>
   <div id="sw-extra" hidden><label>DeepSeek 核算步骤<textarea id="sw-steps" maxlength="1200" rows="2" placeholder="明确给出输入和计算步骤，仅核算，不运行命令。"></textarea></label></div>
   <p>启动会新建 Codex 会话，委派由 T3 审批。任务内容会发给所选服务，可能按量计费。请勿填写密钥。</p>
   <div id="sw-warning"></div><div class="row"><span role="status" id="sw-message"></span><div><button id="sw-save">保存配置</button> <button id="sw-start">启动蜂群 ↗</button></div></div></article>
   <article><div class="row"><b>最近会话</b>${link(3773,'打开 T3')}</div><div id="sw-history">正在读取…</div></article>
   <details><summary>独立工具与 Codex 只读任务</summary><div id="sw-tools"></div></details>`;
  el('project').value=cfg?.project||'';
  el('mode').value=cfg?.mode||'staged';
  for(const a of c.agents){
   const role=cfg?.roles[a.id];
   el(a.id).value=role?.model??a.models.find(m=>m.id===a.preferred)?.id??a.models[0]?.id??'';
   levels(a,role?.effort);
   el(a.id).onchange=()=>{levels(a);sync()};
  }
  for(const k of ['task','steps','message'])if(draft)el(k)[k==='message'?'textContent':'value']=draft[k];
  $('#swarm').oninput=sync;
  el('save').onclick=()=>send(false);
  el('start').onclick=()=>send(true);
  sync();
 }
 return async (data,refresh=false)=>{
  if(loading||!data)return;
  if(!cat||(refresh&&!busy)){
   loading=true;
   try{
    const next=await api();
    if(busy)return;
    const draft=cat?{config:config(),task:el('task').value,steps:el('steps').value,message:el('message').textContent}:null;
    cat=next;mount(cat,draft);
   }catch(e){if(cat)el('message').textContent=e.message;else $('#swarm').textContent=e.message;return}
   finally{loading=false}
  }
  el('tools').innerHTML=pre('rw t3 · rw delegate · rw agents start · rw agents status · rw dsh')+pre((data.deepseek?'rw deepseek check':'rw deepseek')+' · '+(data.dsh?'rw dsh stop':'rw dsh install'))+data.agents.map(([name,s,v])=>card(name+' · '+s,pre(v))).join('');
  records();
 };
})();
