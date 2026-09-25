# Jira CLI Command Reference

This reference covers the bundled `scripts/jira_cli.py` command groups. Endpoint availability and permissions vary by Jira Server/Data Center version, installed applications, project configuration, and permission scheme.

## Configuration

Default config path:

```text
~/.config/jira-cli/config.json
```

Example without real credentials:

```json
{
  "base_url": "https://jira.example.com/jira",
  "api_version": "2",
  "pat": "<personal-access-token>",
  "ca_bundle": "/path/to/organization-ca.pem",
  "timeout": 30
}
```

Credential precedence:

1. Command-line option.
2. Environment variable.
3. Config file.

Supported environment variables:

```text
JIRA_CLI_CONFIG
JIRA_BASE_URL
JIRA_API_VERSION
JIRA_PAT
JIRA_COOKIE
JIRA_USERNAME
JIRA_PASSWORD
JIRA_CA_BUNDLE
JIRA_TIMEOUT
```

若用户已在会话中提供 PAT，优先将其持久化到本配置文件的 `pat` 字段（合并写入、不覆盖其他字段，文件权限 `0600`、目录 `0700`），后续调用自动读取，无需用户重复提供。`JIRA_PAT` 环境变量与 secret manager 仍是有效注入方式。不要把 PAT 放进命令行参数、脚本内容、日志或输出。

## Discovery and diagnostics

```bash
python3 scripts/jira_cli.py server-info
python3 scripts/jira_cli.py whoami
python3 scripts/jira_cli.py projects
python3 scripts/jira_cli.py project PROJ
python3 scripts/jira_cli.py issue-types PROJ
python3 scripts/jira_cli.py create-fields PROJ Bug
python3 scripts/jira_cli.py fields --query epic
python3 scripts/jira_cli.py priorities
python3 scripts/jira_cli.py statuses
python3 scripts/jira_cli.py components PROJ
python3 scripts/jira_cli.py versions PROJ
python3 scripts/jira_cli.py permissions --project PROJ --permission CREATE_ISSUES
python3 scripts/jira_cli.py users alice
python3 scripts/jira_cli.py assignable-users alice --project PROJ
```

`create-fields` uses the Jira 8.4+ granular create metadata endpoints. The CLI falls back only for issue-type discovery on older instances; it does not use the removed global `issue/createmeta` endpoint.

## Issue query and lifecycle

```bash
python3 scripts/jira_cli.py get PROJ-123 --fields summary,status,assignee
python3 scripts/jira_cli.py search "project = PROJ ORDER BY updated DESC" --limit 100
python3 scripts/jira_cli.py create PROJ Bug "Example summary" --description "Example description"
python3 scripts/jira_cli.py create PROJ Bug "Offline payload check" --issue-type-id 12345 --dry-run
python3 scripts/jira_cli.py update PROJ-123 --summary "Updated summary"
python3 scripts/jira_cli.py transitions PROJ-123 --expand-fields
python3 scripts/jira_cli.py transition PROJ-123 "In Progress" --comment "Starting work"
python3 scripts/jira_cli.py assign PROJ-123 alice
python3 scripts/jira_cli.py assign PROJ-123 -
python3 scripts/jira_cli.py delete PROJ-123 --yes
```

Custom fields use `FIELD=JSON` or a JSON object file:

```bash
python3 scripts/jira_cli.py create PROJ Task "Example" \
  --field 'customfield_12345="value"' \
  --field 'labels=["cli","automation"]'

python3 scripts/jira_cli.py update PROJ-123 --fields-file ./fields.json
```

Always discover issue type and custom field IDs from the target instance, and verify allowed fields with `create-fields` or Jira's `editmeta` endpoint before sending them. `--issue-type-id` exists for an offline dry-run or a previously discovered ID; it is not a portable default. Never assume that a custom field name or ID is portable across instances.

Paged search with an explicit field list:

```bash
python3 scripts/jira_cli.py search \
  "project = PROJ ORDER BY updated DESC" \
  --fields key,summary,status,assignee,updated \
  --limit 200
```

`search` issues `POST /rest/api/2/search` and iterates `startAt` / `maxResults` / `total`, so it must be used instead of assuming a single response contains every match. `--limit 0` means "all results".

## Comments

```bash
python3 scripts/jira_cli.py comments PROJ-123
python3 scripts/jira_cli.py comment-add PROJ-123 "Review completed"
python3 scripts/jira_cli.py comment-update PROJ-123 10001 "Corrected comment"
python3 scripts/jira_cli.py comment-delete PROJ-123 10001 --yes
```

