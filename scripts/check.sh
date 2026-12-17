#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
./t3-local status
R="${XDG_DATA_HOME:-$HOME/.local/share}/research-t3"
python3 - "$R" <<'PY'
import sys,json,urllib.request,pathlib
r=pathlib.Path(sys.argv[1])/'state'
assert urllib.request.build_opener(urllib.request.ProxyHandler({})).open('http://127.0.0.1:3773/',timeout=5).status==200
assert json.loads((r/'userdata/settings.json').read_text())['defaultRuntimeMode']=='approval-required'
for name in ['codex','claudeAgent']:
 p=json.loads((r/'caches'/(name+'.json')).read_text())
 print(name,p['version'],p['status'],p['auth']['status'])
 assert p['installed'] and p['status']=='ready' and p['auth']['status']=='authenticated'
PY
for d in humanoid-locomotion mpc-wbc-ik vla-world-models; do
 ./t3-local cli thread list --project "$R/projects/$d" >/dev/null
 echo "$d OK"
done
