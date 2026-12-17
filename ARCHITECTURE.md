# 架构与权限边界

浏览器访问回环控制台，控制台通过只读 API 获取 MLflow、systemd、Tailscale 状态、nvidia-smi 和最近三路任务的摘要。浏览器不提供任意命令、文件浏览或服务控制接口。页面每 10 秒刷新概览。实验详情按需刷新，列表上限 1000 个 run。本机其他用户可能访问回环服务，只适用于可信的单用户机器。

T3 Code 提供统一会话界面。运行 `rw delegate MODEL` 时，父线程按 [官方工具协议](https://t3.codes/docs/subagents) 请求三次异步 delegate_task。使用者在 Supervised 模式逐项审核。通过 task_status 收集结果，task_cancel 取消单项，父线程 Stop 联动停止子任务。不同 Provider、worktree、授权和配额由 T3 与各 Provider 决定。原生委派并发数由提示指定，未强制设限。

| 角色 | 输入与产物 | 初始权限 |
|---|---|---|
| Research | 研究假设、证据、相关工作及限制 | 纯推理 |
| Math | 推导、维度、数值核对 | 纯推理 |
| Reviewer | 预算公平性、可复现条件、审查清单 | 纯推理 |
| Coding | 指定仓库的代码与测试 diff | 默认关闭 |
| Experiment | 训练入口、配置、日志及指标 | 默认关闭 |

`rw agents start` 为单独的本机备用实现，使用三个受 systemd 约束的 Codex CLI 进程，各使用 read-only、临时会话和空目录。不会向 Claude API 发请求。这是只读方法学示例，不能把 read-only 当作对本机全部机密的读取隔离。不要提供敏感上下文。输出与 JSON 事件在 jobs/latest。任务结束后单元回收，状态为 inactive，结果文件保留。

需要写代码时，在真实仓库中从已审查的 commit 选择 T3 worktree 隔离。独立分支仍共享仓库元数据。合并前人工检查 diff、测试、依赖、种子和计算预算。本工具不自动合并或删除分支。

MLflow SQLite 保存 run、parent、配置、代码版本、状态和指标。runs/RUN_ID 中有 stdout、stderr、参数、checkpoint 和 TensorBoard 事件。控制台可查看树、表、差异、loss 和日志。用 `rw experiment --parent ID` 重跑、加 `--lr 0.1` 派生，或加 `--resume` 读取父节点的标量状态继续固定步数。Ctrl+C 停止前台实验。示例每轮最大 120 秒、1000 步，最多 4 轮，GPU 用量为零，仅改变学习率。建议为确定性规则。大规模训练、付费资源和自动代码生成均未启用。

## 手动隔离与审查

在明确批准的 Git 仓库上运行 `rw worktree /absolute/repo coding task01` 或 `rw worktree /absolute/repo experiment trial01`。基线是当前 HEAD 的提交，不包含未提交修改。新 worktree 位于 research-workstation/worktrees。将输出目录用 rw project 添加到 T3。记录基线，审查 git diff、git status 和未跟踪文件。此操作只建分支与工作副本，不授予 Agent 写入权限，不启动实验，不合并。备份时还需备份外部主仓库的 Git 对象。

## 蜂群启动边界

Agents 读取研究站 T3 0.1.16 的本机模型缓存与 SQLite 只读投影。固定三种 Provider，在服务端重新校验项目、模型、档位、全局和项目监督设置。仅本机同 UID 的回环连接可用蜂群接口。写入要求匹配 Host、Origin、JSON 和进程随机 CSRF 令牌。禁止转发控制台端口，同 UID 代理无法区分远端用户。

启动调用官方 CLI 的 `thread start`，任务通过标准输入传递。Codex 的模型与档位是 CLI 参数，两个子任务的目标配置通过主持提示和 [T3 delegate_task](https://t3.codes/docs/subagents) 传递。委派需要主持人发起，模型缓存不保证账户仍有额度。执行范围、次数和 worktree 规则属于提示约束。服务端串行处理提交，保留最近 20 个请求编号用于去重，启动间隔至少五秒。会话状态按实际线程读取。
