# Challenge 12

Self-contained: this directory holds the code for this challenge (`workflows.py` and `worker.py` are the same files in every challenge directory).

Workflow code: `challenge12` (workflows.py line 185), `district` (workflows.py line 112), `fuel_sleigh` (workflows.py line 76).
Apps: `station` + `hangar`. Input: `input.json`.

`fuel_sleigh` is registered only when the worker runs with `APP_ID=hangar` and is called from `challenge12` with `app_id='hangar'`. `management.py` is the HTTP management client used to drive the launch: POST /instances (start), GET /instances/ID (status), GET /instances/ID/history, POST /instances/ID/{pause,resume,event,terminate,purge}.

Run: Dapr runtime >= 1.19, `pip install -r ../requirements.txt`, a state store component named `statestore` with actor state enabled (as `dapr init` creates), then `dapr run -f dapr.yaml` (run file not executed through the CLI in preparation; the same worker/sidecar pairs were run separately) or one `APP_ID=<id> python3 worker.py` per app next to its sidecar. Use a fresh instance ID for every run.
