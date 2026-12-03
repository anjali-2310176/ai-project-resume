"""Turning raw measurements into the numbers that go in the README."""

import json
from pathlib import Path

# The model used is free, so real spend is zero. To express savings in money
# we price the tokens at a published rate for a comparable paid flash-tier
# model. These are REFERENCE rates for the cost calculation, not a bill.
# Change them here if you want to quote a different provider.
PRICE_PER_MILLION_INPUT = 0.10
PRICE_PER_MILLION_OUTPUT = 0.40


def percentile(values: list[float], pct: float) -> float:
    """The value below which `pct` percent of the data falls.

    Percentiles are reported instead of the mean because latency is skewed:
    a handful of slow calls drag the mean somewhere no real request ever was.
    p95 answers "how slow is a bad day", which is what users actually feel.
    """
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(int(round((pct / 100) * (len(ordered) - 1))), len(ordered) - 1)
    return ordered[index]


def cost_usd(prompt_tokens: int, completion_tokens: int) -> float:
    return (
        prompt_tokens / 1_000_000 * PRICE_PER_MILLION_INPUT
        + completion_tokens / 1_000_000 * PRICE_PER_MILLION_OUTPUT
    )


def summarise(task_results: list[dict], label: str, extra: dict | None = None) -> dict:
    """Aggregate per-task rows into the headline metrics."""
    latencies = [ms for row in task_results for ms in row["call_latencies"]]
    prompt_tokens = sum(row["prompt_tokens"] for row in task_results)
    completion_tokens = sum(row["completion_tokens"] for row in task_results)

    paraphrased = [r for r in task_results if r["is_paraphrased"]]
    unique = [r for r in task_results if not r["is_paraphrased"]]

    def success_rate(rows: list[dict]) -> float:
        return round(100 * sum(r["success"] for r in rows) / len(rows), 1) if rows else 0.0

    return {
        "label": label,
        "tasks": len(task_results),
        "llm_calls": sum(row["llm_calls"] for row in task_results),
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": prompt_tokens + completion_tokens,
        "cost_usd": round(cost_usd(prompt_tokens, completion_tokens), 6),
        "latency_p50_ms": round(percentile(latencies, 50), 1),
        "latency_p95_ms": round(percentile(latencies, 95), 1),
        "success_rate_pct": success_rate(task_results),
        "success_rate_paraphrased_pct": success_rate(paraphrased),
        "success_rate_unique_pct": success_rate(unique),
        **(extra or {}),
    }


def print_summary(summary: dict) -> None:
    print(f"\n--- {summary['label']} ---")
    print(f"tasks           : {summary['tasks']}")
    print(f"LLM calls       : {summary['llm_calls']}")
    print(f"tokens          : {summary['prompt_tokens']} in + {summary['completion_tokens']} out")
    print(f"cost (reference): ${summary['cost_usd']:.6f}")
    print(f"latency p50     : {summary['latency_p50_ms']:.0f} ms")
    print(f"latency p95     : {summary['latency_p95_ms']:.0f} ms")
    print(f"success         : {summary['success_rate_pct']}% "
          f"(paraphrased {summary['success_rate_paraphrased_pct']}%, "
          f"unique {summary['success_rate_unique_pct']}%)")
    if "cache_hit_rate_pct" in summary:
        print(f"cache hit rate  : {summary['cache_hit_rate_pct']}%")


def save(summary: dict, task_results: list[dict], path: str, quiet: bool = False) -> None:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"summary": summary, "tasks": task_results}, indent=2))
    if not quiet:
        print(f"\nsaved -> {path}")
