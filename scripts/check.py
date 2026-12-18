"""Non-invasive local smoke checks."""
import os,base64
from pathlib import Path
import subprocess, urllib.request, json,time
http=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def check():
    listeners=subprocess.check_output(['ss','-H','-ltn'],text=True).splitlines()
    for port in (3773,6080,6006,8770):
        addresses={line.split()[3] for line in listeners if line.split()[3].endswith(':'+str(port))}
        if addresses!={f'127.0.0.1:{port}'}:raise RuntimeError(f'Unexpected bind for {port}: {addresses}')
    if any(l.split()[3].endswith(':5909') for l in listeners):raise RuntimeError('Unexpected TCP VNC listener')
    try:http.open('http://127.0.0.1:6080/vnc.html',timeout=3)
    except urllib.error.HTTPError as e:
        if e.code!=401:raise
    else:raise RuntimeError('Missing gateway auth')
    root=Path(os.environ.get('XDG_DATA_HOME',Path.home()/'.local/share'))/'research-workstation'
    token=base64.b64encode(b'research:'+(root/'gateway-password').read_bytes().strip()).decode()
    for port,path in [(3773,'/'),(6080,'/desk.html'),(6080,'/desk.js'),(6080,'/vnc.html'),(6080,'/core/rfb.js'),(6006,'/'),(8770,'/api/status')]:
        req=urllib.request.Request(f'http://127.0.0.1:{port}{path}')
        if port==6080:req.add_unredirected_header('Authorization','Basic '+token)
        with http.open(req,timeout=8) as r:
            if r.status!=200:raise RuntimeError(path)
            if port==8770:
                state=json.load(r)
                if any(v!='active' for k,v in state['services'].items() if k!='DSH'):raise RuntimeError(state['services'])
                print('Network:',state['network'],'Desktop:',state['desktop'])
    folder=Path(os.environ['XDG_RUNTIME_DIR'])
    names=['rw-vnc.sock']+(['rw-virtual.sock'] if state['desktop']=='dual' else [])
    for name in names:
        sock=folder/name
        if not sock.is_socket():raise RuntimeError('Missing desktop socket')
        if sock.stat().st_mode & 0o077:raise RuntimeError('Insecure socket')
    # Half-open RFB probes count as bad logins and can blacklist the shared socket.
    # The opt-in tests/desktop.py exercises the complete credentials exchange.
    print('PASS: loopback bindings, gateway authentication, private VNC sockets')
for i in range(10):
    try:check();break
    except (RuntimeError,OSError):
        if i==9:raise
        time.sleep(1)
