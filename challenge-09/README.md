# Challenge 09

Self-contained: this directory holds the code for this challenge (`workflows.py` and `worker.py` are the same files in every challenge directory).

Workflow code: `route_v1` (workflows.py line 154), `route_v2` (workflows.py line 164), `region_v2` (workflows.py line 159), `plan_region` (workflows.py line 61), `check_airspace` (workflows.py line 62).
Apps: `station`. Input: `input.json`.

Order: start `route_v1` with ENABLE_V2 unset and leave it waiting for `dispatch`; restart only the worker with ENABLE_V2=1; start `route_v2` by its exact name; dispatch both. `check-airspace` is `check_airspace`.

Run: Dapr runtime >= 1.19, `pip install -r ../requirements.txt`, a state store component named `statestore` with actor state enabled (as `dapr init` creates), then `dapr run -f dapr.yaml` (run file not executed through the CLI in preparation; the same worker/sidecar pairs were run separately) or one `APP_ID=<id> python3 worker.py` per app next to its sidecar. Use a fresh instance ID for every run.
