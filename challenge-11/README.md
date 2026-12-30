# Challenge 11

Self-contained: this directory holds the code for this challenge (`workflows.py` and `worker.py` are the same files in every challenge directory).

Workflow code: `challenge11` (workflows.py line 177), `paint` (workflows.py line 70), `quality_check` (workflows.py line 74).
Apps: `station` + `southern-workshop`. Input: `input.json`.

`paint` and `quality_check` are registered only when the worker runs with `APP_ID=southern-workshop` (see `worker.py`) and are called from `challenge11` with `app_id='southern-workshop'`.

Run: Dapr runtime >= 1.19, `pip install -r ../requirements.txt`, a state store component named `statestore` with actor state enabled (as `dapr init` creates), then `dapr run -f dapr.yaml` (run file not executed through the CLI in preparation; the same worker/sidecar pairs were run separately) or one `APP_ID=<id> python3 worker.py` per app next to its sidecar. Use a fresh instance ID for every run.
