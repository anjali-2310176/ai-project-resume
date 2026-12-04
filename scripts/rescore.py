"""Re-score saved benchmark answers against the current expected answers.

Why this exists: a benchmark's expected answers can themselves be wrong. When
one is corrected, the stored model answers are still valid, so the run is
re-scored rather than repeated. That saves API quota and, more importantly,
keeps the comparison honest - the same answers are judged by the new rule.

    python -m scripts.rescore results/baseline.json
"""

import json
import sys

from agentcache.benchmark.report import print_summary, save, summarise
from agentcache.benchmark.tasks import TASKS, check

BY_ID = {t.id: t for t in TASKS}


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else "results/baseline.json"
    data = json.loads(open(path).read())
    rows = data["tasks"]

    changed = 0
    for row in rows:
        task = BY_ID.get(row["id"])
        if task is None or row.get("error"):
            continue
        was = row["success"]
        row["success"] = check(task, row["answer"])
        if row["success"] != was:
            changed += 1
            print(f"  {row['id']}: {was} -> {row['success']}")

    print(f"\n{changed} task(s) re-scored")
    summary = summarise(rows, data["summary"]["label"], extra={
        k: v for k, v in data["summary"].items()
        if k.startswith(("cache_", "retries", "complete"))
    })
    print_summary(summary)
    save(summary, rows, path)


if __name__ == "__main__":
    main()
