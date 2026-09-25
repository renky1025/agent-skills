# Version Differences

Read this when choosing an API root path, when create metadata or user fields behave unexpectedly,
or when a payload valid on one Jira version is rejected on another.

## REST root path

- The stable platform root is normally `/rest/api/2`.
- `latest` is convenient for manual exploration but automation should pin a version that has been
  verified against the target instance.

## Create metadata

- Jira 8.4+ uses `/issue/createmeta/{projectIdOrKey}/issuetypes` to list available issue types.
- Jira 8.4+ uses `/issue/createmeta/{projectIdOrKey}/issuetypes/{issueTypeId}` to fetch the fields
  for one issue type.
- The old global `/issue/createmeta` endpoint was removed in Jira 9 and can place a heavy load on
  large instances. It must not be used as a general implementation.

The bundled CLI uses the 8.4+ granular endpoints. It falls back only for issue-type discovery on
older instances, and never calls the removed global `issue/createmeta` endpoint.

## User fields

- Older Server/DC APIs commonly use `name` or `username`.
- Do not copy Jira Cloud's `accountId` logic into Server/DC.
- The concrete payload is defined by the target version's API documentation and by the schema the
  endpoint actually returns.

## Description and comment formats

- The Server/DC platform API v2 generally accepts a plain string or Jira wiki renderer content.
- Do not default to Jira Cloud REST v3's Atlassian Document Format.

## Search transport

The bundled `search` command issues `POST /rest/api/2/search`, which avoids URL-length limits for
long JQL, and paginates over `startAt` / `maxResults` / `total`.
