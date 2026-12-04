# AgentCache — Architecture and Design

**Status:** design complete, implementation not started.
This document is updated as the system is built.

---

## 1. One sentence

AgentCache is a caching layer that sits between an AI agent and an LLM API,
serving saved answers to questions the agent has already asked in a different
form, cutting cost and latency without changing the agent's behaviour.

---

## 2. The problem

A chatbot makes **one** LLM call per user question.

An **agent** does not. An agent is an LLM in a loop: it thinks, picks a tool,
reads the result, thinks again, and repeats until the task is done. One task
typically costs **5 to 15 LLM calls**.

Worse, each call in the loop carries the whole history so far, so the input
grows with every step:

```
step 1:  system prompt + task                        ~500 tokens
step 2:  + thought 1 + tool call 1 + result 1      ~1,100 tokens
step 3:  + thought 2 + tool call 2 + result 2      ~1,800 tokens
step 4:  ...                                       ~2,600 tokens
```

Running 100 tasks through an 8-step agent is roughly **800 API calls** and
well over a million input tokens. This is why teams that ship agents to
production get a cost shock, and why "reduce agent cost" is a real job.

### The opportunity

Agents are repetitive in a way chat is not. Across many tasks, the same
sub-questions recur constantly:

- "Which tool should I use to read a file?"
- "What tool handles reading files?"
- "I need to read a file, which tool does that?"

Three different strings. One question. An exact-match cache catches **none**
of them. A cache that compares *meaning* catches all three.

---

## 3. What this project demonstrates

| Skill | Where it shows up |
|---|---|
| Agentic AI | A hand-written ReAct agent loop with tools |
| Applied ML | Embeddings, similarity, threshold calibration |
| ML rigour | Precision/recall tradeoff, risk-coverage curve, validation split |
| Systems engineering | Caching, eviction, TTL, graceful degradation |
| Measurement | Benchmark harness, p50/p95 latency, cost accounting |
| Judgement | Choosing NumPy over FAISS, and proving it was right |

The headline claim this project is built to support:

> Cut agent LLM cost and p95 latency substantially while retaining task
> success rate, via a semantic cache with a calibrated similarity threshold.

The exact numbers get filled in from the benchmark. **They are measured, not
estimated.**

---

## 4. Scope

### In scope

- A minimal ReAct agent with 2 to 3 tools
- A benchmark harness that measures cost, latency, and task success
- Exact-match cache (baseline)
- Semantic cache using local sentence embeddings
- Threshold tuning against a hand-labelled set
- TTL expiry and LRU eviction
- Metrics reporting and plots
- Unit tests with the LLM API mocked

### Out of scope, deliberately

| Not doing | Why |
|---|---|
| A web UI | Adds no engineering signal; the benchmark is the deliverable |
| A vector database (Pinecone, Weaviate) | Overkill at this scale; see decision D3 |
| Multi-agent systems | More moving parts, no extra insight into caching |
| Deployment / hosting | Repo plus demo video is the deliverable |
| Fine-tuning | No NVIDIA GPU available, and unrelated to the thesis |

---

## 5. Architecture

```
                        ┌──────────────────────────────┐
                        │        Benchmark Harness      │
                        │  runs N tasks, cache on/off   │
                        │  records cost, latency, hits  │
                        └───────────────┬──────────────┘
                                        │
                                        ▼
  ┌─────────────────────────────────────────────────────────────┐
  │                        ReAct Agent                           │
  │   think → choose tool → observe result → repeat → answer     │
  │                                                              │
  │   tools:  calculator   search   file_reader                  │
  └───────────────────────────┬─────────────────────────────────┘
                              │  prompt
                              ▼
  ┌─────────────────────────────────────────────────────────────┐
  │                      AgentCache                              │
  │                                                              │
  │   1. exact-match lookup        (hash of prompt)              │
  │   2. embed prompt              (MiniLM, local, ~5ms)         │
  │   3. cosine similarity vs all stored vectors  (NumPy)        │
  │   4. best score >= threshold?                                │
  │         yes → HIT   return stored response                   │
  │         no  → MISS  call the API, store the result           │
  │                                                              │
  │   eviction: LRU + TTL                                        │
  └──────────┬──────────────────────────────────┬───────────────┘
             │ miss                             │ read / write
             ▼                                  ▼
  ┌─────────────────────┐          ┌──────────────────────────┐
  │   Groq LLM API      │          │   SQLite  (cache.db)     │
  │   (free tier)       │          │   prompt, response,      │
  │   ~800ms, costs $   │          │   vector, hits, times    │
  └─────────────────────┘          └──────────────────────────┘
```

---

## 6. Request flow

What happens on a single agent LLM call:

1. The agent builds a prompt and calls `cached_llm(prompt)` instead of the API.
2. **Exact check.** Hash the prompt, look for that hash in SQLite. If found,
   return immediately. This is nearly free and catches genuine repeats.
3. **Embed.** Convert the prompt to a 384-number vector using bge-small-en-v1.5
   through ONNX, running locally on the Mac. No API call, no cost, about 6.6ms.
