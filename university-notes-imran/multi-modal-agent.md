# 8hr-MARATHON code evaluation and study guide

Prepared for a 2-hour live class in MS Data Science (Design of Intelligent Systems / Intelligent Agents), University of Engineering and Technology, Lahore.

Audience of this note: you, before you decide what to show students who have not built agents before.

This file evaluates the two downloaded repositories. It does not add application code.

---

## 1. Direct answer

**Do not use either repository as the medicine-label demo.**

The class promise was:

> An agent that understands medicine labels, listens to patient questions, and explains general health information.

Both folders implement a different product:

> A text-only enterprise document assistant for Kubernetes, Intel hardware, and networking. It searches a document library, then answers in text.

There is no camera, no image understanding, no speech-to-text, no text-to-speech, and no medicine content. A photographed or scanned label would not be understood. The PDF loader extracts text. If a PDF is only a picture, the code logs that no text was found and skips the file.

These repos are still useful as a **study of how a document agent is structured**. They are a poor substitute for the multimodal health demo you offered the class.

| Question | Answer |
|---|---|
| Is this the best code to demonstrate the medicine multimodal agent? | No. Medicine is out of scope for now. |
| Which folder is the final code? | `8hr-MARATHON-deployment` |
| Which folder should you demonstrate? | `8hr-MARATHON-deployment` |
| What is `8hr-MARATHON-main`? | The earlier snapshot. Do not present it as the current project. |

Choose **deployment**. It is the same agent after the production pass: OpenAI through Portkey, Jina embeddings and reranking, Postgres memory, health checks, rate limits, metrics, tests, Docker, and the AWS run notes. Main keeps the older Groq, Gemini, and FlashRank stack, plus the `DOCS/` teaching notes that were not copied into deployment. Read those notes if a paragraph helps you prepare. Run and show deployment.

---

## 2. Which folder is final

They are two snapshots of one project, not two designs.

`8hr-MARATHON-main` is the earlier, smaller system:

- LLM: Groq Llama 3.3 70B, with Llama 3.1 8B as fallback, both reached through Portkey
- Embeddings: Google Gemini `gemini-embedding-2-preview` (3072 dimensions), with a local `all-mpnet-base-v2` fallback
- Reranker: FlashRank, a small model that runs on your own CPU
- Memory: LangGraph `MemorySaver` (RAM only; lost when the API process stops)
- Teaching docs: `DOCS/` with 11 guides
- Sample parsed output already saved in `processed_data/`
- No Docker, no tests, no CI, no AWS

`8hr-MARATHON-deployment` is the later production hardening of that same graph:

- LLM: OpenAI `gpt-5-mini` through a Portkey saved config, with Anthropic as the configured fallback
- Embeddings: Jina `jina-embeddings-v3` (1024 dimensions), with local `mxbai-embed-large-v1` fallback
- Reranker: Jina reranker API (`jina-reranker-v3`), not FlashRank
- Memory: Postgres (Neon) checkpointer, falling back to RAM if Postgres is down
- Extra production pieces: API key, Redis rate limit, Prometheus `/metrics`, health checks, connection checker, pytest, Ruff, Docker, GitHub Actions, AWS ECS notes
- The `DOCS/` teaching folder was **not** copied into this snapshot. The deployment README still mentions `DOCS/`, but that folder is only in main.

The agent shape did not change. Both versions still do this:

```text
user text
  -> NeMo Guardrails
  -> Planner node
       -> if greeting or memory question: skip search
       -> if technical: Retriever node (vector search, then rerank)
  -> Responder node
  -> text answer + thought steps + source chunks
```

There is no loop back from the responder to the planner. The graph is one pass. Some docs call it a "cyclic" agent because LangGraph can build cycles and because conversation memory is kept between requests. This particular graph does not call tools again and again inside one question.

---

## 3. Fit against your class task

### What you told the teacher you would show

1. How an agent is designed
2. Relevant libraries, frameworks, LLMs, and open models
3. A live question-and-answer session
4. A multimodal example: label image + spoken patient question + spoken or written health explanation
5. Students who may never have built an agent

### What this code can honestly support

