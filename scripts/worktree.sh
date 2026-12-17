#!/bin/bash
set -euo pipefail
repo=$(git -C "${1:?repository}" rev-parse --show-toplevel)
role=${2:?coding or experiment}
name=${3:?short task name}
[[ $role == coding || $role == experiment ]] || exit 2
[[ $name =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]{0,55}$ ]] || exit 2
base=$(git -C "$repo" rev-parse --verify 'HEAD^{commit}')
dir="${XDG_DATA_HOME:-$HOME/.local/share}/research-workstation/worktrees"
mkdir -p "$dir"
dest="$dir/$role-$name"
[[ ! -e "$dest" ]] || exit 2
git -C "$repo" worktree add -b "rw/$role/$name" "$dest" "$base"
printf 'Base %s\nReview: git -C %q diff %s\n' "$base" "$dest" "$base"
