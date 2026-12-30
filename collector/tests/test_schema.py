import json
from pathlib import Path

from konogoro_collector.adapters.definition import PROMPT_SECTIONS, read_sections, read_subsections
from konogoro_collector.adapters.stack_dictionary import read_stack_dictionary
from konogoro_collector.adapters.schema import (
    JobSchemaValidator,
    load_job_schema,
    model_output_schema,
)

REPO = Path(__file__).resolve().parents[2]
JOB_SCHEMA = load_job_schema(REPO / "schema" / "job.schema.json")


def walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for item in node:
            yield from walk(item)


def test_model_schema_uses_only_what_structured_outputs_accept():
    schema = model_output_schema(JOB_SCHEMA)
    unsupported = {"$ref", "minLength", "pattern", "minimum", "minItems", "uniqueItems"}
    for node in walk(schema):
        assert not unsupported & node.keys(), node
        assert not isinstance(node.get("type"), list), node
        if node.get("type") == "object":
            assert node["additionalProperties"] is False
            assert set(node["required"]) == set(node["properties"])


def test_model_schema_covers_extraction_and_translation_only():
    schema = model_output_schema(JOB_SCHEMA)
    assert set(schema["properties"]) == {"extracted", "translation"}
    extracted = schema["properties"]["extracted"]["properties"]
    assert "company" not in extracted and "first_seen_at" not in extracted
    assert extracted["salary_min"] == {
        "anyOf": [{"type": "number"}, {"const": "unknown"}],
        "description": "Annual salary lower bound in units of 10,000 JPY, as the posting states it. Never derived from a monthly figure.",
    }
    assert extracted["visa_source_text"]["items"] == {"type": "string"}


def test_validator_reports_where_a_job_is_wrong():
    validator = JobSchemaValidator(JOB_SCHEMA)
    errors = validator.errors({"schema_version": 9})
    assert any("job_id" in error for error in errors)


def test_the_tech_dictionary_is_consistent():
    entries = read_stack_dictionary(REPO / "docs" / "stack.csv")
    names = [entry.name for entry in entries]
    assert len(names) == len(set(names))
    assert all(entry.family and entry.name for entry in entries)
    # A variant points at a name that is itself stored, not at another variant.
    stored = {entry.name for entry in entries if entry.same_as is None}
    assert [entry.name for entry in entries if entry.same_as and entry.same_as not in stored] == []


def test_definition_sections_are_read_verbatim():
    text = read_sections(REPO / "docs" / "schema.md")
    for title in PROMPT_SECTIONS:
        assert f"## {title}" in text
    assert "### 일본어 수준" in text and "ビジネスレベル" in text
    assert "## 중복 제거" not in text


def test_a_job_without_translation_is_valid_and_asks_the_model_for_values_only():
    schema = model_output_schema(JOB_SCHEMA, translate=False)
    assert set(schema["properties"]) == set(schema["required"]) == {"extracted"}

    validator = JobSchemaValidator(JOB_SCHEMA)
    assert not any("translation" in error for error in validator.errors({"translation": None}))
    assert any("translation" in error for error in validator.errors({"translation": {}}))


def test_a_backfill_asks_for_the_added_translation_with_its_rules_only():
    from konogoro_collector.core.backfill import ADDED_TRANSLATION, ASKED_SECTIONS, QUOTED_BY

    schema = model_output_schema(JOB_SCHEMA, translated=(ADDED_TRANSLATION,))
    translation = schema["properties"]["translation"]
    assert set(schema["properties"]) == {"translation"}
    assert set(translation["properties"]) == set(translation["required"]) == {ADDED_TRANSLATION}
    assert set(translation["properties"][ADDED_TRANSLATION]["properties"]) == set(QUOTED_BY)

    rules = read_subsections(REPO / "docs" / "schema.md", ASKED_SECTIONS)
    assert "### 보상의 번역" in rules and "123,850円" in rules
    assert "### 보상 구조" not in rules and "## 번역 규칙" not in rules


def test_a_few_extracted_fields_can_be_asked_for_alone():
    schema = model_output_schema(JOB_SCHEMA, fields=("bonus", "retirement_pay"))
    extracted = schema["properties"]["extracted"]
    assert set(schema["properties"]) == {"extracted"}
    assert set(extracted["properties"]) == set(extracted["required"]) == {"bonus", "retirement_pay"}


def test_job_schema_accepts_every_collected_source():
    """A source missing here fails every one of its jobs only after the model was paid for."""
    from konogoro_collector.sources import axol, forkwell, green, greenhouse, herp, hrmos, japandev, lever, lycorp, recruit, sakura, talentio, workable

    named = JOB_SCHEMA["$defs"]["source"]["properties"]["source"]["enum"]
    collected = {module.NAME for module in (axol, forkwell, green, greenhouse, herp, hrmos, japandev, lever, lycorp, recruit, sakura, talentio, workable)}
    assert set(named) == collected


def test_ids_of_the_collectors_whose_sources_use_upper_case_fit_the_schema():
    """An id the schema rejects fails the job only after the model was paid for."""
    import re

    from konogoro_collector.sources import herp

    rule = re.compile(JOB_SCHEMA["$defs"]["identifier"]["pattern"])
    for posting_id in ("zAh5aeHreNZ5", "-4mTWEEYrSO-", "_xPR3lDOQXNh", "019eba09-0154-727b"):
        url = f"https://herp.careers/v1/acme/{posting_id}"
        assert rule.fullmatch(herp.source_id("acme", posting_id, url))
