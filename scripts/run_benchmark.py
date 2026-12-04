"""Run the benchmark and save the results.

    python -m scripts.run_benchmark                     all 36 tasks
    python -m scripts.run_benchmark --limit 6           quick check
    python -m scripts.run_benchmark --batch 10          first 10 not yet done
    python -m scripts.run_benchmark --resume            continue a stopped run
"""

import argparse
from pathlib import Path

from agentcache.agent.react import Agent
from agentcache.benchmark.report import print_summary, save, summarise
from agentcache.benchmark.runner import load_completed, run_all
from agentcache.benchmark.tasks import TASKS
from agentcache.llm_client import LLMClient


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0, help="run only the first N tasks")
    parser.add_argument("--batch", type=int, default=0, help="run at most N new tasks this time")
    parser.add_argument("--resume", action="store_true", help="keep results already saved")
    parser.add_argument("--cache", action="store_true", help="run with the semantic cache on")
    parser.add_argument("--threshold", type=float, default=None, help="similarity threshold")
    parser.add_argument("--fresh", action="store_true", help="delete cache.db before running")
    parser.add_argument("--label", default=None)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    # Sensible defaults so the two runs never overwrite each other's results.
    args.label = args.label or ("cache on" if args.cache else "baseline (no cache)")
    args.out = args.out or ("results/cached.json" if args.cache else "results/baseline.json")

    tasks = TASKS[: args.limit] if args.limit else TASKS
    completed = load_completed(args.out) if args.resume else {}

    if args.batch:
        # Take the already-finished ones plus the next N that are not done.
        todo = [t for t in tasks if t.id not in completed][: args.batch]
        wanted = {t.id for t in todo} | set(completed)
        tasks = [t for t in tasks if t.id in wanted]

    client = LLMClient()
    cache = None
    if args.cache:
        from agentcache.cache.semantic_cache import CachedLLM, DEFAULT_THRESHOLD
        from agentcache.cache.store import CacheStore
        from agentcache.cache.embedder import get_embedder

        if args.fresh:
            Path("cache.db").unlink(missing_ok=True)
        embedder = get_embedder("transformer")
        cache = CachedLLM(
            client,
            store=CacheStore(dim=embedder.dim),
            embedder=embedder,
            threshold=args.threshold or DEFAULT_THRESHOLD,
        )
        print(f"cache: on, threshold {cache.threshold}")

    agent = Agent(cache or client)
    print(f"model: {client.settings.model}")
    print(f"tasks: {len(tasks)}  ({len(completed)} already done)\n")

    def checkpoint(rows):
        save(summarise(rows, args.label), rows, args.out, quiet=True)

    rows, finished = run_all(agent, tasks, on_row=checkpoint, completed=completed)

    extra = {"retries": client.retry_count, "complete": finished and len(rows) == len(TASKS)}
    if cache:
        extra.update(cache.stats())
    summary = summarise(rows, args.label, extra=extra)
    print_summary(summary)
    save(summary, rows, args.out)


if __name__ == "__main__":
    main()
