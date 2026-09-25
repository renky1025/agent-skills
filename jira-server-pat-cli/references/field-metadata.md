# Field and Issue-Type Metadata

Background and edge cases for discovering the runtime metadata that issue creation and updates
depend on. Read this before building any create/update/transition payload, or whenever a field or
issue type must be mapped to an ID.

## Values that are never portable across instances

None of the following are universal constants. They must be read from the target instance at
runtime:

- issue type IDs
- custom field IDs, including Epic Name, Epic Link, and Story Points
- transition IDs
- priority, component, version, and resolution IDs
- user identifiers and project role IDs

## Discovery order

Prefer submitting fields by ID, but only with an ID that was discovered on the current instance.
Run the discovery commands before constructing a payload:

```bash
python3 scripts/jira_cli.py issue-types PROJ
python3 scripts/jira_cli.py create-fields PROJ Bug
python3 scripts/jira_cli.py fields --query epic
python3 scripts/jira_cli.py transitions PROJ-123 --expand-fields
python3 scripts/jira_cli.py request GET /rest/api/2/issue/PROJ-123/editmeta
```

- `create-fields` reads the create metadata for a project + issue type; it is the authority for
  which fields are legal at creation.
- `editmeta` is the authority for which fields are legal on an existing issue.
- `transitions --expand-fields` is the authority for which transition IDs — and which fields — are
  currently available on a given issue.

## Name matching is convenience only

Matching a field, status, transition, or user by display name is acceptable for interactive
convenience, but it is not authoritative. Always handle:

- **Localization** — field and status names are translated; the same field can have different
  display names on instances with different default languages.
- **Duplicate names** — more than one custom field or transition can share a display name. Resolve
  ambiguity by ID, and ask the user when the ambiguity cannot be resolved from metadata.

Never fall back to a cross-instance default ID when a lookup fails; fail loudly instead.

## Submitting custom fields

Custom fields are passed as `FIELD=JSON` or through a JSON object file:

```bash
python3 scripts/jira_cli.py create PROJ Task "Example" \
  --field 'customfield_12345="value"' \
  --field 'labels=["cli","automation"]'

python3 scripts/jira_cli.py update PROJ-123 --fields-file ./fields.json
```

`--issue-type-id` exists only for an offline dry-run payload check or for reusing an ID just
discovered on the current instance. It is not a portable default.
