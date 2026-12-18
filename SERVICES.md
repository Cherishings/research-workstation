# 服务、网络与回滚

所有 Web 服务只监听 127.0.0.1。默认不会向 LAN 或公网发布。不要将 VNC 端口、Websockify 或控制台绑定到通配地址，不要开启 Funnel。回环只能限制网络来源，不能隔离同一主机上的其他用户。

| 名称 | 端口 | 生命周期 |
|---|---|---|
| t3 | 3773 | research-t3.service 临时用户单元，按需启动 |
| virtual | X11 :93，无 TCP 监听 | rw-virtual.service，由双桌面或虚拟模式拉起，停止会结束虚拟会话 |
| desktop | 私有 Unix 套接字和 6080 | rw-desktop.service，VNC 及 Websockify 一起启停 |
| network | 私有 Unix socket | rw-network.service，Tailscale 用户态隧道 |
| dashboard | 8770 | rw-dashboard.service，仅本机 |
| tensorboard | 6006 | rw-tensorboard.service，仅本机 |

对表中名字运行 `rw start NAME`、`rw stop NAME`、`rw status`。除 t3 外，可用 `rw enable NAME`、`rw disable NAME` 控制登录自启。桌面单元依赖图形会话。启用用户系统服务不保证注销后或开机无人登录时可用，脚本不启用 linger。停止桌面将结束其虚拟桌面进程，请先保存工作。日志示例为 `journalctl --user -u rw-desktop -n 30`。T3 自身日志在 research-t3/state/userdata/logs。日志可能含对话，不要公开。

## 桌面

在可信本机终端运行 `rw gateway` 查看用户名 research 和独立的随机入口密码（192 位随机数）。Websockify 对页面和 WebSocket 升级分别检查 HTTP Basic 认证，并限制浏览器来源。用 `rw gateway rotate` 轮换入口密码，会重启桌面服务。浏览器可能在会话中缓存入口密码，使用完毕关闭所有私密窗口。第二步在 noVNC 输入 VNC 密码，两组密码均不使用系统账户密码。它们是两道口令，不能替代硬件 MFA。入口凭据文件仅允许当前用户访问，勿截图、分享或上传。VNC 不再监听 TCP，仅使用运行目录下权限 0600 的 rw-vnc.sock。同一 Linux 账户内的程序可以访问该套接字和凭据。

**远程仅允许 Tailscale Serve HTTPS/WSS**。本机 HTTP 限回环。不要通过 HTTP 反向代理分享，不要映射路由器端口。首次从旧版本更新时，在保存工作后停止旧的 Serve 映射，执行 `systemctl --user restart rw-desktop` 再运行 `rw check`，最后重新核对策略并分享。

初始密码由 secrets 随机生成，仅存于用户私有目录。使用 `rw password` 在可信本地终端查看，建议立即用 `rw passwd` 更改。传统 VncAuth 仅使用前 8 个字符，不能独立保护公网流量。改密后初始密码文件移除。VNC 密码文件为可逆混淆，应视为密钥。虚拟桌面运行 Xvfb、Fluxbox 与 xterm，同一用户身份可以访问本机文件，不能作为隔离沙箱。物理模式需要已登录的 X11 用户会话，远端可以看到并控制本人屏幕。[双桌面切换](REMOTE.md)使用同一私网入口，切换连接无需撤销分享。noVNC 提供缩放、全屏和重连选项，不更改物理显示器分辨率。多屏切换和剪贴板依赖具体服务端支持。

## 个人网络

