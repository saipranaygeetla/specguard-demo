import json

from app.explain import explain

FINDINGS = [{"rule": "missing-auth", "severity": "high",
             "endpoint": "GET /users", "message": "Authentication is not required."}]


def test_valid_reply_is_added():
    reply = json.dumps([{"id": 0, "explanation": "why", "suggested_fix": "fix"}])
    out, status = explain(FINDINGS, ask=lambda prompt: reply)
    assert status == "ok" and out[0]["explanation"] == "why"
    assert out[0]["severity"] == "high"


def test_bad_replies_keep_findings():
    wrong_id = json.dumps([{"id": 7, "explanation": "x", "suggested_fix": "y"}])
    for reply in ("not json", "[]", wrong_id):
        out, status = explain(FINDINGS, ask=lambda prompt: reply)
        assert status == "unavailable" and len(out) == 1
        assert "explanation" not in out[0]
