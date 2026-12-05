# 排障

先跑 `glops doctor`：它把「连不上」「没认证」「没权限」「项目路径错」分开报告，
避免在错误方向上排查。

## TLS：CERTIFICATE_VERIFY_FAILED

**症状**：`curl` 能访问，Python 报 `unable to get local issuer certificate`。

**根因**：macOS 上 `curl` 用系统 Keychain，Python 用 OpenSSL 默认证书路径，
两者不共享。自托管 GitLab 通常签的是内部 CA（如 Caddy internal CA），
必须显式喂给 Python。

**修复**：把根证书导出为 PEM，写进配置。

```bash
mkdir -p ~/.config/gitlab-ops
security find-certificate -a -p -c "Caddy Local Authority" \
  /Library/Keychains/System.keychain > ~/.config/gitlab-ops/root.crt
glops init --ca-bundle ~/.config/gitlab-ops/root.crt
```

Linux 上用 `openssl s_client -connect <host>:443 -showcerts` 取链，保存根证书。

**不要**用 `--insecure` 长期运行：它关闭主机名校验，等于放弃中间人防护。
确需临时排障时，命令行的 `--insecure` 会打印警告，问题定位后应立即移除。

## 401 Unauthorized

token 缺失、过期、被吊销，或 header 没带上。

```bash
glops whoami                      # 确认 token 对应哪个用户
echo ${GITLAB_TOKEN:0:6}          # 确认环境变量存在（只看前缀）
```

token 来源优先级：`--token` > 环境变量（默认 `GITLAB_TOKEN`，可配 `token_env`）> 配置文件。
`glops doctor` 会打出实际来源。

## 403 Forbidden

token 有效但 scope 不足。只读 token 看到 403 而不是 401，这是 GitLab 的刻意设计。

- 创建/修改 issue、评论：需要 `api`
- 合并 MR：需要 `api` 且用户对目标分支有 push 权限
- 删除分支：受保护分支即使有 `api` 也会被拒

## 404 Not Found

三种可能，按顺序排除：

1. 项目路径拼错（大小写敏感）：`glops project show --project Group/Name`
2. token 无权访问该项目（GitLab 对无权限项目返回 404 而非 403，避免泄露存在性）
3. 项目是私有的且未加 membership

## SSH 推送失败

自托管实例常把 SSH 放在非 22 端口（本环境是 2222）。remote 里必须写全：

```bash
git remote set-url origin ssh://git@gitlab.example.com:2222/Group/Project.git
git ls-remote origin HEAD     # 先验证通道，再 push
```

`Permission denied (publickey)` 时确认公钥已加到 GitLab 的 SSH Keys，
且 key 在 `ssh-agent` 里（`ssh-add -l`）。

## 合并冲突 / has_conflicts 为 null

- `has_conflicts: null` = GitLab 还在后台算，不代表无冲突。
- 有冲突时只能本地解决：`git fetch origin && git rebase origin/main`，推回后重查。
- 不要通过 force push 覆盖别人的提交来"消除冲突"。

## 429 Too Many Requests

本 skill 只对 GET 做有限重试（最多 2 次，遵循 `Retry-After`，上限 5 秒）。
持续 429 说明并发过高：降低 `-n/--limit`，或缩小查询范围（加 `--state`、`--label`）。
不要用无界重试掩盖限流问题。

## 输出乱码 / 表格错位

- 中文对齐按显示宽度计算（全角算 2 列）。若终端字体把中文渲染为半角，表格会看起来偏宽，
  属渲染问题，不是数据问题。
- 机器解析一律用 `--json`，不要解析表格。
- `--json` 输出 `ensure_ascii=False`，需要纯 ASCII 时用 `| python3 -c "import sys,json;print(json.dumps(json.load(sys.stdin),ensure_ascii=True))"`。

## git hook 报 "未找到 glops"

hook 里用 `GLOPS` 变量定位入口；默认从 `PATH` 上找 `glops`，找不到则跳过校验并告警。
skill 装到别处时：

```bash
export GLOPS=/actual/path/scripts/glops.py
```

或直接在 hook 文件里改默认值。找不到时 hook 会打印提示并放行（不阻断提交），
这是刻意设计：环境问题不应该阻塞开发。
