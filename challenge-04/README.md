# Challenge 04

Self-contained: this directory holds the code for this challenge (`workflows.py` and `worker.py` are the same files in every challenge directory).

Workflow code: `challenge04` (workflows.py line 102), `read_telemetry` (workflows.py line 26).
Apps: `station`. Input: `input.json`.

Run: Dapr runtime >= 1.19, `pip install -r ../requirements.txt`, a state store component named `statestore` with actor state enabled (as `dapr init` creates), then `dapr run -f dapr.yaml` (run file not executed through the CLI in preparation; the same worker/sidecar pairs were run separately) or one `APP_ID=<id> python3 worker.py` per app next to its sidecar. Use a fresh instance ID for every run.
