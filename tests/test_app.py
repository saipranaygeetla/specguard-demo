from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def upload(data):
    return client.post("/review", files={"file": ("spec.yaml", data)})


def test_finds_planted_defects():
    res = upload(Path("samples/bad.yaml").read_bytes())
    assert res.status_code == 200
    assert {f["rule"] for f in res.json()["findings"]} == {
        "missing-auth", "missing-429", "unbounded-string"}


def test_clean_spec_has_no_findings():
    spec = b"""
openapi: 3.0.3
security: [{key: []}]
paths:
  /ping:
    get:
      responses: {"200": {description: ok}, "429": {description: slow down}}
"""
    assert upload(spec).json()["total"] == 0


def test_rejects_non_openapi_file():
    assert upload(b"hello").status_code == 400
