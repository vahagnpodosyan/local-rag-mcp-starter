"""Thin adapter over Ollama (/api/chat) and OpenAI-compatible servers (vLLM).

Canonical message format used by main.py:
  {"role": "system"|"user", "content": str}
  {"role": "assistant", "content": str, "tool_calls": [{"id", "name", "arguments": dict}]}
  {"role": "tool", "content": str, "tool_call_id": str, "tool_name": str}
"""
import json
import os

import httpx

BACKEND = os.getenv("LLM_BACKEND", "ollama").lower()
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.2:3b")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama:11434").rstrip("/")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "http://vllm:8000/v1").rstrip("/")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "local")

TIMEOUT = httpx.Timeout(300.0, connect=10.0)


def _to_ollama(messages: list[dict], tools: list[dict]) -> dict:
    payload: dict = {"model": LLM_MODEL, "stream": False, "messages": []}
    for m in messages:
        if m["role"] == "assistant" and m.get("tool_calls"):
            payload["messages"].append(
                {
                    "role": "assistant",
                    "content": m.get("content", ""),
                    "tool_calls": [
                        {"function": {"name": c["name"], "arguments": c["arguments"]}}
                        for c in m["tool_calls"]
                    ],
                }
            )
        elif m["role"] == "tool":
            payload["messages"].append(
                {"role": "tool", "content": m["content"], "tool_name": m["tool_name"]}
            )
        else:
            payload["messages"].append({"role": m["role"], "content": m["content"]})
    if tools:
        payload["tools"] = [
            {"type": "function", "function": {"name": t["name"], "description": t["description"], "parameters": t["parameters"]}}
            for t in tools
        ]
    return payload


def _to_openai(messages: list[dict], tools: list[dict]) -> dict:
    payload: dict = {"model": LLM_MODEL, "stream": False, "messages": []}
    for m in messages:
        if m["role"] == "assistant" and m.get("tool_calls"):
            payload["messages"].append(
                {
                    "role": "assistant",
                    "content": m.get("content") or None,
                    "tool_calls": [
                        {
                            "id": c["id"],
                            "type": "function",
                            "function": {"name": c["name"], "arguments": json.dumps(c["arguments"], ensure_ascii=False)},
                        }
                        for c in m["tool_calls"]
                    ],
                }
            )
        elif m["role"] == "tool":
            payload["messages"].append(
                {"role": "tool", "tool_call_id": m["tool_call_id"], "content": m["content"]}
            )
        else:
            payload["messages"].append({"role": m["role"], "content": m["content"]})
    if tools:
        payload["tools"] = [
            {"type": "function", "function": {"name": t["name"], "description": t["description"], "parameters": t["parameters"]}}
            for t in tools
        ]
    return payload


async def chat(messages: list[dict], tools: list[dict]) -> dict:
    """Run one completion turn. Returns {"content": str, "tool_calls": [...]}."""
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        if BACKEND == "openai":
            resp = await client.post(
                f"{OPENAI_BASE_URL}/chat/completions",
                headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
                json=_to_openai(messages, tools),
            )
            resp.raise_for_status()
            msg = resp.json()["choices"][0]["message"]
            calls = []
            for c in msg.get("tool_calls") or []:
                try:
                    args = json.loads(c["function"].get("arguments") or "{}")
                except json.JSONDecodeError:
                    args = {}
                calls.append({"id": c.get("id", "call_0"), "name": c["function"]["name"], "arguments": args})
            return {"content": msg.get("content") or "", "tool_calls": calls}

        resp = await client.post(f"{OLLAMA_URL}/api/chat", json=_to_ollama(messages, tools))
        resp.raise_for_status()
        msg = resp.json().get("message", {})
        calls = [
            {
                "id": f"call_{i}",
                "name": c["function"]["name"],
                "arguments": c["function"].get("arguments") or {},
            }
            for i, c in enumerate(msg.get("tool_calls") or [])
        ]
        return {"content": msg.get("content") or "", "tool_calls": calls}
