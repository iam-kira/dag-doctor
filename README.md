# dag-doctor

An **MCP server that triages data-pipeline failures**. An agent (any MCP client) can
call it to list failed Airflow-style tasks, read a task's log, and get a **diagnosis +
suggested fix** — the kind of first-responder tooling you build to put an LLM to work
on real operational pain.

It ships with sample failure data, so it runs with **no Airflow and no API key**.

## Why it's built this way
- **The brain is pure and tested.** `dag_doctor/triage.py` is dependency-free and
  deterministic, so it's unit-tested and **gated in CI by an eval harness**
  (`evals/run_eval.py` scores it against a golden set and fails the build below
  threshold). The MCP server is a thin shell over it.
- **Honest about scope.** The baseline is rule-based signature matching over logs — no
  model required. An LLM pass can later enrich the suggestion; the project stands on its
  own without one.

## Run it
```bash
pip install -r requirements.txt
pytest -q                      # unit tests
python evals/run_eval.py       # eval gate (accuracy vs the golden set)
python -m dag_doctor.server    # start the MCP server (stdio)
```
Use your own data with `DAG_DOCTOR_DATA=/path/to/runs.json` (same shape as `data/sample_runs.json`).

## Tools exposed
| Tool | Does |
|---|---|
| `list_failed_tasks` | every failed task across known runs |
| `get_task_log` | raw log for one task instance |
| `diagnose_task` | category + confidence + suggested fix + evidence |

## Reading order (to understand it end to end)
1. `dag_doctor/triage.py` — the classification logic (**start here**)
2. `tests/test_triage.py` + `evals/golden.jsonl` — how it's verified
3. `dag_doctor/server.py` — how that logic is exposed as MCP tools
4. `.github/workflows/ci.yml` — how the eval gates every push
