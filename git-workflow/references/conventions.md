# 提交与协作规范（唯一权威）

本文件是 commit / branch / MR / issue 的规范来源。`git-lint` 的机器校验只覆盖
能判定的子集；本文件里标注「约定」的条目靠人与 AI 自觉遵守。

**最高优先级规则**：如果目标仓库已有稳定历史风格，先采样再对齐。

```bash
git log --oneline -30          # 看 type 用词、语言、scope 习惯
git branch -r --sort=-committerdate | head -20   # 看分支前缀
```

仓库历史与本规范冲突时，**以仓库历史为准**，并把差异记录到该仓库的 CONTRIBUTING
或 AGENTS 文档，不要单方面按本文件改风格。

---

## 1. Commit message

采用 Conventional Commits 1.0.0 的收敛子集。

```
<type>(<scope>)<!>: <subject>

<body>

<footer>
```

### 1.1 type（必填，机器校验）

| type | 用途 |
|------|------|
| `feat` | 新增功能、新增能力、新增用例 |
| `fix` | 修 bug、修错误的判据与配置 |
| `docs` | 只改文档、注释 |
| `style` | 格式调整，不改语义（空白、排版） |
| `refactor` | 重构，行为不变 |
| `perf` | 性能优化 |
| `test` | 测试相关（新增/修正测试本身） |
| `build` | 构建系统、依赖、编译选项 |
| `ci` | CI 配置、流水线脚本 |
| `chore` | 杂务（不影响 src 与 test） |
| `revert` | 回滚既有提交 |

### 1.2 scope（可选，机器校验格式）

小写字母、数字与 `.` `_` `/` `-`，按模块或子系统取，例如 `qa`、`starter`、`engine`、
`tools/rst`。**不要**用 issue 号或人名做 scope。同一仓库内 scope 用词要保持一致——
新增 scope 前先 `git log --format=%s -200 | grep -oE '^\w+\([^)]+\)' | sort -u` 看已有集合。

### 1.3 subject（必填，机器校验）

- 祈使语气描述「做了什么」，不是「做了什么之后的状态」。
- 结尾不加句号（`。` `.` 都会被拒）。
- header 整体显示宽度不超过 **72**（中文按 2 计），超出把细节移到 body。
- 语言与仓库历史一致：历史是中文就写中文，是英文就写英文，不要混排。

### 1.4 body（约定）

- 与 header 之间**必须空一行**（机器校验）。
- 说清 **why**，不要重复 diff 已经说清的 what。
- 手工换行到 72–100 列。
- 涉及取舍时写「为什么不选另一种做法」，这是给未来维护者的关键上下文。

### 1.5 footer（约定 + 可选机器校验）

- `Closes #12`：合并/提交后自动关闭 issue。
- `Refs #34`：仅关联，不关闭。
- `BREAKING CHANGE: <说明>`：不兼容变更，配合 header 里的 `!`。
- 多个 footer 之间空行分隔。

### 1.6 示例

```
feat(qa): 新增 3.578 Euler 长算例到 explicit suite

原 suite 缺少 ALE/CEL 组合场景，长算例覆盖不到。该用例实测 273-278 s，
超出单 job 常规时长，故登记进 qa_tools/long_cases.txt。

Closes #42
```

```
fix(qa): 修正并行门禁的基线候选顺序

拓扑优先：ref.<topo>.<isa> -> ref.<topo> -> ref.<isa> -> ref.extract。
旧顺序让 544 个单域基线永远抢先命中，并行腿实际从未读自己的拓扑基线。

Refs #37
```

反例（会被 `git-lint` 拒绝）：

```
修复了一些问题。                          # 无 type
update: 改点东西                          # type 不在集合内
feat: 这一行特别特别长...                  # header 超 72
fix: 修正判据。                            # 结尾句号
fix: 修正判据
直接接正文                                 # body 前缺空行
```

---

## 2. 分支命名

格式固定两段：`<type>/<slug>`。

| 前缀 | 用途 |
|------|------|
| `feat/` | 功能开发 |
| `fix/` | 缺陷修复 |
| `hotfix/` | 线上紧急修复（可直接基于 tag 开） |
| `docs/` `refactor/` `perf/` `test/` `build/` `ci/` `chore/` | 与 commit type 对应 |
| `release/` | 发布准备 |
| `experiment/` | 一次性验证，不合并不保留 |

- slug 只允许小写字母、数字与 `.` `_` `-`，以字母或数字开头。
- 总长不超过 **60** 字符。
- 有对应 issue 时用 `<iid>-<slug>` 前缀，便于反查：`fix/12-restart-race`。
- 生成命令（不要手敲）：

```bash
git-lint branch-name --title "修正 restart 竞态" --issue 12 --kind fix
# -> fix/12
git-lint branch-name --title "Fix restart race" --issue 12 --kind fix
# -> fix/12-fix-restart-race
```

中文标题无法转 slug，此时只保留 issue 号；需要语义化就用英文短语改写标题。

- `main` / `master` / `develop` / `release` 是受保护分支，**禁止直接提交**。
- 分支生命周期：合并即删（MR 上勾 `--remove-source-branch`）。

---

## 3. Merge Request / Pull Request

- **标题**：与 commit 规范同构，优先用 `type(scope): 摘要`；单提交 MR 可直接用该
  commit 的 header。
- **描述模板**：

```
## 变更

（做了什么，1-3 条）

## 原因

（为什么需要，关联 issue）

## 验证

（跑了什么命令 / 看了什么结果 / 有什么已知风险）

Closes #12
```

- **一个 MR 只做一件事**。混入无关改动（格式化全仓、顺手重构）会让 review 与回滚
  都失效，应拆开。
- **草稿**：未完成时用 `--draft`，不要靠标题里手写 WIP。
- **合并策略**：多提交 MR 用 `--squash` 收敛成一条符合规范的提交；单提交 MR 不要
  squash（会丢掉原 author 与信息）。
- **合并前必查**：`has_conflicts`、`head_pipeline.status`、审批状态。
- 合并属于不可逆操作，AI 必须先 `--dry-run` 或向人确认，再加 `--yes`。

---

## 4. Issue

- **标题**：一句话说清现象或目标，不带编号前缀（编号由宿主分配）。
- **正文模板**：

```
## 背景

（现状、影响范围）

## 期望行为

（可验证的验收标准）

## 复现步骤

1.
2.

## 环境

（版本 / commit / 平台，涉及数值时说清架构与 preset）
```

- **label 不要臆造**：先看仓库现有 label 集合（`gh label list` / `glab label list`），再选最近的，
  没有合适的就问人要不要新建。
- 修 bug 时优先「先有 issue，再有分支」：分支名带 iid，commit footer 写 `Closes #N`，
  MR 里 `--close-issue N`，形成闭环。

---

## 5. 机器校验的边界

`git-lint` 只判定这些（能给出确定结论的部分）：

- header 结构、type 集合、scope 字符集、subject 结尾与长度
- body 前是否空行
- branch 前缀集合、slug 字符集、段数、长度、是否受保护分支
- 可选：footer 是否含 issue 引用

明确**不**判定：语言选择、body 质量、whether 改动是否原子、scope 用词是否贴切。
这些靠 review 与 AI 判断，不要指望脚本兜底。
