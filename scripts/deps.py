"""Download user-local runtime dependencies without altering apt or Python."""
import hashlib, os, re, shutil, subprocess, sys, tarfile, tempfile, urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
root=Path(os.environ.get('XDG_DATA_HOME',Path.home()/'.local/share'))/'research-workstation'
root.mkdir(mode=0o700,parents=True,exist_ok=True)
(root/'deps').mkdir(mode=0o700,exist_ok=True)
def get(url,file,digest):
    with urllib.request.urlopen(url,timeout=75) as r,file.open('wb') as f: shutil.copyfileobj(r,f)
    if hashlib.sha256(file.read_bytes()).hexdigest()!=digest: raise ValueError('Bad SHA256 '+url)
def deb(name):
    if (root/'deps'/name/'usr').is_dir():return
    data=subprocess.check_output(['apt-cache','show','--no-all-versions',name],text=True)
    prop=lambda k:re.search('^'+k+': (.+)$',data,re.M)[1]
    with tempfile.TemporaryDirectory() as tmp:
        file=Path(tmp)/'pkg.deb'
        for mirror in ['https://archive.ubuntu.com/ubuntu/','https://mirrors.tuna.tsinghua.edu.cn/ubuntu/','https://mirrors.ustc.edu.cn/ubuntu/']:
            try: get(mirror+prop('Filename'),file,prop('SHA256'));break
            except OSError:
                if mirror.endswith('ustc.edu.cn/ubuntu/'): raise
        with tempfile.TemporaryDirectory(dir=root/'deps') as stage:
            extracted=Path(stage)/name
            subprocess.run(['dpkg-deb','-x',file,extracted],check=True)
            extracted.rename(root/'deps'/name)
        print(name,prop('Version'),flush=True)
def tailscale():
    version='1.106.6'
    base='tailscale_'+version+'_amd64'
    if all((root/'deps'/base/n).is_file() for n in ('tailscale','tailscaled')):return
    url='https://pkgs.tailscale.com/stable/'+base+'.tgz'
    with tempfile.TemporaryDirectory() as tmp:
        file=Path(tmp)/'ts.tgz'
        digest='c5913f5e0ffe507759df6bdc318c6668b808dd798dd48ccdb085403c3b702eb7'
        get(url,file,digest)
        with tarfile.open(file) as t:
            for binary in ['tailscale','tailscaled']:
                t.extract(base+'/'+binary,root/'deps',filter='data')
        print('tailscale',version,digest,flush=True)
def codex():
    dest=root/'deps'/'codex-0.178.0'
    if (dest/'bin/codex').exists():return
    with tempfile.TemporaryDirectory(dir=root/'deps') as tmp:
        pkg=Path(tmp)/'codex.tgz'
        get('https://registry.npmjs.org/@openai/codex/-/codex-0.178.0-linux-x64.tgz',pkg,'8e5bdc15a331b143e1c35863af855f29c1d420d97d5548906aa412a0ba3058ef')
        with tarfile.open(pkg) as t:t.extractall(tmp,filter='data')
        src=Path(tmp)/'package/vendor/x86_64-unknown-linux-musl'
        subprocess.run([src/'bin/codex','--version'],check=True)
        src.rename(dest)
if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1]=='desktop':
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(deb,['tigervnc-scraping-server','tigervnc-tools','novnc','python3-websockify','xvfb','fluxbox','xterm','libimlib2t64','libutempter0']))
    elif sys.argv[1]=='network': tailscale()
    elif sys.argv[1]=='codex':codex()
    else: raise SystemExit('expected desktop, codex or network')
