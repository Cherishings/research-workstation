"""Websockify plugin for authenticated static files and same-origin WebSockets."""
import hmac, os, secrets, sys
from pathlib import Path
ROOT=Path(os.environ.get('XDG_DATA_HOME',Path.home()/'.local/share'))/'research-workstation'
SECRET=ROOT/'gateway-password'
if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1]=='rotate' or not SECRET.exists():
        tmp=SECRET.with_suffix('.'+secrets.token_hex(8))
        with tmp.open('x') as f:f.write(secrets.token_urlsafe(24)+'\n')
        tmp.replace(SECRET)
    sys.exit(0)
from websockify.auth_plugins import BasicHTTPAuth,AuthenticationError
class DesktopAuth(BasicHTTPAuth):
    def __init__(self,src=None):
        if SECRET.stat().st_mode & 0o077:raise PermissionError('Private gateway password required')
        value=SECRET.read_text().strip()
        if len(value)<30:raise ValueError('Invalid gateway password')
        super().__init__('research:'+value)
    def validate_creds(self,username,password):
        return hmac.compare_digest((username+':'+password).encode(),self.src.encode())
    def authenticate(self,headers,target_host,target_port):
        host=headers.get('Host','')
        allowed={'127.0.0.1:6080':'http','localhost:6080':'http'}
        fqdn=ROOT/'desktop-host'
        if fqdn.exists():allowed[fqdn.read_text().strip()+':8443']='https'
        if host not in allowed:raise AuthenticationError(response_code=403)
        if headers.get('Upgrade','').lower()=='websocket' or 'Origin' in headers:
            if headers.get('Origin')!=allowed[host]+'://'+host:raise AuthenticationError(response_code=403)
        super().authenticate(headers,target_host,target_port)
