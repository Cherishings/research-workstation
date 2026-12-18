"""Best-effort X11 output blanking. No changes to display geometry or DPMS."""
import ctypes as c
import fcntl
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import time

X = c.CDLL('libX11.so.6')
RR = c.CDLL('libXrandr.so.2')
Ptr, ID, Int = c.c_void_p, c.c_ulong, c.c_int


class Resources(c.Structure):
    _fields_ = [('timestamp', ID), ('config', ID), ('count', Int), ('crtcs', c.POINTER(ID))]


class Info(c.Structure):
    _fields_ = [('timestamp', ID), ('x', Int), ('y', Int), ('width', c.c_uint),
                ('height', c.c_uint), ('mode', ID)]


class Gamma(c.Structure):
    _fields_ = [('size', Int)] + [(ch, c.POINTER(c.c_ushort)) for ch in ('red','green','blue')]


def bind(lib, name, result, *args):
    fn = getattr(lib, name)
    fn.argtypes, fn.restype = args, result
    return fn


open_display = bind(X,'XOpenDisplay',Ptr,c.c_char_p)
root = bind(X,'XDefaultRootWindow',ID,Ptr)
sync = bind(X,'XSync',Int,Ptr,Int)
resources = bind(RR,'XRRGetScreenResourcesCurrent',c.POINTER(Resources),Ptr,ID)
free_resources = bind(RR,'XRRFreeScreenResources',None,Ptr)
info = bind(RR,'XRRGetCrtcInfo',c.POINTER(Info),Ptr,Ptr,ID)
free_info = bind(RR,'XRRFreeCrtcInfo',None,Ptr)
get = bind(RR,'XRRGetCrtcGamma',c.POINTER(Gamma),Ptr,ID)
put = bind(RR,'XRRSetCrtcGamma',None,Ptr,ID,Ptr)
free = bind(RR,'XRRFreeGamma',None,Ptr)
alloc = bind(RR,'XRRAllocGamma',c.POINTER(Gamma),Int)


def outputs(d):
    r = resources(d,root(d))
    if not r:
        raise RuntimeError('RandR unavailable')
    active = []
    try:
        for i in range(r.contents.count):
            cid = r.contents.crtcs[i]
            item = info(d,r,cid)
            if not item:
                raise RuntimeError('Cannot inspect output')
            if item.contents.mode:
                active.append(cid)
            free_info(item)
        if not active:
            raise RuntimeError('No active displays')
        return active
    finally:
        free_resources(r)


def read(d,cid):
    g = get(d,cid)
    if not g or not 2 <= g.contents.size <= 65536:
        raise RuntimeError('No hardware gamma ramp')
    try:
        return tuple(c.string_at(getattr(g.contents,k),g.contents.size*2) for k in ('red','green','blue'))
    finally:
        free(g)


def apply(d, ramps):
    for cid,values in ramps.items():
        g = alloc(len(values[0])//2)
        if not g:
            raise MemoryError
        try:
            for k,v in zip(('red','green','blue'),values):
                c.memmove(getattr(g.contents,k),v,len(v))
            put(d,cid,g)
        finally:
            free(g)
    sync(d,0)


def lock_screen():
    try:
        subprocess.run(['gdbus','call','--session','--dest','org.gnome.ScreenSaver',
                        '--object-path','/org/gnome/ScreenSaver','--method',
                        'org.gnome.ScreenSaver.Lock'],timeout=3,check=True,stdout=subprocess.DEVNULL)
        time.sleep(.65)
    except (subprocess.SubprocessError,OSError):
        print('Screen lock could not be confirmed', file=sys.stderr)


def run(d, test=False):
    folder=Path(os.environ['XDG_RUNTIME_DIR'])
    handle=(folder/'rw-curtain.lock').open('a')
    fcntl.flock(handle,fcntl.LOCK_NB|fcntl.LOCK_EX)
    reveal=folder/'rw-reveal'
    reveal.unlink(missing_ok=True)
    saved={i:read(d,i) for i in outputs(d)}
    dark={i:tuple(bytes(len(v)) for v in rgb) for i,rgb in saved.items()}
    if any(saved[i]==dark[i] for i in saved):
        raise RuntimeError('Output already blank or unsupported')
    ready=False
    def stop(*_):
        raise SystemExit
    signal.signal(signal.SIGTERM,stop)
    signal.signal(signal.SIGINT,stop)
    try:
        apply(d,dark)
        deadline=time.monotonic()+1800
        while time.monotonic()<deadline and not reveal.exists():
            if outputs(d)!=list(saved) or any(read(d,i)!=dark[i] for i in saved):
                raise RuntimeError('Display state changed')
            if not ready:
                print('ready',flush=True)
                ready=True
            if select.select([sys.stdin],[],[],.4)[0]:
                break
    finally:
        signal.signal(signal.SIGTERM,signal.SIG_IGN)
        signal.signal(signal.SIGINT,signal.SIG_IGN)
        if ready and not test:
            lock_screen()
        active=outputs(d)
        apply(d,{i:v for i,v in saved.items() if i in active and len(read(d,i)[0])==len(v[0])})
        handle.close()


if __name__=='__main__':
    display=open_display(None)
    if not display:
        raise SystemExit('X11 required')
    if sys.argv[1:]==['--check']:
        print('Active output gamma sizes:',[len(read(display,i)[0])//2 for i in outputs(display)])
    elif sys.argv[1:]==['--guard']:
        run(display)
    else:
        raise SystemExit(2)
