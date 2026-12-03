"""Run the benchmark and save the results.

    python -m scripts.run_benchmark                     all 36 tasks
    python -m scripts.run_benchmark --limit 6           quick check
    python -m scripts.run_benchmark --batch 10          first 10 not yet done
    python -m scripts.run_benchmark --resume            continue a stopped run
"""

import argparse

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
    parser.add_argument("--label", default="baseline (no cache)")
    parser.add_argument("--out", default="results/baseline.json")
    args = parser.parse_args()

    tasks = TASKS[: args.limit] if args.limit else TASKS
    completed = load_completed(args.out) if args.resume else {}

    if args.batch:
        # Take the already-finished ones plus the next N that are not done.
        todo = [t for t in tasks if t.id not in completed][: args.batch]
        wanted = {t.id for t in todo} | set(completed)
        tasks = [t for t in tasks if t.id in wanted]

    client = LLMClient()
    agent = Agent(client)
    print(f"model: {client.settings.model}")
    print(f"tasks: {len(tasks)}  ({len(completed)} already done)\n")

    def checkpoint(rows):
        save(summarise(rows, args.label), rows, args.out, quiet=True)

    rows, finished = run_all(agent, tasks, on_row=checkpoint, completed=completed)

    summary = summarise(rows, args.label, extra={
        "retries": client.retry_count,
        "complete": finished and len(rows) == len(TASKS),
    })
    print_summary(summary)
    save(summary, rows, args.out)


if __name__ == "__main__":
    main()
