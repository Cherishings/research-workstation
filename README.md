# Research Workstation

在 Ubuntu 24.04 x86_64 上搭建个人机器人科研环境。入口是一个本机控制台和一条 `rw` 命令。支持 T3 Code、三路只读 Codex、MLflow 实验树、TensorBoard、GPU 监控和 noVNC。私网接入使用独立 Tailscale 身份。

**安装器适用 Ubuntu Desktop 24.04 x86_64。** Windows、iPhone 和其他电脑可作为浏览器客户端。新主机仍须本人登录模型提供商和 Tailscale。不会复制旧机器的密钥或自动授权其他设备。

## 快速开始

从源码目录执行以下命令。默认不加入网络、不开放远程端口、不发送模型请求。首次安装会下载软件，请先查看[安装要求](INSTALL.md)。

```bash
./rw install
./rw help
./rw open
```

也可以将第一步换成 `./rw install --join lab-gpu-01`，按终端提示在浏览器中选择自己的个人网络。每台主机应使用不同名称。安装后可直接运行 `~/.local/bin/rw`。

| 目标 | 命令或页面 |
|---|---|
| 控制台 | [Overview](http://127.0.0.1:8770/) · `rw status` · `rw check` |
| 编程助手 | `rw t3` · `rw project /absolute/path` · `rw delegate MODEL` · `rw worktree REPO coding TASK` |
| 只读并行验证 | `rw agents start` · `rw agents status` · `rw agents stop math` |
| 实验 | `rw experiment --rounds 2` · [曲线](http://127.0.0.1:6006/) |
| 虚拟桌面 | `rw password` 后在 [noVNC](http://127.0.0.1:6080/vnc.html?resize=scale&reconnect=1) 输入密码 |
| 共享已登录的桌面 | `rw desktop physical` 仅限 X11。切换会断开当前桌面连接并结束虚拟桌面进程 |
| 远程接入 | 先读[访问限制](SERVICES.md)，再执行 `rw join NAME` 和授权后的分享命令 |

命令使用订阅或 API 时可能产生费用。T3 审批模式允许用户批准动作，不构成只读隔离。严格的三路验证使用 Codex CLI。实验示例只运行标量优化，自动建议由规则生成，未连接机器人、真实训练或云算力。

## 文档

[安装与复现](INSTALL.md) · [架构与角色](ARCHITECTURE.md) · [服务与回滚](SERVICES.md) · [排障](TROUBLESHOOTING.md) · [验收范围](ACCEPTANCE.md) · [上游致谢](THIRD_PARTY.md) · [MIT](LICENSE)