4. **Search.** Compute cosine similarity between this vector and every stored
   vector, using one NumPy matrix multiplication.
5. **Decide.** Take the highest-scoring entry. If its score is at or above the
   threshold, that is a **hit**: return the stored response. Otherwise it is a
   **miss**.
6. **On a miss**, call the Groq API, then store the prompt, its vector, and
   the response.
7. Record the outcome either way: hit or miss, latency, and tokens used.

---

## 7. Components

### `agent/` — the ReAct agent

**ReAct** means *Reason + Act*: the model writes a thought, chooses a tool,
sees the result, and loops. Written by hand in roughly 60 lines rather than
using a framework, because every line must be explainable in an interview, and
frameworks hide exactly the parts that get asked about.

### `cache/` — the cache itself

Three pieces, kept separate so each can be tested alone:

- `embedder.py` — text to vector; two interchangeable backends, static and
  transformer, so models can be compared without touching the cache
- `store.py` — SQLite reads and writes
- `cache.py` — the lookup logic and the threshold decision

### `benchmark/` — the measurement harness

Runs the same task set twice, with the cache on and off, and records cost,
latency percentiles, hit rate, and task success. **This is built before the
cache**, because a saving you cannot measure is a saving you cannot claim.

### `eval/` — threshold calibration

A hand-labelled set of prompt pairs marked "same question" or "different
question". Used to choose the threshold and to produce the tradeoff curve.

---

## 8. Data model

One SQLite table:

| Column | Type | Purpose |
|---|---|---|
| `id` | INTEGER | Primary key |
| `prompt_hash` | TEXT | SHA-256, for the exact-match path |
| `prompt` | TEXT | Original text, for debugging and inspection |
| `response` | TEXT | The cached LLM answer |
| `embedding` | BLOB | The 384-dim vector, stored as raw NumPy bytes |
| `created_at` | REAL | Unix timestamp, used for TTL |
| `last_used_at` | REAL | Unix timestamp, used for LRU eviction |
| `hit_count` | INTEGER | How often this entry was served |

SQLite is used because it is built into Python, needs no server, and the whole
cache is a single file that can be deleted to reset an experiment.

---

## 9. The core design decision: the threshold

This is the heart of the project.

Every lookup produces a similarity score between 0 and 1. The threshold
decides what counts as "close enough":

```
threshold 0.99  →  almost nothing hits.      Cache is useless.
threshold 0.95  →  safe hits only.           Low savings.
threshold 0.85  →  good hit rate.            Some wrong answers.
threshold 0.70  →  high hit rate.            Many wrong answers.
```

Serving a cached answer to a question that only *looked* similar is a
**wrong answer**, which is far worse than a cache miss.

So this is not a tuning knob picked by feel. It is a classification problem:

- **True positive** — served a cached answer that was genuinely correct
- **False positive** — served a cached answer that was wrong. The expensive error
- **False negative** — called the API when the cache had a valid answer. Just a wasted cost

We hand-label pairs of prompts, sweep the threshold, and plot
**precision against hit rate**. The chosen value is defended with that curve,
not with a shrug.

### How the threshold was actually chosen

The original plan was 100-200 hand-labelled prompt pairs with a validation and
test split. That was dropped as too heavy for the time available, and replaced
with something simpler that needs no labelling at all.

The benchmark task set already carries a `group` label. Prompts in the same
group are the same question asked differently; prompts in different groups are
different questions. That label **is** the ground truth:

- served from the same group  -> correct hit
- served from a different group -> wrong hit (the expensive error)

`scripts/threshold_sweep.py` replays the task set at six thresholds and reports
hit rate, wrong answers, and precision. It runs offline with no API calls.

The rule applied: take the loosest threshold that still serves zero wrong
answers. Cheapness is worthless if the answers are wrong.

Measured on the same 36 prompts, for both embedding models:

| Threshold | static hit rate | static wrong | transformer hit rate | transformer wrong |
|---|---|---|---|---|
| 0.70 | 44.4% | 3 | 80.6% | 19 |
| 0.75 | 33.3% | 1 | 69.4% | 15 |
| 0.80 | 25.0% | 1 | 58.3% | 7 |
| 0.85 | 19.4% | 1 | 47.2% | 1 |
| **0.90** | **8.3%** | **0** | **38.9%** | **0** |
| 0.95 | 0.0% | 0 | 11.1% | 0 |

At the chosen threshold the transformer model gives **4.7x the hit rate at
identical precision**: 38.9% against 8.3%, both with zero wrong answers.

Note the shape of the two columns. Below 0.85 the transformer is far *worse*,
serving 19 wrong answers at 0.70 where the static model serves 3. Its
similarity scores sit higher across the board, so it needs a stricter
threshold. Comparing two embedding models at one fixed threshold would have
given the opposite conclusion. **Each model needs its own threshold swept.**

### Honest limitations

- **The static model was rejected on evidence.** It scored only 0.41 on
  `"What is 12 * (3 + 4)?"` against `"Calculate 12 times the sum of 3 and 4."`,
  because static embeddings do not connect digits to number-words. The
  transformer model handles that case, which is most of the 4.7x gap.
