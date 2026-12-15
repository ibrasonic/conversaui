import pytest

from conversaui import Shortcuts


def test_unmodified_global_character_shortcut_is_rejected() -> None:
    with pytest.raises(ValueError, match="require a modifier"):
        Shortcuts(toggle_recording="R")


def test_duplicate_shortcuts_are_rejected() -> None:
    with pytest.raises(ValueError, match="assigned to both"):
        Shortcuts(focus_composer="Alt+I", toggle_recording="Alt+I")


def test_ctrl_alias_conflicts_with_control() -> None:
    with pytest.raises(ValueError, match="assigned to both"):
        Shortcuts(focus_composer="Ctrl+I", toggle_recording="Control+I")


def test_modifier_cannot_be_used_as_shortcut_key() -> None:
    with pytest.raises(ValueError, match="non-modifier key"):
        Shortcuts(focus_composer="Alt+Control")


def test_modifier_aliases_cannot_repeat() -> None:
    with pytest.raises(ValueError, match="cannot repeat"):
        Shortcuts(focus_composer="Ctrl+Control+I")
