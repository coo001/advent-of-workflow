# Advent of Workflow 2026: Python workflows

Python implementations of the twelve Advent of Workflow challenges on Dapr Workflow (Dapr runtime >= 1.19, `dapr` Python SDK 1.19.1). Written with an AI coding agent, which the event rules allow.

One directory per challenge (`challenge-01/` ... `challenge-12/`). Each directory is self-contained: `workflows.py`, `worker.py`, `input.json`, a run file `dapr.yaml` and a README naming the workflow functions. Challenge 8 and 12 add `management.py` (HTTP management client); challenge 10 adds `config/workflow.yaml` (concurrency limit).

`workflows.py` and `worker.py` are identical in every directory; the challenge README lists which functions belong to that challenge. Attempt counters use the Dapr state API (component `statestore`, as created by `dapr init`).

`tests/` holds contract tests that use a test double, not Dapr: `python3 -m unittest discover -s tests` (needs the pip requirements).