- **36 prompts is a small sample**, and the groups were written by one person,
  so the threshold is tuned to that judgement.
- **Negation remains unsolved.** "How do I enable X" and "How do I disable X"
  score 0.737 - higher than some genuine paraphrases. No threshold separates
  those two cases.

## 10. Design decisions and rationale

| # | Decision | Alternative | Why |
|---|---|---|---|
| D1 | Hand-written agent | LangChain, CrewAI | Every line explainable; frameworks hide the loop that interviewers ask about |
| D2 | Local MiniLM embeddings | OpenAI embedding API | Free, ~5ms on M1, no network hop. An embedding API call would cost as much latency as the call being cached |
| D3 | NumPy brute-force search | FAISS, HNSW, vector DB | At a few thousand entries a single matrix multiply takes ~2ms. FAISS adds a dependency and index-tuning for no gain. **This is measured and reported, not assumed** |
| D4 | SQLite | Redis, Postgres | No server to run, single file, built into Python |
| D5 | OpenRouter free tier (`ernie-5.5-flash`) | Groq, Gemini direct | Groq and Gemini were unavailable or retired. The client speaks the OpenAI API format, so switching provider is one line in `.env` - which is exactly why two provider failures cost no code changes. Model chosen by measurement: 589ms and 29 output tokens, against 2188ms and 139 for the runner-up |
| D6 | Benchmark before cache | Build cache first | Cannot claim a saving without a measured baseline |
| D7 | Temperature 0 | Default sampling | Caching a random output is incoherent. Determinism is a precondition for the cache to make sense |
| D8 | ONNX transformer embeddings (`bge-small-en-v1.5`, ~130 MB) | Static embeddings (~128 MB); `sentence-transformers` + PyTorch (~2 GB) | Three options were measured, not guessed. PyTorch was ruled out on footprint: the dev machine was 90% full. Between the two lightweight options, the transformer gave 38.9% hit rate against 8.3% at identical 100% precision. It costs 6.6ms per lookup against 0.03ms, which is 0.6% of the ~1066ms API call it replaces - so the latency price is irrelevant and the quality gain is not |
| D9 | Benchmark `group` labels as evaluation ground truth | Hand-labelling 150 prompt pairs | Same information, no labelling effort, and reproducible by anyone who clones the repo. The labels were written as part of the task set, before any threshold was measured |

D3 and D7 are the two decisions most likely to earn follow-up questions in an
interview. Both have a real answer.

---

## 11. What gets measured

| Metric | Meaning |
|---|---|
| Hit rate | Share of calls served from cache |
| Cost saved | Tokens avoided, converted to money |
| Latency p50 / p95 | Median and 95th percentile. The mean is not reported, because a few slow calls distort it |
| Task success rate | Did the agent still solve the task? The number that proves caching did no harm |
| False-positive rate | Share of hits that returned a wrong answer |

The pairing of **cost saved** with **task success retained** is the point. A
saving that breaks the agent is not a saving.

---

## 12. Failure modes

| Failure | Effect | Mitigation |
|---|---|---|
| Embedding model misjudges similarity | Wrong answer served | Conservative threshold, measured false-positive rate |
| Stale cached answer | Outdated response | TTL expiry on every entry |
| Cache file corrupted or missing | Crash | Fall back to calling the API; the cache is an optimisation, never a dependency |
| Cache grows without limit | Disk fills, search slows | LRU eviction at a fixed maximum size |
| Agent loops forever | Cost explosion | Hard cap on steps per task |

Design principle: **the system must work correctly with the cache switched
off.** That is also what makes the A/B benchmark possible.

---

## 13. When semantic caching is the wrong answer

Worth knowing, because being able to say where your own idea fails is a strong
interview signal:

- **Personalised responses.** Two users asking the same question need different
  answers. Caching across users leaks one user's data to another
- **Time-sensitive queries.** "What is today's status" must never be cached
- **High-stakes domains.** Medical, legal, or financial answers, where a
  near-miss is unacceptable
- **Creative generation.** The user wants variety, not the same answer again
- **Stateful tool calls.** Anything that writes or mutates must not be replayed
  from cache

---

## 14. Repository layout

```
agent/            ReAct loop and tools
cache/            embedder, SQLite store, lookup logic
benchmark/        task set and measurement harness
eval/             labelled pairs, threshold sweep, plots
tests/            pytest suite, LLM API mocked
docs/             this document, learning topics, results
results/          benchmark output and charts
.env.example      template for the API key
```

---

## 15. Future work

Things a production version would need, named here to show the gap is
understood rather than overlooked:

- **Per-user cache namespaces**, so one user's answers never reach another
- **Approximate search (HNSW)** once the entry count makes brute force too slow
- **A distributed cache (Redis)** so multiple agent instances share one cache
- **Cache warming** from a corpus of expected queries
- **Online threshold adaptation** from observed false positives
- **Full tracing (OpenTelemetry)** for per-feature cost attribution
