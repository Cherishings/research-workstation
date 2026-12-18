"""Fail-closed checks for both the static client and WebSocket upgrade."""
import base64,http.client,os,secrets
from pathlib import Path
root=Path(os.environ.get('XDG_DATA_HOME',Path.home()/'.local/share'))/'research-workstation'
secret=(root/'gateway-password').read_bytes().strip()
def request(password,ws=False,origin='http://127.0.0.1:6080',path=None):
    h={'Origin':origin}
    if password:h['Authorization']='Basic '+base64.b64encode(b'research:'+password).decode()
    if ws:h.update({'Connection':'Upgrade','Upgrade':'websocket','Sec-WebSocket-Protocol':'binary','Sec-WebSocket-Version':'13','Sec-WebSocket-Key':base64.b64encode(secrets.token_bytes(16)).decode()})
    with_conn=http.client.HTTPConnection('127.0.0.1',6080,timeout=4)
    try:
        with_conn.request('GET',path or ('/websockify' if ws else '/vnc.html'),headers=h)
        return with_conn.getresponse().status
    finally:with_conn.close()
for ws in [False,True]:
    for pw in [None,secrets.token_bytes(16).hex().encode()]:
        status=request(pw,ws)
        print('WebSocket' if ws else 'HTTP','incorrect' if pw else 'anonymous',status)
        assert status==401
assert request(secret,True,'https://example.invalid')==403
assert request(secret)==200
print('PASS: origin rejected, authenticated page available')

for path in ('/desk.html','/desk.css','/desk.js'):
    assert request(None,path=path)==401 and request(secret,path=path)==200
assert request(secret,True,path='/curtain')==403
assert request(secret,True,path='/unlisted')==404
if (root/'desktop.mode').read_text().strip()=='dual':
    for path in ('/virtual','/physical'):
        assert request(None,True,path=path)==401
        assert request(secret,True,'https://example.invalid',path)==403
print('PASS: dual desktop assets, target allowlist and authentication')
