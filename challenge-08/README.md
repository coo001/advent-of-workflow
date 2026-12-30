# Challenge 08

Self-contained: this directory holds the code for this challenge (`workflows.py` and `worker.py` are the same files in every challenge directory).

Workflow code: `challenge08` (workflows.py line 145), `stage` (workflows.py line 57).
Apps: `station`. Input: `input.json`.

API: `management.py` (stdlib HTTP server on 127.0.0.1:18088): POST /instances (async start, returns instance ID and status URL), GET /instances/ID, GET /instances/ID/history, POST /instances/ID/{pause,resume,terminate,event,purge,rerun}. Rerun calls the SDK client method `rerun_workflow_from_event` (dapr SDK >= 1.19). Start it with `DAPR_GRPC_PORT=<station sidecar gRPC port> python3 management.py`.

Run: Dapr runtime >= 1.19, `pip install -r ../requirements.txt`, a state store component named `statestore` with actor state enabled (as `dapr init` creates), then `dapr run -f dapr.yaml` (run file not executed through the CLI in preparation; the same worker/sidecar pairs were run separately) or one `APP_ID=<id> python3 worker.py` per app next to its sidecar. Use a fresh instance ID for every run.
