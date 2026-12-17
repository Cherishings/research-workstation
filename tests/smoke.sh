#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
for f in rw scripts/{*.sh,service,t3-local};do bash -n "$f";done
python3 -m compileall -q scripts tests
./rw --help |grep 'rw install'
if ./rw share desktop >/dev/null 2>&1;then exit 1;fi
if ./rw join 'bad name' >/dev/null 2>&1;then exit 1;fi
if ./rw stop unlisted >/dev/null 2>&1;then exit 1;fi
./rw check
python3 tests/gateway.py
python3 tests/swarm_test.py
R="${XDG_DATA_HOME:-$HOME/.local/share}/research-workstation"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export XDG_DATA_HOME="$tmp"
run(){ "$R/venv/bin/python" scripts/experiment.py "$@"; }
run --rounds 2 >"$tmp/ids"
run --parent "$(tail -1 "$tmp/ids")" --resume
run --timeout 0.000001
PYTHONPATH=scripts "$R/venv/bin/python" - <<'PY'
import experiment as e
r=e.runs()
assert len(r)==4
assert sorted(x['status'] for x in r)==['Auto-stopped','Done','Done','Done']
a,b,c,d=sorted(r,key=lambda x:x['started'])
assert b['parent']==a['id'] and c['parent']==b['id']
assert [k for k,v in a['config'].items() if b['config'][k]!=v]==['lr']
assert c['metrics']['loss']<b['metrics']['loss']<a['metrics']['loss']
assert all((e.RUNS/x['id']/'config.json').is_file() for x in r)
print('PASS: parent chain, single variable, resume, timeout')
PY
git init -q -b main "$tmp/example"
git -C "$tmp/example" -c user.name=test -c user.email=test@example.invalid commit -qm initial --allow-empty
./rw worktree "$tmp/example" coding tiny
touch "$tmp/research-workstation/worktrees/coding-tiny/only-in-child"
test ! -e "$tmp/example/only-in-child"
test "$(git -C "$tmp/example" branch --show-current)" = main
echo 'PASS: separate worktree, unchanged original checkout'
