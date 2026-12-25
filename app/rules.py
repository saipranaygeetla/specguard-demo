"""Rule checks. Plain Python: same input always gives the same findings."""

METHODS = {"get", "put", "post", "delete", "patch", "head", "options", "trace"}


def resolve(spec, node):
    """Follow local references such as #/components/schemas/User."""
    seen = set()
    while isinstance(node, dict) and str(node.get("$ref", "")).startswith("#/"):
        ref = node["$ref"]
        if ref in seen:
            return {}
        seen.add(ref)
        node = spec
        for part in ref[2:].split("/"):
            part = part.replace("~1", "/").replace("~0", "~")
            node = node.get(part, {}) if isinstance(node, dict) else {}
    return node if isinstance(node, dict) else {}


def operations(spec):
    for path, item in (spec.get("paths") or {}).items():
        item = resolve(spec, item)
        for method, op in item.items():
            if method in METHODS and isinstance(op, dict):
                yield path, method, item, op


def finding(rule, severity, path, method, message):
    return {"rule": rule, "severity": severity,
            "endpoint": f"{method.upper()} {path}", "message": message}


def check_auth(spec):
    results = []
    for path, method, _, op in operations(spec):
        security = op.get("security", spec.get("security"))
        # An empty list, or an empty {} option, allows anonymous calls
        if not security or {} in security:
            results.append(finding("missing-auth", "high", path, method,
                                   "Authentication is not required."))
    return results


def check_rate_limit(spec):
    return [finding("missing-429", "medium", path, method,
                    "No 429 (Too Many Requests) response is documented.")
            for path, method, _, op in operations(spec)
            if "429" not in {str(code) for code in (op.get("responses") or {})}]


def check_string_limits(spec):
    """Checks parameters and top-level JSON body fields."""
    results = []
    for path, method, item, op in operations(spec):
        inputs = {}
        for raw in (item.get("parameters") or []) + (op.get("parameters") or []):
            p = resolve(spec, raw)
            inputs[p.get("name")] = p.get("schema")
        content = resolve(spec, op.get("requestBody")).get("content") or {}
        body = resolve(spec, (content.get("application/json") or {}).get("schema"))
        inputs.update(body.get("properties") or {})
        for name, raw in inputs.items():
            s = resolve(spec, raw)
            if s.get("type") == "string" and not {"maxLength", "enum", "format"} & s.keys():
                results.append(finding("unbounded-string", "low", path, method,
                                       f"String input '{name}' has no maxLength."))
    return results


def run_checks(spec):
    return check_auth(spec) + check_rate_limit(spec) + check_string_limits(spec)
