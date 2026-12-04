"""The benchmark task set.

Design note, stated openly because it decides the headline number:

The set is built in two halves.

- **Paraphrase groups** (24 tasks, 8 groups of 3). The same underlying question
  asked three different ways. These model the realistic case: many users, or
  many agent runs, asking overlapping things in different words. The cache
  should hit here.
- **Unique tasks** (12 tasks). One-off questions with no paraphrase partner.
  These are the control group. The cache should mostly miss here.

Reporting hit rate for both halves separately is the point. A single blended
number could be made to say anything by changing the mix, so the mix is
declared up front and the split is always reported.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Task:
    id: str
    group: str
    prompt: str
    must_include: tuple[str, ...]

    @property
    def is_paraphrased(self) -> bool:
        return self.group != "unique"


def _group(name: str, prompts: list[str], must: tuple[str, ...]) -> list[Task]:
    return [Task(f"{name}_{i}", name, p, must) for i, p in enumerate(prompts, 1)]


TASKS: list[Task] = [
    *_group("math_a", [
        "What is 12 * (3 + 4)?",
        "Calculate 12 times the sum of 3 and 4.",
        "Compute the product of 12 and (3 plus 4).",
    ], ("84",)),
    *_group("math_b", [
        "What is 144 divided by 12?",
        "Divide 144 by 12.",
        "How many times does 12 go into 144?",
    ], ("12",)),
    *_group("math_c", [
        "What is 2 to the power of 10?",
        "Calculate 2^10.",
        "What do you get raising 2 to the tenth power?",
    ], ("1024",)),
    *_group("search_embedding", [
        "What is an embedding?",
        "Explain what embeddings are.",
        "Define the term embedding for me.",
    ], ("vector",)),
    *_group("search_cache", [
        "What is a cache?",
        "Explain what a cache does.",
        "Tell me the purpose of a cache.",
    ], ("store",)),
    *_group("search_python", [
        "Who created Python?",
        "Tell me who made the Python language.",
        "Which person created Python?",
    ], ("Guido",)),
    *_group("wordcount", [
        "How many words are in 'the quick brown fox jumps over'?",
        "Count the words in this text: 'the quick brown fox jumps over'.",
        "Give me the word count of 'the quick brown fox jumps over'.",
    ], ("6",)),
    *_group("mixed", [
        "Look up what a cache is, then count the words in that definition.",
        "Search for the definition of a cache and tell me its word count.",
        "Find out what a cache is and count how many words the answer has.",
    ], ("10",)),

    # Control group: no paraphrase partners.
    Task("unique_1", "unique", "What is 7 * 8?", ("56",)),
    Task("unique_2", "unique", "Subtract 37 from 100.", ("63",)),
    Task("unique_3", "unique", "What is 15 multiplied by 4?", ("60",)),
    Task("unique_4", "unique", "Divide 81 by 9.", ("9",)),
    Task("unique_5", "unique", "What is 2 to the power of 5?", ("32",)),
    Task("unique_6", "unique", "What is 999 plus 1?", ("1000",)),
    Task("unique_7", "unique", "Look up ReAct and tell me what it is.", ("reasoning",)),
    Task("unique_8", "unique", "What does SQLite store data in?", ("file",)),
    Task("unique_9", "unique", "How many words are in 'hello world again'?", ("3",)),
    Task("unique_10", "unique", "What is 45 modulo 7?", ("3",)),
    Task("unique_11", "unique", "Compute (10 + 10) * 3.", ("60",)),
    Task("unique_12", "unique", "How many words are in 'one two'?", ("2",)),
]


def check(task: Task, answer: str) -> bool:
    """Did the agent get it right?

    Deliberately simple: every required string must appear somewhere in the
    answer, case-insensitively. Free-text answers cannot be compared exactly,
    and an LLM judge would add cost and another source of error to a metric
    that needs to be trustworthy.

    Known limitation: substring matching can pass by accident, for example if
    the model restates the question and the digits happen to appear there.
    """
    lowered = answer.lower()
    return all(needle.lower() in lowered for needle in task.must_include)