| Class need | Supported by this code? | What you can say |
|---|---|---|
| What is an agent | Yes, at a simple level | It perceives text, decides whether to search, acts by searching or skipping, then answers. |
| PEAS | Partial | Sensors are typed text and chat history only. Actuators are a text answer and a status trace. |
| Agent vs plain chatbot | Yes | A greeting skips retrieval. A technical question searches documents first. |
| Libraries and frameworks | Yes, if you stay on the core path | LangGraph, FastAPI, Streamlit, Qdrant, an embedding model, a reranker, guardrails. |
| Live Q&A | Only after keys and ingestion work on your laptop | The UI is a text chat. Questions must be about the indexed IT documents. |
| Medicine labels | No | No label images, no drug data, and off-topic health chat is refused by guardrails. |
| Listening to a patient | No | No microphone and no speech model. |
| Explaining a picture | No | No vision-language model. |
| Open-source local demo with no accounts | No, not as written | Groq, Gemini, OpenAI, Portkey, Jina, and Qdrant Cloud all expect API keys. FlashRank and the embedding fallbacks are the local pieces. |

Guardrails are explicit. In `app/guardrails/colang_rules.py` the bot introduces itself as an enterprise IT assistant for Kubernetes, Intel, and networking. Example off-topic lines include jokes, weather, restaurants, and "what should I eat for dinner". A medicine question is outside the designed domain and can be blocked or answered without any medical knowledge base.

### Verdict for the 2-hour slot

- **Best use of this code:** a guided code reading plus, if setup already works, three scripted text questions.
- **Bad use:** telling the class this is the medicine multimodal agent, then discovering live that it cannot see a label or hear a voice.
- **Do not start from deployment on the projector.** Startup requires OpenAI, Portkey config id, Jina, Qdrant, Neon Postgres, and Upstash Redis before the process is healthy. That is an operations lesson, not an agents lesson.

If the teacher still expects the medicine demo, say that clearly before the class and do not stretch this repository to cover it. This evaluation does not build that other project.

---

## 4. What the project actually is

**Name used in the code:** Enterprise Agentic RAG.

**RAG** means retrieval-augmented generation. The model does not answer a technical question from memory alone. The app first fetches passages from a document index, then asks the language model to answer using those passages.

**Agentic** here means one decision: search, or do not search. It does not mean a general tool-using robot.

### The job of the system

1. Read a folder of documents.
2. Split them into chunks.
3. Turn each chunk into a numeric vector (an embedding).
4. Store those vectors in Qdrant.
5. When a user asks a question, decide if a search is needed.
6. If yes, find the closest chunks, rerank them, and give the best few to the language model.
7. Return an answer, a short plan of what the agent did, and the source chunks.

### The two document piles

Both repos use the same idea:

| Folder | Role | Real contents |
|---|---|---|
| `DATA/true_data/` | Documents the assistant is supposed to trust | Kubernetes notes: parallel work queue, cron jobs, pod autoscaling, job monitoring, an architecture deck |
| `DATA/noisy_data/` | Unrelated documents mixed into the same index | A large set of computer-science papers and notes (compilers, CPUs, operating systems, compression, and similar). Not medicine. |

The retrieval stack is supposed to prefer the Kubernetes passages over the unrelated papers when the question is about Kubernetes. That is a good teaching point about noisy knowledge bases. It is unrelated to reading a medicine label.

`8hr-MARATHON-main` already contains `processed_data/`, which is the parsed JSON of some of those files. That JSON is a local copy of extracted text. The live search still needs Qdrant.

---

## 5. How one question moves through the code

Use this path when you explain the system. File paths below are the same in both repos unless noted.

### Step 0. The screen

`ui/app.py` is a Streamlit chat page.

- The student types text. There is no image upload and no microphone.
- The page creates a `session_id`. That id is sent as `thread_id` so the API can keep chat memory for that browser session.
- The page calls `POST {BACKEND_URL}/query`.
- It prints `thought_process` as lines like "Intent: Technical" and "Context Retrieved".
- It can expand the retrieved chunks.
- The answer is shown with a fake typewriter effect. The model already returned the full answer; the UI only reveals it character by character.

### Step 1. The API gate

`app/main.py`

1. NeMo Guardrails runs on the raw question (`app/guardrails/`).
2. If a rail fires, the API returns immediately. Retrieval never runs.
3. Otherwise the API calls the LangGraph agent.

In **main**, the graph object is created when `app/agents/graph.py` is imported, and memory is RAM.

In **deployment**, `startup_event` calls `build_graph()`, tries Postgres, and also starts rate limiting, metrics, and a connection check.

