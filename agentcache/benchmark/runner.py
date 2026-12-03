"""Runs the task set through the agent and records what happened.

Results are saved after every task, and a run can be resumed. That is not
over-engineering: free API tiers have daily request caps, so a long run can be
cut off part way through. Losing an hour of completed work to a quota error is
avoidable, so it is avoided.
"""

import json
from pathlib import Path

from agentcache.agent.react import Agent
from agentcache.benchmark.tasks import Task, check

# When the daily quota is gone, waiting does not help. Stop immediately and
# say so, rather than hammering a closed door for the remaining tasks.
FATAL_QUOTA_MARKERS = ("free-models-per-day", "quota", "insufficient_quota")


class QuotaExhausted(RuntimeError):
    pass


def run_task(agent: Agent, task: Task) -> dict:
    """Run one task and return a row of measurements."""
    try:
        result = agent.run(task.prompt)
    except Exception as exc:
        if any(marker in str(exc) for marker in FATAL_QUOTA_MARKERS):
            raise QuotaExhausted(str(exc)) from exc
        return {
            "id": task.id, "group": task.group, "is_paraphrased": task.is_paraphrased,
            "success": False, "answer": "", "error": f"{type(exc).__name__}: {exc}",
            "llm_calls": 0, "prompt_tokens": 0, "completion_tokens": 0,
            "call_latencies": [], "steps": 0, "stop_reason": "exception",
        }

    return {
        "id": task.id,
        "group": task.group,
        "is_paraphrased": task.is_paraphrased,
        "success": check(task, result.answer),
        "answer": result.answer,
        "error": None,
        "llm_calls": result.llm_calls,
        "prompt_tokens": result.prompt_tokens,
        "completion_tokens": result.completion_tokens,
        "call_latencies": [round(ms, 1) for ms in result.call_latencies],
        "steps": len(result.steps),
        "stop_reason": result.stop_reason,
    }


def load_completed(path: str) -> dict[str, dict]:
    """Rows already recorded in a previous run, keyed by task id."""
    file = Path(path)
    if not file.exists():
        return {}
    try:
        data = json.loads(file.read_text())
    except json.JSONDecodeError:
        return {}
    return {row["id"]: row for row in data.get("tasks", []) if not row.get("error")}


def run_all(
    agent: Agent,
    tasks: list[Task],
    on_row=None,
    completed: dict[str, dict] | None = None,
) -> tuple[list[dict], bool]:
    """Run the tasks, returning the rows and whether the run finished.

    on_row is called after each task so the caller can save progress.
    """
    completed = completed or {}
    rows: list[dict] = []
    finished = True

    for i, task in enumerate(tasks, 1):
        if task.id in completed:
            rows.append(completed[task.id])
            print(f"[{i:2}/{len(tasks)}] skip {task.id:18} (already done)")
            continue

        try:
            row = run_task(agent, task)
        except QuotaExhausted as exc:
            print(f"\nSTOPPED at {task.id}: daily quota exhausted.")
            print(f"  {str(exc)[:120]}")
            print(f"  {len(rows)} of {len(tasks)} tasks completed and saved.")
            print("  Re-run with --resume tomorrow, or switch provider in .env.")
            finished = False
            break

        rows.append(row)
        mark = "ok  " if row["success"] else "FAIL"
        print(f"[{i:2}/{len(tasks)}] {mark} {task.id:18} "
              f"{row['llm_calls']} calls  {row['prompt_tokens'] + row['completion_tokens']:5} tok")
        if on_row:
            on_row(rows)

    return rows, finished
