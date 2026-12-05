"""Tools the agent can call.

A tool is just a name, a description the model reads, and a Python function.
The description matters: it is the only thing the model sees when deciding
which tool to use, so vague descriptions cause wrong tool choices.
"""

import ast
import operator
from dataclasses import dataclass
from typing import Callable

# Only these operations are allowed in the calculator. Anything else is
# rejected. See the note in calculator() for why this matters.
_ALLOWED_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    # Models often write 2^10 for a power. In Python ^ is XOR, which never
    # makes sense in an arithmetic tool, so it is read as a power here.
    ast.BitXor: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    run: Callable[[str], str]


def _evaluate(node: ast.AST) -> float:
    """Walk the parsed expression, allowing only arithmetic."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_OPS:
        return _ALLOWED_OPS[type(node.op)](_evaluate(node.left), _evaluate(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_OPS:
        return _ALLOWED_OPS[type(node.op)](_evaluate(node.operand))
    raise ValueError("unsupported expression")


def calculator(expression: str) -> str:
    """Evaluate simple arithmetic, e.g. '12 * (3 + 4)'.

    This deliberately does NOT use eval(). The input comes from an LLM, which
    means it is untrusted text, and eval() on untrusted text can run arbitrary
    code. Instead the expression is parsed into a tree and only arithmetic
    nodes are allowed.
    """
    try:
        tree = ast.parse(expression.strip(), mode="eval")
        result = _evaluate(tree.body)
    except Exception:
        return f"Error: '{expression}' is not a valid arithmetic expression."

    # Show 7 rather than 7.0 when the answer is a whole number.
    if isinstance(result, float) and result.is_integer():
        return str(int(result))
    return str(result)


def word_count(text: str) -> str:
    """Count the words in a piece of text."""
    return str(len(text.split()))


# A tiny fixed knowledge base. Real search is out of scope: it would add an
# API dependency and network flakiness without teaching anything about caching.
_FACTS = {
    "python": "Python was created by Guido van Rossum and released in 1991.",
    "sqlite": "SQLite is a serverless database engine stored in a single file.",
    "embedding": "An embedding maps text to a vector where similar meanings are close.",
    "cache": "A cache stores results so repeated work can be skipped.",
    "react": "ReAct is an agent pattern that interleaves reasoning and tool use.",
}


def search(query: str) -> str:
    """Look up a fact by keyword."""
    key = query.strip().lower()
    for term, fact in _FACTS.items():
        if term in key:
            return fact
    return f"No results for '{query}'. Known topics: {', '.join(_FACTS)}."


TOOLS: dict[str, Tool] = {
    tool.name: tool
    for tool in (
        Tool("calculator", "Evaluate arithmetic. Input: an expression like '12 * (3 + 4)'.", calculator),
        Tool("word_count", "Count words in text. Input: the text to count.", word_count),
        Tool("search", "Look up a fact. Input: a keyword such as 'python' or 'cache'.", search),
    )
}


def describe_tools() -> str:
    """The tool list exactly as the model sees it in the prompt."""
    return "\n".join(f"- {t.name}: {t.description}" for t in TOOLS.values())
