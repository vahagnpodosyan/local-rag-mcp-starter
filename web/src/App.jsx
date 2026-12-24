import { useEffect, useRef, useState } from "react";

const SUGGESTIONS = [
  "What is the support response time for Enterprise customers?",
  "Which customers have pending orders?",
  "How do we run Private AI Box fully air-gapped?",
];

let idSeq = 0;
const nextId = () => ++idSeq;

function ToolChip({ tool }) {
  return (
    <div className="flex items-start gap-2 rounded-lg border border-slate-800 bg-slate-900/70 px-3 py-2 text-xs text-slate-400">
      <span className={`mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full ${tool.done ? "bg-emerald-400" : "animate-pulse bg-amber-400"}`} />
      <div className="min-w-0">
        <div className="font-mono text-slate-300">
          {tool.name}
          <span className="text-slate-500">({Object.keys(tool.arguments || {}).join(", ")})</span>
        </div>
        {tool.done && tool.preview && (
          <div className="mt-1 line-clamp-2 break-words text-slate-500">{tool.preview}</div>
        )}
      </div>
    </div>
  );
}

function Message({ message }) {
  const isUser = message.role === "user";
  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-2xl space-y-2 rounded-2xl px-4 py-3 text-sm leading-relaxed ${
          isUser ? "bg-indigo-500 text-white" : "border border-slate-800 bg-slate-900 text-slate-200"
        }`}
      >
        {message.tools?.length > 0 && (
          <div className="space-y-1.5">
            {message.tools.map((t, i) => (
              <ToolChip key={i} tool={t} />
            ))}
          </div>
        )}
        {message.content && <div className="whitespace-pre-wrap break-words">{message.content}</div>}
        {!isUser && !message.content && !message.error && (
          <div className="flex gap-1 py-1">
            <span className="dot h-1.5 w-1.5 rounded-full bg-slate-400" />
            <span className="dot h-1.5 w-1.5 rounded-full bg-slate-400" />
            <span className="dot h-1.5 w-1.5 rounded-full bg-slate-400" />
          </div>
        )}
        {message.error && (
          <div className="rounded-lg border border-rose-900 bg-rose-950/60 px-3 py-2 text-xs text-rose-300">
            {message.error}
          </div>
        )}
      </div>
    </div>
  );
}

export default function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [info, setInfo] = useState(null);
  const endRef = useRef(null);

  useEffect(() => {
    fetch("/api/health")
      .then((r) => (r.ok ? r.json() : null))
      .then(setInfo)
      .catch(() => {});
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const patch = (id, fn) => setMessages((prev) => prev.map((m) => (m.id === id ? fn(m) : m)));

  async function send(text) {
    const content = (text ?? input).trim();
    if (!content || busy) return;

    const userMsg = { id: nextId(), role: "user", content };
    const assistantId = nextId();
    const history = [
      ...messages.filter((m) => m.role === "user" || m.role === "assistant").map(({ role, content }) => ({ role, content })),
      { role: "user", content },
    ];

    setInput("");
    setMessages((prev) => [
      ...prev,
      userMsg,
      { id: assistantId, role: "assistant", content: "", tools: [], error: null },
    ]);
    setBusy(true);

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: history }),
      });
      if (!res.ok || !res.body) throw new Error(`Gateway error: HTTP ${res.status}`);

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        let idx;
        while ((idx = buffer.indexOf("\n\n")) !== -1) {
          const frame = buffer.slice(0, idx);
          buffer = buffer.slice(idx + 2);
          for (const line of frame.split("\n")) {
            if (!line.startsWith("data: ")) continue;
            let ev;
            try {
              ev = JSON.parse(line.slice(6));
            } catch {
              continue;
            }
            if (ev.type === "token") {
              patch(assistantId, (m) => ({ ...m, content: m.content + ev.content }));
            } else if (ev.type === "tool_start") {
              patch(assistantId, (m) => ({
                ...m,
                tools: [...m.tools, { name: ev.name, arguments: ev.arguments, done: false }],
              }));
            } else if (ev.type === "tool_end") {
              patch(assistantId, (m) => {
                const tools = [...m.tools];
                const i = tools.findIndex((t) => t.name === ev.name && !t.done);
                if (i >= 0) tools[i] = { ...tools[i], done: true, preview: ev.preview };
                return { ...m, tools };
              });
            } else if (ev.type === "error") {
              patch(assistantId, (m) => ({ ...m, error: ev.content }));
            }
          }
        }
      }
    } catch (err) {
      patch(assistantId, (m) => ({ ...m, error: String(err.message || err) }));
    } finally {
      setBusy(false);
    }
  }

  function onKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  }

  return (
    <div className="mx-auto flex h-full max-w-4xl flex-col px-4">
      <header className="flex items-center justify-between border-b border-slate-900 py-4">
        <div>
          <h1 className="text-lg font-semibold tracking-tight text-white">Private AI Box</h1>
          <p className="text-xs text-slate-500">On-premise RAG + MCP assistant — nothing leaves this server</p>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <span className="flex items-center gap-1.5 rounded-full border border-emerald-900 bg-emerald-950/50 px-2.5 py-1 text-emerald-400">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
            Local
          </span>
          {info?.model && (
            <span className="hidden rounded-full border border-slate-800 px-2.5 py-1 font-mono text-slate-500 sm:inline">
              {info.model}
            </span>
          )}
        </div>
      </header>

      <main className="flex-1 space-y-4 overflow-y-auto py-6">
        {messages.length === 0 && (
          <div className="flex h-full flex-col items-center justify-center gap-6 text-center">
            <div>
              <h2 className="text-2xl font-semibold text-white">Ask your internal knowledge</h2>
              <p className="mt-2 max-w-md text-sm text-slate-500">
                The assistant searches indexed documents and queries your CRM through MCP tools — all on local models.
              </p>
            </div>
            <div className="flex flex-wrap justify-center gap-2">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  onClick={() => send(s)}
                  disabled={busy}
                  className="rounded-full border border-slate-800 bg-slate-900 px-3 py-1.5 text-xs text-slate-300 transition hover:border-indigo-700 hover:text-white disabled:opacity-50"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}
        {messages.map((m) => (
          <Message key={m.id} message={m} />
        ))}
        <div ref={endRef} />
      </main>

      <footer className="border-t border-slate-900 py-4">
        <div className="flex items-end gap-2 rounded-2xl border border-slate-800 bg-slate-900 p-2 focus-within:border-indigo-700">
          <textarea
            rows={1}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={onKeyDown}
            placeholder="Ask about policies, customers, orders…"
            className="max-h-40 flex-1 resize-none bg-transparent px-2 py-2 text-sm text-slate-100 placeholder-slate-500 outline-none"
          />
          <button
            onClick={() => send()}
            disabled={busy || !input.trim()}
            className="rounded-xl bg-indigo-500 px-4 py-2 text-sm font-medium text-white transition hover:bg-indigo-400 disabled:cursor-not-allowed disabled:opacity-40"
          >
            {busy ? "…" : "Send"}
          </button>
        </div>
        <p className="mt-2 text-center text-[11px] text-slate-600">
          Answers are generated by a local LLM and may contain mistakes. Verify important facts.
        </p>
      </footer>
    </div>
  );
}
