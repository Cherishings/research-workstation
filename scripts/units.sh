#!/bin/bash
set -euo pipefail
umask 077
U="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
R="${XDG_DATA_HOME:-$HOME/.local/share}/research-workstation"
mkdir -p "$U"
for s in network desktop dashboard tensorboard;do
 target=default.target
 if [[ $s == desktop ]];then target=graphical-session.target;fi
 file="$U/rw-$s.service"
 if [[ -e $file ]] && ! grep -q '^# research-workstation$' "$file";then echo "Unit conflict: $file";exit 1;fi
 cat >"$file" <<UNIT
# research-workstation
[Unit]
Description=Research workstation $s
[Service]
ExecStart="$R/app/scripts/service" $s
UMask=0077
NoNewPrivileges=true
Restart=on-failure
RestartSec=5
TimeoutStopSec=12
[Install]
WantedBy=$target
UNIT
done
systemctl --user daemon-reload
