"""Tests for Quill's non-UI helpers. Run with: python3 -m pytest tests"""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "4.0")
except ValueError:
    pytest.skip("GTK 4 typelib is not available", allow_module_level=True)

try:
    from gi.repository import Gio
except ImportError:
    pytest.skip("GTK 4 is not installed", allow_module_level=True)

import quill  # noqa: E402


def test_non_dict_settings_give_defaults():
    assert quill.validate_settings("nonsense") == quill.DEFAULT_SETTINGS
    assert quill.validate_settings(None) == quill.DEFAULT_SETTINGS


def test_valid_settings_are_kept():
    stored = {"theme": "dark", "autosave": True,
              "autosave_minutes": 5, "font_size": 16}
    assert quill.validate_settings(stored) == stored


def test_bad_values_fall_back_to_defaults():
    stored = {"theme": "blue", "autosave": "yes",
              "autosave_minutes": 0, "font_size": "abc"}
    assert quill.validate_settings(stored) == quill.DEFAULT_SETTINGS


def test_out_of_range_values_are_rejected():
    stored = {"autosave_minutes": 121, "font_size": 99}
    assert quill.validate_settings(stored) == quill.DEFAULT_SETTINGS


def test_booleans_are_not_accepted_as_numbers():
    stored = {"autosave_minutes": True, "font_size": True}
    assert quill.validate_settings(stored) == quill.DEFAULT_SETTINGS


def test_unknown_keys_are_dropped():
    stored = {"theme": "light", "something_else": 1}
    assert quill.validate_settings(stored) == {"theme": "light",
                                               "autosave": False,
                                               "autosave_minutes": 1,
                                               "font_size": 11}


def test_with_txt_suffix_adds_extension(tmp_path):
    gfile = Gio.File.new_for_path(str(tmp_path / "notes"))
    result = quill.QuillWindow._with_txt_suffix(gfile)
    assert result.get_basename() == "notes.txt"


def test_with_txt_suffix_keeps_existing_extension(tmp_path):
    gfile = Gio.File.new_for_path(str(tmp_path / "notes.txt"))
    assert quill.QuillWindow._with_txt_suffix(gfile).equal(gfile)


def test_with_txt_suffix_is_case_insensitive(tmp_path):
    gfile = Gio.File.new_for_path(str(tmp_path / "NOTES.TXT"))
    assert quill.QuillWindow._with_txt_suffix(gfile).equal(gfile)
