"""schema/job.schema.json as the single definition of a job record.

The full schema validates stored records.
The part the model fills in is derived from it,
reduced to what structured outputs accept.
"""

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

# Structured outputs reject these; the full schema still enforces them afterwards.
_UNSUPPORTED = {"minLength", "maxLength", "pattern", "minimum", "maximum", "minItems", "uniqueItems"}


def load_job_schema(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def model_output_schema(
    job_schema: dict[str, Any],
    translate: bool = True,
    fields: tuple[str, ...] | None = None,
    translated: tuple[str, ...] | None = None,
) -> dict[str, Any]:
    """The extracted and translation parts, with $refs inlined.
    Without translate, the extracted part alone.
    With fields, the extracted part reduced to those fields, and no translation.
    With translated, the translation part reduced to those fields, and nothing extracted."""
    defs = job_schema["$defs"]

    def simplify(node: Any) -> Any:
        if isinstance(node, list):
            return [simplify(item) for item in node]
        if not isinstance(node, dict):
            return node
        if "$ref" in node:
            target = defs[node["$ref"].removeprefix("#/$defs/")]
            return simplify({**target, **{k: v for k, v in node.items() if k != "$ref"}})
        result = {key: simplify(value) for key, value in node.items() if key not in _UNSUPPORTED}
        if isinstance(result.get("type"), list):
            types = result.pop("type")
            description = result.pop("description", None)
            result = {"anyOf": [{**result, "type": name} if name != "null" else {"type": "null"} for name in types]}
            if description:
                result["description"] = description
        return result

    if translated is not None:
        parts = ["translation"]
    elif translate and fields is None:
        parts = ["extracted", "translation"]
    else:
        parts = ["extracted"]
    properties = {part: simplify(defs[part]) for part in parts}
    for part, kept in (("extracted", fields), ("translation", translated)):
        if kept is not None:
            properties[part] = {
                **properties[part],
                "required": list(kept),
                "properties": {field: properties[part]["properties"][field] for field in kept},
            }
    return {
        "type": "object",
        "additionalProperties": False,
        "required": parts,
        "properties": properties,
    }


class JobSchemaValidator:
    def __init__(self, job_schema: dict[str, Any]):
        self._validator = Draft202012Validator(job_schema, format_checker=FormatChecker())

    def errors(self, job: dict[str, Any]) -> list[str]:
        return [
            f"{'/'.join(str(part) for part in error.absolute_path) or '(root)'}: {error.message}"
            for error in self._validator.iter_errors(job)
        ]
