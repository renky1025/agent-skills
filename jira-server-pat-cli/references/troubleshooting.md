# Troubleshooting

Read this when a request returns a non-2xx status, before deciding whether to retry, change
credentials, or change the payload.

| Status | Likely cause |
|--------|--------------|
| `400` | Malformed field value, field not on the screen, missing required field, or a transition payload that does not satisfy the workflow conditions. |
| `401` | Credential missing or invalid, or a reverse proxy dropped the auth header. |
| `403` | Authenticated but not permitted; also missing XSRF header or an administrator policy restriction. |
| `404` | Resource does not exist, or Jira is hiding a resource the account cannot see in order to avoid leaking its existence. |
| `405` | The current Jira version does not support that method or endpoint. |
| `409` | Concurrent state change or resource conflict. Re-read the latest state and decide again; do not blindly retry a write. |
| `413` | Attachment exceeds the instance limit. |
| `415` | Wrong `Content-Type`; attachments must use `multipart/form-data`. |
| `429` / `5xx` | Rate limiting or server-side failure. |

## Retry policy

- Retry with bounded backoff **only** for idempotent read operations.
- For non-idempotent writes — issue creation, comments, worklogs — first confirm whether the server
  already persisted the change before retrying. A blind retry can duplicate the write.
