"""JSON Patch (RFC 6902) and JSON Pointer (RFC 6901), with the escaping rules that are easy to miss.

A pointer is a string of `/`-separated tokens where `~1` means `/` and `~0` means `~`, and `-` as the
last token means "after the last element" of an array. The patch operations here are add, remove,
replace, move, copy and test. `diff` produces a patch that turns one document into another; it is
correct rather than minimal, replacing a changed subtree wholesale.
"""
from __future__ import annotations

import copy

_MISSING = object()


class PatchError(ValueError):
    pass


def _unescape(token: str) -> str:
    return token.replace("~1", "/").replace("~0", "~")


def _escape(token: str) -> str:
    return str(token).replace("~", "~0").replace("/", "~1")


def _split_pointer(pointer: str) -> list[str]:
    if pointer == "":
        return []
    if not pointer.startswith("/"):
        raise PatchError(f"pointer must start with /: {pointer!r}")
    return [_unescape(token) for token in pointer[1:].split("/")]


def resolve_pointer(document, pointer: str):
    """Return the value the pointer names, or raise PatchError."""
    current = document
    for token in _split_pointer(pointer):
        if isinstance(current, list):
            if token == "-":
                raise PatchError("'-' only makes sense as an add destination")
            try:
                index = int(token)
            except ValueError:
                raise PatchError(f"array index expected, got {token!r}") from None
            if not -len(current) <= index < len(current):
                raise PatchError(f"index {index} out of range for length {len(current)}")
            current = current[index]
        elif isinstance(current, dict):
            if token not in current:
                raise PatchError(f"no key {token!r} in the document")
            current = current[token]
        else:
            raise PatchError(f"cannot descend into {type(current).__name__} with {token!r}")
    return current


def _parent(document, pointer: str):
    tokens = _split_pointer(pointer)
    if not tokens:
        raise PatchError("cannot modify the whole document")
    parent = resolve_pointer(document, "/" + "/".join(_escape(token) for token in tokens[:-1])) \
        if len(tokens) > 1 else document
    return parent, tokens[-1]


def _set(document, pointer: str, value, *, mode: str) -> None:
    parent, last = _parent(document, pointer)
    if isinstance(parent, list):
        if last == "-":
            if mode != "add":
                raise PatchError("'-' is only valid for add")
            parent.append(value)
            return
        try:
            index = int(last)
        except ValueError:
            raise PatchError(f"array index expected, got {last!r}") from None
        if mode == "add":
            if not 0 <= index <= len(parent):
                raise PatchError(f"index {index} out of range for insert")
            parent.insert(index, value)
            return
        if not -len(parent) <= index < len(parent):
            raise PatchError(f"index {index} out of range")
        if mode == "remove":
            del parent[index]
        else:
            parent[index] = value
        return
    if isinstance(parent, dict):
        if mode == "add":
            parent[last] = value
            return
        if last not in parent:
            raise PatchError(f"cannot {mode} missing key {last!r}")
        if mode == "remove":
            del parent[last]
        else:
            parent[last] = value
        return
    raise PatchError(f"cannot modify {type(parent).__name__}")


def apply_patch(document, patch):
    """Apply a patch to a deep copy of the document and return the result."""
    if not isinstance(patch, list):
        raise PatchError("a patch must be a list of operations")
    result = copy.deepcopy(document)
    for number, operation in enumerate(patch, start=1):
        if not isinstance(operation, dict):
            raise PatchError(f"operation {number} is not an object")
        kind = operation.get("op")
        path = operation.get("path")
        if not isinstance(path, str):
            raise PatchError(f"operation {number} has no path")
        if kind == "add":
            if "value" not in operation:
                raise PatchError(f"operation {number} has no value")
            _set(result, path, copy.deepcopy(operation["value"]), mode="add")
        elif kind == "remove":
            _set(result, path, None, mode="remove")
        elif kind == "replace":
            if "value" not in operation:
                raise PatchError(f"operation {number} has no value")
            _set(result, path, copy.deepcopy(operation["value"]), mode="replace")
        elif kind == "move":
            source = operation.get("from")
            if not isinstance(source, str):
                raise PatchError(f"operation {number} has no from")
            value = resolve_pointer(result, source)
            _set(result, source, None, mode="remove")
            _set(result, path, value, mode="add")
        elif kind == "copy":
            source = operation.get("from")
            if not isinstance(source, str):
                raise PatchError(f"operation {number} has no from")
            _set(result, path, copy.deepcopy(resolve_pointer(result, source)), mode="add")
        elif kind == "test":
            if "value" not in operation:
                raise PatchError(f"operation {number} has no value")
            if resolve_pointer(result, path) != operation["value"]:
                raise PatchError(f"test failed at {path}")
        else:
            raise PatchError(f"unknown operation {kind!r}")
    return result


def diff(before, after, pointer: str = "") -> list[dict]:
    """A patch that turns `before` into `after`. Replaces changed subtrees wholesale."""
    if type(before) is not type(after):
        return [{"op": "replace", "path": pointer, "value": copy.deepcopy(after)}]
    if isinstance(before, dict):
        operations = []
        for key in before:
            if key not in after:
                operations.append({"op": "remove", "path": f"{pointer}/{_escape(key)}"})
        for key, value in after.items():
            if key not in before:
                operations.append({"op": "add", "path": f"{pointer}/{_escape(key)}",
                                   "value": copy.deepcopy(value)})
            else:
                operations.extend(diff(before[key], value, f"{pointer}/{_escape(key)}"))
        return operations
    if isinstance(before, list):
        if before == after:
            return []
        return [{"op": "replace", "path": pointer, "value": copy.deepcopy(after)}]
    if before != after:
        return [{"op": "replace", "path": pointer, "value": copy.deepcopy(after)}]
    return []
