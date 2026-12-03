"""A ReAct agent: an LLM in a loop with tools.

ReAct means Reason + Act. Each turn the model writes a thought, picks a tool,
and reads the result, then repeats until it can answer.

The loop is written out by hand rather than imported from a framework, because
this file is the thing worth understanding: the growing transcript here is
exactly why agents are expensive, and why caching them pays off.
"""

import re
import time
from dataclasses import dataclass, field

from agentcache.agent.tools import TOOLS, describe_tools

SYSTEM_PROMPT = """You are a careful assistant that solves tasks step by step using tools.

Available tools:
{tools}

Always reply in exactly one of these two formats.

To use a tool:
Thought: <your reasoning in one sentence>
Action: <tool name>
Action Input: <the input for the tool>

When you know the answer:
Thought: <your reasoning in one sentence>
Final Answer: <the answer>

Rules:
- Use one tool at a time. Never write Action and Final Answer together.
- Never invent an Observation. The tool result is given to you.
- Stop as soon as you can answer.
"""


@dataclass
class Step:
    """One pass through the loop."""

    thought: str
    action: str | None
    action_input: str | None
    observation: str | None


@dataclass
class AgentResult:
    """Everything the benchmark needs to measure one task."""

    answer: str
    steps: list[Step] = field(default_factory=list)
    llm_calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: float = 0.0
    stop_reason: str = "final_answer"
    # One entry per LLM call. Needed for latency percentiles, because the
    # total hides how individual calls behaved.
    call_latencies: list[float] = field(default_factory=list)

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


def _parse(reply: str) -> tuple[str, str | None, str | None, str | None]:
    """Pull thought, action, input, and final answer out of the model's reply.

    Models are not perfectly obedient, so this is deliberately tolerant. The
    reply is cut at 'Observation:' because models often hallucinate a tool
    result and carry on; everything after that point is fiction.
    """
    reply = reply.split("Observation:")[0].strip()

    thought_match = re.search(r"Thought:\s*(.+?)(?=\n\s*(?:Action|Final Answer)|$)", reply, re.S)
    thought = thought_match.group(1).strip() if thought_match else ""

    final_match = re.search(r"Final Answer:\s*(.+)", reply, re.S)
    if final_match:
        return thought, None, None, final_match.group(1).strip()

    action_match = re.search(r"Action:\s*(.+)", reply)
    input_match = re.search(r"Action Input:\s*(.+?)(?=\n\s*(?:Thought|Action):|$)", reply, re.S)
    if action_match:
        action = action_match.group(1).strip().strip("`\"'")
        action_input = input_match.group(1).strip().strip("`") if input_match else ""
        return thought, action, action_input, None

    return thought, None, None, None


class Agent:
    """Runs tasks by looping an LLM over a set of tools."""

    def __init__(self, llm, max_steps: int = 6) -> None:
        """llm is any object with a .complete(prompt, system, temperature) method.

        Passing it in rather than creating it here is what lets the cache be
        slipped in later without touching this file at all.
        """
        self.llm = llm
        self.max_steps = max_steps

    def run(self, task: str, verbose: bool = False) -> AgentResult:
        system = SYSTEM_PROMPT.format(tools=describe_tools())
        # The transcript grows every step. This is the cost problem in one line.
        transcript = f"Task: {task}\n"
        result = AgentResult(answer="")
        started = time.perf_counter()

        for _ in range(self.max_steps):
            reply = self.llm.complete(transcript, system=system, temperature=0.0)
            result.llm_calls += 1
            result.prompt_tokens += reply.prompt_tokens
            result.completion_tokens += reply.completion_tokens
            result.call_latencies.append(reply.latency_ms)

            thought, action, action_input, final = _parse(reply.text)

            if final is not None:
                result.steps.append(Step(thought, None, None, None))
                result.answer = final
                break

            if action is None:
                # The model ignored the format. Tell it so, and let it retry.
                observation = (
                    "Error: your reply did not follow the format. "
                    "Reply with either 'Action:' plus 'Action Input:', or 'Final Answer:'."
                )
            elif action not in TOOLS:
                observation = f"Error: no tool named '{action}'. Available: {', '.join(TOOLS)}."
            else:
                try:
                    observation = TOOLS[action].run(action_input or "")
                except Exception as exc:
                    observation = f"Error running {action}: {exc}"

            result.steps.append(Step(thought, action, action_input, observation))
            transcript += (
                f"Thought: {thought}\nAction: {action}\n"
                f"Action Input: {action_input}\nObservation: {observation}\n"
            )

            if verbose:
                print(f"  thought: {thought[:70]}")
                print(f"  action : {action}({action_input})")
                print(f"  result : {observation[:70]}\n")
        else:
            # The for-loop finished without break: the step cap was hit.
            # Without this cap an agent can loop forever and burn the quota.
            result.stop_reason = "max_steps"
            result.answer = "Could not finish within the step limit."

        result.latency_ms = (time.perf_counter() - started) * 1000
        return result
