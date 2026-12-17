#!/bin/bash
set -euo pipefail
umask 077
A="$HOME/.local/share/dsh-standalone"
unit=dsh-standalone.service
src=$(dirname "$(realpath "$0")")
yesplease(){
 local answer
 [[ -t 0 ]] && read -rp "$1 [y/N] " answer && [[ $answer =~ ^([Yy]|[Yy][Ee][Ss])$ ]]
}
shortcut(){
 local desktop
 desktop=$(xdg-user-dir DESKTOP)
 [[ -d "$desktop" && "$desktop" != "$HOME" && -f $A/icon.svg ]] || { echo '无法定位桌面或图标'; exit 1; }
 mkdir -p "$HOME/.local/share/applications"
 local file="$HOME/.local/share/applications/dsh-standalone.desktop"
 cat >"$file" <<EOF
[Desktop Entry]
Type=Application
Name=DeepSeek Harness
Comment=独立启动本机 DSH
Exec="$A/open"
Icon=$A/icon.svg
Terminal=false
Categories=Development;
Actions=Stop;

[Desktop Action Stop]
Name=停止 DSH 服务
Exec="$A/open" stop
EOF
 chmod 700 "$file"
 install -m 700 "$file" "$desktop/dsh-standalone.desktop"
 gio set "$desktop/dsh-standalone.desktop" metadata::trusted true || echo '请右键选择允许启动'
}
install_dsh(){
 [[ $(uname -sm) == 'Linux x86_64' && $HOME =~ ^/[a-zA-Z0-9_./-]+$ ]] || { echo '仅支持 Linux x86_64 和常规主目录路径';exit 2; }
 if [[ -x $A/open && -f $HOME/.config/systemd/user/$unit ]];then echo '复用已有独立 DSH';return;fi
 command -v conda >/dev/null || { echo '请先安装 Miniforge 或 Conda';exit 1; }
 local P tmp
 P=$(conda env list --json | python3 -c 'import json,sys;print(next((p for p in json.load(sys.stdin)["envs"] if p.endswith("/dsh")),""))')
 if [[ -n $P && ! -f "$A/.rw-managed" ]];then echo '已有其他 dsh 环境，未覆盖';exit 1;fi
 mkdir -p "$A"/{app,playground,home} "$HOME/.config/systemd/user"
 if [[ -z $P ]];then
  conda create -n dsh --offline --no-default-packages -y
  P=$(conda run -n dsh printenv CONDA_PREFIX |head -1)
 fi
 [[ $P =~ ^/[a-zA-Z0-9_./-]+/dsh$ ]] || exit 2
 touch "$A/.rw-managed"
 tmp=$(mktemp -d)
 wget -q -O "$tmp/node.tar.xz" https://nodejs.org/dist/v24.22.3/node-v24.22.3-linux-x64.tar.xz
 echo "4f2b175a6d53a5c617a80dba2676238a0688cef28c6da4eba35c7d844e66fcfb  $tmp/node.tar.xz" | sha256sum -c -
 tar -xJf "$tmp/node.tar.xz" -C "$P" --strip-components=1
 env -i HOME="$A/home" PATH="$P/bin:/usr/bin:/bin" npm_config_cache="$A/npm-cache" npm install --prefix "$A/app" --save-exact --no-audit --no-fund --maxsockets=5 @deepseek-ai/dsh@0.3.0-rc.3
 cat >"$P/bin/dsh" <<EOF
#!/bin/bash
set -eu
umask 077
exec /usr/bin/env -i HOME="$A/home" PATH="$P/bin:/usr/bin:/bin" USER="$(id -un)" LANG=C.UTF-8 "$P/bin/node" "$A/app/node_modules/@deepseek-ai/dsh/lib/bin.js" "\$@"
EOF
 cat >"$A/serve" <<EOF
#!/bin/bash
set -eu
umask 077
exec "$P/bin/dsh" web --no-open --host 127.0.0.1 --port 3080 >"\$RUNTIME_DIRECTORY/launch.log" 2>&1
EOF
 chmod 700 "$P/bin/dsh" "$A/serve"
 cp "$A/app/node_modules/@deepseek-ai/dsh-web-frontend/dist/favicon.svg" "$A/icon.svg"
 cat >"$HOME/.config/systemd/user/$unit" <<EOF
[Unit]
Description=DeepSeek Harness (local standalone)
[Service]
WorkingDirectory=$A/playground
RuntimeDirectory=dsh-standalone
RuntimeDirectoryMode=0700
ExecStart=$A/serve
UMask=0077
NoNewPrivileges=yes
EOF
 systemctl --user daemon-reload
 install -m 700 "$src/dsh-open" "$A/open"
 rm -rf -- "$tmp"
}
case "${1:-open}" in
 install)
   if yesplease '是否安装或复用独立 DeepSeek Harness（DSH）？'; then
     install_dsh
     if yesplease '是否创建桌面和应用菜单快捷方式？';then shortcut;fi
     echo '启动请执行 rw dsh'
   else echo '已跳过 DSH';fi;;
 open) [[ -x "$A/open" ]] || { echo '请先运行 rw dsh install';exit 1; };exec "$A/open";;
 stop|start|status) exec systemctl --user "$1" "$unit";;
 shortcut) if yesplease '是否创建 DSH 快捷方式？';then shortcut;fi;;
 *) echo 'rw dsh [install|open|start|stop|status|shortcut]';exit 2;;
esac
