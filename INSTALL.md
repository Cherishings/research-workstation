# 安装与复现

在已登录桌面的普通用户终端执行。需要 Ubuntu 24.04 amd64、systemd 用户会话、可用 Ubuntu main 和 universe 软件包索引、Git、系统 Python 3.12、pkg_resources、X11 客户端库、xauth、mcookie、xdpyinfo、ss、tar 和 dpkg-deb。精简系统可能缺少前置依赖。管理员可审查后安装缺少的 Ubuntu 包，脚本不会调用 sudo。预留至少 3 GiB。请勿在共享多用户主机上直接启用本机服务。

1. 获取源码并进入仓库。运行 `./rw install`。脚本将程序放在 `~/.local/share/research-workstation` 和 `~/.local/share/research-t3`，并将 rw 链接到 `~/.local/bin`。支持 XDG_DATA_HOME，安装与 systemd 会话必须使用相同值。用户服务写入 `~/.config/systemd/user`。命令可重复执行，不自动升级已存在的程序。
2. T3 独立程序无需 npm。若本机有 Google Chrome 和支持内置模块的 Node.js 22+，安装时会尝试配置专用浏览器。否则在浏览器访问 http://127.0.0.1:3773/ 并运行 `rw pair`。配对链接等同于授权，不得发给其他人。手动开启 Appearance → Render math 和 Sidebar → Project grouping。可在关闭专用窗口后用 `node scripts/browser.mjs` 重新配对。
3. 复用原有 Codex、Claude Code 或 VS Code 扩展。未检测到 Codex 时，从官方 npm 包提取 0.178.0 Linux 版，按 SHA-256 校验后保存于本工具私有目录。运行 rw login 登录。Claude Code 按需自行安装并配置。仅启动服务不会发起推理。通过 T3 选择模型并检查 Supervised。启动器尝试从系统 PATH、ChatGPT 安装目录与 Anthropic VS Code 扩展查找 CLI。
4. 默认项目是三个空目录。用 `rw project /path/to/repo` 接入自己的 Git 工作区。真实项目需要独立审批和代码审查。
5. 运行 `rw check`。访问控制台后，运行 `rw experiment --rounds 2`，检查两条父子记录及 TensorBoard。需要网络时按 SERVICES.md 配置。服务启动不会自动批准 tailnet 设备。

默认使用本机 apt 索引获取桌面依赖。重新部署时不要跨设备复制 network、chrome、vnc.pass 或认证目录。新机器须使用新身份。升级前做冷备份并在测试账号核对新版服务和数据迁移。
