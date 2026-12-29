import json

from app.services.validation_logger import ValidationLogger


def test_unexpected_key_location_is_not_persisted(tmp_path):
    path = tmp_path / "failures.jsonl"
    ValidationLogger(path).log_failure(
        schema_name="candidate", attempt=1, raw_output="{}",
        error_type="pydantic_validation_error",
        details=[
            {"type": "extra_forbidden", "loc": ("private@example.com",)},
            {"type": "missing", "loc": ("email",)},
        ],
    )

    record = json.loads(path.read_text())
    assert "private@example.com" not in path.read_text()
    assert record["details"] == [
        {"type": "extra_forbidden", "loc": []},
        {"type": "missing", "loc": ["email"]},
    ]


def test_failure_log_omits_raw_output_and_error_payloads_on_append(tmp_path):
    path = tmp_path / "failures.jsonl"
    logger = ValidationLogger(path)
    secret = "synthetic-private-marker"
    raw = json.dumps({"email": secret}, ensure_ascii=False)

    for attempt in (1, 2):
        logger.log_failure(
            schema_name="candidate", attempt=attempt, raw_output=raw,
            error_type="pydantic_validation_error",
            details=[{
                "type": "value_error", "loc": ("email",),
                "msg": secret, "input": secret, "ctx": {"error": ValueError(secret)},
            }],
        )

    contents = path.read_text(encoding="utf-8")
    assert secret not in contents
    records = [json.loads(line) for line in contents.splitlines()]
    assert [record["attempt"] for record in records] == [1, 2]
    for record in records:
        assert record["output_characters"] == len(raw)
        assert record["details"] == [{"type": "value_error", "loc": ["email"]}]
        assert "raw_output" not in record
