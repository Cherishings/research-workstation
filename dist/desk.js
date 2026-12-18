import RFB from './core/rfb.js';

const $=id=>document.getElementById(id);
const labels={
 virtual:['独立虚拟桌面','单独的显示空间，共用已安装的软件与文件。右键桌面打开研究站、VS Code 或终端。切换不会移动原有窗口，也不会自动锁定原桌面。'],
 physical:['原桌面 · 现场可见','远端和笔记本显示相同窗口。现场人员可能看到并操作你的桌面。'],
 curtain:['原桌面 · 实验性遮屏','用 X11 色表压黑物理输出。显卡、夜灯或热插拔可能使画面恢复。最长 30 分钟，退出时会请求锁屏再恢复色表。请先现场验证。']
};
const mode=document.body.dataset.mode;
const buttons=[...document.querySelectorAll('[data-target]')];
const allowed=t=>Object.hasOwn(labels,t) && (mode==='dual'||mode===(t==='curtain'?'physical':t)) &&
 (t!=='curtain'||location.protocol==='https:');
let target,client,secret='',connected=false;
function status(text,warn=false){
 $('status').textContent=text;
 $('status').className=warn?'warn':'';
}
function stop(clear=true){
 const prev=client;
 client=null;connected=false;
 if(prev)prev.disconnect();
 if(clear){secret='';$('password').value=''}
 $('end').disabled=true;
 $('panel').hidden=false;
 $('screen').replaceChildren();
}
function show(t){
 target=t;
 for(const b of buttons)b.setAttribute('aria-pressed',String(b.dataset.target===t));
 $('title').textContent=labels[t][0];$('hint').textContent=labels[t][1];$('error').textContent='';
 status('未连接 · '+labels[t][0]);
}
function connect(){
 $('panel').hidden=true;
 $('end').disabled=false;
 status('正在连接 '+labels[target][0]+'…');
 const scheme=location.protocol==='https:'?'wss':'ws';
 try{
  const r=new RFB($('screen'),scheme+'://'+location.host+'/'+target,{credentials:{password:secret},shared:true});
  client=r;r.scaleViewport=true;r.resizeSession=false;
  r.addEventListener('connect',()=>{
   if(client!==r)return;
   connected=true;
   status({virtual:'独立显示 :93 · 右键桌面打开工具，原桌面请单独锁屏',physical:'现场可见 · 离开前请锁屏',curtain:'已写入黑色色表 · 无法保证现场全黑 · 最长 30 分钟，切换或断开将请求锁屏'}[target],target!=='virtual');
   r.focus();
  });
  r.addEventListener('disconnect',()=>{
   if(client!==r)return;
   const was=connected;
   stop();status('已断开');
   $('error').textContent=was?'连接已结束，重新输入密码可连接。':target==='curtain'?'未能建立遮屏会话。请检查密码与显示支持，未自动切换到可见模式。':'请检查 VNC 密码和桌面状态，稍后重试。';
  });
 }catch{stop();status('连接未建立，请检查浏览器和服务。',true)}
}
for(const b of buttons){
 const t=b.dataset.target;
 b.hidden=!allowed(t);
 b.onclick=()=>{
  if(!allowed(t)||t===target)return;
  if(t==='curtain'&&!confirm(labels[t][1]+' 继续吗？'))return;
  if(t==='physical'&&client&&!confirm('将显示原桌面，现场人员也能看到。继续吗？'))return;
  stop(false);show(t);if(secret)connect();
 };
}
const requested=location.hash.slice(1);
show(allowed(requested)&&requested!=='curtain'?requested:mode==='physical'?'physical':'virtual');
$('login').onsubmit=e=>{e.preventDefault();secret=$('password').value;$('password').value='';connect()};
$('end').onclick=()=>{stop();status('已断开 · 已清除本页 VNC 密码')};
$('full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
window.addEventListener('pagehide',()=>stop());
