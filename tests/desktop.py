"""Authenticate over the noVNC WebSocket. Do not request screen pixels or send input."""
import os,base64,socket,struct,sys
from pathlib import Path
from cryptography.hazmat.primitives.ciphers import Cipher,modes
from cryptography.hazmat.decrepit.ciphers.algorithms import TripleDES
root=Path(os.environ.get('XDG_DATA_HOME',Path.home()/'.local/share'))/'research-workstation'
password=(root/'initial-password').read_bytes().strip()
auth=base64.b64encode(b'research:'+(root/'gateway-password').read_bytes().strip())
target=sys.argv[1] if len(sys.argv)>1 else 'websockify'
if target not in ('physical','virtual','websockify'):raise SystemExit('expected physical, virtual or websockify')
with socket.create_connection(('127.0.0.1',6080),5) as s:
    key=base64.b64encode(os.urandom(16))
    s.sendall(b'GET /'+target.encode()+b' HTTP/1.1\r\nHost: 127.0.0.1:6080\r\nOrigin: http://127.0.0.1:6080\r\nAuthorization: Basic '+auth+b'\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Protocol: binary\r\nSec-WebSocket-Key: '+key+b'\r\n\r\n')
    f=s.makefile('rb')
    assert b'101' in f.readline()
    while f.readline() not in (b'\r\n',b''):pass
    def send(b):
        mask=os.urandom(4)
        s.sendall(bytes([130,128+len(b)])+mask+bytes(c^mask[i%4] for i,c in enumerate(b)))
    buf=bytearray()
    def read(n):
        while len(buf)<n:
            typ,size=f.read(2);assert typ==130 and size<126
            buf.extend(f.read(size))
        chunk=bytes(buf[:n]);del buf[:n];return chunk
    version=read(12);assert version==b'RFB 003.008\n';send(version)
    assert read(2)==bytes([1,2]);send(bytes([2]))
    key=bytes(int(f'{b:08b}'[::-1],2) for b in password)
    send(Cipher(TripleDES(key*3),modes.ECB()).encryptor().update(read(16)))
    assert read(4)==bytes(4);send(bytes([1]))
    print('WebSocket + VNC authenticated. Size:',struct.unpack('>HH',read(4)))