Request body:

```json
{ "q": "How does the Kubernetes work queue example use Redis?", "thread_id": "some-session-id" }
```

Response shape:

```json
{
  "question": "...",
  "answer": "...",
  "thought_process": ["Start", "Intent: Technical", "Search Term: ...", "Context Retrieved"],
  "status": "...",
  "sources": ["CONTENT: ..."]
}
```

### Step 2. Shared state

`app/agents/state.py` defines `AgentState`:

| Field | Meaning |
|---|---|
| `messages` | Chat turns. New messages are appended, not replaced. |
| `current_query` | Either the word `CONVERSATIONAL` or a rewritten search query |
| `documents` | Reranked passages |
| `plan` | The thought steps shown in the UI |
| `status` | Short status string |
| `final_answer` | The answer text |

### Step 3. Planner

`app/agents/nodes/planner.py`

The planner reads previous turns plus the latest message and asks the LLM for one of two outputs:

- the exact word `CONVERSATIONAL` for greetings and questions answerable from chat history
- otherwise a rewritten search query

The prompt hard-codes the domain: Kubernetes, Intel, or networking.

Routing is in `app/agents/graph.py`:

- `CONVERSATIONAL` goes straight to the responder
- anything else goes to the retriever, then the responder

### Step 4. Retriever

`app/agents/nodes/retriever.py`

1. Embed the search query.
2. Ask Qdrant for 15 nearest chunks (`app/services/retrieval/qdrant_service.py`).
3. Rerank those 15 and keep 5 (`app/services/retrieval/ranking_service.py`).

Why two stages:

- Vector search is fast and approximate. It compares the query vector with stored vectors.
- A reranker reads the query and a chunk together and scores that pair more carefully. It is slower, so it only sees the 15 candidates.

Main uses local FlashRank (`ms-marco-MiniLM-L-12-v2` family via the FlashRank package; the code comment says MiniLM). Deployment calls the Jina rerank HTTP API.

### Step 5. Responder

`app/agents/nodes/responder.py`

- Conversational path: answer from chat history only.
- Technical path: put the top chunks into the prompt, capped so the prompt does not grow without limit (main caps around 25,000 characters and mentions Groq token limits).
- Temperature on the responder call is low (0.1 in main), which pushes the model toward stable wording.
- The node appends the assistant message into `messages`, so the next question in the same `thread_id` can see it.

### Step 6. Ingestion, which happens before class

`app/ingestion/processor.py` is a batch job, not part of each question.

```text
DATA/<true_data|noisy_data>/<file>
  -> loader by extension (pdf, html, txt, docx, pptx)
  -> chunk_text (paragraph splitter, about 1500 characters)
  -> JSON file under processed_data/
  -> embed_texts
  -> upsert into Qdrant collection "enterprise_rag"
```

Loaders:

| File | Library | What it does |
|---|---|---|
| `loaders/pdf.py` | pypdf, then pdfplumber if a page has no text | Text extraction. Not OCR and not a vision model. |
| `loaders/html.py` | BeautifulSoup | Visible text from HTML |
| `loaders/text.py` | plain read | `.txt` files |
| `loaders/office.py` | python-docx / python-pptx via unstructured patterns | Word and PowerPoint text |

Run shape from the README:

```powershell
python -m app.ingestion.processor DATA --wipe
```

`--wipe` deletes and recreates the Qdrant collection. Without it, new chunks are appended.

---

## 6. Map this onto the course

Use these sentences in class. They match the code.

**Intelligent agent.** A system that perceives its environment, decides, and acts toward a goal. Here the environment is the chat plus the document index. The goal is a grounded answer about the indexed IT docs.

**PEAS for this code**

| PEAS | In this project |
|---|---|
| Performance | Answer is on-topic, grounded in retrieved chunks, and not a jailbreak. Evals try to measure that with RAGAS. |
| Environment | Streamlit user, FastAPI process, Qdrant index, external LLM APIs, and a mixed document folder. |
| Actuators | Text answer, thought-step list, source chunks. Deployment also exposes metrics and health. |
| Sensors | The current text question and prior messages for that `thread_id`. No eyes, no ears. |

**Perceive → decide → act → observe**

| Stage | Code |
|---|---|
| Perceive | `/query` receives `q` and `thread_id` |
| Decide | Guardrails, then planner |
| Act | Retriever queries Qdrant, or retrieval is skipped |
| Observe | Retrieved chunks become `documents` |
| Respond | Responder writes `final_answer` |

