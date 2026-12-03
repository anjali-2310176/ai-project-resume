"""Run the agent on one task and print every step.

    python -m scripts.run_agent "What is 12 * (3 + 4)?"
"""

import sys

from agentcache.agent.react import Agent
from agentcache.llm_client import LLMClient


def main() -> None:
    task = sys.argv[1] if len(sys.argv) > 1 else "What is 12 * (3 + 4)?"
    agent = Agent(LLMClient())

    print(f"Task: {task}\n")
    result = agent.run(task, verbose=True)

    print(f"Answer     : {result.answer}")
    print(f"Steps      : {len(result.steps)}  ({result.stop_reason})")
    print(f"LLM calls  : {result.llm_calls}")
    print(f"Tokens     : {result.prompt_tokens} in + {result.completion_tokens} out")
    print(f"Latency    : {result.latency_ms:.0f} ms")


if __name__ == "__main__":
    main()
