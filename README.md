# Private AI Box — Local RAG + MCP Starter Kit

**English** · [Русский](#русский) · [Հայերեն](#հայերեն)

One `docker compose up` — and you have a private, on-premise AI assistant on your own server:
a local LLM (**Ollama** or **vLLM**), a vector database (**Qdrant**), an **MCP server**
(Model Context Protocol) that safely reaches internal docs and a local CRM database,
and a minimalist **React + Tailwind** chat UI. No OpenAI, no external API calls, zero data leaks.

```mermaid
flowchart LR
    U[Browser<br/>React + Tailwind] -->|SSE /api/chat| G[Gateway<br/>FastAPI]
    G -->|tool calling| O[Ollama<br/>LLM + embeddings]
    G -->|MCP Streamable HTTP| M[MCP Server]
    M -->|semantic search| Q[(Qdrant)]
    M -->|read-only SELECT| D[(SQLite CRM)]
    M -->|/api/embed| O
    G -.->|optional profile| V[vLLM<br/>OpenAI-compatible]
```

## Quick start

```bash
cp .env.example .env
docker compose up -d --build
# first run downloads the models (~2 GB) — follow progress with:
docker compose logs -f model-pull mcp-server
```

Open **http://localhost:3000** and ask e.g. *"Which customers have pending orders?"*
or *"What is the Enterprise support SLA?"* — the assistant will call MCP tools and answer
from your documents and CRM.

## What you get

| Component | Stack | Role |
| --- | --- | --- |
| `ollama` | Ollama | Local LLM (`llama3.2:3b` by default) + `nomic-embed-text` embeddings |
| `qdrant` | Qdrant | Vector store for document chunks |
| `mcp-server` | Python, `mcp` SDK | Exposes MCP tools over Streamable HTTP at `:8001/mcp` |
| `gateway` | FastAPI | LLM ↔ MCP agent loop, streams answers to the UI via SSE |
| `web` | React 18, Vite, Tailwind | Minimalist chat UI with live tool-call indicators |

### MCP tools

| Tool | Description |
| --- | --- |
| `search_knowledge_base(query, top_k)` | Semantic search over markdown docs indexed in Qdrant |
| `describe_database()` | Returns the CRM schema so the model can write correct SQL |
| `sql_query(query)` | Single `SELECT`/`WITH` only, opens SQLite with `mode=ro`, 50-row cap, blocks write/DDL/`PRAGMA`/`ATTACH` |

The demo CRM (customers + orders) is seeded automatically on first start. Add your own
`.md` files to `mcp-server/docs/` and restart `mcp-server` — they are re-chunked, re-embedded
and re-indexed on boot.

## Configuration

All settings live in `.env` (see [`.env.example`](.env.example)):

| Variable | Default | Notes |
| --- | --- | --- |
| `LLM_MODEL` | `llama3.2:3b` | Any Ollama model (`llama3.1:8b`, `qwen2.5:14b`, …) |
| `EMBED_MODEL` | `nomic-embed-text` | Embedding model pulled by Ollama |
| `QDRANT_COLLECTION` | `knowledge` | Vector collection name |
| `SYSTEM_PROMPT` | built-in | System prompt of the assistant |
| `WEB_PORT` / `GATEWAY_PORT` / `MCP_PORT` | `3000` / `8000` / `8001` | Host ports |

### GPU with vLLM (optional)

```bash
docker compose --profile vllm -f docker-compose.yml -f docker-compose.vllm.yml up -d --build
```

Runs the LLM on an NVIDIA GPU via vLLM's OpenAI-compatible API (`VLLM_MODEL`, default
`Qwen/Qwen2.5-7B-Instruct`). Embeddings and RAG stay on Ollama + Qdrant. The gateway
switches backend automatically via `LLM_BACKEND=openai`.

### Air-gapped deployment

```bash
# 1. On a connected machine
docker compose up -d --build   # pulls images and models once
bash scripts/export-airgap.sh  # -> airgap/images.tar + airgap/ollama-volume.tgz

# 2. On the isolated host
bash scripts/import-airgap.sh
docker compose up -d
```

### Local development (without Docker for the UI)

```bash
cd web && npm install && npm run dev   # http://localhost:5173, proxies /api -> :8000
```

## Project layout

```
├─ docker-compose.yml          # Ollama + Qdrant + MCP server + gateway + web
├─ docker-compose.vllm.yml     # optional GPU/vLLM override
├─ mcp-server/                 # MCP tools, ingest job, demo CRM seed, docs/
├─ gateway/                    # FastAPI agent loop + Ollama/vLLM adapter
├─ web/                        # React + Tailwind chat UI + nginx config
└─ scripts/                    # air-gap export/import helpers
```

## Security model

- Everything runs on your hardware; no telemetry, no external requests by default.
- Database access is read-only at the SQLite level, not just by prompt instruction.
- Chat history lives only in the browser session; the server keeps no transcripts.
- Suitable starting point for regulated / on-premise scenarios — review and harden
  authentication, TLS and network policies before exposing beyond localhost.

MIT License — see [LICENSE](LICENSE).

---

## Русский

**Готовый шаблон приватного корпоративного ИИ на своём сервере.**
Одна команда `docker compose up` поднимает локальную LLM (**Ollama** или **vLLM**),
векторную базу (**Qdrant**), **MCP-сервер** с безопасным доступом к внутренним документам
и локальной CRM, а также минималистичный чат на **React + Tailwind**.
Данные не уходят в OpenAI и за пределы вашего контура.

