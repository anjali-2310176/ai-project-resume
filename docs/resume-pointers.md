# Resume Pointers

How to present this project, and what is honestly claimable at each stage.

**Rule: never put a number on a resume that you cannot reproduce on request.**
Interviewers ask "how did you measure that". Having a real answer is the whole
advantage of this project.

---

## Project header

```
AgentCache - Semantic Caching Layer for LLM Agents
Python, SQLite, NumPy, ONNX embeddings, Ollama, pytest        github.com/<user>/<repo>
```

Call it a **caching layer**, not an "AI agent project". The first sounds like
infrastructure engineering. The second sounds like everyone else's submission.

---

## How ATS screening actually works

Worth being accurate about this, because the advice online is mostly wrong.

Applicant Tracking Systems do not give a universal "score". Most rank you by
**keyword overlap with the specific job description**, then a recruiter reads
the top results. So:

- There is no resume that scores 90+ everywhere. There is a resume that scores
  high **for a given JD**, which means re-ordering keywords per application.
- Mirror the JD's exact words. If it says "LLM", write LLM. If it says "large
  language models", write both: "large language model (LLM)".
- Formatting matters more than people think. Plain single-column layout,
  standard headings (Experience, Projects, Skills, Education), no tables, text
  boxes, columns, headers/footers, icons or graphics. Those break parsers.
- Submit .docx unless the portal demands PDF.
- Put a metric in every bullet. Recruiters scan for numbers.

The bullets below are written keyword-dense **and** defensible. Never use one
whose number you cannot reproduce.

---

## Final bullets (all measured, session 6 complete)

Every number below is in `results/` or `docs/architecture.md` and can be
reproduced with the commands in the README.

7. Engineered a **semantic caching layer** for **large language model (LLM)**
   agents that embeds prompts locally, stores **vectors** in **SQLite**, and
   serves paraphrased queries by **cosine similarity**; cut LLM **API calls by
   40.5%**, tokens by 41.5%, and p95 **latency by 20.6%** across a 36-task
   benchmark while holding **100% task success**.

2. Selected the similarity threshold **empirically** by sweeping six values
   against labelled prompt groups; an **ONNX transformer embedding** model gave
   **4.7x the hit rate** of a static model (38.9% vs 8.3%) at **100%
   precision**, and the predicted hit rate matched the live run (40.5%).

8. Diagnosed a production-style **evaluation mismatch**: the first live run
   dropped task success to 75% because the cache matched whole agent
   transcripts the offline eval never saw; redesigned matching (semantic on the
   question, exact hash on agent state) and restored **100% success**, locked
   in with **regression tests**.

1. Built an automated **benchmark harness** in **Python** measuring p50/p95
   **latency**, token **cost**, and task success across a 36-task agent suite,
   with per-task checkpointing and resume that survives **API rate-limit**
   failures mid-run.

3. Implemented a **ReAct (reason-act-observe) agent loop** with **tool
   calling**, step limits, and recovery from malformed tool calls, hallucinated
   observations, and unknown tool names.

4. Hardened **LLM**-driven tool execution against **prompt injection** by
   parsing expressions to an **AST** rather than calling `eval()` on untrusted
   model output; verified with **34 pytest tests** (external APIs mocked).

5. Designed a **provider-agnostic LLM client** on the **OpenAI-compatible
   API**, running across four providers (Groq, Gemini, OpenRouter, and a local
   **Ollama** model) with **zero application code changes**.

---

## Skills line (keyword density for the parser)

```
Python, Large Language Models (LLM), AI Agents, ReAct, Tool Calling,
Embeddings, Vector Search, Semantic Similarity, Cosine Similarity, Caching,
SQLite, NumPy, REST APIs, OpenAI API, Benchmarking, Evaluation Metrics
(Precision/Recall, p50/p95 Latency), pytest, Unit Testing, Git
```

---

## Which bullets for which role

| Role in the JD | Use bullets |
|---|---|
| AI / LLM Engineer | 7, 8, 2, 3 |
| Backend / Platform | 7, 8, 1, 5 |
| ML Engineer | 7, 2, 8 |
| SDE (general) | 7, 1, 4 |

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

**"Did anything go wrong?"**
Yes. The offline sweep predicted zero wrong answers, but the first live run
dropped success to 75%. The sweep only tested bare questions, while the real
cache saw whole agent transcripts. Two transcripts differing in one tool
result, an error versus 1024, scored 0.927 and got confused, so the agent
looped. I fixed it by matching the question semantically and the agent's
history exactly, added regression tests, and re-ran: 100% success, 40.5% fewer
calls. The lesson: an offline eval must see the same inputs as production.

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
"I built a caching layer that cut agent API calls by 40%, without losing a
single task, and here is how I measured it."
