"""Choose the similarity threshold with evidence, offline.

No API calls: this only embeds the benchmark prompts and compares them.

The task set already carries a `group` label, and that label is the ground
truth. Two prompts in the same group are the same question asked differently,
so serving one's answer for the other is CORRECT. Two prompts in different
groups are different questions, so serving one for the other is WRONG.

That turns threshold choice into a measurable classification problem without
hand-labelling anything:

    correct hit  = served a cached answer from the same group
    wrong hit    = served a cached answer from a different group  <- the costly error
    miss         = called the API

    python -m scripts.threshold_sweep
"""

import argparse

import numpy as np

from agentcache.benchmark.tasks import TASKS
from agentcache.cache.embedder import get_embedder

THRESHOLDS = [0.70, 0.75, 0.80, 0.85, 0.90, 0.95]

# The agent caches the whole transcript, whose first line is the task. Matching
# that shape here keeps the measurement honest.
def as_prompt(task) -> str:
    return f"Task: {task.prompt}\n"


def simulate(vectors: np.ndarray, threshold: float) -> dict:
    """Replay the task set in order, as the cache would see it."""
    correct = wrong = misses = 0
    seen: list[int] = []

    for i in range(len(TASKS)):
        if seen:
            scores = vectors[seen] @ vectors[i]
            best = int(np.argmax(scores))
            if float(scores[best]) >= threshold:
                if TASKS[seen[best]].group == TASKS[i].group:
                    correct += 1
                else:
                    wrong += 1
                continue
        misses += 1
        seen.append(i)

    hits = correct + wrong
    return {
        "threshold": threshold,
        "hits": hits,
        "correct": correct,
        "wrong": wrong,
        "misses": misses,
        "hit_rate": 100 * hits / len(TASKS),
        # Of the answers we served from cache, how many were right.
        "precision": 100 * correct / hits if hits else 100.0,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="static", choices=["static", "transformer"])
    args = parser.parse_args()

    embedder = get_embedder(args.model)
    vectors = embedder.encode([as_prompt(t) for t in TASKS])

    print(f"model   : {embedder.model_name}  (dim {embedder.dim})")
    print(f"prompts : {len(TASKS)}\n")
    print("threshold | hit rate | correct | WRONG | precision")
    print("----------|----------|---------|-------|----------")

    rows = [simulate(vectors, t) for t in THRESHOLDS]
    for r in rows:
        print(f"   {r['threshold']:.2f}   |  {r['hit_rate']:5.1f}%  |"
              f"   {r['correct']:3}   |  {r['wrong']:3}  |  {r['precision']:5.1f}%")

    # Pick the loosest threshold that still serves no wrong answers. Being
    # cheap is worthless if the answers are wrong, so precision comes first.
    safe = [r for r in rows if r["wrong"] == 0]
    best = max(safe, key=lambda r: r["hit_rate"]) if safe else max(rows, key=lambda r: r["precision"])
    print(f"\nchosen threshold: {best['threshold']:.2f}")
    print(f"  hit rate {best['hit_rate']:.1f}%, precision {best['precision']:.1f}%, "
          f"{best['wrong']} wrong answers")


if __name__ == "__main__":
    main()
