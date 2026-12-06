---
name: git-workflow
description: |
  宿主无关的 git 协作工作流：commit message 与分支名的确定性规范校验（纯本地、可离线、可进
  hook 与 CI），从 issue 到合入的链路，以及按宿主选择落地命令（git 原生 / gh / glab，覆盖
  GitHub、GitLab、自托管实例、内部 CA、多账号、非 22 端口 SSH）。不封装原生 git，也不复刻宿主
  客户端。触发场景：commit message 怎么写、commit 规范、分支命名规范、Conventional Commits、
  建 PR、建 MR、review PR、合并 PR、看流水线、装 commit-msg hook、推送被拒、内部 CA 证书报错、
  多账号切错实例；trigger phrases: conventional commits, branch naming, create pull request,
  review MR, commit-msg hook, TLS certificate verify failed, git workflow.
version: 1.0.0
agent_created: true
---

# Git 工作流（git-workflow）

把「提交 -> 评审 -> 合入」这条链路里真正会出错的环节固定下来：规范有可执行的判据，宿主有
明确的路由，失败有分层的定位顺序。

## Purpose

三件事，且只做这三件：

1. **确定性规范校验**：commit message 与分支名能否通过，由 `git-lint` 给出确定结论（纯本地、无网络、无第三方依赖），而不是靠人记。
2. **宿主路由**：同一个动作在 GitHub、GitLab、自托管实例上分别用哪条命令，一次查清，不在两套工具间来回试探。
3. **分层排障**：连不上 / 没认证 / 没权限 / 被规则拦，症状相似但修复完全不同，按层定位。

刻意不做：不复刻原生 git（提交、rebase、冲突解决一律用 git 本体），不自研宿主 REST 客户端（`gh` 与 `glab` 已经成熟，重复实现只会同时维护两套 bug）。

## When to Use

- 要写 commit message 或定分支名，想知道是否符合约定，或要用一句话生成合规分支名。
- 要走完「看 issue -> 开分支 -> 提交 -> 评审 -> 合入」的链路。
- 仓库在 GitHub / GitLab / 自托管实例上，不确定该用 `gh`、`glab` 还是 git 原生通道。
- 推送被拒、TLS 证书报错、401 / 403 / 404 / 429、多账号切错实例；或想装 `commit-msg` / `pre-push` hook 在本地拦住不合规提交。
- 触发词：commit 规范、分支命名、Conventional Commits、建 PR/MR、review、合并、装 hook、推送被拒。

## When NOT to Use

- 要查宿主 REST API 的端点与 scope 细节 -> 直接看官方文档，本技能不维护端点表。
- 平台侧管理（runner、用户、项目设置、备份）-> 不覆盖，属平台职责。
- 只是看 diff、查历史、格式化输出 -> 用原生 git。
- 想绕过规范（force push 覆盖他人提交、常态 `--no-verify`、改写已推送历史）-> 拒绝。

## Workflow

四段，按任务选其一；命令细节见 `references/host-commands.md`。

**A. 本地改动到提交**

1. **先采样再对齐**：`git log --oneline -30` 看 type 用词与语言，`git branch -r | head` 看分支
   前缀。仓库既有风格与规范冲突时**以仓库历史为准**，把差异记进该仓库的 CONTRIBUTING。
2. `git status --short` 与 `git diff --cached` 看实际改动范围，不凭记忆写 message。
3. 定 type / scope / subject：type 取变更性质（新能力 feat、修错误行为 fix、只动文档 docs、
   行为不变的重构 refactor、测试 test、流水线与构建 ci/build），scope 取模块名且沿用已有写法。
4. **提交前必须** `git-lint commit -m "<message>"`，有 error 就改，不用 `--no-verify` 绕过。
5. `git commit` 之后 `git-lint branch` 校验当前分支名；不合规用 `git branch -m <new>` 改名，
   不要先推送再补救。

**B. 推到远端并开 MR/PR**

1. 判宿主：`git remote get-url origin` 看是 github.com、gitlab.*、还是自建域名。
2. `git push -u origin HEAD`。
3. 开 MR/PR：GitHub 用 `gh pr create --fill`；GitLab 有 `glab` 用 `glab mr create`，没有就用
   git 原生 push options（`git push -o merge_request.create ...`）。
4. 描述按三段式：**变更 / 原因 / 验证**；验证段写实际跑过的命令与结果，不写「已测试」。

**C. 评审与合并**

1. 看改动与状态：`gh pr view <n> --json mergeable,reviewDecision,files` 或 `glab mr view <n>`。
2. 回复评审意见与提交评审结论，用对应的 `--comment` / `--approve` / `--request-changes`。
3. 合并前确认三件事：无冲突、评审通过、CI 绿。缺一不合并。
4. 合并用 `gh pr merge --squash --delete-branch` 或 `glab mr merge --squash`。高风险操作先只读
   预览并把结论讲给人听，再执行。

**D. 维护规范**

