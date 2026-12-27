import pytest

from app.services.json_parser import (
    MAX_INTEGER_DIGITS,
    MAX_JSON_CHARACTERS,
    MAX_JSON_NESTING_DEPTH,
    JSONParseError,
    parse_json_object,
)


def test_parse_valid_json_object() -> None:
    assert parse_json_object('{"name":"Ramesh"}') == {"name": "Ramesh"}


def test_rejects_invalid_json() -> None:
    with pytest.raises(JSONParseError):
        parse_json_object('{"name":')


def test_rejects_top_level_array() -> None:
    with pytest.raises(JSONParseError, match="top level"):
        parse_json_object("[]")


@pytest.mark.parametrize(
    "payload",
    ['{"name":"first","name":"second"}', '{"candidate":{"email":"a","email":"b"}}'],
)
def test_rejects_duplicate_keys_at_any_depth(payload: str) -> None:
    with pytest.raises(JSONParseError, match="Duplicate JSON object key"):
        parse_json_object(payload)


@pytest.mark.parametrize("payload", [
    '{"price":NaN}', '{"price":Infinity}', '{"price":-Infinity}',
    '{"price":1e999}', '{"price":-1e999}', '{"nested":[{"value":NaN}]}',
])
def test_rejects_non_finite_numbers_at_any_depth(payload: str) -> None:
    with pytest.raises(JSONParseError, match="Non-finite JSON number"):
        parse_json_object(payload)


def test_preserves_finite_numbers_and_numeric_strings() -> None:
    assert parse_json_object('{"small":1e-3,"large":1e100,"text":"Infinity"}') == {
        "small": 0.001, "large": 1e100, "text": "Infinity",
    }


def test_rejects_integer_larger_than_parser_budget() -> None:
    payload = '{"value":' + "9" * (MAX_INTEGER_DIGITS + 1) + "}"

    with pytest.raises(JSONParseError, match="integer exceeds"):
        parse_json_object(payload)


def test_rejects_output_larger_than_parser_budget() -> None:
    payload = '{"value":"' + "x" * MAX_JSON_CHARACTERS + '"}'

    with pytest.raises(JSONParseError, match="output exceeds"):
        parse_json_object(payload)


def test_rejects_json_deeper_than_parser_budget() -> None:
    payload = '{"value":' + "[" * MAX_JSON_NESTING_DEPTH + "0" + "]" * MAX_JSON_NESTING_DEPTH + "}"

    with pytest.raises(JSONParseError, match="nesting exceeds"):
        parse_json_object(payload)


def test_nesting_budget_ignores_brackets_inside_strings() -> None:
    brackets = "[{" * (MAX_JSON_NESTING_DEPTH + 1)

    assert parse_json_object('{"value":"' + brackets + '"}') == {"value": brackets}


def test_nesting_budget_handles_escaped_quotes_and_backslashes() -> None:
    import json

    # An escaped quote must not end the string; an escaped backslash must
    # not hide its closing quote and the deeply nested structure after it.
    quoted = '" ' + "[" * (MAX_JSON_NESTING_DEPTH + 1)
    assert parse_json_object(json.dumps({"value": quoted})) == {"value": quoted}

    payload = '{"value":"\\\\",' + '"nested":' + "[" * MAX_JSON_NESTING_DEPTH
    payload += "0" + "]" * MAX_JSON_NESTING_DEPTH + "}"
    with pytest.raises(JSONParseError, match="nesting exceeds"):
        parse_json_object(payload)


def test_accepts_exact_integer_digit_budget() -> None:
    digits = "9" * MAX_INTEGER_DIGITS
    assert parse_json_object('{"value":' + digits + '}')["value"] == int(digits)


def test_accepts_exact_output_character_budget() -> None:
    prefix, suffix = '{"value":"', '"}'
    text = "x" * (MAX_JSON_CHARACTERS - len(prefix) - len(suffix))
    assert parse_json_object(prefix + text + suffix) == {"value": text}


def test_accepts_exact_structural_depth_budget() -> None:
    levels = MAX_JSON_NESTING_DEPTH - 1  # The enclosing object is also one level.
    payload = '{"value":' + "[" * levels + "0" + "]" * levels + "}"
    value = parse_json_object(payload)["value"]
    for _ in range(levels):
        assert isinstance(value, list) and len(value) == 1
        value = value[0]
    assert value == 0