1. 运行 `rw join lab-gpu-01`，在官方页面登录个人 tailnet。到管理台核对设备归属与审批状态。若已有系统 Tailscale，此工具创建的是另一份独立身份。不要重复加入公司设备。用户态模式不改系统 DNS、路由、SSH 或防火墙。
2. 在 Windows、iPhone 或另一授权设备上安装 [Tailscale 官方客户端](https://tailscale.com/download)，本人登录相同网络。用 `rw peers` 和 `rw ping 对端名称` 核对连接。查阅 [MagicDNS](https://tailscale.com/docs/features/magicdns) 和 [Grants](https://tailscale.com/docs/features/access-control/grants)。核对既有放行规则，只允许已选设备访问此节点的 TCP 8443 或 443。全网放行策略下不能直接使用下列分享命令。策略由网络所有者控制，工具不改写。开启 HTTPS 前注意证书透明度日志可能公开设备域名。
3. 确认来源和目标限制后执行 `rw share desktop --acl-reviewed` 或 `rw share t3 --acl-reviewed`。该标志用于人工确认，程序不会读取企业策略。通过 [Serve](https://tailscale.com/docs/reference/tailscale-cli/serve) 输出的 HTTPS 地址访问，桌面在地址后加 `/desk.html`。使用授权设备和未授权设备分别验证。T3 仍需单独配对。不要转发配对链接或在命令行 URL 中放密码。
4. `rw unshare desktop` 或 `rw unshare t3` 撤销转发，之后才停止对应本地服务。Serve 后台映射会持久保留。退出身份用 `rw leave`，再从管理台检查设备。若设置了公网或其他私网服务，本工具不会改动这些服务。
5. 用户态节点只提供显式 Serve 转发，不自动开放 SSH，也不给宿主机建立透明的 tailnet 路由。需要 VS Code Remote SSH 时，另行审批系统级 Tailscale 及既有 OpenSSH 访问策略。禁止将任意 SSH 入口自动透传。

## 冷备份、卸载和恢复

先取消运行中的作业、关闭专用 Chrome、解除转发。停止五项服务后，用 `rw backup /绝对路径/已存在的加密目录` 备份到两个数据目录之外。备份含私有身份和项目，不可上传。用 tar -tzf 校验文件列表，恢复前保留原目录。若永久停用，先撤销转发并退出网络，再运行 `rw uninstall`，它停止服务、移除注册的用户单元及本工具的 rw 软链接，数据和程序保留。确认备份后可将两个数据目录移至离线存储。回滚时在同机恢复冷备份，重新执行对应版本的安装器恢复依赖和单元。跨设备只迁移研究数据，勿复制网络与认证身份。

## 可选 DeepSeek

- T3 内的 DeepSeek 使用独立 CODEX_HOME。运行 `rw deepseek remove` 仅移除该实例。设置备份和模型目录保留在用户数据目录的 rw-deepseek 下。密钥单独保存在 ~/.config/rw-deepseek，停用时可在开放平台撤销。研究站的常规备份不包含该目录或独立 DSH 数据。
- `rw dsh` 启动并打开带临时认证的本地界面，`rw dsh start` 仅启动，`rw dsh status` 查看状态，`rw dsh stop` 停止，`rw dsh shortcut` 确认后添加图标。服务按需运行，绑定 127.0.0.1:3080。不要分发启动链接。
- DSH 独立于 rw uninstall。若要卸载，先停止 DSH，移除用户 systemd 目录的 dsh-standalone.service，运行 `systemctl --user daemon-reload`。移除桌面和应用目录中 dsh-standalone.desktop。确认 dsh 环境专用于此组件后可执行 `conda env remove -n dsh`。保留 ~/.local/share/dsh-standalone/home 和 playground，另行备份后再清理程序文件。

### T3 蜂群

复用 dashboard 和 t3，无新增常驻进程。用 `rw start dashboard`、`rw stop dashboard`、`rw status` 管理。关闭页面或停止 dashboard 不会停止 T3 任务，须在 T3 内停止。配置与最近 20 条启动索引位于 `${XDG_DATA_HOME:-~/.local/share}/research-workstation/swarm/`，文件权限 0600。索引标题含任务开头 48 个字符，T3 自身保留会话。停控制台后可备份并移走该目录以重置，恢复原目录即可回滚。卸载沿用 `rw uninstall`。
