# Topics to Study

Everything needed to build this project and defend it in an interview.

Each topic says **why it matters here**, so nothing on this list is generic
syllabus filler.

**Priority:**
`P1` learn before or while building · `P2` needed to explain it well ·
`P3` depth for later

---

## Suggested order

1. LLM basics (section 1) — a couple of hours, before writing any code
2. Agentic AI (section 2) — before evening 1
3. Embeddings and similarity (section 3) — before evening 3
4. Caching (section 4) — before evening 3
5. Evaluation and calibration (section 5) — before evening 4. **The hardest
   and most valuable section**
6. Measurement (section 6) — before evening 2
7. Engineering and storage (sections 7 and 8) — as you go
8. System design and interview prep (sections 9 and 10) — last

---

## 1. LLM fundamentals

| | Topic | Why it matters here |
|---|---|---|
| P1 | **Tokens and tokenization** | APIs bill per token, so the entire cost claim is counted in tokens. You need to know why "hello world" is 2 tokens and a long word might be 4 |
| P1 | **Input vs output token pricing** | Output tokens cost several times more than input. Changes which calls are worth caching |
| P1 | **Context window** | The hard limit on how much history an agent can carry. The reason long agent loops break |
| P1 | **Temperature and sampling** | At temperature > 0 the same prompt gives different answers. Caching only makes sense at temperature 0 — this is design decision D7 |
| P2 | **Time to first token vs total latency** | Two different latency numbers. You will measure and report both |
| P2 | **System vs user vs assistant roles** | How chat APIs structure a conversation |
| P3 | **Prompt caching (provider-side)** | Some providers cache prompt prefixes natively. You should know how your cache differs |

## 2. Agentic AI

Your stated learning goal. This is the section to go deepest on.

| | Topic | Why it matters here |
|---|---|---|
| P1 | **What an agent actually is** | LLM + tools + a loop + a stopping condition. Nothing more mystical than that |
| P1 | **The ReAct pattern** | Reason → Act → Observe → repeat. The loop you are writing by hand. Read the original ReAct paper, it is short and readable |
| P1 | **Tool / function calling** | How the model requests an action and how you parse that request safely |
| P1 | **Why agent context grows every step** | The cost explosion this project exists to address |
| P2 | **Stopping conditions and step caps** | Agents loop forever without them. A real failure mode, not theory |
| P2 | **Agent failure modes** | Hallucinated tool names, malformed arguments, infinite loops, context overflow |
| P2 | **Scratchpad / working memory** | How the agent remembers what it already tried |
| P3 | **Planning vs reactive agents** | Plan-then-execute versus step-by-step. Different cost profiles |
| P3 | **Multi-agent systems** | Know what they are, and why you deliberately did not build one |

## 3. Embeddings and vector similarity

| | Topic | Why it matters here |
|---|---|---|
| P1 | **What an embedding is** | Text to a fixed-length list of numbers where similar meanings land near each other |
| P1 | **Sentence embeddings vs word embeddings** | You need whole-sentence meaning. Averaging word vectors is not the same thing |
| P1 | **Cosine similarity** | The score your threshold is applied to. Understand the formula, not just the function call |
| P1 | **Normalized vectors** | When vectors are unit length, cosine similarity equals the dot product — which is why one matrix multiply does the whole search |
| P2 | **Bi-encoder vs cross-encoder** | Bi-encoders are fast and approximate (what you use); cross-encoders are accurate and slow |
| P2 | **Embedding dimensionality** | MiniLM gives 384 numbers. Bigger is not automatically better |
| P2 | **Where embeddings fail** | Negation is the classic trap: "how do I enable X" and "how do I disable X" embed very close together but are opposites. **This is the single biggest risk in your project** |
| P3 | **Approximate nearest neighbour (HNSW, IVF)** | How FAISS works, and why you measured that you did not need it |
| P3 | **Curse of dimensionality** | Why distances get less meaningful as dimensions grow |

## 4. Caching

| | Topic | Why it matters here |
|---|---|---|
| P1 | **Hit rate, hit, miss** | The basic vocabulary of every result you report |
| P1 | **Exact-match vs semantic caching** | Your two-stage lookup. Know why the exact stage comes first |
| P1 | **TTL (time to live)** | How entries expire, and why stale answers are a correctness problem |
| P1 | **LRU eviction** | Least Recently Used — how you keep the cache bounded |
| P2 | **Cache invalidation** | "One of the two hard problems in computer science." Be ready to say why |
| P2 | **Read-through caching** | The pattern you are implementing |
| P3 | **Cache stampede / thundering herd** | What happens when many identical requests miss at once |
| P3 | **Write-through vs write-back** | Relevant only if the cache ever became shared |

## 5. Evaluation and calibration

**The section that makes this project stand out.** Most candidates skip all of
it. You come from ML, so this is your advantage — spend real time here.

