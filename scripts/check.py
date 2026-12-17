"""Non-invasive local smoke checks."""
import socket, subprocess, urllib.request, json,time
http=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def check():
    listeners=subprocess.check_output(['ss','-H','-ltn'],text=True).splitlines()
    for port in (3773,5909,6080,6006,8770):
        addresses={line.split()[3] for line in listeners if line.split()[3].endswith(':'+str(port))}
        if addresses!={f'127.0.0.1:{port}'}:raise RuntimeError(f'Unexpected bind for {port}: {addresses}')
    for port,path in [(3773,'/'),(6080,'/vnc.html'),(6080,'/core/rfb.js'),(6006,'/'),(8770,'/api/status')]:
        with http.open(f'http://127.0.0.1:{port}{path}',timeout=8) as r:
            if r.status!=200:raise RuntimeError(path)
            if port==8770:
                state=json.load(r)
                if any(v!='active' for v in state['services'].values()):raise RuntimeError(state['services'])
                print('Network:',state['network'],'Desktop:',state['desktop'])
    with socket.create_connection(('127.0.0.1',5909),3) as s:
        if s.recv(12)!=b'RFB 003.008\n':raise RuntimeError('RFB version')
        s.sendall(b'RFB 003.008\n')
        if s.recv(2,socket.MSG_WAITALL)!=bytes([1,2]):raise RuntimeError('Expected only VncAuth')
    print('PASS: loopback bindings, HTTP, RFB authentication required')
for i in range(10):
    try:check();break
    except (RuntimeError,OSError):
        if i==9:raise
        time.sleep(1)
