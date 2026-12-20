from __future__ import annotations

from glowpy.design.style import StyleError, parse_style


def test_parse_style_tokens() -> None:
    style = parse_style("success rounded bold")

    assert style.semantic == "success"
    assert style.border == "rounded"
    assert style.has("bold")


def test_parse_style_rejects_unknown_token_with_suggestion() -> None:
    try:
        parse_style("succes rounded")
    except StyleError as error:
        message = str(error)
    else:
        raise AssertionError("expected StyleError")

    assert 'Unknown style token: "succes"' in message
    assert 'Did you mean "success"?' in message
