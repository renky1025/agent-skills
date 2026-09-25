# Authentication and TLS

Edge-case and background detail for the auth/TLS steps of the main workflow. Read this when the
target instance is self-hosted, enforces 2FA or SSO, sits behind a reverse proxy, presents an
internal CA or self-signed certificate, or when `whoami` fails with `401` / `403`.

## Auth options and precedence

1. **OAuth 2.0** — for delegated, formally approved integrations. Configuration cost is higher than
   a personal CLI warrants, so it is rarely the right choice for ad-hoc operator work.
2. **PAT Bearer** — first choice for personal scripts and CLIs. PATs are supported from Jira
   Core/Software 8.14+ and Jira Service Management 4.15+.
3. **Basic Auth** — only where the instance explicitly permits it and the security policy accepts
   the credential exposure.
4. **Browser Cookie** — a temporary troubleshooting fallback only; never a long-lived automation
   credential.

PATs are sent as `Authorization: Bearer <token>` with **no** username attached.

Minimal PAT usage without a config file:

```bash
export JIRA_BASE_URL="https://jira.example.com/jira"
export JIRA_PAT="<secret>"
python3 scripts/jira_cli.py whoami
```

## PAT persistence and reuse

Once the user supplies a PAT (pasted in chat, exported in the environment, or already present in a
config file), persist it immediately so it is never requested twice. Write rules:

- Merge into the `pat` field of `~/.config/jira-cli/config.json`; do **not** overwrite `base_url`,
  `ca_bundle`, or other existing fields.
- Directory permissions `0700`, file permissions `0600`.
- The token must never appear in a command-line argument, script body, log, or output, and must not
  be echoed back after writing.

```bash
# Token arrives via the environment, so it never lands in shell history.
# The script prints only the save path, never the token.
JIRA_PAT="<secret>" python3 - <<'PY'
import json
import os
from pathlib import Path

config_path = Path.home() / ".config" / "jira-cli" / "config.json"
config_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
config = {}
if config_path.exists():
    config = json.loads(config_path.read_text(encoding="utf-8"))
config["pat"] = os.environ["JIRA_PAT"]
config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
config_path.chmod(0o600)
print("PAT saved:", config_path)
PY
```

Persist `base_url` into the same config file so later commands need no credential flags:

```bash
python3 scripts/jira_cli.py whoami   # reads pat and base_url from config.json
```

When the user asks to rotate or revoke a credential, update or delete only the `pat` field and
never print the old value.

## Diagnosing `401` / `403`

Do not conclude "SSO took over the session" from a single `401` / `403`. Check, in order:

1. Is the PAT expired, revoked, or incompletely copied?
2. Are the base URL and context path correct?
3. Does the reverse proxy preserve the `Authorization` header?
4. Does the Jira version support PATs, and has an administrator disabled them?
5. Do the user's permissions or account status limit the resource being requested?

`403` can additionally mean a missing `XSRF` header or an administrator policy restriction, not just
insufficient permission.

## TLS configuration

Preference order:

1. Use the system trust store.
2. Point `JIRA_CA_BUNDLE` or the `ca_bundle` config key at the organization CA PEM file.
3. Use `--insecure` for temporary diagnosis only.

Never disable certificate verification by default: `--insecure` drops server identity verification
and is unsafe as a standing configuration. Default config path:

```text
~/.config/jira-cli/config.json
```

## Self-hosted / 2FA / SSO / internal-CA edge cases

- **Context path**: a `base_url` may include a prefix such as `/jira`; a wrong or missing prefix
  produces misleading `404`s rather than an auth error.
- **Reverse proxy**: proxies that terminate TLS and do not forward `Authorization` turn a valid PAT
  into a `401`. Test the same token directly against the Jira node to isolate the proxy.
- **2FA / SSO**: an SSO-enforced deployment does not necessarily reject PATs. Verify PAT capability
  and administrator policy before switching to cookie auth.
- **Internal CA / self-signed certificate**: supply the CA bundle rather than using `--insecure`, so
  hostname verification stays on.
- **Server identification**: do not treat the absence or presence of `/login.jsp` as the sole
  Server/DC vs Cloud discriminator.
