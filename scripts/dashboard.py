"""Loopback dashboard with a narrow, same-user T3 launch API."""
import json,subprocess,shutil,socket,os,re,sqlite3
import swarm
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from experiment import ROOT,RUNS,runs,client
WEB=Path(__file__).resolve().parents[1]/'dist'
def call(*args):
    try:return subprocess.run(args,capture_output=True,text=True,timeout=4).stdout.strip()
    except (OSError,subprocess.TimeoutExpired):return ''
def snapshot():
    units={'T3 Code':'research-t3','Desktop':'rw-desktop','TensorBoard':'rw-tensorboard','Tailscale':'rw-network','Dashboard':'rw-dashboard'}
    dsh=(Path.home()/'.local/share/dsh-standalone/open').is_file()
    if dsh: units['DSH']='dsh-standalone'
    try:
        ds=json.loads((ROOT.parent/'research-t3/state/userdata/settings.json').read_text()).get('providerInstances',{}).get('rw_deepseek',{}).get('enabled',False)
    except (OSError,ValueError): ds=False
    services={k:call('systemctl','--user','is-active',v) for k,v in units.items()}
    gpu=call('nvidia-smi','--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu','--format=csv,noheader,nounits')
    agents=[]
    for role in ('research','math','reviewer'):
        f=ROOT/'jobs/latest'/(role+'.txt')
        agents.append([role,call('systemctl','--user','is-active','rw-agent-'+role),f.read_text()[:600] if f.is_file() else ''])
    network=call(str(ROOT/'deps/tailscale_1.106.6_amd64/tailscale'),'--socket='+str(ROOT/'network/tailscaled.sock'),'status','--json')
    disk=shutil.disk_usage(ROOT)
    return dict(deepseek=ds,dsh=dsh,host=socket.gethostname(),services=services,gpu=[r.split(', ') for r in gpu.splitlines() if r.count(',')==4],
                agents=agents,experiments=runs(),disk=round(disk.free/2**30),network=json.loads(network or '{}').get('BackendState','Offline'),
                desktop=(ROOT/'desktop.mode').read_text().strip() if (ROOT/'desktop.mode').exists() else 'offline')
class Handler(BaseHTTPRequestHandler):
    def swarm_request(self):
        host=self.headers.get('Host')
        if (host not in ('127.0.0.1:8770','localhost:8770') or
                not swarm.peer_is_owner(self.client_address,self.server.server_port) or
                self.headers.get('Sec-Fetch-Site','same-origin') not in ('same-origin','none')):
            return self.send_error(403)
        status=200
        try:
            if self.command=='GET' and self.path=='/api/swarm':
                result=swarm.catalog()
            elif self.command=='GET' and self.path=='/api/swarm/history':
                result=swarm.history()
            elif self.command=='POST' and self.path in ('/api/swarm/save','/api/swarm/start'):
                if (self.headers.get('Origin')!='http://'+host or
                        self.headers.get('X-RW-CSRF')!=swarm.CSRF or
                        self.headers.get_content_type()!='application/json' or
                        self.headers.get('Transfer-Encoding')):
                    return self.send_error(403)
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=48000:return self.send_error(413)
                self.connection.settimeout(10)
                result=swarm.submit(json.loads(self.rfile.read(size)),self.path.endswith('/start'))
            else:return self.send_error(404)
        except swarm.Invalid as e:
            status,result=400,dict(error=str(e))
        except (ValueError,OSError,sqlite3.Error,KeyError,TypeError,RecursionError):
            status,result=503,dict(error='无法读取配置或 T3 状态，请检查 rw status 后刷新。')
        self.reply(json.dumps(result,ensure_ascii=False).encode(),'application/json',status)

    def do_POST(self):
        return self.swarm_request()

    def do_GET(self):
        if self.path.startswith('/api/swarm'):return self.swarm_request()
        if self.headers.get('Host') not in ('127.0.0.1:8770','localhost:8770'):return self.send_error(403)
        path=self.path.split('?')[0]
        if path in ('/swarm.js','/swarm.css'):
            data=(WEB/path[1:]).read_bytes();kind='text/javascript' if path.endswith('.js') else 'text/css'
        elif path in ('/','/app.js','/tree.js','/style.css'):
            name,kind={'/':('index.html','text/html'),'/tree.js':('tree.js','text/javascript'),'/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css')}[path]
            data=(WEB/name).read_bytes()
        elif path=='/api/status':data=json.dumps(snapshot(),allow_nan=False).encode();kind='application/json'
        elif m:=re.fullmatch('/api/run/([0-9a-f]{32})',path):
            uid=m[1]
            if not any(r['id']==uid for r in runs()):return self.send_error(404)
            data=json.dumps(dict(history=[v.value for v in client.get_metric_history(uid,'loss')],logs={p.name:p.read_text()[-6000:] for p in (RUNS/uid).glob('*.log') if not p.is_symlink() and p.name in ['stdout.log','stderr.log']})).encode();kind='application/json'
        else:return self.send_error(404)
        self.reply(data,kind)

    def reply(self,data,kind,status=200):
        self.send_response(status);self.send_header('Content-Type',kind+'; charset=utf-8');self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'")
        self.end_headers();self.wfile.write(data)
if __name__=='__main__':
    ThreadingHTTPServer(('127.0.0.1',8770),Handler).serve_forever()
