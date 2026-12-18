# 从 Windows 或 Ubuntu 切换远程桌面

这份指南可交给控制端上的 AI 助手。请仅检查本机客户端、私网 DNS、HTTPS 和桌面连接。登录、密码输入和设备批准由本人完成。不要索取凭据、创建公网入口、扩大访问规则或重启工作站。

## 工作站端的一次性准备

Ubuntu 24.04，已登录 X11，具备 dbus-run-session、Xauthority 和研究站桌面依赖。新版安装默认仅提供虚拟桌面。共享物理屏幕需要本人在工作站执行 `rw desktop dual`。首次从旧版升级前先保存旧虚拟桌面中的工作。旧服务重启会结束它管理的虚拟会话。

已安装旧版本时，在更新后的仓库根目录执行以下命令即可只升级桌面组件。先确认没有人在使用远程连接，备份目录仅本人可读。若用过自定义 XDG_DATA_HOME，请沿用原设置。

```bash
set -eu
R="${XDG_DATA_HOME:-$HOME/.local/share}/research-workstation"
B=$(mktemp -d "$R/desktop-backup.XXXXXX")
cp -a "$R/app" "$R/desktop.mode" "$B/"
echo "$B"
cp scripts/{service,units.sh,desktop_proxy.py,curtain.py,check.py} "$R/app/scripts/"
cp dist/{app.js,desk.html,desk.css,desk.js} "$R/app/dist/"
cp rw "$R/app/"
"$R/app/scripts/units.sh" virtual
"$R/app/rw" desktop dual
"$R/app/rw" check
```

若尚未配置 Tailscale，请遵照 [私网设置](SERVICES.md) 核实访问策略，仅允许本人到工作站 TCP 8443，再启用私网 Serve。已有分享无需重新授权。出门前请先锁定工作站，保持通电、联网且不挂起。登录后自启依赖图形会话，注销或重启需要重新登录。

## 回到控制端

1. 用 [Windows](https://tailscale.com/download/windows) 或 [Ubuntu](https://tailscale.com/download/linux) 官方客户端登录同一私人网络。不要覆盖既有公司网络配置。无需在控制端安装研究站。若提示设备审批，在个人管理后台核对自己的设备后再批准。
2. 浏览器打开 `https://<工作站的完整 MagicDNS 域名>:8443/desk.html`。以 Serve 输出为准，不跳过 HTTPS 警告。入口用户名 `research`，使用独立入口密码，再在页面输入 VNC 密码。经典 `/vnc.html` 仍保留，双桌面下它直连现场可见的原桌面。
3. 在浏览器顶部换桌面，保持同一标签页。切换不重启服务，已登录的切换页在内存中复用 VNC 密码。点「断开」或刷新清除引用，关闭全部相关浏览器窗口以结束浏览器缓存的 HTTP 认证。在公共电脑上请勿使用。
4. 页面无法打开时，Windows PowerShell 运行 `Test-NetConnection <完整域名> -Port 8443`。Ubuntu 用 `getent ahostsv4 <完整域名>` 检查解析。未带密码的 HTTPS 请求返回 401 属正常现象。不要启用公网 Funnel。

## 顶栏的三个选择

| 选项 | 适用场景 | 注意 |
|---|---|---|
| 独立虚拟桌面 | 默认选择。看日志、打开研究站、编辑同一批文件 | 独立 Xvfb 显示 :93。物理桌面需单独锁屏。不会迁移原窗口 |
| 原桌面 · 可见 | 继续操作原有 Codex、VS Code 和其他窗口 | 现场同步显示，切换前先锁屏 |
| 原桌面 · 遮屏 | 需要原有窗口并想减少现场窥屏 | 仅私网 HTTPS，首次使用必须在现场核验。实验性功能，不能承诺物理屏幕全黑 |

虚拟桌面中右键空白处可打开终端、研究站、蜂群和 VS Code。也可使用 `rw open`、`rw swarm`、`rw t3` 或 `rw editor`。Chrome 与 VS Code 使用独立配置目录，首次可能需要配对或登录。仍以同一 Linux 用户读写文件，不要同时编辑同一个未保存的文件。其他单实例程序可能复用物理窗口。虚拟桌面不保证硬件 OpenGL 或仿真可视化与物理桌面一致。断开不等于停止程序，重要训练仍建议用 tmux 或独立服务。

遮屏在两层认证通过后保存活动显示输出色表，写入黑色色表并回读。远程图像来自 X11 帧缓冲。切换、检测到断开、色表异常、运行 `rw reveal` 或满 30 分钟后，守护进程会尝试锁定 GNOME 并恢复色表。网络中断检测可能延迟。无法建立遮屏时不会自动改连可见模式。重新连接可选虚拟桌面，在其终端运行 `rw reveal`。驱动、夜灯、扩展屏、硬件光标、挂起和异常退出可能造成短暂或持续可见、锁屏失败或显示未恢复。不要把遮屏当作安全隔离。物理键鼠仍可使用。

需要更强的防窥保障时，请先锁定原桌面，用虚拟桌面工作。若必须操作原窗口，优先用不接触屏幕、不挡通风口的独立不透光遮挡物，并照顾外接屏。不要用布包住运行中的电脑。

## 停止与回滚

- `rw stop desktop` 停止网关和 VNC。单独的虚拟桌面服务保留其窗口。需要撤销分享时先执行 `rw unshare desktop`，这会断开远程连接。
- `rw desktop physical` 或 `rw desktop virtual` 限制网关能连接的显示，属于工作站端管理命令，会重启共享服务。远程日常切换用网页按钮。
- `rw status` 查看状态。只有保存全部虚拟工作后才可执行 `rw stop virtual`，它会关闭虚拟窗口和所属进程。使用 `rw start virtual` 启动，双桌面网关也会自动拉起此服务。
- 回滚前在工作站本地保存虚拟会话，在没有远程用户时停止 desktop 和 virtual。将备份中的 app 与 desktop.mode 恢复到原处，移走本次新增的 rw-virtual.service 用户单元，运行 `systemctl --user daemon-reload` 和 `rw start desktop`。完整卸载仍用 `rw uninstall`。备份与虚拟应用配置含私人数据，请勿提交。