**Быстрый старт**

```bash
cp .env.example .env
docker compose up -d --build
# первая загрузка моделей (~2 ГБ), прогресс:
docker compose logs -f model-pull mcp-server
```

Откройте **http://localhost:3000** и спросите, например: «У каких клиентов есть неоплаченные
заказы?» или «Какой SLA поддержки на тарифе Enterprise?»

**Что внутри**

| Компонент | Роль |
| --- | --- |
| `ollama` | Локальная LLM (`llama3.2:3b`) и эмбеддинги (`nomic-embed-text`) |
| `qdrant` | Векторное хранилище чанков документов |
| `mcp-server` | MCP-инструменты по Streamable HTTP (`:8001/mcp`) |
| `gateway` | FastAPI: цикл «LLM ↔ MCP-инструменты», стриминг ответа по SSE |
| `web` | Чат-интерфейс React + Tailwind с индикаторами вызовов инструментов |

**MCP-инструменты:** `search_knowledge_base` (семантический поиск по `mcp-server/docs/`),
`describe_database` (схема CRM), `sql_query` (только один `SELECT`/`WITH`, соединение
SQLite в режиме `mode=ro`, лимит 50 строк, запрет записи, DDL, `PRAGMA` и `ATTACH`).

**Настройка:** скопируйте `.env.example` в `.env` и поменяйте `LLM_MODEL`,
`EMBED_MODEL`, `SYSTEM_PROMPT`, порты. Для GPU:

```bash
docker compose --profile vllm -f docker-compose.yml -f docker-compose.vllm.yml up -d --build
```

**Air-gapped контур:** `bash scripts/export-airgap.sh` на машине с интернетом →
перенесите папку `airgap/` → `bash scripts/import-airgap.sh` → `docker compose up -d`.

**Безопасность:** данные не покидают ваш сервер; доступ к БД ограничен на уровне SQLite;
история чата хранится только в браузере. Перед публикацией наружу добавьте аутентификацию
и TLS.

---

## Հայերեն

**Տեղական RAG + MCP մեկնարկային հավաքածու — մասնավոր կորպորատիվ AI ձեր սեփական սերվերում։**
`docker compose up` մեկ հրամանով բարձրացնում է տեղական LLM (**Ollama** կամ **vLLM**),
վեկտորային բազա (**Qdrant**), **MCP-սերվեր** (Model Context Protocol), որն անվտանգ կերպով
մուտք է գործում ներքին փաստաթղթեր և տեղական CRM տվյալների բազա, ինչպես նաև մինիմալիստական
չատ ինտերֆեյս **React + Tailwind**-ով։ Տվյալները չեն ուղարկվում OpenAI կամ արտաքին
ծառայություններ։

**Արագ մեկնարկ**

```bash
cp .env.example .env
docker compose up -d --build
# մոդելների առաջին ներբեռնումը (~2 ԳԲ).
docker compose logs -f model-pull mcp-server
```

Բացեք **http://localhost:3000** և հարցրեք, օրինակ՝ «Ո՞ր հաճախորդներն ունեն չվճարված
պատվերներ» կամ «Որքա՞ն է Enterprise փաթեթի աջակցության SLA-ն»։

**Բաղադրիչներ**

| Բաղադրիչ | Դերը |
| --- | --- |
| `ollama` | Տեղական LLM (`llama3.2:3b`) և էմբեդինգներ (`nomic-embed-text`) |
| `qdrant` | Փաստաթղթերի վեկտորային պահոց |
| `mcp-server` | MCP գործիքներ Streamable HTTP-ով (`:8001/mcp`) |
| `gateway` | FastAPI՝ «LLM ↔ MCP գործիքներ» ցիկլ, SSE հոսքային պատասխան |
| `web` | React + Tailwind չատ՝ գործիքների կանչերի ցուցիչներով |

**MCP գործիքներ՝** `search_knowledge_base` (իմաստային որոնում `mcp-server/docs/`-ում),
`describe_database` (CRM սխեմա), `sql_query` (միայն մեկ `SELECT`/`WITH`, SQLite `mode=ro`,
առավելագույնը 50 տող, արգելված են գրումը, DDL-ը, `PRAGMA`-ն և `ATTACH`-ը)։

**Կարգավորում՝** պատճենեք `.env.example`-ը `.env` և փոխեք `LLM_MODEL`, `EMBED_MODEL`,
`SYSTEM_PROMPT` և պորտերը։ GPU-ի համար՝

```bash
docker compose --profile vllm -f docker-compose.yml -f docker-compose.vllm.yml up -d --build
```

**Փակ ցանց (air-gapped)՝** `bash scripts/export-airgap.sh` ինտերնետ ունեցող մեքենայում →
տեղափոխեք `airgap/` պանակը → `bash scripts/import-airgap.sh` → `docker compose up -d`։

**Անվտանգություն՝** տվյալները չեն լքում ձեր սերվերը, տվյալների բազայի հասանելիությունը
սահմանափակված է SQLite-ի մակարդակում, չատի պատմությունը պահվում է միայն զննարկիչում։
Արտաքին հասանելիությունից առաջ ավելացրեք նույնականացում և TLS։

MIT արտոնագիր — տես [LICENSE](LICENSE)։
