import {spawn,execFileSync} from 'node:child_process';
import {setTimeout as sleep} from 'node:timers/promises';
import {existsSync} from 'node:fs';
const root=(process.env.XDG_DATA_HOME||process.env.HOME+'/.local/share')+'/research-t3';
const origin='http://127.0.0.1:3773';
const pid=execFileSync('systemctl',['--user','show','research-t3.service','-p','MainPID','--value'],{encoding:'utf8'}).trim();
if(!execFileSync('ss',['-ltnp','sport = :3773'],{encoding:'utf8'}).includes('pid='+pid+','))throw Error('Check service');
if(existsSync(root+"/chrome/SingletonSocket"))throw Error("Close research Chrome first");
const chrome=spawn('google-chrome',['--headless','--user-data-dir='+root+'/chrome','--remote-debugging-pipe','--no-first-run','--no-default-browser-check','--disable-background-networking','about:blank'],{stdio:['ignore','ignore','ignore','pipe','pipe']});
let id=0,buf='',sessionId;const waiting=new Map();
chrome.stdio[4].setEncoding('utf8').on('data',data=>{buf+=data;let i;while((i=buf.indexOf('\0'))>=0){const m=JSON.parse(buf.slice(0,i));buf=buf.slice(i+1);waiting.get(m.id)?.(m);waiting.delete(m.id)}});
function call(method,params={}){return new Promise((resolve,reject)=>{waiting.set(++id,m=>m.error?reject(Error(method)):resolve(m.result));chrome.stdio[3].write(JSON.stringify({method,params,id,sessionId})+'\0')})}
const evaluate=async expression=>(await call('Runtime.evaluate',{expression,returnByValue:true})).result.value;
const timer=setTimeout(()=>{chrome.kill();process.exit(1)},35000);
try{
 const {targetId}=await call('Target.createTarget',{url:'about:blank'});
 sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId;
 const pair=process.argv[2]==='verify'?origin:execFileSync(root+'/0.1.16/t3',['pair','--base-dir',root+'/state','--ttl','1m'],{encoding:'utf8'}).match(/http:\/\/127\.0\.0\.1:3773\/pair#token=[A-Za-z0-9_-]+/)?.[0];
 if(!pair)throw Error('Pairing unavailable');
 await call('Page.navigate',{url:pair});await sleep(3500);
 if(await evaluate('location.origin')!==origin)throw Error('Unexpected origin');
 const key='t3code:client-settings:v1';
 const patch={threadDetailsItems:{tasks:true,usage:true,context:true,machineLoad:true},toolCallVisibility:"showAll",mathRenderingEnabled:true,sidebarProjectGroupingMode:'repository',effortDisplay:'label',environmentIdentificationMode:'pill',persistComposerContextStrip:true,timestampFormat:'24-hour',usageLimitsShowUsed:true};
 if(process.argv[2]!=='verify')await evaluate(`localStorage.setItem('${key}',JSON.stringify({...JSON.parse(localStorage.getItem('${key}')||'{}'),...${JSON.stringify(patch)}}))`);
 await call('Page.reload');await sleep(3200);
 const saved=JSON.parse(await evaluate(`localStorage.getItem('${key}')`));
 if(!Object.keys(patch).every(k=>typeof patch[k]==='object'?Object.keys(patch[k]).every(i=>saved[k]?.[i]===true):patch[k]===saved[k]))throw Error('Preferences verification failed');
 console.log('Preferences verified',Object.keys(patch));

 if(await evaluate("location.pathname.startsWith('/pair')"))throw Error('Pairing required');
 if(process.argv[2]==='verify'){
 await evaluate(`[...document.querySelectorAll('*')].find(e=>e.children.length===0&&e.textContent.trim()==='Phase 1 · Codex')?.click()??null`);
 await sleep(3000);
 console.log('Test formula rendered:',await evaluate(`!!document.querySelector('[data-markdown-math] svg[aria-label="2+3=5"]')`));
 }
}finally{clearTimeout(timer);sessionId=undefined;await call('Browser.close')}