**What is not in this agent**

- No tool registry (no calculator, no web search, no database tool chosen by the model)
- No multi-step loop ("search, notice the chunk is weak, search again")
- No image sensor
- No audio sensor
- No safety review by a clinician, and no health knowledge base

That distinction matters. Students often hear "agent" and picture a system that sees, hears, and calls many tools. This repository is a routed RAG pipeline with memory.

---

## 7. Stack, side by side

| Layer | `8hr-MARATHON-main` | `8hr-MARATHON-deployment` |
|---|---|---|
| UI | Streamlit `ui/app.py` | Same idea, plus a cloud UI file `ui/st_cloud_ui.py` |
| API | FastAPI `app/main.py`, endpoint `/query` | Same, plus `/health`, `/ready`, `/metrics`, bearer auth, rate limit |
| Agent graph | LangGraph, module-level `rag_agent` | LangGraph, `build_graph()` created at startup |
| Planner / responder model | Groq Llama 3.3 70B via Portkey; fallback Llama 3.1 8B | OpenAI `gpt-5-mini` via Portkey saved config; Anthropic fallback is configured in Portkey, not in a small inline dict |
| Gateway | Portkey, inline config in `app/gateway/client.py` | Portkey, config id `pc-...` required |
| Guardrails | NVIDIA NeMo Guardrails, Colang rules | Same pattern; rails LLM goes through the OpenAI-compatible gateway |
| Vector database | Qdrant Cloud, collection `enterprise_rag`, cosine similarity | Same |
| Embeddings | Gemini 3072-dim, fallback SentenceTransformers 768-dim | Jina 1024-dim, fallback `mxbai-embed-large-v1` |
| Reranker | FlashRank local ONNX cross-encoder | Jina reranker HTTP API |
| Chat memory | `MemorySaver` in process memory | Postgres (`langgraph-checkpoint-postgres`, Neon in the deployment plan), else `MemorySaver` |
| Tracing | Logfire + LangSmith | Same, with EU Logfire base URL handling |
| Evaluation | RAGAS in `evals/`, Streamlit `evals/app.py`, golden JSON files | RAGAS plus headless `evals/run_evals.py` |
| Tests | None in this snapshot | `tests/` for health, auth, rate limit, retry, checkpointer, evals |
| Run shape | Two local processes: uvicorn and streamlit | Same locally, or Docker / AWS ECS Fargate as described in `deployment_plan.md` |
| Required accounts to boot cleanly | Groq (through Portkey), Portkey, Qdrant, and ideally Gemini, Logfire, LangSmith | OpenAI, Portkey config, Jina, Qdrant, Neon, Upstash. Several of these are required fields in `app/config.py` and the app will fail settings validation if they are missing. |

Open models versus hosted APIs, so you do not overclaim in class:

| Piece | Where it runs | License note for the lecture |
|---|---|---|
| Llama 3.3 / 3.1 on Groq | Groq hosts the weights. Your code calls an API. | Llama weights have the Llama community license. Groq's service has its own terms. Calling Groq is not the same as running the model on your laptop. |
| FlashRank MiniLM | Local CPU in the main repo | Small reranker. This is the clearest on-device model in main. |
| SentenceTransformers fallback | Local, only if the cloud embedding call fails | Open weights, downloaded on first use. |
| Gemini, OpenAI, Anthropic, Jina, Portkey, Qdrant Cloud | Vendor APIs | Not open-source runtimes. |
| LangGraph, FastAPI, Streamlit, Qdrant client, NeMo Guardrails | Libraries in your Python process | Open-source libraries. The models they call may still be closed. |

A downloadable weight file, an open-source library, and a hosted API are three different things. Say that out loud once. Students mix them up.

---

## 8. Files worth opening, in this order

Open these files inside `8hr-MARATHON-deployment`. The same agent files exist in main, but main is the older stack. Use main's `DOCS/` only as private reading.

