"""Breaking changes between two versions of a spec."""
import re

from app.rules import operations, resolve


def endpoints(spec):
    # /users/{id} and /users/{userId} are the same endpoint to a client
    return {(method, re.sub(r"\{[^}]*\}", "{}", path)): (path, item, op)
            for path, method, item, op in operations(spec)}


def inputs(spec, item, op):
    """Map of input name to (required, type): parameters and top-level JSON body."""
    params = {}
    for raw in (item.get("parameters") or []) + (op.get("parameters") or []):
        p = resolve(spec, raw)
        if p.get("in") != "path":
            params[(p.get("in"), p.get("name"))] = p  # operation level wins
    found = {f"{where} '{name}'": (bool(p.get("required")),
                                   resolve(spec, p.get("schema")).get("type"))
             for (where, name), p in params.items()}

    content = resolve(spec, op.get("requestBody")).get("content") or {}
    body = resolve(spec, (content.get("application/json") or {}).get("schema"))
    required = set(body.get("required") or [])
    for name, schema in (body.get("properties") or {}).items():
        found[f"body field '{name}'"] = (name in required,
                                         resolve(spec, schema).get("type"))
    return found


def compare(old, new):
    changes = []
    new_endpoints = endpoints(new)
    for key, (path, item, op) in endpoints(old).items():
        name = f"{key[0].upper()} {path}"

        def add(rule, message):
            changes.append({"rule": rule, "endpoint": name, "message": message})

        if key not in new_endpoints:
            add("removed-endpoint", "Endpoint was removed.")
            continue
        before = inputs(old, item, op)
        after = inputs(new, *new_endpoints[key][1:])
        for field, (required, kind) in after.items():
            was_required, old_kind = before.get(field, (False, None))
            if required and not was_required:
                add("new-required-input", f"{field} is now required.")
            if field in before and old_kind != kind:
                add("changed-type", f"{field} changed from {old_kind} to {kind}.")
    return changes
