"""Extraction and translation through the local Claude Code CLI.

Runs on the Claude subscription of whoever is logged in on this machine,
so it needs no API key.
Meant for running by hand, not for CI.
"""

import json
import subprocess
import tempfile
from typing import Any

from ..core.ports import ExtractionError

MODEL = "opus"
TIMEOUT_SECONDS = 300

VALUES_ONLY = (
    "This posting is published without translation: "
    "give the extracted values only, by the same criteria.\n"
)


class ClaudeCodeExtractor:
    def __init__(
        self,
        system_prompt: str,
        output_schema: dict[str, Any],
        values_schema: dict[str, Any],
        model: str = MODEL,
        run=subprocess.run,
    ):
        """values_schema is the output schema without the translation,
        for postings that are not translated."""
        self._run = run
        self._model = model
        self._commands = {
            translate: [
                "claude",
                "--print",
                "--model", model,
                "--system-prompt", system_prompt,
                "--json-schema", json.dumps(schema, ensure_ascii=False),
                "--output-format", "json",
                "--tools", "",
                "--strict-mcp-config",
                "--setting-sources", "",
                "--no-session-persistence",
            ]
            for translate, schema in ((True, output_schema), (False, values_schema))
        }

    def extract(self, text: str, translate: bool = True) -> dict[str, Any]:
        try:
            completed = self._run(
                self._commands[translate],
                input=f"<posting>\n{text}\n</posting>\n" + ("" if translate else VALUES_ONLY),
                capture_output=True,
                text=True,
                timeout=TIMEOUT_SECONDS,
                cwd=tempfile.gettempdir(),
            )
        except FileNotFoundError as error:
            raise ExtractionError("the claude command is not installed") from error
        except subprocess.TimeoutExpired as error:
            raise ExtractionError(f"no answer within {TIMEOUT_SECONDS}s") from error

        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout).strip()[:300]
            raise ExtractionError(f"claude exited with {completed.returncode}: {detail}")
        try:
            result = json.loads(completed.stdout)
        except json.JSONDecodeError as error:
            raise ExtractionError(f"claude output is not JSON: {error}") from error
        if result.get("is_error") or result.get("subtype") != "success":
            raise ExtractionError(f"claude reported {result.get('subtype')}: {result.get('result')}")
        output = result.get("structured_output")
        if not isinstance(output, dict):
            raise ExtractionError("no structured output in the answer")
        return {"translation": None, **output, "model": _model_used(result) or self._model}


def _model_used(result: dict[str, Any]) -> str | None:
    """The full id of the model that wrote the answer; the command takes an alias."""
    usage = result.get("modelUsage")
    if not isinstance(usage, dict) or not usage:
        return None
    return max(usage, key=lambda name: usage[name].get("outputTokens", 0))
