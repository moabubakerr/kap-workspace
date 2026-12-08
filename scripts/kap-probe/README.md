# KAP probe

Three checks that the platform-layer design depends on (see `docs/kap-platform-layer.md` §3). Everything runs on the **sandbox** tenant; SCEAI and Economic Affairs are not touched.

| File | What it is |
|---|---|
| `gateway.py` | Logging pass-through to vLLM. KAP's model provider points here; every request and response is written to `logs/gateway.jsonl`. |
| `callback_receiver.py` | Receives KAP job callbacks into `logs/callbacks.jsonl`. `--fail` answers 503 to test retries. |
| `inspect_trace.py` | Prints the gateway log as a readable trace and answers check 2. |
| `run-checks.sh` | Drives the KAP API: `info`, `check1`, `check2`, `check3`, `audit`, `restore`. |

Requirements on the VM: Python 3.8+, bash, curl, jq. No packages to install.

## Before you start

- **A sandbox administrator API token.** In the admin panel, open `sandbox_admin` → **Create API Token**. The script asks for it without echoing and keeps it in `logs/.headers` (mode 600) until `restore`.
- **The vLLM address.** `./run-checks.sh info` prints the current `base_url` of every sandbox provider; the gateway's `--upstream` is that URL's origin (e.g. `http://10.100.14.5:8000`, without `/v1`).
- **Tell the team** that sandbox agents go through the gateway during the test (they keep working; the gateway only forwards).

Copy the folder to the VM, then:

```bash
cd kap-probe
chmod +x run-checks.sh
./run-checks.sh info
```

## Check 1 — can KAP be pointed at the gateway?

Terminal A:
```bash
python3 gateway.py --listen 127.0.0.1:8090 --upstream http://<vllm-origin>
```
Terminal B:
```bash
./run-checks.sh check1
```
It saves the original `base_url`, changes only `base_url` of sandbox `agent_default` to the gateway (the stored API key is kept), and calls `POST /model-providers/{id}/check`.

- **Pass:** `"status": "ok"`, and terminal A prints the check's requests (`GET /v1/models`, then a model probe).
- **`base_url_unreachable`:** KAP cannot reach `127.0.0.1:8090`. Most likely KAP's services run in containers, where `127.0.0.1` is the container itself. Find the Docker bridge address (`ip -4 addr show docker0`, usually `172.17.0.1`), restart the gateway with `--listen 172.17.0.1:8090`, and run `GATEWAY_ORIGIN=http://172.17.0.1:8090 ./run-checks.sh check1`. Do not listen on `0.0.0.0`.
- **`base_url_unauthorized` / `api_key_rejected`:** the gateway is forwarding but vLLM refused the key; check `--upstream`.

## Check 2 — what does KAP send the model?

Gateway still running:
```bash
./run-checks.sh check2
python3 inspect_trace.py --contains "probe-<the reference it printed>"
```

Look for:
1. **The question arrives verbatim.** If `--contains probe-…` finds calls, the `user_prompt` reaches the model word for word, so jobs can be matched to model calls by their text.
2. **Tool calls and results.** You should see `find_indicator`, `get_indicator_value`, `actual_vs_target` as `tool call` lines in replies, and their outputs as `[tool result]` lines in the next request. That is the data for the trace page.
3. **A job or request ID in the headers** (summary at the end). If there is one, correlation is exact.
4. **`requests ask for streaming`.** `[True]` or `[False]` decides how token streaming is built.
5. **Tokens** per call (`usage`). That is the data for cost and model-usage screens.

Save the log (`logs/gateway.jsonl`); it is the reference for writing the trace parser. It contains prompts and data from the sandbox collections, so keep it on the VM.

## Check 3 — do callbacks reach a service on the VM?

Terminal C:
```bash
python3 callback_receiver.py --listen 127.0.0.1:8091
```
Terminal B:
```bash
./run-checks.sh check3
```
- **Pass:** a callback line appears for the job, shortly after `finished_at`. The printed `keys` show what KAP sends.
- **Nothing arrives:** same container issue as check 1; use the bridge address for both the receiver and `CALLBACK_URL`.

Retries: stop the receiver, start it again with `--fail`, run `./run-checks.sh check3` again, wait a few minutes, then `./run-checks.sh audit <job_id>`. Look for repeated callback lines in `logs/callbacks.jsonl` (KAP retries) and `agent_job.delivery_failed` in the audit output.

## Finish

```bash
./run-checks.sh restore     # original base_url back, KAP re-checks it, saved token deleted
```
Stop the gateway and the receiver (Ctrl+C) only after `restore` succeeds, otherwise sandbox agents lose their model.

Send back: the output of the three checks and the summary block of `inspect_trace.py`.
