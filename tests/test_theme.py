import pytest

from conversaui import Theme


def test_custom_theme_tokens_are_serialized_as_css_variables() -> None:
    theme = Theme("ocean", {"primary": "#004f59", "radius": "8px"})

    assert theme.css_tokens() == {
        "--primary": "#004f59",
        "--radius": "8px",
    }


def test_unknown_theme_token_is_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown theme tokens"):
        Theme(tokens={"made-up-token": "red"})


def test_unsafe_theme_value_is_rejected() -> None:
    with pytest.raises(ValueError, match="CSS delimiters"):
        Theme(tokens={"primary": "red; background: black"})