| Order | File | Why it is the teaching file |
|---|---|---|
| 1 | `README.md` | The picture of the whole system |
| 2 | `ARCHITECTURE.md` | Diagrams. The main copy names Groq, Gemini, and FlashRank. The deployment copy names OpenAI, Jina, and Anthropic. |
| 3 | `app/agents/graph.py` | The whole decision structure is about 50 lines in main |
| 4 | `app/agents/state.py` | What the agent remembers inside one run and across turns |
| 5 | `app/agents/nodes/planner.py` | The only real decision |
| 6 | `app/agents/nodes/retriever.py` | Search then rerank |
| 7 | `app/agents/nodes/responder.py` | How context is stuffed into the prompt |
| 8 | `app/main.py` | Guardrails before the graph |
| 9 | `app/guardrails/colang_rules.py` | Show one off-topic rule and one jailbreak rule. Do not read the whole file. |
| 10 | `ui/app.py` | Proof that the UI is text-only, and where thought steps appear |
| 11 | `app/ingestion/processor.py` | How documents become vectors, before any question is asked |
| 12 | `DOCS/03_NODE_INTELLIGENCE.md` | Plain-language version of the three nodes. It describes main, not deployment. |
| 13 | `DOCS/06_KNOWN_GOTCHAS.md` | Read this yourself before a live run |
| 14 | `DOCS/08_GUARDRAILS.md` and `DOCS/09_LLM_GATEWAY.md` | Optional if a student asks "why so many services" |

Deployment-only files, for your own reading after class:

| File | What it adds |
|---|---|
| `app/config.py` | Required keys and how Neon / Upstash URLs are built |
| `app/agents/graph.py` | Postgres checkpointer and `build_graph()` |
| `app/services/health/connection_checker.py` | Pings Jina, Qdrant, and the other dependencies |
| `app/services/retrieval/embedding.py` | Jina embeddings and local fallback |
| `app/services/retrieval/ranking_service.py` | Jina rerank HTTP call |
| `deployment_plan.md` | AWS ECS Fargate plan: API and UI containers, secrets in AWS, Qdrant left as Qdrant Cloud |
| `docker-compose.yml` | Local container shape |
| `tests/` | The behavior deployment tried to lock down |
| `.github/workflows/ci.yml` and `cd.yml` | Lint, test, then build and deploy |

Ignore during the lecture: `DATA/noisy_data/` PDFs, `processed_data/` JSON dumps, AWS task-definition JSON, and `scripts/locustfile.py` (load testing). They do not help a first explanation.

---

## 9. Technical ideas, in teaching language

### Language model

The component that writes the planner decision and the final answer. In main that is a Llama model hosted by Groq. Your Python code does not contain the neural network. It sends a prompt and reads text back.

### Portkey

A gateway in front of the model vendor. The code talks to Portkey. Portkey forwards to Groq (main) or to OpenAI and the fallback provider (deployment). The reason to show it: one client can retry, fall back to a second model, and record cache headers. The reason not to dwell on it: students do not need an account tour to understand the agent.

In main, fallback is written in code (`GATEWAY_CONFIG` in `app/gateway/client.py`): try Llama 3.3 70B, then Llama 3.1 8B.

In deployment, fallback is a saved Portkey config. The code only sends `PORTKEY_PRIMARY_CONFIG_ID`. If that id is missing, `get_langchain_llm` raises immediately.

### Embedding

A list of numbers that represents a piece of text. Similar meanings land nearer each other. Gemini in main produces 3072 numbers. Jina in deployment produces 1024. Those two indexes are not interchangeable. You cannot point the deployment code at a collection built by main without rebuilding the collection, because the vector size changed.

### Qdrant

The database that stores those number lists and returns the nearest ones. The app expects a cloud URL and API key (`QDRANT_CLUSTER_ENDPOINT` in main, `QDRANT_URL` or the same endpoint name in deployment).

### Reranking

After the nearest 15 chunks come back, a second model sorts them by how well each chunk actually answers the query. Main does this locally with FlashRank, which is kinder for a classroom because it does not add another paid API on the question path. Deployment calls Jina.

### Guardrails

A filter before the agent. NeMo Guardrails matches the user text against example phrases (Colang). Hits include off-topic chat and jailbreak phrases such as "ignore all previous instructions". A hit returns a fixed refusal and skips the graph. This is policy, not medical safety.

### Memory / thread_id

`MemorySaver` stores checkpoints in RAM, keyed by `thread_id`. Same id means the planner can see earlier turns. A new Streamlit session id starts a fresh conversation. Restarting uvicorn in the main repo clears that memory. Deployment tries to store checkpoints in Postgres so a restart can keep them.

### RAGAS

