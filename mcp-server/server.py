"""MCP server exposed over Streamable HTTP at http://<host>:8001/mcp.

Tools:
  * search_knowledge_base - semantic search over docs/ indexed in Qdrant
  * describe_database      - schema of the local CRM (read-only)
  * sql_query              - guarded SELECT-only access to the local CRM
"""
import os

from mcp.server.fastmcp import FastMCP

from crm import describe_schema, ensure_seed, run_readonly_sql
from rag import COLLECTION, embed, qdrant

mcp = FastMCP(
    "private-ai-box",
    instructions=(
        "Tools for an on-premise enterprise assistant. Use search_knowledge_base for "
        "policies, product docs and FAQs; use describe_database + sql_query for CRM data."
    ),
    host=os.getenv("MCP_HOST", "0.0.0.0"),
    port=int(os.getenv("MCP_PORT", "8001")),
)


@mcp.tool()
def search_knowledge_base(query: str, top_k: int = 4) -> str:
    """Semantic search over the company knowledge base (internal documents, FAQs, policies).

    Args:
        query: natural-language search query
        top_k: number of chunks to return (1-10)
    """
    top_k = max(1, min(int(top_k), 10))
    try:
        vector = embed([query])[0]
        points = qdrant().query_points(collection_name=COLLECTION, query=vector, limit=top_k).points
    except Exception as exc:
        return f"Knowledge base unavailable: {exc}"
    if not points:
        return "No relevant documents found."
    parts = [
        f"[{i + 1}] source={p.payload.get('source')} score={p.score:.3f}\n{p.payload.get('text', '')}"
        for i, p in enumerate(points)
    ]
    return "\n\n---\n\n".join(parts)


@mcp.tool()
def describe_database() -> str:
    """Return the schema (CREATE TABLE statements) of the local CRM database."""
    return describe_schema()


@mcp.tool()
def sql_query(query: str) -> str:
    """Run a single read-only SELECT query against the local CRM database (max 50 rows).

    Args:
        query: a SQLite SELECT statement
    """
    try:
        return run_readonly_sql(query)
    except ValueError as exc:
        return f"Query rejected: {exc}"


if __name__ == "__main__":
    ensure_seed()
    mcp.run(transport="streamable-http")
