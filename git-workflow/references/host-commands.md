# 宿主命令对照（git / gh / glab）

按宿主选命令，不要为同一个动作在两套工具间来回切。本文件只列常用形态；参数以
`gh <cmd> --help`、`glab <cmd> --help` 为准。

`gh` 已在本机验证。`glab` 未在本机安装验证，其参数以官方文档与 `--help` 为准；无 `glab`
时用「GitLab 原生通道」一列的做法，它们只依赖 git 与 HTTP。

## 本地操作（一律用 git）

提交、分支、rebase、cherry-pick、stash、tag、conflict 解决全部走原生 git。本技能不封装这些，
只用 `git-lint` 校验它们的产出（message 与分支名）是否符合约定。

## GitHub（gh）

| 目的 | 命令 |
|---|---|
| 认证 | `gh auth login`（自建 GHES 加 `--hostname ghe.example.com`） |
| 当前账号 | `gh auth status` / 多账号 `gh auth switch` |
| 建 issue | `gh issue create --title "..." --body-file - --label bug` |
| 列 issue | `gh issue list --state open --label bug --limit 20` |
| 看 issue | `gh issue view 12 --comments` |
| 评论 | `gh issue comment 12 --body "..."` |
| 建 PR | `gh pr create --title "..." --body-file - --base main --fill` |
| 列 PR | `gh pr list --state open` |
| 看 PR | `gh pr view 7 --comments` / `gh pr diff 7` |
| 机器读状态 | `gh pr view 7 --json state,mergeable,reviewDecision,files` |
| 提交评审 | `gh pr review 7 --approve` / `--request-changes --body "..."` |
| 合并 | `gh pr merge 7 --squash --delete-branch` |
| 流水线 | `gh run list --limit 10` / `gh run view <id>` |
| 查额度 | `gh api rate_limit` |
| 现有 label | `gh label list` |

`gh` 没有 `--dry-run`。高风险操作（合并、删分支、强推）先用只读命令预览：
`gh pr view <n> --json mergeable,reviewDecision,files`，把结论讲给人听再执行。

## GitLab（glab，或 GitLab 原生通道）

| 目的 | glab | 无 glab 时的原生通道 |
|---|---|---|
| 认证 | `glab auth login --hostname gitlab.example.com` | 配 `GITLAB_TOKEN`（scope `api`），HTTP 头 `PRIVATE-TOKEN` |
| 建 MR | `glab mr create -t "..." -d "..." -b main` | `git push -o merge_request.create -o merge_request.target=main -o merge_request.title="..."` |
| 列 MR | `glab mr list --state opened` | `GET /api/v4/projects/:id/merge_requests?state=opened` |
| 看 MR | `glab mr view 7` | `GET .../merge_requests/7` |
| 合并 | `glab mr merge 7 --squash` | `PUT .../merge_requests/7/merge` |
| 建 issue | `glab issue create -t "..." -d "..."` | `POST .../issues` |
| 现有 label | `glab label list` | `GET .../labels` |

GitLab 的 push options 是 git 原生能力，因此在没有装 `glab` 的机器上也能一条命令开 MR 并设置
标题、目标分支。`merge_request.description` 同样支持，但长正文用 `--body-file` 更稳。

## 认证与凭据

- 交互环境用 `gh auth login` / `glab auth login`，token 落盘由工具自己管理（权限由工具保证）。
- CI 与脚本用环境变量：`GH_TOKEN` / `GITHUB_TOKEN`、`GITLAB_TOKEN`。不要把 token 写进仓库、
  命令行历史或日志；`--json` 输出前确认无 token 字段。
- 自托管多实例：`gh` 用 `--hostname` 区分，`glab` 用 `--hostname` 与环境变量 `GITLAB_HOST` 区分。
  切错实例最常见的症状是 404 而不是 401（宿主对无私权限的资源返回 404 避免泄露存在性）。

## 内部 CA / 自签证书

先在 git 层解决，其余工具大多继承 git 的证书配置：

```bash
git config --global http.sslCAInfo ~/.config/certs/internal-root.pem
git ls-remote origin HEAD        # 先验证通道，再谈 API
```

- macOS 上 `curl` 读系统 Keychain，而 Python / OpenSSL 读自己的证书路径，两者不共享——
  `curl` 能通不代表其他工具能通，这是最常见的误判。
- `gh` 与 `glab` 是 Go 程序：macOS 走系统验证器，Linux 读 `SSL_CERT_FILE` / `SSL_CERT_DIR`。
  握手失败时先加 verbose 看具体是 issuer 还是 hostname 校验失败。
- 不要用「关闭校验」当长期方案：`GIT_SSL_NO_VERIFY` / `--insecure` 等于放弃中间人防护，
  只应在排障时临时用，问题定位后立即移除。

## 分支保护与直推

- 受保护分支直推会被宿主拒绝（GitLab 返回 403，GitHub 通常直接拒绝 push）。不要用 force push
  绕过；走 MR/PR。
- 需要临时直推时用 `--no-verify` 跳过本地 hook 是可以的，但不要养成习惯：它跳过的是 hook，
  不是宿主规则。