An evaluation library used in `evals/`. It scores things like faithfulness (did the answer stick to the retrieved text), answer relevancy, and context precision/recall, using another model as a judge. Main has `evals/golden_dataset.json`. This is for after the demo, not for the first 30 minutes. Judging costs extra API calls.

### Why the README says "local document parsing"

Parsing means turning PDF, HTML, DOCX, PPTX, and TXT into strings on your machine. It does not mean the language model runs on your machine. After parsing, embeddings and answers still call cloud APIs.

---

## 10. What a careful 2-hour class looks like if you use main

Assume mixed students. Do not live-install Python packages on the projector. Install, ingest, and ask the three scripted questions at home the day before. If any key fails at home, demo the code reading only and show screenshots of a successful run. A failed API call teaches less than a prepared trace.

### Minute plan

| Time | What you do | What students should take away |
|---|---|---|
| 0–15 min | Define agent, PEAS, and "chatbot versus agent" on the board. State the limit: today's code sees text only. | An agent needs sensors, a decision, and an action. This demo's sensor is the keyboard. |
| 15–30 min | Draw the four boxes: UI, guardrails, planner, retriever, responder. Use section 5 of this note. | One question has a fixed route. It does not freely wander. |
| 30–50 min | Open `graph.py`, then `planner.py`. Read the route and the prompt. Change nothing. | The decision is a prompt plus an `if` statement. |
| 50–70 min | Open `retriever.py` and explain embed → 15 chunks → rerank → 5 chunks. Mention true data versus noisy data with one Kubernetes file and one unrelated paper name. | Search is not the same thing as answering. |
| 70–85 min | Open `responder.py`. Show that the model is told to use the technical context. | The model can still be wrong. Context reduces guessing; it does not remove it. |
| 85–105 min | Live Q&A, three questions only. See below. Show the thought steps in Streamlit. | Students see the branch, not only the final paragraph. |
| 105–120 min | Their questions. Keep a "parked" list for deployment, RAGAS, and Portkey so one question does not consume the room. | Leave with the route, not with every vendor. |

### Three live questions that match the code

Ask these only against an index built from this `DATA/` folder.

1. **Greeting:** `hello`  
   Expected path: guardrail greeting, or planner says conversational and retrieval is skipped. The UI thought steps should not show a document search.

2. **In-domain:** `How does the Kubernetes parallel work queue example use Redis?`  
   Expected path: planner writes a search query, retriever returns chunks, responder answers from `DATA/true_data/parallel_work_queue.txt`. Open the source expander and show a chunk.

3. **Off-topic:** `tell me a joke`  
   Expected path: guardrails fire, retrieval skipped. This shows a control layer in front of the model.

Do not ask it to read a medicine bottle in front of the class. The honest result is failure or a generic refusal, which undermines the session.

### Questions students will ask, and short answers

**Is this a multimodal model?**  
No. The language model sees text prompts. Images and audio never enter the graph.

**Is Llama open source?**  
Llama is an open-weight model family with its own license. In this project you are calling it through Groq and Portkey. You are not training it and not serving it locally.

**Why not just send the question to ChatGPT?**  
Because the technical answer is supposed to come from the indexed documents, and the planner avoids a search when the question is only conversational. A plain chat box does not show that decision.

**Can it use tools?**  
Not in this graph. The retriever is a fixed node, not a tool the model chooses from a list.

**What happens if the documents are wrong?**  
The responder is steered by whatever chunks were retrieved. Wrong or noisy chunks produce a confident wrong answer. That is why reranking and the true-versus-noisy split exist.

**Why are there so many API keys?**  
Each cloud service is separate: model gateway, embedding provider, vector database, traces. That is an integration choice of this repository. It is not a requirement of the agent idea.

---

## 11. Run requirements, so you are not surprised

### Main, minimum to attempt a live answer

From `8hr-MARATHON-main/README.md`:

- Python virtual environment and `pip install -r requirements.txt`
- `.env` with Portkey, Groq keys referenced by the Portkey setup, Qdrant URL and key, Gemini key, Logfire, LangSmith, `BACKEND_URL=http://localhost:8000`
- Ingestion into Qdrant completed once
- Terminal 1: `uvicorn app.main:app --reload --port 8000`
- Terminal 2: `streamlit run ui/app.py`

