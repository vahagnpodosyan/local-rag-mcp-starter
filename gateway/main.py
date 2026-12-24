"""Chat gateway: LLM ↔ MCP tool-calling loop streamed to the browser as SSE."""
import json
import os
import re
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from pydantic import BaseModel

from llm import BACKEND, LLM_MODEL, chat

MCP_URL = os.getenv("MCP_URL", "http://mcp-server:8001/mcp")
SYSTEM_PROMPT = os.getenv(
    "SYSTEM_PROMPT",
    "You are a helpful enterprise assistant. Use the available tools to answer questions.",
)
MAX_STEPS = 5
MAX_TOOL_RESULT_CHARS = 6000


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[Message]


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield


app = FastAPI(title="private-ai-box gateway", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def sse(event: dict) -> str:
    return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


def split_tokens(text: str) -> list[str]:
    return re.findall(r"\S+\s*|\s+", text)


async def load_mcp_tools(session: ClientSession) -> tuple[list[dict], set[str]]:
    listed = await session.list_tools()
    tools = [
        {
            "name": t.name,
            "description": t.description or "",
            "parameters": t.inputSchema or {"type": "object", "properties": {}},
        }
        for t in listed.tools
    ]
    return tools, {t["name"] for t in tools}


async def run_agent(history: list[Message]):
    try:
        async with streamablehttp_client(MCP_URL) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools, known = await load_mcp_tools(session)

                messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
                messages += [{"role": m.role, "content": m.content} for m in history]

                for step in range(MAX_STEPS):
                    reply = await chat(messages, tools if step < MAX_STEPS - 1 else [])
                    if not reply["tool_calls"]:
                        for token in split_tokens(reply["content"]):
                            yield sse({"type": "token", "content": token})
                        yield sse({"type": "done"})
                        return

                    messages.append(
                        {"role": "assistant", "content": reply["content"], "tool_calls": reply["tool_calls"]}
                    )
                    for call in reply["tool_calls"]:
                        yield sse({"type": "tool_start", "name": call["name"], "arguments": call["arguments"]})
                        if call["name"] not in known:
                            result_text = f"Unknown tool: {call['name']}"
                        else:
                            try:
                                result = await session.call_tool(call["name"], call["arguments"])
                                result_text = "\n".join(
                                    c.text for c in result.content if getattr(c, "text", None)
                                ) or "(empty result)"
                            except Exception as exc:
                                result_text = f"Tool failed: {exc}"
                        yield sse({"type": "tool_end", "name": call["name"], "preview": result_text[:280]})
                        messages.append(
                            {
                                "role": "tool",
                                "tool_call_id": call["id"],
                                "tool_name": call["name"],
                                "content": result_text[:MAX_TOOL_RESULT_CHARS],
                            }
                        )
                yield sse({"type": "error", "content": "Stopped after too many tool steps."})
    except Exception as exc:
        yield sse({"type": "error", "content": f"{type(exc).__name__}: {exc}"})


@app.get("/api/health")
async def health():
    return {"status": "ok", "backend": BACKEND, "model": LLM_MODEL, "mcp": MCP_URL}


@app.post("/api/chat")
async def api_chat(req: ChatRequest):
    history = [m for m in req.messages if m.role in ("user", "assistant") and m.content.strip()]
    return StreamingResponse(
        run_agent(history),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
