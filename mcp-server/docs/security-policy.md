# Security Policy

## Data handling

- All prompts, documents, embeddings and generated answers stay on customer-controlled hardware.
- The vector database and model weights are stored in local Docker volumes.
- Logs contain only request metadata and tool names, never document contents.

## Database access

The MCP server opens the CRM database in read-only mode (`mode=ro`). Only a single `SELECT`
or `WITH` statement is accepted; write, DDL, `PRAGMA` and `ATTACH` keywords are rejected,
and results are capped at 50 rows per tool call.

## Air-gapped deployments

1. On a connected machine run `docker compose pull` and `docker compose build`.
2. Export images with `docker save` and copy them with the model files (Ollama volume) via
   removable media.
3. On the isolated host run `docker load`, start the stack with the same `.env`, and set
   `HF_HUB_OFFLINE=1` if the vLLM profile is used.

## Incident response

Report suspected incidents to security@example.com. Critical vulnerabilities are patched
within 72 hours for Enterprise customers and within 10 business days for other plans.

## Retention

Chat history is stored only in the browser session and is never persisted server-side.
