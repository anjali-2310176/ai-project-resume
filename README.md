# AgentCache

A semantic caching layer for LLM agents. It sits between a ReAct agent and the
LLM API and serves saved answers to questions the agent has already asked in
different words, cutting API calls and latency without changing what the agent
answers.

---

## Why this exists

A chatbot makes one LLM call per question. An **agent** makes many: it thinks,
picks a tool, reads the result, and loops until done. Each call also carries
the whole history so far, so prompts grow with every step.

Across many tasks, the same sub-questions keep coming back in different words:

```
"What is 12 * (3 + 4)?"
"Calculate 12 times the sum of 3 and 4."
```

An exact-match cache catches none of these. AgentCache compares **meaning**,
using sentence embeddings and cosine similarity, so it catches both.

---

## Results

Same 36 tasks, run once without the cache and once with it.

| Metric | Baseline (no cache) | Cache on | Change |
|---|---|---|---|
| Task success | 36 / 36 (100%) | _TBD_ | _TBD_ |
| LLM API calls | 74 | _TBD_ | _TBD_ |
| Tokens (in + out) | 17,941 + 5,490 | _TBD_ | _TBD_ |
| Cost (reference pricing) | $0.00399 | _TBD_ | _TBD_ |
| Latency p50 | 1066 ms | _TBD_ | _TBD_ |
| Latency p95 | 3316 ms | _TBD_ | _TBD_ |
| Cache hit rate | n/a | _TBD_ | |
| Wrong cached answers | n/a | _TBD_ | |

Raw data: [`results/baseline.json`](results/baseline.json) and
`results/cached.json`.

**Task success is the number that matters most.** Saving money by serving
wrong answers is not a saving.

---

## How it works

```
                 ┌──────────────────────────────┐
                 │       Benchmark harness       │
                 │  36 tasks, cache on or off    │
                 │  records calls, tokens, p95   │
                 └───────────────┬──────────────┘
                                 ▼
  ┌──────────────────────────────────────────────────────────┐
  │                       ReAct agent                         │
  │   think → choose tool → observe → repeat → answer         │
  │   tools: calculator   word_count   search                 │
  └───────────────────────────┬──────────────────────────────┘
                              │ prompt
                              ▼
  ┌──────────────────────────────────────────────────────────┐
  │                       AgentCache                          │
  │   1. exact match        (SHA-256 of the prompt)           │
  │   2. embed prompt       (bge-small-en-v1.5, ONNX, local)  │
  │   3. cosine similarity  (one NumPy matrix multiply)       │
  │   4. score >= 0.90 ?    yes → HIT, return stored answer   │
  │                         no  → MISS, call API, store it    │
  │   expiry: TTL (24 h)    eviction: LRU (5,000 entries)     │
  └──────────┬──────────────────────────────────┬────────────┘
             │ miss                             │ read / write
             ▼                                  ▼
  ┌────────────────────┐            ┌──────────────────────────┐
  │  LLM API           │            │  SQLite (cache.db)       │
  │  OpenRouter, free  │            │  prompt, response,       │
  │  tier              │            │  vector as BLOB, times   │
  └────────────────────┘            └──────────────────────────┘
```

If the cache fails for any reason, the agent calls the API as normal. The cache
is an optimisation, never a dependency.

---

## Key design decisions

| Decision | Why |
|---|---|
| Hand-written ReAct loop, no LangChain | Every line can be explained. Frameworks hide the loop. |
| Local ONNX embeddings, no PyTorch | Free and about 6.6 ms per lookup, which is 0.6% of the ~1066 ms API call it replaces. |
| NumPy brute-force search, no FAISS | At a few thousand entries one matrix multiply is fast enough. FAISS would add complexity for no gain. |
| SQLite | No server, built into Python, the whole cache is one file. |
| Temperature 0 | Caching a random output makes no sense. Deterministic answers are needed for caching to be valid. |
| Benchmark built before the cache | You can't claim a saving without a measured baseline. |
| Calculator parses an AST, never `eval()` | Model output is untrusted input. |

Full reasoning: [`docs/architecture.md`](docs/architecture.md).

---

## Choosing the threshold

The similarity threshold decides what counts as "the same question". Too loose
and the cache serves wrong answers; too strict and nothing hits.

Each benchmark task has a `group` label: same group means same question. That
label is the ground truth. `scripts/threshold_sweep.py` replays all 36 prompts
offline at six thresholds:

| Threshold | Static model hit rate | wrong | Transformer hit rate | wrong |
|---|---|---|---|---|
| 0.70 | 44.4% | 3 | 80.6% | 19 |
| 0.80 | 25.0% | 1 | 58.3% | 7 |
| 0.85 | 19.4% | 1 | 47.2% | 1 |
| **0.90** | 8.3% | 0 | **38.9%** | **0** |
| 0.95 | 0.0% | 0 | 11.1% | 0 |

**Rule:** take the loosest threshold that serves zero wrong answers. That gives
0.90 with the transformer model: **4.7x the hit rate of the static model at the
same 100% precision.**

The table also shows that below 0.85 the transformer model is *worse*, serving
19 wrong answers at 0.70. Its scores run higher overall, so each model needs
its own threshold. Comparing them at one fixed value would give the wrong
conclusion.

---

## Running it

Needs Python 3.11 and a free [OpenRouter](https://openrouter.ai) API key.

```bash
git clone https://github.com/anjali-2310176/ai-project-resume.git
cd ai-project-resume
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env          # then put your key in .env
```

```bash
python -m scripts.smoke_test                         # check the API works
python -m scripts.run_agent "What is 12 * (3 + 4)?"  # watch the agent think
python -m scripts.threshold_sweep                    # offline, no API calls
python -m scripts.run_benchmark                      # baseline, cache off
python -m scripts.run_benchmark --cache --fresh      # cache on, empty cache
pytest                                               # 30 tests, no network
```

The free tier allows 50 requests a day. If a run stops part way, continue it
with `--resume`. Progress is saved after every task.

---

## Limitations

- **Negation is unsolved.** "Enable logging" and "disable logging" score 0.737,
  higher than some real paraphrases. No threshold separates them.
- **Small sample.** 36 prompts, and one person wrote the group labels.
- **The hit rate depends on the task mix.** The task set deliberately contains
  paraphrase clusters, as declared in `agentcache/benchmark/tasks.py`. Real
  workloads may repeat more or less.
- **Single user only.** Sharing one cache between users would leak answers
  across them.

Semantic caching is the wrong tool for personalised answers, time-sensitive
queries, high-stakes domains, creative generation, and any tool call that
changes state.

---

## Project layout

```
agentcache/
  agent/        ReAct loop and tools
  cache/        embedder, SQLite store, lookup logic
  benchmark/    task set, runner, report
  config.py     loads .env, fails loudly if the key is missing
  llm_client.py OpenAI-compatible client, retries on rate limits
scripts/        command-line entry points
tests/          pytest suite, LLM API mocked
results/        benchmark output
docs/           architecture and design decisions
```
