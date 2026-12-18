# Research Workstation

在 Ubuntu 24.04 x86_64 上搭建个人机器人科研环境。入口是一个本机控制台和一条 `rw` 命令。支持 T3 Code、三路只读 Codex、MLflow 实验树、TensorBoard、GPU 监控和 noVNC。私网接入使用独立 Tailscale 身份。

**安装器适用 Ubuntu Desktop 24.04 x86_64。** Windows、iPhone 和其他电脑可作为浏览器客户端。新主机仍须本人登录模型提供商和 Tailscale。不会复制旧机器的密钥或自动授权其他设备。

## 快速开始

从 [GitHub](https://github.com/Cherishings/research-workstation) 获取源码。默认不加入网络、不开放远程端口、不发送模型请求。首次安装会下载软件，请先查看[安装要求](INSTALL.md)。

```bash
git clone https://github.com/Cherishings/research-workstation.git
cd research-workstation
./rw install
./rw help
./rw open
```

也可以将安装命令换成 `./rw install --join lab-gpu-01`，按终端提示在浏览器中选择自己的个人网络。每台主机应使用不同名称。安装后可直接运行 `~/.local/bin/rw`。

| 目标 | 命令或页面 |
|---|---|
| 控制台 | [Overview](http://127.0.0.1:8770/) · `rw status` · `rw check` |
| 编程助手 | `rw t3` · `rw project /absolute/path` · `rw delegate MODEL` · `rw worktree REPO coding TASK` |
| T3 蜂群配置 | `rw swarm` 打开 Agents，选择项目、模型、推理强度和分工 |
| 只读并行验证 | `rw agents start` · `rw agents status` · `rw agents stop math` |
| 实验 | `rw experiment --rounds 2` · [曲线](http://127.0.0.1:6006/) |
| 双桌面切换 | [Windows / Ubuntu 连接指南](REMOTE.md) · `rw desktop dual` 启用 · `rw desk` 打开切换页 |
| 桌面双层认证 | `rw gateway` 查看入口凭据，`rw password` 查看初始 VNC 密码，在 [noVNC](http://127.0.0.1:6080/desk.html) 依次输入 |
| 共享已登录的桌面 | `rw desktop physical` 仅限 X11。切换会断开当前桌面连接并结束虚拟桌面进程 |
| 远程接入 | 先读[访问限制](SERVICES.md)，再执行 `rw join NAME` 和授权后的分享命令 |

命令使用订阅或 API 时可能产生费用。T3 审批模式允许用户批准动作，不构成只读隔离。严格的三路验证使用 Codex CLI。实验示例只运行标量优化，自动建议由规则生成，未连接机器人、真实训练或云算力。

## 文档

[安装与复现](INSTALL.md) · [架构与角色](ARCHITECTURE.md) · [服务与回滚](SERVICES.md) · [排障](TROUBLESHOOTING.md) · [验收范围](ACCEPTANCE.md) · [上游致谢](THIRD_PARTY.md) · [MIT](LICENSE)


## 实验谱系

在控制台打开 **Experiments → Tree**。每个卡片对应一个实际 MLflow run，曲线连接父子实验。可以拖动画布、滚轮缩放、展开、按状态过滤或切换到 Table。筛选时隐藏父节点的实验会作为独立根节点显示。点击名称查看指标，Logs 展开日志，Code 显示记录的 Git 版本和工作目录。选择两条记录可对比参数。实验代码未纳入 Git 时显示 unversioned。此视图由本仓库实现，独立于 T3 的 Agent 线程树。

## DeepSeek 与可选的 DSH

已部署的 Ubuntu 研究站运行 `rw deepseek` 即可。首次在隐藏输入提示中填写[开放平台 API Key](https://platform.deepseek.com/api_keys)，验证通过后在 T3 新会话选择 **DeepSeek → DeepSeek-Flash / DeepSeek-V4-Pro**。原来的 Codex、Claude 和三路只读任务保持原配置。新机器运行 `./rw install` 时也有同样的选项。

独立的 DeepSeek Harness 可单独用 `rw dsh install` 安装。安装或复用 DSH、创建快捷方式分别提问，默认都跳过。在 Windows 上只作浏览器客户端无需安装任何 DSH 组件。如需本机体验，可阅读[独立安装说明](INSTALL.md)后运行 `.\dsh-windows.ps1`。Windows 脚本不部署 Ubuntu 服务。

## 从研究站启动 T3 蜂群

1. 在 Ubuntu 本机运行 `rw swarm` 或打开 [Agents](http://127.0.0.1:8770/#agents)。T3 需要已登录 Codex、Claude Code 和通过 `rw deepseek` 接入的 DeepSeek。首次使用可先用 `rw project /absolute/path` 登记项目。
2. 选项目，在每张卡片选择该服务支持的模型和推理强度，填写分工。**保存配置**只保留一套本地预设，不调用模型。任务框用于填写本轮目标、必要背景和验收条件，不自动导入旧对话。
3. **启动蜂群**会用当前表单新建一个 Codex 会话，可能消耗订阅额度或 API 余额。分阶段流程由 Codex 构思、Claude Code 审核、Codex 修订，等你在 T3 确认后才交给 DeepSeek 执行。并行只读流程要求额外填写核算步骤，让 DeepSeek 仅按步骤计算，同时由 Claude 审核。
4. 在「最近会话」打开实际主线程或子任务，在 T3 查看输出、审批或停止。新浏览器可能需要 `rw pair`。仅看到主线程时，子任务可能还没创建。请核对实际模型、权限和改动范围，遇到意外委派请拒绝。

分工、只读要求和执行顺序由提示传递给主持人，依赖模型遵守。Supervised 仍可能批准写入。只允许在隔离 worktree 中改代码，非 Git 目录先准备独立副本。切勿将控制台反向代理到其他网络。