规范变动只改 `references/conventions.md`（唯一权威），并同步 `scripts/lint_rules.py` 的阈值。
机器能判的才进脚本，其余保持「约定」并写明靠判断。

## Decision Rules

宿主决定工具链，不要凭偏好选：

| origin 形态 | 开 MR/PR | issue | 流水线 |
|---|---|---|---|
| `github.com` 或 GHES 域名 | `gh pr create` | `gh issue` | `gh run list` |
| `gitlab.*` 且有 `glab` | `glab mr create` | `glab issue` | `glab ci status` |
| `gitlab.*` 无 `glab` | `git push -o merge_request.create` | HTTP API | 项目页面 |

风险分级决定是否需要先确认：

| 级别 | 操作 | 要求 |
|---|---|---|
| 低（可逆） | 本地提交、开分支、建 MR/PR、评论、查状态 | 直接执行 |
| 高（不可逆或影响他人） | 合并、删分支、强推、改写已推送历史 | 先只读预览，说明影响面，取得明确同意后再执行 |

- 分支名生成：`git-lint branch-name --title "..." --issue 12 --kind fix`。中文标题的 slug 会被丢弃（分支名保持 ASCII 是刻意的），只剩编号时手补英文 slug。
- 同一条命令有多种形态时选可机器读的那种（`--json`），不要解析人读表格。

## Constraints

- **规范唯一权威是 `references/conventions.md`**；该文件与仓库历史冲突时以仓库历史为准。
- 不复刻原生 git，不自研宿主 REST 客户端；远端操作只用 git / gh / glab。
- 机器校验只覆盖能判定的子集，不假装兜底一切；判不了的保持「约定」并说明靠判断。
- 高风险操作先预览后执行，不假设用户同意；非交互环境尤其如此。
- token 不进输出、日志与命令行历史；`GITHUB_TOKEN` / `GITLAB_TOKEN` 只从环境变量读。
- 不用 force push 覆盖他人的提交来「消除冲突」；`--no-verify` 只用于临时放行，不常态使用。
- 关闭 TLS 校验（`GIT_SSL_NO_VERIFY`、`--insecure`）只允许临时排障，定位后立即移除。

## Verification

- 提交前：`git-lint commit -m "..."` 无 error；需要更严时加 `--strict`（warning 也算失败）。
- 提交前：`git-lint branch` 通过（保护分支名需 `--allow-protected` 才放行）。
- 合并前：无冲突、评审通过、CI 绿，三项逐条确认，缺一即停在评审阶段。
- 装 hook 后：故意用一条不合规 message 提交一次，确认真的被拦。装完不验证等于没装。
- 改动 `scripts/lint_rules.py` 后：`python3 -m unittest discover -s tests` 必须全绿。

## Output

- 提交类任务：分支名、最终 message、`git-lint` 结果（error / warning 分级）、推送结果与 MR/PR 链接。
- 评审类任务：改动摘要、阻塞项（冲突 / 未通过 / CI 红）、合并建议与否决理由。
- 排障类任务：分层结论（失败在 git 层、CLI 层还是宿主 API 层）+ 根因 + 修复命令。
- 机器读场景一律用 `--json`（`git-lint` 与 `gh` 都支持）。

## References

按需加载：

- `references/conventions.md` — 写 commit message、定分支名、写 MR/PR 描述、提 issue 前读；commit / branch / MR / issue 规范唯一权威。
- `references/host-commands.md` — 不确定该用哪条命令、或要切换宿主工具链时读；git / gh / glab 命令对照、认证、内部 CA、多实例。
- `references/troubleshooting.md` — 连不上、401 / 403 / 404 / 429、冲突、hook 报错时读；按 git -> CLI -> API 三层定位。

## Scripts

- `scripts/git_lint.py` — 唯一入口，纯本地无网络：`commit` / `branch` / `branch-name` 三个子命令，支持 `--json` 与 `--strict`。装到 PATH 后才供 hook 调用：

  ```bash
  ln -sf <skill>/scripts/git_lint.py ~/.local/bin/git-lint && chmod +x <skill>/scripts/git_lint.py
  ```

- `scripts/lint_rules.py` — 判定规则与阈值（`TYPES`、`BRANCH_PREFIXES`、header 72 列、分支名 60 字符）。只在要改规范判据时读，日常调用不必展开。
- `scripts/hooks/commit-msg`、`scripts/hooks/pre-push` — 复制到 `<repo>/.git/hooks/` 并 `chmod +x`；依赖 `git-lint` 在 PATH（或显式 `GIT_LINT`），找不到时告警放行，不阻塞提交。
- `tests/test_lint_rules.py` — 31 个回归测试，覆盖合法/非法 message 与分支名、自动消息豁免、issue 引用提取。

## Related Skills

- `project-workflow` — 进入陌生仓库时先定位约定与验证方式，再进入本技能的提交链路。
- `claude-simplify` — 提交或合并前的并行代码审查与精简。
- `jira-server-pat-cli` — issue 不在 GitHub/GitLab 上而在 Jira 时用它，本技能只负责 git 宿主侧。
