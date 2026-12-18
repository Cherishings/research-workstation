# 验收范围

2026-12-17 在 Ubuntu 24.04 x86_64、GNOME X11 的一台已有开发环境笔记本上测试。下表区分本机检查和跨设备验收。主机身份、令牌和实验数据不随仓库发布。

| 阶段 | 已验证 | 未完成或限制 |
|---|---|---|
| 1 | T3 v0.1.16、Codex 和 Claude 各一次算术回复。浏览器数学 SVG、首选项、三个目录、配置摘要未变 | 新主机须自行登录 |
| 2 | 三个 Codex 只读会话同时 active，全部正常返回，事件无工具调用，临时 Git 仓库的独立 worktree 验证通过 | T3 delegate_task 测试等待审批。跨模型、真实 worktree 合并和取消传播未验收 |
| 3 | MLflow SQLite、父子树、配置、日志、TensorBoard、标量 checkpoint 续跑和超时终止 | 未接入真实 RL 训练器或 W&B |
| 4 | 用户态守护进程、socket、登录入口 | 未完成双机、MagicDNS、ACL 拒绝、SSH 与重启验证 |
| 5 | 独立虚拟桌面与物理 X11 两种模式、回环监听、noVNC 静态资源、页面与 WebSocket 未认证和错误密码均返回 401，跨站来源返回 403，双密码连接成功，VNC 仅使用私有 Unix 套接字 | 未验收跨网 WSS、键鼠、剪贴板和多屏 |
| 6 | 浏览器读取真实 GPU、服务、子实验详情、日志入口 | 未测试手机真机，蜂群写入接口另见下文 |
| 7 | 两轮零 GPU 单变量示例、运行上限和规则建议 | 无自动训练授权或自主修改代码 |

在正常启动后执行 `tests/smoke.sh`。实验测试在临时目录中运行，不发模型请求。仅在初始密码仍有效时，可用 `~/.local/share/research-workstation/venv/bin/python tests/desktop.py` 验证认证，不请求像素也不发送操作。真实的安装、升级、卸载和恢复应在干净测试机再验收。

## DeepSeek 可选接入

Ubuntu 24.04 上使用隔离的 T3 0.1.16 和离线测试凭据加载 Codex 实例，缓存状态 ready，模型目录包含 deepseek-flash 和 deepseek-v4-pro。这仅验证加载，不证明真实 API 认证或推理成功。运行 `python3 tests/deepseek.py` 验证原设置保留、无密钥拒绝启动、移除实例和无人值守跳过。手动验证现有 DSH 复用后拒绝创建快捷方式。实机 rw check 在 DSH 停止时通过。未做 Windows 实机测试。

2026-12-17 真实服务复测通过。开放平台模型列表返回 Flash 和 V4 Pro。T3 Code 0.1.16 通过 rw_deepseek 实例向 deepseek-flash 提交一条低推理强度的短消息，会话状态为 completed，回复与指定字符串完全一致，未报告错误。未测试 Pro 推理、工具调用或多 Agent 协作。

### Agents 蜂群

在本机浏览器验证项目选择、非 Git 提醒、切换模型与推理档位、并行步骤必填和页面刷新保留草稿。通过只读投影核对已有 T3 主子会话。运行 `python3 tests/swarm_test.py` 使用临时 CLI 替身覆盖两种流程、保存、去重、权限、非法模型和跨站请求。此测试不调用付费模型，未覆盖完整三方在线委派与人工审批。

### 双桌面

双桌面下使用 `python3 tests/gateway.py` 验证新页面和两条连接的认证、未知目标、跨站请求与本机遮屏拒绝。若未更换初始密码，可用研究站 venv 的 Python 依次运行 `tests/desktop.py virtual` 和 `tests/desktop.py physical`。本机实测两条连接及旧入口均完成 RFB 认证，来回切换保持虚拟显示进程。隔离 Xvfb 浏览器测试覆盖三种连接、遮屏写入和退出，另验证色表恢复。真实面板的肉眼效果、锁屏恢复和异地网络需现场与第二台设备验收。日常 rw check 仅核对监听、HTTP 认证与私有套接字，避免未完成的 RFB 探测触发临时封禁。
