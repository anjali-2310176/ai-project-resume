"""Agent loop tests.

The LLM is replaced by a fake that returns scripted replies. This keeps the
tests fast, free, and deterministic - a real API call would be none of those.
"""

from dataclasses import dataclass

from agentcache.agent.react import Agent, _parse


@dataclass
class FakeReply:
    text: str
    prompt_tokens: int = 10
    completion_tokens: int = 5
    latency_ms: float = 1.0


class FakeLLM:
    """Returns pre-written replies, one per call."""

    def __init__(self, replies: list[str]) -> None:
        self.replies = list(replies)
        self.prompts: list[str] = []

    def complete(self, prompt, system=None, temperature=0.0):
        self.prompts.append(prompt)
        return FakeReply(self.replies.pop(0) if self.replies else "Final Answer: done")


def test_parse_tool_call():
    thought, action, action_input, final = _parse(
        "Thought: I need maths\nAction: calculator\nAction Input: 2 + 2"
    )
    assert thought == "I need maths"
    assert action == "calculator"
    assert action_input == "2 + 2"
    assert final is None


def test_parse_final_answer():
    _, action, _, final = _parse("Thought: easy\nFinal Answer: 42")
    assert action is None
    assert final == "42"


def test_parse_ignores_hallucinated_observation():
    """Models often invent a tool result. Everything after 'Observation:' is
    fiction and must be discarded."""
    _, action, action_input, _ = _parse(
        "Thought: go\nAction: calculator\nAction Input: 2+2\nObservation: 5\nFinal Answer: 5"
    )
    assert action == "calculator"
    assert action_input == "2+2"


def test_agent_uses_tool_then_answers():
    llm = FakeLLM([
        "Thought: compute\nAction: calculator\nAction Input: 2 + 2",
        "Thought: got it\nFinal Answer: 4",
    ])
    result = Agent(llm).run("what is 2 + 2")

    assert result.answer == "4"
    assert result.llm_calls == 2
    assert result.steps[0].observation == "4"


def test_transcript_grows_each_step():
    """This is the cost problem the cache exists to solve: every call carries
    the whole history, so prompts get longer as the agent works."""
    llm = FakeLLM([
        "Thought: a\nAction: calculator\nAction Input: 1 + 1",
        "Thought: b\nAction: calculator\nAction Input: 2 + 2",
        "Thought: c\nFinal Answer: done",
    ])
    Agent(llm).run("task")

    assert len(llm.prompts[1]) > len(llm.prompts[0])
    assert len(llm.prompts[2]) > len(llm.prompts[1])


def test_unknown_tool_is_reported_not_crashed():
    llm = FakeLLM([
        "Thought: try\nAction: teleport\nAction Input: moon",
        "Thought: ok\nFinal Answer: recovered",
    ])
    result = Agent(llm).run("task")

    assert "no tool named" in result.steps[0].observation
    assert result.answer == "recovered"


def test_malformed_reply_is_corrected():
    llm = FakeLLM([
        "I think the answer might be around four.",
        "Thought: retry\nFinal Answer: 4",
    ])
    result = Agent(llm).run("task")

    assert "did not follow the format" in result.steps[0].observation
    assert result.answer == "4"


def test_step_cap_stops_infinite_loop():
    """Without a cap, an agent that never answers burns the whole quota."""
    llm = FakeLLM(["Thought: again\nAction: calculator\nAction Input: 1 + 1"] * 20)
    result = Agent(llm, max_steps=3).run("task")

    assert result.stop_reason == "max_steps"
    assert result.llm_calls == 3