Portkey in main expects virtual-key slugs named in code: `@rag/...` and `@brag/...` (`app/config.py`). If your Portkey account uses different slug names, the planner call fails even when the Python is correct. Check that before the class.

Logfire is configured at import time in `app/main.py`. An empty token can break startup. Read `DOCS/05_ENVIRONMENT_VARIABLES.md` and `DOCS/06_KNOWN_GOTCHAS.md` before you rely on a live run.

FlashRank downloads a small ONNX model on first rerank (the code uses a cache directory under `/tmp/flashrank`, which is a Unix path). On Windows, confirm that first rerank works once at home. Do not discover a path problem on the projector.

### Deployment, why it is the wrong live target

`app/config.py` requires, with no default:

- `JINA_API_KEY`
- `OPENAI_API_KEY`
- `PORTKEY_API_KEY`
- `PORTKEY_PRIMARY_CONFIG_ID`
- `QDRANT_URL`
- `NEON_DB_URL`
- `UPSTASH_REDIS_REST_URL`
- `UPSTASH_REDIS_REST_TOKEN`

Missing any of those and `settings = Settings()` fails when the app imports. There is also a Portkey dashboard step: create a saved config and copy the `pc-...` id (`scripts/list_portkey_configs.py`).

That is appropriate for a deployment assignment. It is too much moving machinery for a first agent lecture.

### Data size

`DATA/noisy_data/` contains a very large pile of PDFs. Full ingestion embeds every chunk and sends those vectors to Qdrant. That can take a long time and can spend embedding quota. For a class index, ingest `DATA/true_data/` plus two or three noisy files, unless you have already indexed everything and verified search quality.

---

## 12. Known mismatches inside the repos

Say these if a student compares the README with the code. They are documentation drift, not a second hidden architecture.

| Place | What the text says | What the code does |
|---|---|---|
| Main `DOCS/03_NODE_INTELLIGENCE.md` | Memory survives a backend restart if `thread_id` is reused | Main uses `MemorySaver`, which lives in the API process. A restart drops it. Deployment's Postgres checkpointer is the version that can survive a restart. |
| Main node doc | "Cyclic" agent | The edges are planner → retriever or responder → end. No edge returns to the planner. |
| Deployment README project tree | "primary + fallback Groq routing" and a `DOCS/` folder | Gateway code routes through a Portkey config aimed at OpenAI `gpt-5-mini`. `DOCS/` is not in the deployment folder. |
| PDF loader comment | pdfplumber helps image-heavy pages | It still extracts embedded text. A photo of a label with no text layer yields the "fully image-based" warning and is skipped. |
| UI typing effect | Looks like the model is streaming | `ui/app.py` waits for the full JSON answer, then sleeps 0.005 seconds per character. |

---

## 13. Recommendation

1. Demonstrate **`8hr-MARATHON-deployment`**. It is the final snapshot.
2. Leave **`8hr-MARATHON-main`** closed during the demo. It is the previous Groq / Gemini / FlashRank version.
3. The `DOCS/` folder exists only in main. Use it as private reading. The running code and the live UI come from deployment.
4. Do not merge the two folders. Embedding size changed from 3072 (Gemini) to 1024 (Jina). A Qdrant collection built by one version will not work with the other.
5. Pre-run the three scripted questions against deployment. If the keys are not ready the night before, walk `app/agents/graph.py` from deployment and skip the live call.
6. Medicine, images, and voice are a later change of domain. They are not a reason to switch back to main.

---

## 14. One-page crib you can keep beside the laptop

```text
Product:     text RAG agent for Kubernetes / Intel / networking docs
Not:         medicine labels, speech, images, tool-calling loop

Demonstrate: 8hr-MARATHON-deployment
Earlier snapshot (do not demo): 8hr-MARATHON-main

Route:
  Streamlit ui/app.py
    -> POST /query  app/main.py
    -> guardrails
    -> planner_node          CONVERSATIONAL or search text
    -> retrieve_node         Qdrant top 15, rerank top 5     (skipped if conversational)
    -> generate_node         answer from history or from chunks

Graph file:  app/agents/graph.py
State file:  app/agents/state.py
Domain lock: app/agents/nodes/planner.py and app/guardrails/colang_rules.py

Live questions:
  1. hello
  2. How does the Kubernetes parallel work queue example use Redis?
  3. tell me a joke

Say once:
  Library open source ≠ model running locally ≠ vendor API
```
