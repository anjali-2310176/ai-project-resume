"""Tool tests. No LLM involved, so these are instant."""

from agentcache.agent.tools import TOOLS, calculator, search, word_count


def test_calculator_basic():
    assert calculator("12 * (3 + 4)") == "84"
    assert calculator("10 / 4") == "2.5"


def test_calculator_returns_whole_numbers_cleanly():
    """8 / 2 should read as '4', not '4.0'."""
    assert calculator("8 / 2") == "4"


def test_calculator_rejects_code():
    """The input comes from an LLM, so it is untrusted. Anything that is not
    arithmetic must be refused rather than executed."""
    assert calculator("__import__('os').system('ls')").startswith("Error")
    assert calculator("open('/etc/passwd').read()").startswith("Error")


def test_calculator_handles_nonsense():
    assert calculator("hello world").startswith("Error")


def test_word_count():
    assert word_count("one two three") == "3"
    assert word_count("") == "0"


def test_search_finds_and_misses():
    assert "Guido" in search("python")
    assert search("quantum").startswith("No results")


def test_every_tool_has_a_description():
    """The description is all the model sees when choosing a tool."""
    for tool in TOOLS.values():
        assert tool.description
        assert "Input:" in tool.description


def test_caret_is_read_as_a_power():
    assert calculator("2^10") == "1024"
