# 安装与复现

在已登录桌面的普通用户终端执行。需要 Ubuntu 24.04 amd64、systemd 用户会话、可用 Ubuntu main 和 universe 软件包索引、Git、系统 Python 3.12、pkg_resources、X11 客户端库、xauth、mcookie、xdpyinfo、ss、tar 和 dpkg-deb。精简系统可能缺少前置依赖。管理员可审查后安装缺少的 Ubuntu 包，脚本不会调用 sudo。预留至少 3 GiB。请勿在共享多用户主机上直接启用本机服务。

1. 获取源码并进入仓库。运行 `./rw install`。脚本将程序放在 `~/.local/share/research-workstation` 和 `~/.local/share/research-t3`，并将 rw 链接到 `~/.local/bin`。支持 XDG_DATA_HOME，安装与 systemd 会话必须使用相同值。用户服务写入 `~/.config/systemd/user`。命令可重复执行，不自动升级已存在的程序。
2. T3 独立程序无需 npm。若本机有 Google Chrome 和支持内置模块的 Node.js 22+，安装时会尝试配置专用浏览器。否则在浏览器访问 http://127.0.0.1:3773/ 并运行 `rw pair`。配对链接等同于授权，不得发给其他人。手动开启 Appearance → Render math 和 Sidebar → Project grouping。可在关闭专用窗口后用 `node scripts/browser.mjs` 重新配对。
3. 复用原有 Codex、Claude Code 或 VS Code 扩展。未检测到 Codex 时，从官方 npm 包提取 0.178.0 Linux 版，按 SHA-256 校验后保存于本工具私有目录。运行 rw login 登录。Claude Code 按需自行安装并配置。仅启动服务不会发起推理。通过 T3 选择模型并检查 Supervised。启动器尝试从系统 PATH、ChatGPT 安装目录与 Anthropic VS Code 扩展查找 CLI。
4. 默认项目是三个空目录。用 `rw project /path/to/repo` 接入自己的 Git 工作区。真实项目需要独立审批和代码审查。
5. 运行 `rw check`。访问控制台后，运行 `rw experiment --rounds 2`，检查两条父子记录及 TensorBoard。需要网络时按 SERVICES.md 配置。服务启动不会自动批准 tailnet 设备。

默认使用本机 apt 索引获取桌面依赖。重新部署时不要跨设备复制 network、chrome、vnc.pass 或认证目录。新机器须使用新身份。升级前做冷备份并在测试账号核对新版服务和数据迁移。

## DeepSeek

Ubuntu 研究站运行 `rw deepseek`。需要已安装 T3 和支持自定义 Responses 模型目录的 Codex CLI。此命令只向官方 /models 验证 API Key，不发送对话。填写密钥前确认终端可信。DSH 的账号授权不能代替此密钥。进入 T3 的新会话选择 DeepSeek，发送消息会按量收费。

- `rw deepseek key` 隐藏输入新密钥，验证通过后启用。密钥文件仅当前用户可读，位于 `~/.config/rw-deepseek/api-key`。同用户进程仍可能读取，请勿分享或提交。
- `rw deepseek check` 验证 API 模型目录。该检查不测试余额、推理或工具权限。
- `rw dsh install` 需要 Conda、wget、tar、xz、systemd 用户会话和 GNOME 桌面工具。使用独立 dsh 环境及校验过的 Node 24.22.3，安装 npm 包 @deepseek-ai/dsh 0.3.0-rc.3。复用现有独立安装，不覆盖其他同名 Conda 环境。选择快捷方式前会再次询问。非交互跳过可选安装。DSH 需自行登录。
- Windows 可只使用浏览器。若需要单独装 DSH，在已安装 Node.js 24.22.3 或同系列更新版本及 npm 的 PowerShell 中，审阅并执行 `.\dsh-windows.ps1`。第一次确认后仅在当前用户 LocalAppData 下安装 DSH，第二次确认才创建桌面快捷方式。使用现有 Node 和 DSH 默认账户配置。按 Ctrl+C 停止。卸载时保留个人数据，移除该快捷方式和 LocalAppData 下 ResearchWorkstation-DSH 中的 node_modules。无需更改系统执行策略。
