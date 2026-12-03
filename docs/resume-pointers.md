# Resume Pointers

How to present this project, and what is honestly claimable at each stage.

**Rule: never put a number on a resume that you cannot reproduce on request.**
Interviewers ask "how did you measure that". Having a real answer is the whole
advantage of this project.

---

## Project header

```
AgentCache - Semantic Caching Layer for LLM Agents
Python, SQLite, sentence-transformers, pytest        github.com/<user>/<repo>
```

Call it a **caching layer**, not an "AI agent project". The first sounds like
infrastructure engineering. The second sounds like everyone else's submission.

---

## Claimable NOW (sessions 1-3 complete)

These are true today and defensible line by line.

- Built a **ReAct agent** (reason, act, observe loop) with a tool registry and
  a hand-written response parser; handles malformed tool calls, unknown tool
  names, and hallucinated observations without crashing, with a step cap that
  prevents runaway loops.

- Hardened an LLM-driven tool against **untrusted model output**: the
  arithmetic tool parses expressions to an AST and permits only arithmetic
  nodes instead of calling `eval()`, with unit tests proving code-injection
  attempts are rejected.

- Built a **benchmark harness** measuring p50/p95 latency, token cost, and task
  success across a 36-task suite, with per-task checkpointing and resume so a
  provider quota failure cannot lose a completed run.

- Designed a **provider-agnostic LLM client** on the OpenAI-compatible API
  format; swapped providers three times mid-project (Groq, Gemini, OpenRouter)
  with zero application code changes.

## Claimable AFTER session 4 (the cache)

Fill in the real measured numbers. Do not guess them.

- Implemented a **semantic cache** that embeds prompts locally with MiniLM and
  serves near-duplicate queries from SQLite, cutting LLM API calls by **__%**
  and p95 latency by **__%** across a 36-task agent benchmark while retaining
  **__%** task success.

- Chose the similarity threshold by measurement rather than intuition, sweeping
  __ values against __ hand-labelled prompt pairs and selecting on the
  hit-rate versus wrong-answer tradeoff.

---

## How to pick bullets

Resume space is limited. For most applications use **three**:

1. The semantic cache bullet (the headline, with numbers)
2. The benchmark harness bullet (proves you measure)
3. The AST / untrusted-input bullet (proves you think about security)

Swap in the provider-agnostic bullet if the role mentions platform or
infrastructure work.

---

## Interview answers to rehearse

**"Why does caching work for agents?"**
An agent is an LLM in a loop. One task takes 5 to 15 calls, and each call
carries the whole history, so prompts get longer every step. Across many tasks
the same sub-questions keep recurring in different words. An exact-match cache
catches none of those; one that compares meaning catches them.

**"How did you decide what counts as a cache hit?"**
Cosine similarity between prompt embeddings, with a threshold. Picking the
threshold is a precision/recall tradeoff: too loose serves wrong answers, too
strict means nothing hits. I swept values against labelled pairs and chose on
the measured tradeoff.

**"What is the risk in this design?"**
False positives. Serving a cached answer to a question that only looked similar
is a wrong answer, which is far worse than a cache miss. Embeddings are
particularly weak on negation: "how do I enable X" and "how do I disable X"
embed very close together but are opposites.

**"Why not FAISS or a vector database?"**
At a few thousand entries, one NumPy matrix multiply does the search in about
two milliseconds. FAISS would add a dependency and index tuning for no gain at
this scale. I would reach for approximate search when the entry count made
brute force too slow.

**"What is the weakest part?"**
The labelled set is small and I labelled it myself, so the threshold could be
overfitted to my own judgement. With more time I would add a second annotator
and a held-out test split.

**"Where would this approach be wrong?"**
Personalised responses, where caching across users leaks data. Time-sensitive
queries. High-stakes domains where a near-miss is unacceptable. Creative
generation, where repetition is the failure. Any tool call that writes or
mutates state.

---

## What this project signals

Hiring teams screening for applied AI roles are looking for evidence of three
things, and this project demonstrates all three:

| Signal | Evidence |
|---|---|
| Can measure, not just build | Benchmark harness built before the optimisation |
| Thinks about cost and latency | The entire premise of the project |
| Treats model output as untrusted | AST-based tool parsing, injection tests |

The thing to avoid saying is "I built an AI agent". Everyone says that. Say
"I built a caching layer that cut agent inference cost by __%, and here is how
I measured it."
