# 本机验收

在项目根目录运行 tests/smoke.sh。覆盖 Bash 语法、命令拒绝、回环端口、HTTP、VNC 认证协商、临时 MLflow 实验库、单变量对比、恢复、超时和临时 Git worktree。需要先运行 rw install。不会对真实 Git 项目做操作。tests/desktop.py 的额外认证检查见 ACCEPTANCE.md。
