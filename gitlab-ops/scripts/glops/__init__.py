"""gitlab-ops: 通过 GitLab REST API 操作 issue / MR / 仓库的 CLI 工具集。

设计约束：
- 只依赖 Python 标准库，便于在 macOS / Linux 与 CI runner 上原地运行。
- token 只从显式参数、环境变量、配置文件读取，永不打印、永不写日志。
- 所有破坏性操作默认 dry-run 提示，必须显式 `--yes` 才落库。
"""

__version__ = "1.0.0"
