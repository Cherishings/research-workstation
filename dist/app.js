const $=s=>document.querySelector(s),esc=v=>String(v??'').replace(/[&<>"']/g,x=>'&#'+x.charCodeAt(0)+';');
const pages=['Overview','Agents','Experiments','GPU Monitor','Remote Desktop','TensorBoard','Services','Settings'];
let data,page=location.hash==="#agents"?1:location.hash==="#desktop"?4:0,tree=true,selected=[],detail='';
const card=(h,b)=>'<article><h2>'+esc(h)+'</h2>'+b+'</article>',pre=v=>'<pre>'+esc(v)+'</pre>';
const link=(port,title,path='')=>'<a target="_blank" rel="noreferrer" href="http://127.0.0.1:'+port+'/'+path+'">'+title+' ↗</a>';
const table=(titles,rows)=>'<table><thead><tr>'+titles.map(t=>'<th>'+t+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
function render(){
 $('nav').innerHTML=pages.map((p,i)=>'<button data-page="'+i+'" class="'+(i===page?'on':'')+'">'+p+'</button>').join('');
 $('h1').textContent=pages[page];if(!data)return;
 $('#view').hidden=page===1; $('#swarm').hidden=page!==1; if(page===1){swarmView(data);return}
 const {services,gpu,agents,experiments:r,host,network,disk,desktop}=data;
 $('#host').textContent=host+'   /   '+new Date().toLocaleTimeString();
 const servicesView=card('本机服务',table(['服务','systemd 状态'],Object.entries(services).map(([k,v])=>[esc(k),v==='active'?'<em>● active</em>':esc(v)]))+pre('Tailscale · '+network));
 const hardware=gpu.length?gpu.map(([name,u,m,t,c])=>card(name,'<div class="row"><span>GPU '+esc(u)+'%</span><span>'+esc(c)+' °C</span></div><progress max="100" value="'+Number(u)+'"></progress><p>显存 '+esc(m)+' / '+esc(t)+' MiB</p><progress max="'+Number(t)+'" value="'+Number(m)+'"></progress>')).join(''):card('GPU','未检测到 NVIDIA GPU');
 const display=(x,level)=>['<button data-run="'+esc(x.id)+'">'+(level?'└─ '.repeat(level):'')+esc(x.name)+'</button>',esc(x.status),Number(x.config.lr).toPrecision(3),Number(x.metrics.loss??NaN).toPrecision(4),esc(x.id.slice(0,8)),'<button data-pick="'+esc(x.id)+'">'+(selected.includes(x.id)?'已选':'对比')+'</button>'];
 const mkTable=xs=>table(['实验','状态','学习率','Loss','Run ID','配置'],xs.map(x=>display(x,0)));
 const list=card('实验记录 · '+r.length,'<button data-page="2">查看实验树 ↗</button>'+mkTable(r.slice(0,6)));
 const panel=page===2?workspace(r,card('实验列表',mkTable(r.filter(x=>!filterState||x.status===filterState)))):'';
 const compare=r.filter(x=>selected.includes(x.id));
 const comp=compare.length===2?card('配置差异',table(['参数',...compare.map(x=>esc(x.id.slice(0,8)))],Object.keys(compare[0].config).filter(k=>compare[0].config[k]!==compare[1].config[k]).map(k=>[esc(k),...compare.map(x=>esc(x.config[k]))]))):'';
 const metrics='<div class="grid">'+[['正在运行',Object.values(services).filter(v=>v==='active').length+' / '+Object.keys(services).length],['实验',r.length],['GPU',gpu.length],['可用空间',disk+' GiB']].map(([k,v])=>card(k,'<strong>'+v+'</strong>')).join('')+'</div>';
 $('#view').innerHTML=[metrics+hardware+list+servicesView,'',panel+comp+detail,hardware,desktopView(desktop),card('TensorBoard',link(6006,'查看训练曲线')+pre('rw experiment --rounds 2')),servicesView+card('在终端管理服务',pre('rw start desktop\nrw stop desktop\nrw status\nrw help')),card('设备与权限',pre(host+'\nTailscale · '+network+'\n'+desktop+' desktop\nCodex CLI · read-only × 3\n每路 1 CPU / 1536 MiB / 150 s')+'<p>蜂群仅从本机启动，其他页面只读。使用 rw help 查看登录、访问限制、备份和卸载命令。</p>')][page];wireGraph();
}
async function load(){try{const res=await fetch('/api/status');data=await res.json();render()}catch{$('#host').textContent='无法读取状态 · 请检查 rw status'}}
document.addEventListener('click',async e=>{
 const t=e.target,d=t.dataset;
 if(t.id==='refresh'){if(page===1)swarmView(data,true);return load()}
 if(d.page!==undefined){page=Number(d.page);history.replaceState(null,'',page===1?'#agents':page===4?'#desktop':location.pathname);detail=''}
 if(t.id==='treeMode'||t.id==='tableMode'){tree=t.id==='treeMode';camera=null}
 else if(t.id==='expand'){expanded=!expanded;camera=null}
 else if(!d.run&&!d.pick&&d.page===undefined)return;
 if(d.run||d.pick)expanded=false;
 if(d.pick)selected=selected.includes(d.pick)?selected.filter(x=>x!==d.pick):selected.concat(d.pick).slice(-2);
 if(d.run){
  focusId=d.run;const x=data.experiments.find(x=>x.id===d.run),{history:h,logs}=await (await fetch('/api/run/'+d.run)).json();
  const max=Math.max(...h,1e-12),points=h.map((y,i)=>[i*600/Math.max(1,h.length-1),110-100*y/max].join(',')).join(' ');
  detail=card(x.name,(d.action==='Code'?pre('Commit '+x.tags.commit+'\nBranch '+x.tags.branch+'\nWorktree '+x.tags.worktree):'')+'<svg viewBox="0 0 600 120" aria-label="loss"><polyline fill="none" stroke="#908aff" stroke-width="3" points="'+points+'"/></svg>'+pre(JSON.stringify(x,null,2))+'<details '+(d.action==='Logs'?'open':'')+'><summary>Logs</summary>'+pre(JSON.stringify(logs,null,2).replaceAll('\\n','\n'))+'</details>'+pre('rw experiment --parent '+x.id+' --lr 0.1\nrw experiment --parent '+x.id+' --resume'));page=2
 }
 render();if(d.run||d.pick)$('#view').lastElementChild?.scrollIntoView({block:'nearest'})
});render();load();setInterval(()=>{if([0,1,3,6].includes(page))load()},10000);

function desktopView(mode){
 const dual=mode==='dual',virt=dual||mode==='virtual',phys=dual||mode==='physical';
 const item=(name,desc,target,label)=>card(name,'<p>'+desc+'</p>'+link(6080,label,'desk.html#'+target));
 return card('桌面切换 · '+(dual?'双桌面已启用':esc(mode)),
  '通过 noVNC 连接，切换只影响当前浏览器。回家后用私网网址的 /desk.html，顶部可直接切换。'+
  pre('rw desk    ·    rw desktop dual    ·    rw reveal'))+
  '<div class="grid">'+
  (virt?item('独立虚拟桌面','独立窗口，共用文件和软件。右键打开研究站、蜂群或 VS Code。','virtual','打开虚拟桌面'):'')+
  (phys?item('物理桌面 · 现场可见','继续操作已经打开的程序。在本机连接自己可能看到画面递归。','physical','打开原桌面'):'')+'</div>'+
  (phys?card('原桌面遮屏 · 实验性','<p>仅在私网 HTTPS 切换页选择「原桌面 · 遮屏」。30 分钟后或断线时请求锁屏并恢复输出。驱动、夜灯或热插拔可能使画面提前恢复，请先现场验证。紧急恢复可运行 rw reveal。</p>'):'')+
  card('经典 noVNC',link(6080,'打开经典界面','vnc.html?resize=scale&reconnect=1')+pre('rw gateway  ·  rw password'));
}
