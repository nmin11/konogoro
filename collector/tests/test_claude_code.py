import json
import subprocess
from types import SimpleNamespace

import pytest

from konogoro_collector.adapters.claude_code import ClaudeCodeExtractor, ClaudeCodeWriter
from konogoro_collector.core.ports import ExtractionError
from konogoro_collector.core.models import StackEntry
from konogoro_collector.core.prompt import build_system_prompt

ANSWER = {"extracted": {}, "translation": {}}


def completed(result=None, returncode=0, stdout=None, stderr=""):
    if stdout is None:
        stdout = json.dumps(
            result or {"is_error": False, "subtype": "success", "structured_output": ANSWER}
        )
    return SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)


def extractor(outcome):
    calls = []

    def run(command, **kwargs):
        calls.append((command, kwargs))
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    return ClaudeCodeExtractor("SYSTEM", {"type": "object"}, {"title": "values"}, run=run), calls


def option(command, name):
    return command[command.index(name) + 1]


def test_makes_a_plain_model_call_with_the_posting_as_input():
    subject, calls = extractor(completed())
    assert subject.extract("本文") == {**ANSWER, "model": "opus"}

    command, kwargs = calls[0]
    assert command[:2] == ["claude", "--print"]
    assert option(command, "--model") == "opus"
    assert option(command, "--system-prompt") == "SYSTEM"
    assert json.loads(option(command, "--json-schema")) == {"type": "object"}
    assert option(command, "--tools") == ""
    assert option(command, "--setting-sources") == ""
    assert kwargs["input"] == "<posting>\n本文\n</posting>\n"


@pytest.mark.parametrize(
    "outcome, message",
    [
        (FileNotFoundError(), "not installed"),
        (subprocess.TimeoutExpired("claude", 300), "no answer"),
        (completed(returncode=1, stdout="", stderr="not logged in"), "not logged in"),
        (completed(stdout="oops"), "not JSON"),
        (completed({"is_error": True, "subtype": "error_during_execution"}), "error_during_execution"),
        (completed({"is_error": False, "subtype": "success", "result": "text only"}), "no structured output"),
    ],
)
def test_every_failure_is_an_extraction_error(outcome, message):
    subject, _ = extractor(outcome)
    with pytest.raises(ExtractionError, match=message):
        subject.extract("本文")


def test_system_prompt_wraps_the_definition():
    dictionary = [
        StackEntry("language", "Go"),
        StackEntry("language", "Shell Script"),
        StackEntry("language", "Bash", "Shell Script"),
        StackEntry("cloud", "AWS"),
    ]
    prompt = build_system_prompt("## 분류 기준\n내용\n", dictionary)
    assert "language: Go | Shell Script\ncloud: AWS\nvariants: Bash -> Shell Script" in prompt
    assert "<definition>\n## 분류 기준\n내용\n</definition>" in prompt


def test_reports_the_full_id_of_the_model_that_answered():
    result = {
        "is_error": False,
        "subtype": "success",
        "structured_output": ANSWER,
        "modelUsage": {"small-model": {"outputTokens": 3}, "big-model": {"outputTokens": 900}},
    }
    subject, _ = extractor(completed(result))

    assert subject.extract("本文")["model"] == "big-model"


def test_a_posting_not_translated_is_asked_for_its_values_only():
    answer = {"is_error": False, "subtype": "success", "structured_output": {"extracted": {}}}
    subject, calls = extractor(completed(answer))
    assert subject.extract("本文", translate=False) == {
        "extracted": {},
        "translation": None,
        "model": "opus",
    }

    command, kwargs = calls[0]
    assert json.loads(option(command, "--json-schema")) == {"title": "values"}
    assert kwargs["input"].startswith("<posting>\n本文\n</posting>\n")
    assert "without translation" in kwargs["input"]


def test_a_report_draft_is_written_from_the_numbers_alone():
    calls = []
    draft = {"title": "제목"}

    def run(command, **kwargs):
        calls.append((command, kwargs))
        return completed({"is_error": False, "subtype": "success", "structured_output": draft})

    writer = ClaudeCodeWriter("WRITE", {"type": "object"}, run=run)
    assert writer.write({"month": "2026-12", "new_count": 425}) == draft

    command, kwargs = calls[0]
    assert option(command, "--system-prompt") == "WRITE"
    assert option(command, "--tools") == ""
    assert kwargs["input"] == '<numbers>\n{"month": "2026-12", "new_count": 425}\n</numbers>\n'
