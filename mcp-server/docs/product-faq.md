# Private AI Box — Product FAQ

## What is Private AI Box?

Private AI Box is an on-premise AI starter kit. It bundles a local LLM runtime (Ollama or vLLM),
a vector database (Qdrant), an MCP server that gives the model controlled access to internal
data sources, and a small web chat UI. All inference runs inside the customer's network.

## Does any data leave our infrastructure?

No. With the default configuration there are zero external API calls. Telemetry is disabled,
and the system can run fully air-gapped after images and models are loaded once.

## Which models are supported?

Any model available in Ollama. Recommended defaults:
- `llama3.2:3b` for laptops and small servers (8 GB RAM);
- `llama3.1:8b` or `qwen2.5:14b` for teams (16-32 GB RAM);
- larger models via vLLM on an NVIDIA GPU with at least 24 GB VRAM.

Embeddings use `nomic-embed-text` by default.

## Minimum hardware

CPU-only: 4 cores, 8 GB RAM, 20 GB disk. For comfortable responses from a 7-8B model,
16 GB RAM is recommended. A GPU is optional.

## How do we add our own documents?

Drop `.md` or `.txt` files into `mcp-server/docs/` and restart the `mcp-server` container;
the ingest job re-chunks, re-embeds and re-indexes the collection automatically.

## Which MCP tools are provided?

`search_knowledge_base` (semantic RAG search), `describe_database` (CRM schema) and
`sql_query` (SELECT-only, read-only SQLite connection, 50-row cap). New tools can be added
in `mcp-server/server.py`.
