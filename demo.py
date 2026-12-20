"""Apply a patch, show the result, then generate a patch by diffing two documents."""
import json

from jsonpatchlite import PatchError, apply_patch, diff

document = {
    "service": "ranker",
    "replicas": 2,
    "limits": {"cpu": "500m", "memory": "1Gi"},
    "tags": ["api", "internal"],
}

patch = [
    {"op": "replace", "path": "/replicas", "value": 4},
    {"op": "add", "path": "/limits/cpu", "value": "1"},
    {"op": "add", "path": "/tags/-", "value": "canary"},
    {"op": "remove", "path": "/limits/memory"},
    {"op": "move", "from": "/service", "path": "/name"},
    {"op": "test", "path": "/replicas", "value": 4},
]

updated = apply_patch(document, patch)
print("patch:")
for operation in patch:
    print("  " + json.dumps(operation))
print()
print("result:")
print(json.dumps(updated, indent=2, sort_keys=True))
print()
print("original document unchanged:", document["replicas"] == 2 and "name" not in document)

try:
    apply_patch(document, [{"op": "test", "path": "/replicas", "value": 9}])
except PatchError as exc:
    print(f"a failing test stops the patch: {exc}")

print()
target = {
    "name": "ranker",
    "replicas": 3,
    "limits": {"cpu": "1"},
    "tags": ["api", "internal", "canary"],
    "owner": "ml-platform",
}
generated = diff(updated, target)
print("diff from the result to a target document:")
for operation in generated:
    print("  " + json.dumps(operation))
print()
print("applying it reproduces the target:", apply_patch(updated, generated) == target)
