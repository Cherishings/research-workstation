# 上游项目与边界

本仓库的 MIT 许可证仅覆盖原创集成脚本、示例、页面和文档。下列程序由安装器在用户机器上下载，或复用已有安装。仓库不分发它们的二进制、源代码、商标或凭据。各项目遵循自己的许可证和服务条款。与上游无隶属或背书关系。

| 上游 | 本项目如何使用 |
|---|---|
| [pingdotgg/t3code](https://github.com/pingdotgg/t3code/tree/v0.1.16) | 运行官方 CLI、Web UI、Provider 和委派工具。客户端键名来自该版本的 [settings.ts](https://github.com/pingdotgg/t3code/blob/v0.1.16/packages/contracts/src/settings.ts) |
| [OpenAI Codex](https://github.com/openai/codex) 与 [Anthropic Claude Code](https://github.com/anthropics/claude-code) | 优先检测用户已有安装和认证。缺少 Codex 时从 [官方 npm 包](https://www.npmjs.com/package/@openai/codex) 下载独立 CLI。未包含模型、订阅或 API 额度 |
| [Tailscale](https://github.com/tailscale/tailscale) | 官方 Linux 1.106.6，独立用户态守护进程和 Serve。控制平面由用户选择的账号提供 |
| [TigerVNC](https://github.com/TigerVNC/tigervnc)、[noVNC](https://github.com/novnc/noVNC)、[Websockify](https://github.com/novnc/websockify) | X0tigervnc、VNC 密码管理、浏览器客户端和 WebSocket 桥接 |
| [X.Org](https://www.x.org/)、[Fluxbox](https://fluxbox.org/)、[xterm](https://invisible-island.net/xterm/)、[Imlib2](https://www.enlightenment.org/)、[libutempter](https://github.com/altlinux/libutempter) | 虚拟 X 显示、窗口管理与终端。Ubuntu 包内的 usr/share/doc/*/copyright 保留在用户目录 |
| [uv](https://github.com/astral-sh/uv)、[MLflow](https://github.com/mlflow/mlflow)、[TensorBoard](https://github.com/tensorflow/tensorboard) | 隔离 Python 依赖、实验存储、曲线及事件格式。完整 Python 版本见 requirements.txt |
| [systemd](https://github.com/systemd/systemd)、[Git](https://git-scm.com/)、[Chrome](https://www.google.com/chrome/)、[NVIDIA SMI](https://docs.nvidia.com/deploy/nvidia-smi/) | 调用已有工具，不安装或替换驱动、浏览器和系统服务管理器 |

下载来源包括 GitHub Releases、pkgs.tailscale.com、PyPI 及 Ubuntu 软件包镜像。Ubuntu 包按本机 apt 索引的 SHA-256 校验，实际补丁版本随签名索引更新。T3、Tailscale 和 uv 归档按版本与固定摘要校验。Python 依赖固定版本，未锁定全部平台的 wheel 哈希。重新分发依赖时须独立审阅上游许可。

[DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) 通过官方 npm 包按需安装，快捷方式使用所安装包自带的图标。模型目录依据 [DeepSeek 的 Codex 接入文档](https://api-docs.deepseek.com/zh-cn/quick_start/agent_integrations/codex/) 和官方配置脚本中的模型元数据整理，使用独立指令和本地密钥。Linux 可选安装下载 [Node.js](https://nodejs.org/) 官方二进制。上游软件按各自许可分发。
