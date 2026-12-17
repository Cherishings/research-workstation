#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
R="${XDG_DATA_HOME:-$HOME/.local/share}/research-workstation"
mkdir -p "$R"
if [[ ! -x "$R/uv" ]]; then
python3 - "$R" <<'PY'
import sys,urllib.request,io,zipfile,hashlib,pathlib
url='https://files.pythonhosted.org/packages/7d/8e/9a205ae3201d5fcb6665900ed9b5ff0b02938787ce88668c40cf5b8800c4/uv-0.13.17-py3-none-manylinux2014_x86_64.manylinux_2_17_x86_64.whl'
b=urllib.request.urlopen(url,timeout=90).read()
if hashlib.sha256(b).hexdigest()!='e7e1c02b0855c86a7c13c35eaf41392b81d94de407e325d34a3e1ab733edfc32': raise ValueError('uv checksum')
z=zipfile.ZipFile(io.BytesIO(b));target=pathlib.Path(sys.argv[1])/'uv'
target.write_bytes(z.read(next(n for n in z.namelist() if n.endswith('/bin/uv') or n.endswith('/scripts/uv'))));target.chmod(0o700)
PY
fi
export UV_NO_CONFIG=1 UV_CACHE_DIR="$R/uv-cache" UV_INDEX_URL=https://pypi.org/simple
[[ -x "$R/venv/bin/python" ]] || "$R/uv" venv --python /usr/bin/python3 "$R/venv"
"$R/uv" pip install --python "$R/venv/bin/python" -r requirements.txt