| | Topic | Why it matters here |
|---|---|---|
| P1 | **Precision and recall** | Applied to cache hits: of the answers you served, how many were right |
| P1 | **Why accuracy is the wrong metric** | With imbalanced data, accuracy hides the errors that matter |
| P1 | **False positive vs false negative cost** | Here they are wildly asymmetric: a false positive is a wrong answer to a user, a false negative is a few cents wasted |
| P1 | **Threshold selection** | Sweeping a threshold and choosing with evidence instead of by feel |
| P2 | **Precision-recall curves** | The plot that justifies your chosen threshold |
| P2 | **Validation vs test split** | Tune on validation, touch test once. Otherwise your number is self-congratulation |
| P2 | **Overfitting a threshold to a small set** | A real risk with ~150 hand-labelled pairs. Say so out loud |
| P2 | **Confidence calibration** | Whether a 0.9 similarity really means 90% likely correct. Usually it does not |
| P3 | **Temperature scaling, isotonic regression** | The standard fixes for miscalibration |
| P3 | **Selective prediction and risk-coverage curves** | The formal name for "know when to abstain". Your cache is exactly this |
| P3 | **Inter-annotator agreement** | How you would validate labels if more than one person labelled them |

## 6. Measurement and benchmarking

| | Topic | Why it matters here |
|---|---|---|
| P1 | **Percentiles: p50, p95, p99** | You report these instead of the mean, because a few slow calls drag the mean around |
| P1 | **Why the mean lies for latency** | Have a one-sentence answer ready |
| P2 | **A/B methodology** | Same tasks, same order, only the cache changes |
| P2 | **Warm-up effects** | First run is slower: model loading, imports, cold caches. Discard or report separately |
| P2 | **Cost accounting per request** | Tokens in, tokens out, price per million, summed |
| P3 | **Statistical significance on small samples** | Whether 100 tasks is enough to claim a difference |

## 7. Python engineering

| | Topic | Why it matters here |
|---|---|---|
| P1 | **Virtual environments** | Isolating this project's dependencies |
| P1 | **Environment variables and `.env`** | Where your API key lives so it never reaches git |
| P1 | **Project structure and imports** | Why packages and `__init__.py` exist |
| P1 | **pytest basics** | The tests that show engineering discipline |
| P2 | **Mocking external APIs in tests** | Tests must not call Groq: slow, flaky, and uses quota |
| P2 | **Type hints and dataclasses** | Readability, and catching errors before runtime |
| P2 | **Logging vs print** | Levels, and why `print` does not belong in a library |
| P2 | **Dependency injection** | Passing the cache into the agent, so it can be swapped or switched off. This is what makes the A/B test possible |
| P3 | **`pyproject.toml` and packaging** | Making the repo installable |
| P3 | **Context managers** | Clean handling of database connections |

## 8. Storage

| | Topic | Why it matters here |
|---|---|---|
| P1 | **SQLite basics** | Create, insert, select, and indexes |
| P1 | **Storing a NumPy array as a BLOB** | `.tobytes()` and `np.frombuffer()` round-trip |
| P2 | **Indexes** | Why `prompt_hash` needs one and what it costs on write |
| P2 | **When SQLite is enough** | Single process, single file, no server. Know the limits |
| P3 | **Vector databases** | What Pinecone, Weaviate, and Chroma add, and when the extra complexity earns its place |

## 9. System design vocabulary

Naming these patterns correctly makes you sound like an engineer rather than
someone who wired libraries together.

| | Topic | Why it matters here |
|---|---|---|
| P2 | **Proxy / middleware pattern** | What your cache structurally is |
| P2 | **Graceful degradation** | Cache fails, system still works. A stated design principle here |
| P2 | **Observability: metrics, logs, traces** | The three pillars. You implement the first |
| P3 | **Idempotency** | Why cached replay is safe for reads and dangerous for writes |
| P3 | **Cache coherence across instances** | The problem Redis would solve if you scaled out |

## 10. Interview preparation

Rehearse answers to these. They **will** be asked.

| | Question | Where the answer lives |
|---|---|---|
| P1 | "Walk me through what happens on one request" | Architecture doc, section 6 |
| P1 | "How did you choose the threshold?" | The precision-recall curve. Never say "it felt right" |
| P1 | "What happens when the cache returns a wrong answer?" | False positive rate, and why it is the expensive error |
| P1 | "Why not FAISS or a vector database?" | Decision D3 — and you measured it |
| P1 | "Why does caching even work for agents?" | Loops repeat sub-questions; context grows each step |
| P2 | "When would this approach fail?" | Architecture doc, section 13 |
| P2 | "How would you scale this to 1000 users?" | Per-user namespaces, Redis, HNSW |
| P2 | "What is the weakest part of your project?" | The small labelled set. Say it before they find it |
| P2 | "Why write the agent by hand instead of using LangChain?" | Decision D1 |

---

## Resources worth the time

- **ReAct: Synergizing Reasoning and Acting in Language Models** — the paper
  behind the agent loop. Short and readable
- **Sentence-Transformers documentation** — the embedding library, with clear
  explanations of bi-encoders and cross-encoders
- **"Cache me if you can"**-style engineering blog posts on semantic caching —
  read how production teams describe the same tradeoffs
- Any solid tutorial on **precision, recall, and PR curves** — use one aimed at
  practitioners, not a formula sheet

---

## A note on how to study this

Do not read the whole list first. Learn each section the evening before you
need it, then build with it immediately. Topics learned just before use are
retained; topics read in advance are forgotten by the time they matter.

The exception is **section 5**. Read that one early and more than once. It is
where your ML background turns an ordinary infrastructure project into one
that is hard to compete with.
