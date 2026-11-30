# Metric Definition Agent

## Project overview
- ADK (Google Agent Development Kit) agents with Gemini on Vertex AI, plus a dbt MetricFlow project (`semantic-layer/`).
- Read `README.md` for the layout and `doc/development-plan.md` for phases and scope.
- Layout follows `gemini-enterprise-agents-2`: one deployable agent per folder under `agents/` (`agent.py` with `root_agent`, `requirements.txt`), shared tools in `tools/`, documentation in `doc/`.

## Build and test commands
```bash
uv sync --python 3.12
uv run pytest -vv
uv run pytest -vv -k <test_keyword>
cd semantic-layer && uv run dbt parse --profiles-dir .
```
- Activate the existing `.venv` before running tests. Install packages only when necessary, and only inside the environment.

## Code style guidelines
- Use the idiomatic approaches as of today.
- Keep the code simple. Never over-engineer.
- Avoid excessive defensive programming.
- Avoid leading underscores in names unless there is a public counterpart with the same name.
- Be concise. Keep the README minimal. No emojis.
- Model IDs come only from `GEMINI_*_MODEL` environment variables, never from source.

## Testing instructions
- `tests/01_unit` for isolated units, `tests/02_integration` for processes with external connections, `tests/03_eval` for agent evaluations.
- Add tests for the main building blocks you create, and design them so adding cases is simple.
- On integration tests, avoid mocking database responses; decouple the data-retrieval functions instead.

## Security considerations
- The repository is public. Never commit Confluence content, internal quotes, secrets or `.env`; the real formula examples stay in the gitignored `tests/fixtures/formula_examples.local.yaml`.
- Warehouse access is read-only; the consumer agent has no raw SQL access.
