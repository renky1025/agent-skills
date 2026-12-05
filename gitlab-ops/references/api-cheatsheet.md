# GitLab REST API 速查与实现约束

本 skill 统一走 REST v4 + PAT。**不使用**浏览器会话 cookie / CSRF token 的方式：
那条路径依赖登录态、易被 2FA 与 CSRF 保护打断，也无法在 CI 里复用。
Web UI 能做的事都有对应端点，见末尾的映射表。

## 认证

```
PRIVATE-TOKEN: <personal access token>
```

PAT 生成路径：Web UI 右上头像 -> Edit profile -> Access tokens -> 勾选 scope。

| scope | 能力 |
|-------|------|
| `api` | 读写全部（本 skill 默认需要） |
| `read_api` | 只读；`issue create` / `mr merge` 等会 403 |
| `write_repository` | 仅 git 与仓库文件写 |

PAT 有过期时间，`glops doctor` 打出 401 时先怀疑过期，不要先怀疑网络。

## 项目标识

端点里的项目参数接受两种形式：

- 数字 id：`/projects/42/...`
- 完整路径 URL-encode：`/projects/OpenRadioss%2FOpenRadioss_Engine_Cpp/...`

本 skill 的 `project_ref()` 对非数字路径自动 quote，所以传 `--project Group/Name` 即可。
子组同理：`group/sub/project`。

## 分页

`per_page` 上限 100，翻页依据响应头 `X-Next-Page`（不是 `Link`）。
本 skill 的 `paginate()` 按该头翻页，`--limit` 控制总量上限，避免默认拉全库。

## 常用端点

| 操作 | 方法与路径 |
|------|-----------|
| 实例版本 | `GET /version`（需认证） |
| 当前用户 | `GET /user` |
| 项目详情 | `GET /projects/:id` |
| 搜索项目 | `GET /projects?search=kw` |
| label 列表 | `GET /projects/:id/labels` |
| milestone 列表 | `GET /projects/:id/milestones?state=active` |
| issue 列表 | `GET /projects/:id/issues?state=opened&labels=a,b` |
| issue 详情 | `GET /projects/:id/issues/:iid` |
| issue 创建 | `POST /projects/:id/issues` |
| issue 改字段 | `PUT /projects/:id/issues/:iid` |
| issue 开关 | `PUT /projects/:id/issues/:iid` body `state_event=close\|reopen` |
| issue 评论 | `POST /projects/:id/issues/:iid/notes` |
| MR 列表 | `GET /projects/:id/merge_requests?state=opened` |
| MR 创建 | `POST /projects/:id/merge_requests` |
| MR 合并 | `PUT /projects/:id/merge_requests/:iid/merge` |
| MR 批准 | `POST /projects/:id/merge_requests/:iid/approve` |
| MR 变更 | `GET /projects/:id/merge_requests/:iid/diffs` |
| 分支列表 | `GET /projects/:id/repository/branches` |
| 分支创建 | `POST /projects/:id/repository/branches` body `branch`,`ref` |
| 分支删除 | `DELETE /projects/:id/repository/branches/:branch` |
| 提交历史 | `GET /projects/:id/repository/commits?ref_name=main` |
| 读文件 | `GET /projects/:id/repository/files/:path/raw?ref=main` |
| tag 创建 | `POST /projects/:id/repository/tags` body `tag_name`,`ref` |

## 容易踩的点

1. **`iid` 与 `id` 不同**。用户看到的是项目内 `iid`，API 全局 `id` 是另一个数字。
   本 skill 一律用 `iid`，与界面显示一致。

2. **文件路径必须二次编码**。`repository/files/:path` 里的 `/` 要编码成 `%2F`，
   否则会把路径当资源层级。`repo.py` 用 `quote(path, safe="")` 处理。

3. **`state` 与 `state_event` 是两套**。查询用 `state=opened`，变更用
   `state_event=close`。写成 `state=closed` 做更新请求会 400。

4. **MR 合并不会自动关 issue**，除非描述或 commit 里有 `Closes #N`，或创建 MR 时
   传了关联。`mr create --close-issue N` 会帮你把 footer 补进描述。

5. **`squash` 语义**：MR 上 `squash=true` 只对多提交生效；单提交时无副作用但会改写
   author 信息，本 skill 默认不加。

6. **`has_conflicts` 需要 GitLab 计算**，刚创建 MR 时可能为 `null`（后台在算），
   不要把它当成"无冲突"。`merge_status` 更可靠但不实时。

7. **自托管 TLS**：Python 默认上下文不读 macOS Keychain，内部 CA 必须显式
   `ca_bundle`。`curl` 能通不代表 Python 能通——这是本 skill 踩过的坑。

8. **`/version` 需要认证**。未带 token 时返回 401，这正是"TLS 通但没认证"和
   "TLS 不通"的区分点：401 = TLS OK，SSL 错误 = 证书问题。

## Web UI 与 API 的对应

| Web UI 动作 | API |
|------------|-----|
| 新建 issue | `POST /projects/:id/issues` |
| 拖 issue 到 Closed | `PUT .../issues/:iid` + `state_event=close` |
| 在 issue 下回复 | `POST .../issues/:iid/notes` |
| Create merge request | `POST /projects/:id/merge_requests` |
| Approve | `POST .../merge_requests/:iid/approve` |
| Merge | `PUT .../merge_requests/:iid/merge` |
| 新建分支（Web） | `POST .../repository/branches` |
| 在 Web 上编辑文件 | `PUT /projects/:id/repository/files/:path`（本 skill 未封装） |

Web 上"编辑单个文件"的路径本 skill 没有封装：本地改 + commit + push 更可控，
也能走完整的 lint 与 review。
