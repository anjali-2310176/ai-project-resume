# Session Plan

Work is split into 6 sessions. **One session = one chat.** Each session is
sized to finish well before the context window fills.

---

## Current status

**Last completed:** session 5 - threshold chosen by measurement
**Next session:** 6 - cache benchmark, README, demo video
**Date of last update:** 2026-12-04

### What exists and works

- `agentcache/` - config, LLM client, ReAct agent, 3 tools, semantic cache
- 30 pytest tests, all passing, no network calls
- Baseline benchmark complete: `results/baseline.json`

### Measured so far

| Metric | Baseline (no cache) |
|---|---|
| Tasks | 36 / 36, 100% success |
| LLM calls | 74 |
| Tokens | 17,941 in + 5,490 out |
| Cost (reference pricing) | $0.00399 |
| Latency p50 / p95 | 1066 ms / 3316 ms |

Provider: OpenRouter, model `baidu/ernie-5.5-flash-preview:free`.
Embedder: `bge-small-en-v1.5` via fastembed (ONNX, no PyTorch).
Threshold: **0.90**, chosen by sweep. 38.9% predicted hit rate, 100%
precision, zero wrong answers. Full table in `docs/architecture.md` section 9.

### Blocker

OpenRouter free tier allows **50 requests per day**. The baseline used the
2026-12-04 allowance. The cache run needs a fresh day.

### First command of the next session

```bash
python -m scripts.run_benchmark --cache --fresh
```

Then compare `results/cached.json` against `results/baseline.json`.
If the quota runs out part way, re-run with `--resume` the following day;
progress is saved after every task.

> Update this section at the end of every session. It is the first thing a
> new chat reads.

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

Three embedding models were then compared on the same 36 prompts. The
transformer model (`bge-small-en-v1.5`, ONNX) gave 38.9% hit rate against the
static model's 8.3%, both at 100% precision and zero wrong answers.

Result: embedder `bge-small-en-v1.5`, threshold **0.90**, 38.9% predicted hit
rate, zero wrong answers. Full table in `docs/architecture.md` section 9.

Key finding worth repeating in an interview: below 0.85 the transformer is
*worse* than the static model (19 wrong answers at 0.70 against 3). Its scores
sit higher across the range, so each model needs its own threshold swept.
Comparing them at one fixed threshold would have given the opposite answer.

## Session 6 — Finish

TTL, LRU eviction, and the mocked test suite are already done (session 4).
What remains:

1. **Run the cache benchmark** - `--cache --fresh`. Needs API quota.
2. **Compare the two runs** - calls saved, tokens saved, p95 change, and
   whether task success held at 100%. A saving that breaks the agent is not a
   saving.
3. **Write `README.md`** - one-sentence summary, the ASCII diagram from
   `docs/architecture.md`, the results table, how to run it, and the
   limitations below.
4. **Fill in resume bullet 7** in `docs/resume-pointers.md` with the real
   numbers. It is the only bullet still blank.
5. **Record the demo video** - shot list in `docs/demo-video.md`.

**Done when:** a stranger can clone the repo, read the README, and understand
both what it does and what the numbers mean.

### Limitations to state honestly in the README

- Negation is unsolved: "enable logging" and "disable logging" score 0.737,
  higher than some genuine paraphrases. No threshold separates them.
- 36 prompts is a small sample, and one person wrote the group labels.
- The task set deliberately contains paraphrase clusters, so the hit rate
  reflects that mix. The mix is declared in `agentcache/benchmark/tasks.py`.

### Cleaning up afterwards

The project uses about 513 MB (venv plus cached model weights). After the
video is recorded, both can be removed and the repo still works for anyone
who clones it:

```bash
rm -rf .venv ~/.cache/huggingface
```

**Also remove Ollama** (installed in session 6 for the local model, ~2 GB):

```bash
pkill ollama                 # stop the server if running
brew uninstall ollama
rm -rf ~/.ollama             # downloaded model weights
```

> REMINDER: do this cleanup once the project is complete.

---

## Rules that apply every session

- Finish one step before starting the next
- Commit at the end of each session
- Never commit `.env`
- If a session runs long, split it. Two short sessions beat one truncated one
