"""Proves the API connection works. Run this first.

    python -m scripts.smoke_test
"""

from agentcache.llm_client import LLMClient


def main() -> None:
    client = LLMClient()
    print(f"provider : {client.settings.provider}")
    print(f"model    : {client.settings.model}\n")

    reply = client.complete("Reply with exactly: connection ok")

    print(f"response : {reply.text.strip()}")
    print(f"tokens   : {reply.prompt_tokens} in + {reply.completion_tokens} out")
    print(f"latency  : {reply.latency_ms:.0f} ms")


if __name__ == "__main__":
    main()
