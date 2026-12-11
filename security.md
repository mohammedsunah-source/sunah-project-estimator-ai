# Security and Safe Operations

## Trust boundaries
Treat DXF, ZIP/archive, spreadsheet, PDF, uploaded files, external text, and generated content as untrusted input. Validate file type by content where practical; do not rely only on extension or user-supplied MIME type.

## File handling
- Restrict reads/writes to explicitly approved project directories.
- Resolve and validate paths; block path traversal, absolute-path escape, symlink escape, and unexpected overwrite.
- Enforce file-size, entity-count, decompression, recursion-depth, CPU, and memory limits.
- Reject or quarantine malformed, encrypted, unsupported, or suspicious files with a clear reason.
- Never execute macros, embedded scripts, shell commands, or code found in project files.
- Keep source files immutable; write derived outputs to a separate controlled location.

## Secrets and permissions
- Never commit API keys, tokens, passwords, private keys, credentials, or production secrets.
- Load secrets from environment variables or an approved secret manager; never print them in logs or reports.
- Use least-privilege permissions for GitHub, cloud services, and integrations.
- Do not expose private project data in public logs, test fixtures, examples, or reports.
- If a secret is exposed, report it and rotate/revoke it; deleting the latest copy is not sufficient.

## Dangerous operations
Do not perform destructive or irreversible actions without explicit authorization: deleting source files, bulk overwrites, force-pushes, rewriting shared history, changing repository visibility, deploying to production, or modifying access controls.
- Preview affected paths and scope before bulk changes.
- Preserve backups or version history where appropriate.
- Do not run shell commands or scripts from untrusted project content.

## Logging and incident handling
Log operational events and validation failures without secrets or unnecessary personal data. Record file identifiers, timestamps, operation status, and safe error details. Escalate suspected malware, credential exposure, unexpected file writes, or data leakage.
