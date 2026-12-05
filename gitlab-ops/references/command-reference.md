# 命令速查与首次配置

不确定子命令、参数或首次配置步骤时读本文件。规范判据在 `conventions.md`，端点细节在
`api-cheatsheet.md`，排错在 `troubleshooting.md`。

## 首次配置

```bash
glops init --url https://gitlab.example.com --set-default
glops doctor
```

- `init` 交互输入 PAT（不回显），写入 `~/.config/gitlab-ops/config.toml`（权限 600）。
- 自托管实例若用内部 CA，先导出根证书并 `--ca-bundle` 指过去。Python 默认 SSL 上下文不读
  macOS Keychain，`curl` 能通不代表这里能通，见 `troubleshooting.md`。
- 多实例：`glops init --name eitdev --url ...`，之后用 `--instance eitdev` 或环境变量
  `GLOPS_INSTANCE` 选择；未指定时按 `default_instance` -> 仓库 origin host 匹配。
- `--project` 不填时从 `git remote origin` 推断，所以在仓库目录内多数命令无需指定项目。
- 配置字段样例见 skill 根目录的 `config.example.toml`。

## 安装入口

```bash
# 直接调用
python3 <skill>/scripts/glops.py --help
# 或装到 PATH（hooks 依赖这一步）
ln -sf <skill>/scripts/glops.py ~/.local/bin/glops
chmod +x <skill>/scripts/glops.py
```

## 命令速查

| 目的 | 命令 |
|---|---|
| 自检 | `glops doctor` |
| 我是谁 | `glops whoami` |
| 项目信息 | `glops project show` |
| 有哪些 label | `glops project labels` |
| 列 issue | `glops issue list --state opened -l bug -n 20` |
| 看 issue | `glops issue show 12 --comments` |
| 建 issue | `glops issue create --title "..." -d @body.md -l bug` |
| 改 issue | `glops issue update 12 -l bug -a kyren` |
| 关/开 issue | `glops issue close 12` / `glops issue reopen 12` |
| 评论 | `glops issue comment 12 -m "..."` |
| 列 MR | `glops mr list --state opened` |
| 看 MR | `glops mr show 7 --changes --comments` |
| 建 MR | `glops mr create --title "..." -d @body.md --close-issue 12` |
| 看改动 | `glops mr diff 7 --stat-only` |
| 批准 | `glops mr approve 7` |
| 合并 | `glops mr merge 7 --squash --yes` |
| 列分支 | `glops branch list -s feat` |
| 建分支 | `glops branch create feat/12-x --ref main` |
| 删分支 | `glops branch delete feat/12-x --yes` |
| 提交历史 | `glops commit list --ref main -n 20` |
| 读远端文件 | `glops file get path/to/file --ref main` |
| 列 tag | `glops tag list` |
| 校验 commit | `glops lint commit -m "feat(qa): ..."` |
| 校验区间 | `glops lint commit --range origin/main..HEAD` |
| 校验分支 | `glops lint branch`（当前）或 `glops lint branch feat/x` |
| 生成分支名 | `glops lint branch-name --title "..." --issue 12 --kind fix` |

所有命令都支持 `--json`。需要机器解析或让 agent 判断时用它，不要解析表格——表格会截断长文本。

## 仓库级 hook

`scripts/hooks/` 下两个 hook 用于在本地拦截不合规的 commit 与分支：

```bash
cp <skill>/scripts/hooks/commit-msg <repo>/.git/hooks/commit-msg
cp <skill>/scripts/hooks/pre-push  <repo>/.git/hooks/pre-push
chmod +x <repo>/.git/hooks/commit-msg <repo>/.git/hooks/pre-push
```

两者要求 `glops` 在 PATH 上（或显式导出 `GLOPS` 指向入口）；找不到时只告警并放行，不阻塞
提交。临时放行单个操作可用 `git commit --no-verify`，但不应成为常态。
