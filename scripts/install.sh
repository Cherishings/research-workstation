#!/bin/bash
set -euo pipefail
umask 077
[[ $(uname -sm) == 'Linux x86_64' ]]
root="${XDG_DATA_HOME:-$HOME/.local/share}/research-t3"
mkdir -p "$root"
cd "$root"
if [[ ! -e 0.1.16 ]]; then
 tmp=$(mktemp -d "$root"/stage.XXXXXX)
 trap 'rm -rf -- "$tmp"' EXIT
 pkg=t3-0.1.16-linux-x64.tar.gz
 if [[ -n ${ARCHIVE:-} ]]; then cp "$ARCHIVE" "$tmp/$pkg"; else
 python3 -c 'import sys,urllib.request as u;u.urlretrieve("https://github.com/pingdotgg/t3code/releases/download/v0.1.16/"+sys.argv[1],sys.argv[2])' "$pkg" "$tmp/$pkg"
 fi
 echo "f1ba7ef3a640126cfdffd328e2ddbc3d634aa251189889f10b2242a481d413ca  $tmp/$pkg" | sha256sum -c -
 tar -xzf "$tmp/$pkg" -C "$tmp"
 mv -T "$tmp/t3-0.1.16-linux-x64" 0.1.16
fi
mkdir -p "$root/state/userdata"
if [[ ! -e "$root/state/userdata/settings.json" ]]; then
 printf '%s\n' '{"defaultRuntimeMode":"approval-required"}' >"$root/state/userdata/settings.json"
fi
T3CODE_HOME="$root/state" ./0.1.16/t3 --version
