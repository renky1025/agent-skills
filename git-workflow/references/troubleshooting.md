# 排障

按「git 层 -> CLI 层 -> 宿主 API 层」的顺序定位，不要一上来就怀疑 token。

先分清三类失败：**连不上**（网络 / TLS）、**没认证**（token 缺失或过期）、**没权限**
（token 有效但 scope 或 membership 不足）。三类症状高度相似，修复方式完全不同。

## TLS：CERTIFICATE_VERIFY_FAILED

**症状**：`curl` 能访问，`git` 或 `gh` / `glab` 报 `unable to get local issuer certificate`。

**根因**：macOS 上 `curl` 与系统工具读 Keychain，Python / OpenSSL 读自己的证书路径，Go 程序
在自己的验证器里读系统信任库或 `SSL_CERT_FILE`——三套信任来源互不共享。自托管实例常签内部
CA（如 Caddy internal CA），必须显式喂给对应工具。

**修复**：导出根证书为 PEM，配到 git 层（多数工具继承该配置）。

```bash
security find-certificate -a -p -c "Caddy Local Authority" \
  /Library/Keychains/System.keychain > ~/.config/certs/internal-root.pem
git config --global http.sslCAInfo ~/.config/certs/internal-root.pem
git ls-remote origin HEAD        # 通道验证通过，再排查 API 侧
```

Linux 上用 `openssl s_client -connect <host>:443 -showcerts` 取链，保存根证书。

**不要**把关闭校验当长期方案：`GIT_SSL_NO_VERIFY=1`、`--insecure` 都等于放弃中间人防护，
只应临时排障，定位后立即移除。

## 401 Unauthorized

token 缺失、过期、被吊销，或请求没带上。

```bash
gh auth status                    # gh 认为自己是哪个账号、token 有哪些 scope
glab auth status                  # GitLab 侧同上
echo ${GITHUB_TOKEN:0:6}          # 确认环境变量存在（只看前缀）
```

环境变量与 CLI 登录态同时存在时先确认谁生效：`GH_TOKEN` / `GITLAB_TOKEN` 会覆盖交互登录态。
别在错误的那份凭据上反复改 scope。

## 403 Forbidden

token 有效但权限不足。

- 建 issue / 评论：GitHub 需 `repo`（或 fine-grained 的 issues 写权限），GitLab 需 `api`。
- 合并 MR/PR：除 token scope 外还需要对目标分支的推送权限。
- 删分支：受保护分支即使 scope 齐全也会被拒，这是宿主规则而非凭据问题。

## 404 Not Found

三种可能，按顺序排除：

1. 项目路径拼错（大小写敏感）：`OWNER/NAME` 要对得上。
2. 凭据无权访问该项目——GitLab 对无权项目返回 404 而非 403，GitHub 私有仓库同理，
   这是刻意设计，避免泄露资源是否存在。
3. 用错了实例或账号（多账号、多 hostname 场景的高频错误）。

## SSH 推送失败

自托管实例常把 SSH 放在非 22 端口。remote 里必须写全：

```bash
git remote set-url origin ssh://git@gitlab.example.com:2222/Group/Project.git
git ls-remote origin HEAD     # 先验证通道，再 push
```

`Permission denied (publickey)` 时确认公钥已加到宿主的 SSH Keys，且 key 在 `ssh-agent` 里
（`ssh-add -l`）。

## MR/PR 显示无法合并

- 目标分支已前进或有人强推：本地 `git fetch origin && git rebase origin/<base>`，解决冲突后
  推回；不要用 force push 覆盖别人的提交来「消除冲突」。
- GitLab API 的 `has_conflicts` 为 `null` 表示后台仍在计算，不等于无冲突。
- 检查 CI 是否为必需项：流水线未通过时合并按钮会被锁，这属于宿主配置，不是权限问题。

## 429 Too Many Requests

- 先查额度再谈重试：`gh api rate_limit`；GitLab 看响应头 `RateLimit-*`。
- 持续 429 说明并发或翻页过多：降低 `--limit`、缩小时间范围、避免在循环里逐条请求。
- 不要用无界重试掩盖限流——重试只会放大问题；只对幂等读请求做有限重试。

## git hook 报「未找到 git-lint」

hook 用 `GIT_LINT` 变量定位入口，默认从 `PATH` 上找 `git-lint`，找不到则告警并放行
（不阻断提交——环境问题不该阻塞开发）。

```bash
ln -sf <skill>/scripts/git_lint.py ~/.local/bin/git-lint && chmod +x <skill>/scripts/git_lint.py
# 或
export GIT_LINT=/actual/path/scripts/git_lint.py
```

## 人读文本被当成机器数据

状态查询与校验一律加 `--json`（`git-lint` 与 `gh` 都支持）。`git-lint --json` 输出 `ok` 与
`findings[]`，按 `level` 分流；`gh pr view --json` 输出结构化字段。解析被截断的表格会得出
错误结论。
