# UET Agentic Assistant

**A multimodal agentic RAG assistant for students.** Ask by **text, voice or image** and get answers grounded in curated university documents: UET Lahore programs, admissions, fees and courses, with comparison data for ITU, FAST-NUCES, LUMS and COMSATS, plus HEC rules and Pakistan's IT industry.

Designed and developed by **Muhammad Imran Shabbir** (2025-MSDS-102), MS Data Science, UET Lahore.

<p align="center">
  <img src="docs/assets/agent-flow.svg" alt="How a question flows: input, chat UI, API, safety check, then a LangGraph agent with Planner, Retriever and Responder, and the answer back to the UI" width="100%">
</p>

---

## What it does

- **Understands three kinds of input.** Typed text, a voice recording (transcribed with Whisper) or an image (read by a vision model). Everything becomes text before the agent thinks.
- **Decides before it answers.** A Planner chooses whether a question needs the university documents or can be answered directly.
- **Answers from evidence.** University questions trigger a search over the knowledge base. The best passages are reranked and the answer is written from them, with the sources shown in the chat.
- **Remembers the conversation.** Follow-up questions work within the same chat session.
- **Stays safe.** A safety check answers greetings instantly and refuses jailbreak attempts before the agent runs.
- **Can speak.** Optionally reads answers aloud.

## How it works

1. The **Chat UI** (Streamlit) sends the question to the **API** (FastAPI).
2. A **safety check** handles greetings and blocks jailbreak attempts.
3. The **Planner** decides: search the documents, or answer directly.
4. The **Retriever** finds the 15 closest passages in the vector database and keeps the best 5.
5. The **Responder** writes the answer using only those passages and the chat history.
6. The UI shows the answer, the thinking steps and the sources, and can read the answer aloud.

## Tech stack

| Layer | Runs locally by default | Optional cloud alternative |
|---|---|---|
| Agent orchestration | LangGraph | LangGraph |
| Language model | Ollama · `qwen2.5:3b-instruct` | LLM gateway (Portkey) |
| Vision model | Ollama · `qwen2.5vl:3b` | LLM gateway (Portkey) |
| Speech to text | faster-whisper | faster-whisper |
| Embeddings | fastembed · `bge-small-en-v1.5` | Jina embeddings |
| Vector database | Qdrant (on disk) | Qdrant Cloud |
| Conversation memory | In-memory checkpointer | Postgres checkpointer |
| Safety | Built-in phrase rules | NeMo Guardrails |
| API and UI | FastAPI · Streamlit | FastAPI · Streamlit |
| Observability | Logfire · Prometheus metrics | Logfire · Prometheus metrics |

The app picks the local option automatically for any service that is not configured, so it runs fully offline after the one-time setup.

## Quick start (Windows)

**Requirements:** [Python 3.11](https://www.python.org/downloads/release/python-3119/) and [Ollama](https://ollama.com/download).

```powershell
# 1. One-time setup: virtual environment, packages, models, knowledge base
powershell -ExecutionPolicy Bypass -File scripts\setup_local.ps1

# 2. Start the API (port 8000) and the chat UI (port 8501)
powershell -ExecutionPolicy Bypass -File scripts\run_local.ps1
```

Then open **http://localhost:8501**.

The first setup downloads about 5 GB of models. On a laptop CPU an answer takes roughly 30 to 60 seconds, and the first image or voice question is slower while its model loads.

## Configuration

Copy `.env.example` to `.env`. The defaults run everything locally, so no keys are needed. Cloud services are optional and are switched on by filling in their keys in `.env`.

> Keep `.env` private. It is listed in `.gitignore` and must never be committed.

## Updating the knowledge base

Source documents live in `DATA_CLASSROOM/`. After adding or editing files, stop the API and rebuild the index:

```powershell
.\.venv\Scripts\python.exe -m app.ingestion.processor DATA_CLASSROOM --wipe
```

Supported formats: `.txt`, `.pdf`, `.html`, `.docx`, `.pptx`.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/query` | Ask a question and get the answer, thinking steps and sources |
| POST | `/vision` | Read the text and content of an image |
| POST | `/transcribe` | Convert a voice recording to text |
| POST | `/speak` | Convert an answer to speech (Windows) |
| GET | `/health`, `/ready` | Liveness and readiness checks |
| GET | `/docs` | Interactive API documentation |

```powershell
curl -X POST "http://localhost:8000/query" `
  -H "Content-Type: application/json" `
  -d '{"q": "What is the first semester MS fee at UET Lahore?", "thread_id": "demo-1"}'
```

## Project structure

```text
app/
├── main.py            API endpoints
├── config.py          settings (local or cloud services)
├── agents/            LangGraph agent: state, graph, planner, retriever, responder
├── guardrails/        safety check
├── gateway/           language model client
├── services/          vision, speech, embeddings, vector search, reranking
└── ingestion/         document loaders, chunking, indexing
ui/                    Streamlit chat interface
DATA_CLASSROOM/        knowledge base documents
evals/                 evaluation suite and golden dataset
tests/                 automated tests
scripts/               setup and run scripts
university-notes-imran/  class presentation and study notes
```

## Quality

```powershell
# Automated tests
$env:LOGFIRE_IGNORE_NO_CONFIG=1
.\.venv\Scripts\python.exe -m pytest tests/

# Answer-quality evaluation (needs the API running and a judge model key)
python -m evals.run_evals
```

The evaluation suite scores answers for faithfulness, relevancy, context precision and recall, correctness, and whether the agent chose the right path.

---

*Built for students exploring universities and programs in Pakistan.*