## Worklogs

```bash
python3 scripts/jira_cli.py worklogs PROJ-123
python3 scripts/jira_cli.py worklog-add PROJ-123 "1h 30m" --comment "Implementation"
python3 scripts/jira_cli.py worklog-update PROJ-123 10001 "2h" --comment "Corrected time"
python3 scripts/jira_cli.py worklog-delete PROJ-123 10001 --yes
```

Estimate adjustment behavior depends on Jira configuration. For non-default behavior, use `--adjust-estimate` with `--new-estimate` or `--reduce-by` as required by the selected mode.

## Attachments

```bash
python3 scripts/jira_cli.py attachments PROJ-123
python3 scripts/jira_cli.py attachment-add PROJ-123 ./artifact.zip
python3 scripts/jira_cli.py attachment-download 10001 ./downloads/artifact.zip
python3 scripts/jira_cli.py attachment-delete 10001 --yes
```

The upload command sets `X-Atlassian-Token: nocheck` and uses multipart form data. Jira attachment enablement, project permission, and maximum upload size still apply.

## Links, watchers, and votes

```bash
python3 scripts/jira_cli.py link-types
python3 scripts/jira_cli.py link-add Blocks PROJ-123 PROJ-456
python3 scripts/jira_cli.py link-delete 10001 --yes
python3 scripts/jira_cli.py watchers PROJ-123
python3 scripts/jira_cli.py watch PROJ-123
python3 scripts/jira_cli.py watch PROJ-123 alice
python3 scripts/jira_cli.py unwatch PROJ-123
python3 scripts/jira_cli.py vote PROJ-123
python3 scripts/jira_cli.py unvote PROJ-123
```

Watcher management may require the Manage Watchers permission. Voting may be disabled globally.

## Raw REST access

Use `request` for supported Jira resources not wrapped by a dedicated command:

```bash
python3 scripts/jira_cli.py request GET /rest/api/2/issue/PROJ-123/editmeta
python3 scripts/jira_cli.py request POST /rest/api/2/issue/PROJ-123/notify --body-file ./notify.json --yes
python3 scripts/jira_cli.py request GET /rest/agile/1.0/board --query startAt=0 --query maxResults=50
```

Raw `POST`, `PUT`, and `DELETE` requests require `--yes`. Use an absolute REST path and do not pass an external URL.

## Version-specific capability groups

Platform REST API commonly covers:

- Projects, users, groups, permissions, roles, priorities, resolutions, statuses, fields, versions, and components.
- Issue create/read/update/delete, transitions, comments, worklogs, attachments, links, watchers, votes, properties, remote links, notifications, and JQL search.
- Filters, dashboards, workflow metadata, issue security, and administration endpoints when the account has permission.

Jira Software REST API under `/rest/agile/1.0` commonly covers:

- Boards and board configuration.
- Backlogs and board issues.
- Sprints and moving issues into sprints.
- Epics and rank operations, depending on Jira Software version.

Jira Service Management REST APIs commonly cover:

- Service desks, customers, organizations, requests, request participants, approvals, queues, and SLA information.

These application-specific APIs are intentionally accessed through `request` rather than hardcoded into the core CLI because their paths and payloads vary more by installed product and version.

## Capability groups deliberately left to `request`

The following are exposed through `request` instead of dedicated subcommands. Verify each against
the target version's official documentation before relying on it:

- Version-dependent platform features: issue properties, remote links, notifications, bulk create,
  archive/restore, move, and clone.
- Administrative features: project roles, versions, components, filters, dashboards, workflow,
  screens, and permission schemes.
- Jira Software `/rest/agile/1.0`: boards, backlog, sprints, epics, and rank.
- Jira Service Management: service desks, customers, organizations, requests, participants,
  approvals, queues, and SLA.
- Plugin-provided custom REST endpoints.

The generic CLI must not assume Jira Software or Jira Service Management is installed, and must not
assume the current user holds administrator rights.

## Official sources

- Jira Data Center REST API reference — select the documentation matching the target Jira version.
- Jira REST API examples — create, edit, comment, search, and create metadata.
- Atlassian Personal Access Tokens documentation — supported versions, creation, Bearer usage, and
  revocation.
- Atlassian attachment REST documentation — multipart upload, `X-Atlassian-Token: nocheck`,
  permissions, and size limits.
