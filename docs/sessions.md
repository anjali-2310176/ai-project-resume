# Session Plan

Work is split into 6 sessions. **One session = one chat.** Each session is
sized to finish well before the context window fills.

---

## Current status

**Next session:** 6 (finish: cache benchmark, README, video)
**Last completed:** 5 - threshold sweep
**Blockers:** OpenRouter free tier is 50 requests/day. Baseline used today's.
Run `--cache` tomorrow.

Provider: OpenRouter, model `baidu/ernie-5.5-flash-preview:free`.
Free models rate-limit (429s seen); if it blocks, switch to Ollama in `.env`.

> Update these three lines at the end of every session. They are the first
> thing a new chat reads.

---

## Starting a new chat

Paste this as the first message:

```
Read CLAUDE.md and docs/sessions.md, then start the next session.
```

That is all. The repo holds the rest.

## Ending a session

When context reaches about **70%**, say **"wrap up"**. Then:

1. Finish or safely park the current step
2. Update **Current status** above
3. Commit the work
4. Note anything unfinished under **Blockers**

Do not start a new step past 70%. Running out of context mid-step loses
reasoning that has to be rebuilt.

**Checking context in Claude Code:** run `/context`.

---

## Session 1 — Foundations

**Goal:** the project runs and can talk to the LLM.

- Package structure: `agent/`, `cache/`, `benchmark/`, `eval/`, `tests/`
- `requirements.txt`, virtual environment
- `config.py` — loads `.env`, fails loudly if the key is missing
- `llm_client.py` — one function that sends a prompt and returns text plus
  token counts
- A smoke test that proves the API works

**Done when:** a script prints a real model response and its token usage.

## Session 2 — The agent

**Goal:** a working ReAct agent.

- 3 tools: calculator, word counter, fake search
- The ReAct loop: think, pick a tool, observe, repeat
- Step cap so it cannot loop forever
- Parsing and handling of malformed tool calls

**Done when:** the agent solves a multi-step task and prints every step.

## Session 3 — Benchmark harness

**Goal:** the baseline numbers. **Built before the cache on purpose.**

- 30 to 50 benchmark tasks with known answers
- A runner that records per task: LLM calls, tokens, latency, success
- Reporting: hit rate placeholder, p50 and p95 latency, total cost
- Results saved to `results/baseline.json`

**Done when:** you have a measured "before" number to compare against.

## Session 4 — The cache

**Goal:** semantic caching works end to end.

- `embedder.py` — MiniLM, local
- `store.py` — SQLite, vectors stored as BLOBs
- `cache.py` — exact-match stage, then embedding stage
- Wired into the agent behind an on/off switch
- Fallback: if the cache errors, call the API anyway

**Done when:** the benchmark runs with the cache on and hit rate is above zero.

## Session 5 — Threshold choice  [DONE, simplified]

The original plan (150 hand-labelled pairs, validation/test split, calibration)
was cut as too heavy. Replaced with `scripts/threshold_sweep.py`, which uses the
task set's existing `group` labels as ground truth and runs offline.

Result: threshold 0.90, 8.3% hit rate, 100% precision, 0 wrong answers.
Full table in `docs/architecture.md` section 9.

## Session 6 — Finish

**Goal:** shippable.

- TTL expiry and LRU eviction
- pytest suite with the LLM API mocked
- Final benchmark: cache on vs off, all metrics
- Plots in `results/`
- `README.md` with architecture, results, and how to run it
- Demo video recorded

**Done when:** a stranger can clone the repo, read the README, and understand
both what it does and what the numbers mean.

---

## Rules that apply every session

- Finish one step before starting the next
- Commit at the end of each session
- Never commit `.env`
- If a session runs long, split it. Two short sessions beat one truncated one
