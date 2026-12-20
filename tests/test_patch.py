import copy

import pytest

from jsonpatchlite import PatchError, apply_patch, diff, resolve_pointer

DOCUMENT = {"name": "ahmed", "tags": ["a", "b"], "nested": {"x": 1, "y/z": 2, "w~q": 3}}


def test_pointer_escaping():
    assert resolve_pointer(DOCUMENT, "/nested/y~1z") == 2
    assert resolve_pointer(DOCUMENT, "/nested/w~0q") == 3
    assert resolve_pointer(DOCUMENT, "") == DOCUMENT


def test_add_remove_replace():
    patch = [
        {"op": "add", "path": "/tags/1", "value": "new"},
        {"op": "replace", "path": "/name", "value": "sara"},
        {"op": "remove", "path": "/nested/x"},
    ]
    result = apply_patch(DOCUMENT, patch)
    assert result["tags"] == ["a", "new", "b"]
    assert result["name"] == "sara"
    assert "x" not in result["nested"]


def test_append_with_dash_and_add_to_missing_key():
    result = apply_patch(DOCUMENT, [{"op": "add", "path": "/tags/-", "value": "c"},
                                    {"op": "add", "path": "/new", "value": True}])
    assert result["tags"] == ["a", "b", "c"]
    assert result["new"] is True


def test_move_and_copy():
    patch = [{"op": "move", "from": "/nested/x", "path": "/moved"},
             {"op": "copy", "from": "/tags", "path": "/tags_copy"}]
    result = apply_patch(DOCUMENT, patch)
    assert result["moved"] == 1 and "x" not in result["nested"]
    assert result["tags_copy"] == ["a", "b"]
    result["tags_copy"].append("mutated")
    assert result["tags"] == ["a", "b"]


def test_test_operation():
    apply_patch(DOCUMENT, [{"op": "test", "path": "/name", "value": "ahmed"}])
    with pytest.raises(PatchError):
        apply_patch(DOCUMENT, [{"op": "test", "path": "/name", "value": "someone else"}])


def test_document_is_not_mutated():
    before = copy.deepcopy(DOCUMENT)
    apply_patch(DOCUMENT, [{"op": "remove", "path": "/tags"}])
    assert DOCUMENT == before


def test_errors():
    for patch in ([{"op": "replace", "path": "/missing", "value": 1}],
                  [{"op": "remove", "path": "/tags/9"}],
                  [{"op": "add", "path": "no-slash", "value": 1}],
                  [{"op": "frobnicate", "path": "/name"}],
                  [{"op": "add", "value": 1}],
                  "not a list"):
        with pytest.raises(PatchError):
            apply_patch(DOCUMENT, patch)


def test_diff_round_trip():
    after = {"name": "ahmed", "tags": ["a"], "nested": {"x": 1, "y/z": 2, "w~q": 9}, "extra": [1, 2]}
    patch = diff(DOCUMENT, after)
    assert apply_patch(DOCUMENT, patch) == after
    assert diff(DOCUMENT, DOCUMENT) == []


def test_diff_of_type_change_replaces_the_whole_value():
    patch = diff({"a": 1}, {"a": "1"})
    assert patch == [{"op": "replace", "path": "/a", "value": "1"}]
