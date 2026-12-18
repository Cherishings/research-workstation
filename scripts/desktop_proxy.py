"""One authenticated Websockify listener, fixed per-connection Unix targets."""
import os
import select
import socket
import subprocess
import sys
import threading
from pathlib import Path
from urllib.parse import urlsplit

from websockify.websocketproxy import WebSocketProxy, ProxyRequestHandler
from desktop_auth import DesktopAuth, ROOT

HERE = Path(__file__).resolve().parent
STATIC = HERE.parent/'dist'
ASSETS = {'/desk.html':'text/html', '/desk.css':'text/css', '/desk.js':'text/javascript'}


def routes(mode, folder):
    primary = str(folder/'rw-vnc.sock')
    result = {'/websockify':primary}
    if mode in ('dual','physical'):
        result.update({'/physical':primary, '/curtain':primary})
    if mode in ('dual','virtual'):
        result['/virtual'] = primary if mode=='virtual' else str(folder/'rw-virtual.sock')
    return result


class Handler(ProxyRequestHandler):
    def end_headers(self):
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Cache-Control','no-store')
        super().end_headers()

    def do_GET(self):
        path=urlsplit(self.path).path
        if path not in ASSETS:
            return super().do_GET()
        self.auth_connection()
        payload=(STATIC/path[1:]).read_bytes()
        if path=='/desk.html':
            payload=payload.replace(b'__MODE__',self.server.mode.encode())
        self.send_response(200)
        if path=='/desk.html':
            self.send_header('Content-Security-Policy',"default-src 'self'; connect-src 'self' wss://"+self.headers['Host']+
                             " ws://"+self.headers['Host']+"; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
        self.send_header('Content-Type',ASSETS[path]+'; charset=utf-8')
        self.send_header('Content-Length',str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def handle_upgrade(self):
        # Websockify's normal fork-per-client server keeps each selection private.
        path=urlsplit(self.path).path
        if path not in self.server.targets:
            return self.send_error(404)
        if path=='/curtain' and not self.headers.get('Host','').endswith(':8443'):
            return self.send_error(403)
        self.server.unix_target=self.server.targets[path]
        self.handshake=bytearray() if path=='/curtain' else None
        self.guard=None
        super().handle_upgrade()

    def do_proxy(self,target):
        self.backend=target
        try:
            super().do_proxy(target)
        finally:
            if self.guard:
                self.guard.stdin.close()
                self.guard.wait(timeout=7)

    def send_frames(self,bufs=None):
        # TigerVNC RFB 3.8 server bytes: version, security types, challenge,
        # SecurityResult. Never read or persist the client's password here.
        if self.handshake is not None and bufs:
            for block in bufs:
                self.handshake.extend(block[:34-len(self.handshake)])
            if len(self.handshake)==34:
                h,self.handshake=self.handshake,None
                if h[:14]!=b'RFB 003.008\n\x01\x02' or h[30:]!=bytes(4):
                    raise self.CClose(1008,'VNC authentication required')
                self.start_guard()
        return super().send_frames(bufs)

    def start_guard(self):
        self.guard=subprocess.Popen([sys.executable,str(HERE/'curtain.py'),'--guard'],
                                    stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        if not select.select([self.guard.stdout],[],[],5)[0] or self.guard.stdout.readline()!=b'ready\n':
            raise self.CClose(1011,'Cannot verify display curtain')
        def monitor():
            self.guard.wait()
            try:
                self.backend.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        threading.Thread(target=monitor,daemon=True).start()


if __name__=='__main__':
    mode=sys.argv[1]
    targets=routes(mode,Path(os.environ['XDG_RUNTIME_DIR']))
    proxy=WebSocketProxy(RequestHandlerClass=Handler,listen_host='127.0.0.1',listen_port=6080,
                         unix_target=targets['/websockify'],web_auth=True,auth_plugin=DesktopAuth(),
                         web=str(ROOT/'deps/novnc/usr/share/novnc'),file_only=True)
    proxy.mode,proxy.targets=mode,targets
    proxy.start_server()
