#!/bin/bash
set -euo pipefail
umask 077
R="${XDG_DATA_HOME:-$HOME/.local/share}/research-workstation"
export PATH="$PATH:/usr/lib/chatgpt/resources"
roles=(research math reviewer)
case "${1:-help}" in
 start)
  command -v codex >/dev/null || { echo 'Install and sign in to Codex first'; exit 1; }
  codex login status 2>&1 |grep -q ChatGPT || { echo "ChatGPT login required. API billing is disabled for this shortcut."; exit 1; }
  mkdir -p "$R/jobs"
  exec 9>"$R/jobs/.lock"
  flock -n 9 || exit 2
  if systemctl --user is-active --quiet rw-agent-{research,math,reviewer}.service; then echo 'Busy';exit 2;fi
  job=$(mktemp -d "$R/jobs/run.XXXXXXXX")
  mkdir "$job/empty"
  ln -sfn "$job" "$R/jobs/latest"
  prompts=('Research: Explain one benefit of paired seeds.' 'Math: Give the mean of 2,4,6.' 'Reviewer: Give one fairness check for a locomotion ablation.')
  for i in 0 1 2;do
   role=${roles[i]}
   systemd-run --user --unit="rw-agent-$role" --collect -p UMask=0077 -p MemoryMax=1536M -p CPUQuota=100% -p TasksMax=128 -p RuntimeMaxSec=150 -p "WorkingDirectory=$job/empty" -p "StandardOutput=append:$job/$role.log" -p "StandardError=append:$job/$role.log" "$(command -v codex)" exec --ephemeral --skip-git-repo-check --ignore-user-config -s read-only -c 'approval_policy="never"' -c 'features.multi_agent=false' -o "$job/$role.txt" --json "Do not use tools, inspect files, delegate or modify anything. Answer in one short sentence. ${prompts[i]} ${2:-}"
  done
  echo "$job";;
 status)
  for role in "${roles[@]}"; do
   echo "$role: $(systemctl --user is-active rw-agent-$role.service || true)"
   test ! -f "$R/jobs/latest/$role.txt" || cat "$R/jobs/latest/$role.txt"
   echo
  done;;
 stop)
  case "${2:-all}" in
   all) for role in "${roles[@]}";do systemctl --user stop "rw-agent-$role.service" 2>/dev/null || true;done;;
   math|reviewer|research) systemctl --user stop "rw-agent-$2.service";;
   *) exit 2;;
  esac;;
 *) echo 'agents start [short context] | status | stop [research|math|reviewer|all]';;
esac
