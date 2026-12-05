---
name: gitlab-ops
description: |
  GitLab 操作工具集（glops CLI）：用 REST API v4 + PAT 完成 issue 增删改查、merge request
  全流程（创建/审阅/批准/合并）、分支与提交查询、tag 与远端文件读取、流水线查看，并强制
  commit message 与分支命名规范。支持 gitlab.com 与自托管实例（含内部 CA 证书）、多实例切换。
  触发场景：GitLab 提 issue、查/关/改 issue、建 MR、review MR、合并 MR、回复 MR 评论、
  查分支、查提交历史、看流水线、commit message 怎么写、commit 规范、分支命名规范、
  把这个问题记成 issue、帮我开个 MR、看看这个 MR 改了什么、提交代码到 GitLab；
  trigger phrases: glops, GitLab API, PAT, create merge request, conventional commits,
  branch naming convention, review MR.
version: 1.0.0
agent_created: true
---

# GitLab 操作（gitlab-ops）

把「只有在 Web 上点鼠标才能做的事」变成可脚本化、可自检、对 agent 可靠的命令。

## Purpose

用 REST API v4 + PAT 覆盖研发日常的 GitLab 操作：issue 管理、MR 全流程、分支与提交查询，
并把 commit message 与分支命名的规范校验做成可执行检查，而不是靠人记。三条设计取向贯穿
全文：统一走 REST + PAT（不用浏览器会话）；规范有单一权威；写操作先预览、高风险操作显式确认。

## When to Use

- 要读写 GitLab 上的 issue / MR / 分支 / 提交 / tag / 流水线，而不想开浏览器。
- 要按团队的 Conventional Commits 与分支命名规范校验提交、生成 commit message 或分支名。
- 仓库在自托管 GitLab 上、证书由内部 CA 签发，浏览器或 `curl` 能通但脚本报 TLS 错误。
- 需要在多个 GitLab 实例之间切换（个人 / 公司）。
- 触发词：GitLab 操作、提 issue、建 MR、review MR、合并 MR、commit 规范、分支命名规范、glops。

## When NOT to Use

- 只是普通本地 git 操作（add / commit / push / branch 切换）-> 直接用 git，本技能不封装。
- 目标是 Jira 的 issue 流程 -> 用 `jira-server-pat-cli`。
- GitLab 管理与运维（用户、runner、项目设置、备份）-> 不覆盖，属于平台侧职责。
- 想用 cookie / CSRF 复用 Web 登录态 -> 不支持；2FA 与 CI 场景都无法复用。
- 想绕过规范（`--no-verify` 常态化、改写他人提交、force push）-> 拒绝，属人工决策。

## Workflow

三段，按任务选其一。命令细节见 `references/command-reference.md`。

**A. 从 issue 到合入（主链路）**

1. 定位：`glops issue show <iid> --comments`。先读懂验收标准与已有讨论，别凭标题猜需求；
   缺信息就用 `glops issue comment` 提问，不要自己补假设。
2. 开分支：`glops lint branch-name --title "<issue 标题>" --issue <iid> --kind fix` 取名，
   再 `git switch -c <name>`。不手敲分支名。
3. 改代码，并在本地跑验证。
4. 写 message 并自查（见 B），然后 `git commit`。
5. 推送并建 MR：`git push -u origin HEAD`，再 `glops mr create --title ... -d @body.md
   --close-issue <iid>`。描述按三段式：变更 / 原因 / 验证。
6. 跟进：`glops mr show <iid> --changes` 看改动与流水线；评审意见用 `glops mr comment` 回复；
   合并前确认 `has_conflicts=false` 且流水线通过，再 `glops mr merge <iid> --squash --yes`。

**B. 写 commit message**

1. `git diff --cached --stat` 看改动范围，`git diff --cached` 看具体内容。
2. 判定 type：新能力 `feat`、修错误行为 `fix`、只动文档 `docs`、行为不变的重构 `refactor`、
   测试自身 `test`、流水线与构建脚本 `ci` / `build`。
3. scope 取模块名，先看仓库已有的：`git log --format=%s -200 | grep -oE '^\w+\([^)]+\)' | sort -u`。
4. 写 header，然后必须 `glops lint commit -m "<message>"` 自查；有 error 就改，不绕 hook。
5. body 写 why 不写 what；有对应 issue 就在 footer 写 `Closes #N`。

**C. 只做提交（代码已写好，只差提交）**

`git status --short` -> `glops lint branch` -> `glops lint commit -m "..."` -> `git commit`。
分支名不合规用 `git branch -m <new>` 改名，不要先推送再补救。

