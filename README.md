# json-patch-rfc6902

JSON Patch and JSON Pointer, with the escaping rules that are easy to get wrong: `~1` for a slash, `~0` for a tilde, and `-` for the end of an array. Operations are add, remove, replace, move, copy and test, plus a `diff` that produces a patch between two documents.

## Layout

```
jsonpatchlite/patch.py   apply_patch, diff, resolve_pointer, PatchError
tests/test_patch.py       9 tests
demo.py                   the run below
```

## Run it

```
pip install -r requirements.txt
python demo.py
python -m pytest -q
```

## Real output

`python demo.py`:

```
patch:
  {"op": "replace", "path": "/replicas", "value": 4}
  {"op": "add", "path": "/limits/cpu", "value": "1"}
  {"op": "add", "path": "/tags/-", "value": "canary"}
  {"op": "remove", "path": "/limits/memory"}
  {"op": "move", "from": "/service", "path": "/name"}
  {"op": "test", "path": "/replicas", "value": 4}

result:
{
  "limits": {
    "cpu": "1"
  },
  "name": "ranker",
  "replicas": 4,
  "tags": [
    "api",
    "internal",
    "canary"
  ]
}

original document unchanged: True
a failing test stops the patch: test failed at /replicas

diff from the result to a target document:
  {"op": "replace", "path": "/replicas", "value": 3}
  {"op": "add", "path": "/owner", "value": "ml-platform"}

applying it reproduces the target: True
```

`python -m pytest -q`:

```
.........                                                                [100%]
9 passed in 0.01s
```

## What the numbers say

- A six-operation patch (replace, add, append with `-`, remove, move, test) produces the expected document, and the original is untouched because the patch runs on a deep copy.
- A failing `test` stops the patch with `test failed at /replicas` instead of half-applying the rest.
- `diff` from the patched document to a target produced two operations, a replace and an add, and applying them reproduces the target exactly.
- `copy` deep-copies: mutating the copied list in the result leaves the source list alone.

## Limits

- `diff` replaces a changed list wholesale. It is correct, not minimal: two lists that differ in one element produce a whole-array replace rather than an indexed add.
- `move` does not check that the destination is inside the source. RFC 6902 calls that an error; here it will do something surprising instead of refusing.
- A patch that fails partway leaves the working copy modified, but the document you passed in is never touched.
- Array indexes are integers only, with no support for negative indexes from the end.
- `test` compares with Python `==`, so `1` and `true` are equal, which JSON does not consider the same value.
