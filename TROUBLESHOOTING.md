# 排障

- **找不到 rw**　从仓库执行 ./rw 或使用 ~/.local/bin/rw。安装器不修改 shell 配置。
- **缺少 Ubuntu 软件包**　检查系统版本、联网、apt 索引、universe 和桌面前置库。检查镜像、索引是否同步。摘要不符时停止，不要跳过校验。用户目录内仅解包指定程序，精简服务器可能缺共享库。
- **端口已被占用**　用 rw status 及 ss -ltnp 定位。不要停止未知服务。rw check 在服务未开启时也会失败。
- **桌面黑屏**　确认当前是 X11 且 systemd 用户会话有 DISPLAY 与 XAUTHORITY。Wayland 下选 rw desktop virtual。虚拟显示 :93 必须空闲。切换模式前先保存工作。
- **连接需要授权**　Tailscale 的 NeedsLogin、Serve 的访问授权、VNC 密码和 T3 配对是四项独立检查。优先核对网络身份、HTTPS 与 ACL。不要绕过证书告警。
- **模型不可用**　确认对应 Provider 的登录状态。Codex 备用三路任务仅接受 ChatGPT 登录，使用本机 codex exec 支持的只读选项。T3 的 needs input 可能是正常审批。只批准预期的任务，不要通过全权限模式消除提示。安装器不购买订阅。
- **曲线为空**　运行 rw experiment --rounds 2 后稍等 TensorBoard 扫描。若遇到中断，检查 runs 下的日志和 checkpoint。强制杀进程可能留下 Running，先核对真实进程，不要单凭旧 PID 发信号。
- **缺少 GPU**　控制台使用 nvidia-smi 只读查询。无 NVIDIA 驱动时保留其余功能，不会自动安装驱动。

- **启动蜂群不可用**　检查 `rw status` 和 `rw deepseek check`，在 T3 确认三方已就绪、默认权限与所选项目均为 Supervised。选择项目并填入任务，并行流程另需核算步骤。服务重启后刷新页面。403 时用当前 Linux 账户直接访问 127.0.0.1，检查 /proc/net/tcp 可读性，勿绕过校验。
- **启动结果未知**　先在 T3 以「蜂群 · 」开头的标题查找，避免重复计费。模型与档位来自 T3 缓存，版本不匹配时先核对 0.1.16 的数据结构。会话不会被自动重试。
