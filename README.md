# SpecGuard

Reviews OpenAPI 3.x specs for security and design issues and detects breaking changes between versions. Rules make the decisions; Gemini only explains them.

## Features
- **Rule checks:** missing authentication (high), no documented 429 response (medium), strings without `maxLength` (low)
- **Breaking changes:** removed endpoints, newly required inputs, changed request types
- **CI gate:** fails a pull request on high findings or breaking changes in `api/openapi.yaml`
- **AI explanations (optional):** Gemini explains findings and drafts fixes; Apigee policy names come from a fixed mapping

## Run it
Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/Scripts/activate   # Git Bash; on Mac/Linux use .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs. `POST /review` checks one spec and `POST /compare` compares two. Sample files are in `samples/`.

For AI explanations, set `GEMINI_API_KEY` (and optionally `GEMINI_MODEL`), then call `/review` with `explain=true`. Endpoint names and finding messages are sent to Google.

## Design decisions
- Results are repeatable: the model cannot add, remove or re-rate findings.
- Invalid or failed AI replies are discarded and the findings are still returned.
- The CI gate does not call the model.

## Limitations
- Response changes, removed request fields and nested fields are not compared.
- String checks cover parameters and top-level JSON body fields only.
- AI-suggested fixes are not verified.
- A missing 429 response does not prove the gateway has no rate limit.