## Decision Rules

风险级别决定是否需要确认：

| 级别 | 操作 | 要求 |
|---|---|---|
| 低（可逆） | issue / MR 创建与评论、字段更新、approve、建分支、所有读操作 | 直接执行 |
| 高（不可逆或影响他人） | `mr merge`、`branch delete`、任何 DELETE | 必须 `--yes`；先 `--dry-run` 并向人说明 |

- 非交互环境缺 `--yes` 会硬失败——这是刻意设计，不允许「假设用户同意」。
- label / assignee / milestone 不得自行推断：先 `glops project labels` 查，再问人选哪个；
  传 `--assignee` 前确认是唯一匹配。
- 不要手写 `--project`，让工具从 `git remote origin` 推断；推断失败再显式指定。
- 结果需要 agent 判断时加 `--json`；解析被截断的表格会得出错误结论。

## Constraints

- **统一 REST v4 + PAT**，不使用浏览器会话 cookie（登录态依赖、2FA、CSRF、CI 复用都不可行）。
- 规范以 `references/conventions.md` 为唯一权威；脚本只校验能判定的部分，其余靠判断，
  不假装脚本兜底一切。
- token 不进入输出、日志与命令行历史：`doctor` 只报来源（`env:GITLAB_TOKEN` / `config:...`）。
- 写操作默认 `--dry-run` 预览；高风险操作必须 `--yes`。
- 不封装 Web 上「编辑单个文件」：本地改 + commit + push 更可控，也能走完整 review。

## Verification

- 写操作前：`glops doctor` 通过（配置、TLS、token、项目可达四项齐全）。
- 提交前：`glops lint commit -m "..."` 无 error，`glops lint branch` 通过。
- 合并前：`glops mr show <iid> --changes` 确认 `has_conflicts=false` 且流水线通过。
- 交付前：检查输出里不含 token 值；高风险操作的 `--dry-run` 结果已向人展示。

## Output

- 人读：默认表格，长文本截断。机器读：`--json`，返回 GitLab 原始对象（字段与官方文档一致）。
- 写操作报告：执行的命令、`--dry-run` 预览、实际影响面、失败原因与建议下一步。
- 校验类命令报告：逐条 finding 的级别（error / warn）与判定依据，不只给「通过 / 不通过」。

## References

按需加载：

- `references/conventions.md` — 写 commit message、定分支名、建 MR、提 issue 前读；commit / branch / MR / issue 规范唯一权威。
- `references/command-reference.md` — 不确定子命令或参数、或首次配置时读；含命令速查表与 hook 安装。
- `references/api-cheatsheet.md` — 需要直接调端点、或排查 scope / 参数错误时读；端点表、scope 要求、易错点。
- `references/troubleshooting.md` — `doctor` 失败，或遇到 401 / 403 / 404、内部 CA、SSH 端口、限流时读。

## Scripts

- `scripts/glops.py` — 唯一入口（等价 `python3 -m glops`）；装到 PATH 后才供 hook 调用，安装命令见 `references/command-reference.md`。
- `scripts/glops/` — 包实现，按职责分层：`cli.py`（argparse 装配与顶层错误处理）、`http.py`（REST v4 请求与错误映射）、`config.py`（多实例配置与 remote 推断）、`conventions.py`（规范判定）、`formatting.py`（表格与 JSON 输出）、`commands/`（`issues.py`、`mrs.py`、`repo.py`、`project.py`、`diagnostics.py`、`conventions_cmd.py`、`base.py`）、`__init__.py` / `__main__.py`。
  - 何时展开：只在需要改动 glops 行为时读对应模块；日常调用按命令行契约使用，不必读实现。
- `scripts/hooks/commit-msg`、`scripts/hooks/pre-push` — 仓库级校验 hook，复制到 `<repo>/.git/hooks/` 并 `chmod +x`；依赖 `glops` 在 PATH（或显式 `GLOPS`），找不到时告警放行，不阻塞提交。
- `config.example.toml` — `glops init` 的字段参考；需要多实例或自定义 token 环境变量时读。
- `tests/test_conventions.py` — 规范校验回归测试；改动 `scripts/glops/conventions.py` 后必须跑 `python3 -m unittest discover -s tests`。

## Related Skills

- `jira-server-pat-cli` — Jira 侧同类 CLI（PAT + REST），流程可对应但 API 与字段不同。
- `claude-simplify` — 建 MR 前的并行代码审查与精简。
