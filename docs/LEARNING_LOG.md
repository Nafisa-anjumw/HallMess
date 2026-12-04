# Learning log (edit dates/hours/links to match what you actually did)

| Date | Time | What I did | Resource | Result |
|------|------|-----------|----------|--------|
| D1 | 1 h | Read Schemathesis docs "Getting started", ran against the demo API | schemathesis.io docs | Found 36 failures on first run |
| D1 | 1.5 h | Investigated HTTP 500 on `GET /bills/0/0/9223372036854775808` | server traceback | SQLite integer overflow + `calendar.monthrange(.., 0)` |
| D2 | 1 h | Added `Field(ge=, le=)` bounds; re-ran | FastAPI docs "Query/Path validation" | 500s gone |
| D2 | 45 min | `false` accepted as float 0.0 | Pydantic docs "Strict mode" | Added `ConfigDict(strict=True)` on StockIn |
| D2 | 1 h | Wrote CI job for Schemathesis | GitHub Actions docs | Job green after fixing server start-up `sleep` |
| D3 | 30 min | Tried ChatGPT-generated explanation of `ST201`, then verified with `st explain ST201` | tool's own help | Official help was more accurate |

## Honest evaluation of resources
- Official docs: best for correctness, weak on "why does my case fail".
- AI assistant: fast for scaffolding, but wrong once about CLI flags (v3 vs v4); I verified with `--help`.
- Video tutorials: skipped - most targeted old Schemathesis versions.

## Viva checklist (be able to explain each)
Why Strategy vs if/elif - how EventBus decouples - why Adapter makes payment testable - how the clock mock tests the cutoff -
what Schemathesis found - how coverage gate works in CI - what the merge conflict was.
