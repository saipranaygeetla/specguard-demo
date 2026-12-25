import yaml
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool

from app.diff import compare
from app.explain import explain as add_explanations
from app.rules import run_checks

app = FastAPI(title="SpecGuard")
MAX_BYTES = 1_000_000


async def load_spec(file: UploadFile):
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File is larger than 1 MB.")
    try:
        spec = yaml.safe_load(data.decode("utf-8"))  # also reads JSON
    except (UnicodeDecodeError, yaml.YAMLError):
        raise HTTPException(400, "Not a valid YAML or JSON file.")
    if (not isinstance(spec, dict) or not str(spec.get("openapi", "")).startswith("3.")
            or not isinstance(spec.get("paths"), dict)):
        raise HTTPException(400, "Expected an OpenAPI 3.x file with paths.")
    return spec


@app.post("/review")
async def review(file: UploadFile, explain: bool = False):
    spec = await load_spec(file)
    try:
        findings = run_checks(spec)
    except (AttributeError, TypeError):
        raise HTTPException(400, "The spec has an invalid structure.")
    result = {"total": len(findings), "findings": findings}
    if explain:
        result["findings"], result["ai_status"] = await run_in_threadpool(
            add_explanations, findings)
    return result


@app.post("/compare")
async def compare_specs(old: UploadFile, new: UploadFile):
    old_spec, new_spec = await load_spec(old), await load_spec(new)
    try:
        changes = compare(old_spec, new_spec)
    except (AttributeError, TypeError):
        raise HTTPException(400, "A spec has an invalid structure.")
    return {"breaking": bool(changes), "changes": changes}
