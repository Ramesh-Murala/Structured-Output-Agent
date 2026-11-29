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
