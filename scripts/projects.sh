#!/bin/bash
set -eu
umask 077
base="${XDG_DATA_HOME:-$HOME/.local/share}/research-t3/projects"
for name in humanoid-locomotion mpc-wbc-ik vla-world-models;do
 mkdir -p "$base/$name"
 if "$(dirname "$0")/t3-local" cli thread list --project "$base/$name" >/dev/null 2>&1; then continue; fi
 "$(dirname "$0")/t3-local" cli project add "$base/$name"
done
