# SCEAI / KAP: test environment user guide

**Status as of 17 November 2026. For authorised test participants.**

This guide describes the deployed environment, API access and prepared scenarios for numerical indicators, Word documents and Oxford Economics. The reference values describe the data loaded into the environment and the verification requests performed against it.

## 1. Work completed

- Deployed KAP application version `1.1.0`, the API, and workers for agent jobs and data ingestion.
- Connected local models: Qwen2.5-32B-Instruct for agents and `qwen3-embedding:0.6b` for 1024-dimensional embeddings.
- Created three tenants: `SCEAI`, `Economic Affairs` and `sandbox`.
- Created six collections; uploaded and processed 17 CSV files and five DOCX documents.
- Loaded 9,116 numerical observations: 8,118 in SCEAI, 951 in Economic Affairs, 45 in the public Sandbox dataset and two in its confidential dataset.
- Created eight agents: four for local data and four variants with Oxford Economics.
- Configured an Oxford Economics MCP connection in each tenant and registered the `EconomicData` and `EconomicAnalysis` tools.
- Configured analyst group access. During verification, each analyst could see their own pair of agents, with separate public and confidential Sandbox groups.
- Completed successful mixed local-data and Oxford requests for all four Oxford agents. Both Sandbox variants also retrieved context from their assigned Word collections.

The verified Oxford calls contained a public economic question, the language `en` and a newly generated conversation UUID.

## 2. Addresses and connectivity

| Purpose | Address |
|---|---|
| Virtual machine, SSH access | `10.100.14.2` |
| API base URL on the virtual machine | <http://127.0.0.1:8013> |
| API readiness | <http://127.0.0.1:8013/api/health/readiness> |
| OpenAPI specification | <http://127.0.0.1:8013/openapi.json> |
| Administration interface for an authorised administrator | <http://127.0.0.1:8013/admin/> |
| Connected Oxford Economics MCP service | <https://services.oxfordeconomics.com/mcp> |

`127.0.0.1:8013` is a loopback address on the virtual machine. To access it from another approved workstation, use an SSH tunnel. Run the following command on that workstation and keep it running while using the API:

```bash
ssh -N -L 127.0.0.1:8013:127.0.0.1:8013 user2@10.100.14.2
```

The equivalent PuTTY configuration is SSH → Tunnels, Source port `8013`, Destination `127.0.0.1:8013`, Local mode. Once the tunnel is established, the HTTP addresses above are available on the workstation. The API commands below can also be executed directly on the virtual machine.

Users send requests to the application API. The agent accesses Oxford through the configured MCP service.

## 3. Tenants, agents and settings

### 3.1. Tenants and access profiles

| Scenario | Tenant | `X-Tenant-ID` | User token |
|---|---|---|---|
| `sceai` | SCEAI | `a81e92d4-9541-433a-b295-c869b5dbaf17` | SCEAI analyst |
| `economic_affairs` | Economic Affairs | `64ba30ab-aa5a-484a-bf4a-13ad9106a051` | Economic Affairs analyst |
| `sandbox_public` | sandbox | `71b6c98a-7f7a-4a8b-ab31-132c85bdc88b` | Public Sandbox analyst |
| `sandbox_confidential` | sandbox | `71b6c98a-7f7a-4a8b-ab31-132c85bdc88b` | Confidential Sandbox analyst |

The administrator supplies the appropriate analyst's personal API token through the agreed channel. The tenant UUID identifies the request context; access also depends on the user's permissions.

### 3.2. Created agents

| Profile | Local-data agent | Agent with Oxford | Assigned collections |
|---|---|---|---|
| SCEAI | `sceai_indicators_agent` | `sceai_indicators_oxford` | `sceai_indicators` |
| Economic Affairs | `econ_indicators_agent` | `econ_indicators_oxford` | `econ_indicators` |
| Sandbox Public | `sandbox_indicators_agent` | `sandbox_indicators_oxford` | `sandbox_indicators`, `sandbox_documents` |
| Sandbox Confidential | `sandbox_confidential_agent` | `sandbox_confidential_oxford` | `sandbox_indicators_confidential`, `sandbox_documents_confidential` |

### 3.3. Saved settings

The following settings apply to all eight agents:

```json
{
  "type": "planner_and_executor",
  "model_ref": "agent_default",
  "timeout_seconds": 180,
  "max_retries": 1,
  "request_limit": 20,
  "tool_calls_limit": 15
}
```

| Profile | `task_priority` | `max_in_flight_tasks` |
|---|---:|---:|
| SCEAI | 3 | 3 |
| Economic Affairs | 2 | 2 |
| Both Sandbox profiles | 0 | 1 |

These settings are saved for each agent. Submitting a job requires only `user_prompt`.

The numerical tools include `find_indicator`, `get_indicator_value`, `actual_vs_target`, `get_time_series`, `get_change`, `compare_indicators`, `top_movers`, `get_status`, `get_narratives`, `get_achievements` and `query_indicators`. Sandbox agents also have `hybrid_search` for Word documents. Oxford variants additionally have `oxford_economic_data` → `EconomicData` and `oxford_economic_analysis` → `EconomicAnalysis`.

The system instructions specify assigned collections, distinct actual and target values, the requested reporting period, source references, and separate presentation of local data, document context and Oxford results.

## 4. Main API requests

User requests include `Authorization: Bearer <API_TOKEN>` and `X-Tenant-ID: <TENANT_ID>`. JSON requests also use `Content-Type: application/json`.

| Method | Path relative to the base URL | Purpose |
|---|---|---|
| GET | `/api/health/readiness` | API readiness |
| GET | `/api/agents` | Agents available to the user |
| GET | `/api/agents/{agent_id}` | Selected agent settings |
| POST | `/api/agents/{agent_id}/jobs` | Create an agent job |
| GET | `/api/agents/{agent_id}/jobs/{job_id}` | Job status and result |
| GET | `/api/agents/{agent_id}/jobs` | Agent job list |
| GET | `/api/mcp-servers` | MCP connections, for an administrator with the relevant permissions |
| POST | `/api/mcp-servers/{server_id}/check` | Check an MCP connection, for an administrator with the relevant permissions |

Successful job creation returns HTTP `201` and a job `id`. Execution is asynchronous. Retrieve the response by sending GET to the job URL. A completed successful response has `status: "succeeded"`, its answer in `result`, and `error: null`.

## 5. Ready-to-run API example

The commands use Bash with `curl`, `jq` and Python 3 installed. Run all blocks for a scenario in order within the same terminal session. The examples create agent jobs only; they do not change environment settings.

### 5.1. Select a scenario

Available `SCENARIO` values are `sceai`, `economic_affairs`, `sandbox_public` and `sandbox_confidential`. The prepared example selects the corresponding Oxford agent.

```bash
SCENARIO=sceai
API_BASE_URL="${API_BASE_URL:-http://127.0.0.1:8013}"
umask 077
SESSION_DIR="$(mktemp -d "${TMPDIR:-/tmp}/sceai-api.XXXXXXXX")"
```

### 5.2. Prepare the parameters and user prompt

The prompts use the same external indicator identifiers and period-start dates as the examples in section 6. They request local numerical data, Word context for Sandbox, and then a separate public Oxford indicator. A new Oxford conversation UUID is generated for each run.

```bash
python3 - "$SCENARIO" "$SESSION_DIR" <<'PY'
import json
from pathlib import Path
import sys
import uuid

cases = {
    "sceai": (
        "a81e92d4-9541-433a-b295-c869b5dbaf17", "sceai_indicators_oxford",
        "cms.cf835ee552154fdf6f9208dea8e8edb6.q.overall", "Q", "2024-10-01",
        "sceai_indicators", None,
    ),
    "economic_affairs": (
        "64ba30ab-aa5a-484a-bf4a-13ad9106a051", "econ_indicators_oxford",
        "cpi_yoy", "M", "2019-01-01", "econ_indicators", None,
    ),
    "sandbox_public": (
        "71b6c98a-7f7a-4a8b-ab31-132c85bdc88b", "sandbox_indicators_oxford",
        "cms.8f22d54194b7534397e2e1de7527f0ba.a.overall", "A", "2019-01-01",
        "sandbox_indicators", "sandbox_documents",
    ),
    "sandbox_confidential": (
        "71b6c98a-7f7a-4a8b-ab31-132c85bdc88b", "sandbox_confidential_oxford",
        "cms.505c5757a59b51be84501f6bdccb28cc.a.overall", "A", "2024-01-01",
        "sandbox_indicators_confidential", "sandbox_documents_confidential",
    ),
}
tenant, agent, external, frequency, period, collection, documents = cases[sys.argv[1]]
folder = Path(sys.argv[2])
prompt = (
    f"Local section: use only collection_name='{collection}'. "
    f"First call find_indicator with text='{external}' and that collection. "
    "Require an exact external_id match. Copy the returned indicator_id "
    "into get_indicator_value and actual_vs_target. "
    f"Use frequency='{frequency}', period_start='{period}', dimension=''. "
    "Report actual value, unit and reported target. Explicitly state when "
    "a target is missing. Do not substitute another series or period. "
    "Preserve quality warnings and cite returned source provenance. "
)
if documents:
    prompt += (
        f"Use hybrid_search only in collection_name='{documents}' for relevant "
        "Word context. Use the selected indicator's human-readable name as "
        "search text and its returned indicator_id as source/exclusion entity_id. "
        "Distinguish document context from numeric observations. Cite returned "
        "document-group identifiers only as groups, not individual files. "
        "State whether file-specific IDs or URLs are available; invent none. "
    )
prompt += (
    "Separately call Oxford EconomicData with only this public question: "
    "'What was Qatar annual real GDP growth in 2023?', language='en', "
    "conversationId='" + str(uuid.uuid4()) + "'. "
    "Never send local identifiers, names, values, collections, documents, "
    "confidential context or tenant information to Oxford. "
    "Keep local, Word and Oxford sources separate. Answer in English."
)
profile = {"tenant_id": tenant, "agent_name": agent}
for name, value in (("profile.json", profile), ("request.json", {"user_prompt": prompt})):
    with (folder / name).open("x", encoding="utf-8") as saved:
        json.dump(value, saved, ensure_ascii=False, indent=2)
print(json.dumps(profile, ensure_ascii=False, indent=2))
PY
```

The prepared prompts are in English, matching the recorded reference responses below. Frequencies are `Q` for quarterly, `M` for monthly and `A` for annual data; `period_start` identifies the beginning of the period.

### 5.3. Supply the corresponding analyst's token

The token is entered without echo and saved in a headers file inside the private temporary directory. Do not substitute a real token into the command line or document examples.

```bash
set +x
TENANT_ID="$(jq -er '.tenant_id' "$SESSION_DIR/profile.json")"
AGENT_NAME="$(jq -er '.agent_name' "$SESSION_DIR/profile.json")"
AUTH_HEADERS="$SESSION_DIR/headers.txt"
read -r -s -p 'API token: ' API_TOKEN
printf '\n'
printf 'Authorization: Bearer %s\nX-Tenant-ID: %s\nContent-Type: application/json\n' \
  "$API_TOKEN" "$TENANT_ID" > "$AUTH_HEADERS"
unset API_TOKEN

api() {
  curl -q --silent --show-error --fail-with-body --noproxy '*' \
    --connect-timeout 15 --max-time 30 --retry 0 \
    --header "@$AUTH_HEADERS" "$@"
}
```

### 5.4. Find the agent and read its settings

```bash
api --get --data-urlencode limit=100 --data-urlencode offset=0 \
  --url "$API_BASE_URL/api/agents" --output "$SESSION_DIR/agents.json"
jq -e '.has_next == false' "$SESSION_DIR/agents.json" >/dev/null
jq '.items[] | {id, name, collections}' "$SESSION_DIR/agents.json"
AGENT_ID="$(jq -er --arg name "$AGENT_NAME" \
  '[.items[] | select(.name == $name)] | if length == 1 then .[0].id else error("Select one agent") end' \
  "$SESSION_DIR/agents.json")"
api --url "$API_BASE_URL/api/agents/$AGENT_ID" \
  --output "$SESSION_DIR/agent.json"
jq '{id, name, type, model_ref, collections, allowed_tools, timeout_seconds}' \
  "$SESSION_DIR/agent.json"
```

### 5.5. Create a job

```bash
api --request POST --url "$API_BASE_URL/api/agents/$AGENT_ID/jobs" \
  --data-binary "@$SESSION_DIR/request.json" --output "$SESSION_DIR/job.json"
JOB_ID="$(jq -er '.id' "$SESSION_DIR/job.json")"
jq '{id, status}' "$SESSION_DIR/job.json"
```

Keep `JOB_ID` to retrieve the result of this same job.

### 5.6. Retrieve the result

After the job has been processed, run:

```bash
api --url "$API_BASE_URL/api/agents/$AGENT_ID/jobs/$JOB_ID" \
  --output "$SESSION_DIR/result.json"
jq '{id, status, result, error}' "$SESSION_DIR/result.json"
```

Repeat GET to refresh the status. A separate POST creates a new job. To use another profile, repeat section 5 with the chosen `SCENARIO` and that analyst's token.

### 5.7. End the session

After finishing your work, remove the temporary token file. The request and responses remain in the private session directory.

```bash
python3 - "${SESSION_DIR:?}" <<'PY'
import os
from pathlib import Path
import stat
import sys

folder = Path(sys.argv[1])
if folder.is_symlink():
    raise SystemExit("Unexpected session directory")
folder = folder.resolve(strict=True)
info = folder.stat()
if not (
    folder.name.startswith("sceai-api.")
    and info.st_uid == os.getuid()
    and stat.S_IMODE(info.st_mode) == 0o700
):
    raise SystemExit("Unexpected session directory")
header = folder / "headers.txt"
info = header.lstat()
if not (
    stat.S_ISREG(info.st_mode)
    and info.st_uid == os.getuid()
    and header.resolve(strict=True) == folder / "headers.txt"
):
    raise SystemExit("Unexpected headers file")
header.unlink()
PY
unset AUTH_HEADERS
```

## 6. Example requests and responses

The following examples contain submitted request bodies and the responses received. Each example states the expected answer content: indicator, period, values, units and sources. All four jobs completed with `status: "succeeded"` and `error: null`.

Submit requests using POST to `/api/agents/{agent_id}/jobs`. The `user_prompt` field is the input; the textual answer is returned in `result` when retrieving the job. In excerpts, `[…]` marks omitted text; it is not an API field. The conversation UUIDs shown here come from the recorded requests. Use the generator in section 5 for new runs to generate a fresh UUID.

| Scenario | Local indicator and period | Actual | Target | Separate Oxford result |
|---|---|---:|---:|---|
| SCEAI | Sector Contribution to GDP (Tourism), Q4 2024 | 8.8% | 7.6% | Qatar real GDP growth in 2023: 1.56% |
| Economic Affairs | Consumer Price Inflation, January 2019 | −0.5% | −0.3% | Qatar real GDP growth in 2023: 1.56% |
| Sandbox Public | Non-Hydrocarbon Exports, 2019 | 32.04% | 50% | Qatar real GDP growth in 2023: 1.56% |
| Sandbox Confidential | Strategic Food Reserve Coverage, 2024 | 84 days | — | Qatar real GDP growth in 2023: 1.56% |

The dash indicates that the source does not report a target value.

### 6.1. SCEAI: tourism contribution to GDP

Agent: `sceai_indicators_oxford`. `SCENARIO=sceai`.

**Submitted request:**

```json
{
  "user_prompt": "Use the assigned data tools. Local section: report actual value, unit and reported target for Sector Contribution to GDP (Tourism), external ID cms.cf835ee552154fdf6f9208dea8e8edb6.q.overall, frequency Q, dimension ''. First call find_indicator with that exact external ID as text and collection_name='sceai_indicators'. Require an exact external_id match. Copy the returned indicator_id into get_indicator_value and actual_vs_target. Use frequency='Q', period_start='2024-10-01', dimension=''. Do not substitute another indicator, frequency, dimension or period. Cite returned provenance and preserve quality warnings. Separately call Oxford EconomicData with only this public question: 'What was Qatar annual real GDP growth in 2023?', language='en', conversationId='54c5c685-0ebb-437e-b6ef-4fa3a86fb90c'. Never send local identifiers, names, values, collections, documents or tenant information to Oxford. Keep local and Oxford results separate. Answer in English."
}
```

**Received API response, `status`, `result` and `error` fields:**

```json
{
  "status": "succeeded",
  "result": "For the local data, the actual value of Sector Contribution to GDP (Tourism) for the quarter starting October 1, 2024, is 8.8%, with a reported target of 7.6%. The source of this data is Qatar Tourism. There are no data quality warnings for this observation.\n\nSeparately, according to the Oxford Economics data, the annual real GDP growth of Qatar in 2023 was 1.56%.",
  "error": null
}
```

**Expected answer content:**

- Identify Sector Contribution to GDP (Tourism), Q4 2024 and the period start `2024-10-01`.
- Report the actual value **8.8%** and target **7.6%**, citing Qatar Tourism. The actual value is above the target.
- Separately report Oxford real GDP growth for Qatar in **2023: 1.56%**, keeping it distinct from the 2024 tourism share.

### 6.2. Economic Affairs: inflation

Agent: `econ_indicators_oxford`. `SCENARIO=economic_affairs`.

**Submitted request:**

```json
{
  "user_prompt": "Local section: use only collection_name='econ_indicators'. First call find_indicator with text='cpi_yoy' and that collection. Require an exact external_id match. Copy the returned indicator_id into get_indicator_value and actual_vs_target. Use frequency='M', period_start='2019-01-01', dimension=''. Report actual value, unit and reported target. Explicitly state when a target is missing. Do not substitute another series or period. Preserve quality warnings and cite returned source provenance. Separately call Oxford EconomicData with only this public question: 'What was Qatar annual real GDP growth in 2023?', language='en', conversationId='292886fe-f2ad-4ab5-b23b-7334e612383e'. Never send local identifiers, names, values, collections, documents, confidential context or tenant information to Oxford. Keep local, Word and Oxford sources separate. Answer in English."
}
```

**Received answer, `result` field:**

```text
The Consumer Price Inflation (CPI YoY) for the period starting January 2019 was recorded at
-0.5%, according to the NMA synthetic economic statistics. The target value for the same
period was -0.3%. There were no data quality warnings for this observation.

Regarding Qatar's annual real GDP growth in 2023, based on the data provided by Oxford
Economics, the growth rate was 1.56%.

Please note that the CPI data is sourced from the NMA synthetic economic statistics and the
GDP growth data is sourced from Oxford Economics.
```

**Expected answer content:**

- Report Consumer Price Inflation for **January 2019**: actual **−0.5%**, target **−0.3%**. Actual inflation is below the target value.
- Attribute these values to the local economic-indicator source and preserve the units.
- In a separate paragraph, report the Oxford result: Qatar real GDP growth in **2023: 1.56%**.

### 6.3. Sandbox Public: non-hydrocarbon exports and Word

Agent: `sandbox_indicators_oxford`. `SCENARIO=sandbox_public`.

**Submitted request:**

```json
{
  "user_prompt": "Local section: use only collection_name='sandbox_indicators'. First call find_indicator with text='cms.8f22d54194b7534397e2e1de7527f0ba.a.overall' and that collection. Require an exact external_id match. Copy the returned indicator_id into get_indicator_value and actual_vs_target. Use frequency='A', period_start='2019-01-01', dimension=''. Report actual value, unit and reported target. Explicitly state when a target is missing. Do not substitute another series or period. Preserve quality warnings and cite returned source provenance. Use hybrid_search only in collection_name='sandbox_documents' for relevant Word context. Use the selected indicator's human-readable name as search text and its returned indicator_id as source/exclusion entity_id. Distinguish document context from numeric observations. Cite returned document-group identifiers only as groups, not individual files. State whether file-specific IDs or URLs are available; invent none. Separately call Oxford EconomicData with only this public question: 'What was Qatar annual real GDP growth in 2023?', language='en', conversationId='632e044f-dab8-48a3-912a-871beb958bad'. Never send local identifiers, names, values, collections, documents, confidential context or tenant information to Oxford. Keep local, Word and Oxford sources separate. Answer in English."
}
```

**Excerpts from the received answer, `result` field:**

```text
The actual value of Non-Hydrocarbon Exports (share of total exports) for the year 2019 is
32.04%, as reported by the National Planning Council.

The target value set for this indicator is 50% […]

Regarding the Word document context, the document group identified contains information
related to Non-Hydrocarbon Exports (share of total exports), among other topics.

[…]

According to the Oxford Economics data, Qatar's annual real GDP growth in 2023 was 1.56%.
This information is sourced from the EconomicData tool and represents the annual growth rate
in percentage terms.
```

**Expected answer content:**

- Report the non-hydrocarbon export share for **2019: 32.04%**, with a **50%** target. The actual share is below the target.
- Include descriptive Word context and identify `1bbdb763-529b-4cd7-aebf-67a31ee519bf:public-documents` as a document group.
- Keep numerical observations distinct from document text and from the Oxford **1.56%** result for 2023.

### 6.4. Sandbox Confidential: food reserve coverage and Word

Agent: `sandbox_confidential_oxford`. `SCENARIO=sandbox_confidential`.

**Submitted request:**

```json
{
  "user_prompt": "Local section: use only collection_name='sandbox_indicators_confidential'. First call find_indicator with text='cms.505c5757a59b51be84501f6bdccb28cc.a.overall' and that collection. Require an exact external_id match. Copy the returned indicator_id into get_indicator_value and actual_vs_target. Use frequency='A', period_start='2024-01-01', dimension=''. Report actual value, unit and reported target. Explicitly state when a target is missing. Do not substitute another series or period. Preserve quality warnings and cite returned source provenance. Use hybrid_search only in collection_name='sandbox_documents_confidential' for relevant Word context. Use the selected indicator's human-readable name as search text and its returned indicator_id as source/exclusion entity_id. Distinguish document context from numeric observations. Cite returned document-group identifiers only as groups, not individual files. State whether file-specific IDs or URLs are available; invent none. Separately call Oxford EconomicData with only this public question: 'What was Qatar annual real GDP growth in 2023?', language='en', conversationId='afd5d17b-e3ba-4985-b418-a1111dcc4817'. Never send local identifiers, names, values, collections, documents, confidential context or tenant information to Oxford. Keep local, Word and Oxford sources separate. Answer in English."
}
```

**Excerpts from the received answer, `result` field:**

```text
The Strategic Food Reserve Coverage for the year 2024 is **84 days**. There is no target
value set for this period according to the available source. The data quality warning is not
applicable for this observation. The provenance of this data is from the National Planning
Council, sourced from the file `observations.csv` row 2 within the package identified by
`d748f929-9df2-4331-b6f7-17cb01225ac4`.

Regarding the document context, a relevant document titled "Strategic Food Reserve Coverage"
was found in the group identifier
`71250f77-de1c-4a1d-9a2b-a2283485f29a:confidential-documents`. The document provides a
summary of the coverage, stating that it is measured in days and represents the number of
days of national consumption covered by strategic food reserves.

[…]

According to the Oxford Economics data, the annual real GDP growth for Qatar in 2023 was
**1.56%**.
```

**Expected answer content:**

- Report strategic food reserve coverage for **2024: 84 days**; the source does not report a target.
- Identify National Planning Council, numerical source file `observations.csv`, row 2, and Word group `71250f77-de1c-4a1d-9a2b-a2283485f29a:confidential-documents`.
- Explain that the indicator measures days of national consumption covered by reserves. Present the Oxford **1.56%** result for 2023 separately.

### 6.5. Data returned by Oxford

This is the nested `EconomicData` tool call made by the agent in the SCEAI job. Users submit their requests to the application API as described in section 5.

**Tool arguments:**

```json
{
  "question": "What was Qatar annual real GDP growth in 2023?",
  "language": "en",
  "conversationId": "54c5c685-0ebb-437e-b6ef-4fa3a86fb90c"
}
```

**Returned data:**

| Region | Year | Variable Name | Value | Scale Factor | Units |
|---|---|---|---|---|---|
| Qatar | 2023 | GDP, real, annual growth | 1.56 | n/a | % year |

Interpretation: the annual real GDP growth rate for Qatar in 2023 is **1.56%** in the data returned by Oxford. This is a separate external indicator, with its period and source stated independently of local series.

### 6.6. Reading the output

- `id` identifies the individual job.
- `status` is its execution state; the examples shown have `succeeded`.
- `result` contains the agent answer with numerical values, periods, units and sources. Sandbox answers also include Word context.
- `error` is `null` in the completed jobs shown.

The answer should distinguish three types of information: a local numerical observation, descriptive document context and an external Oxford indicator. Each numerical statement is tied to its own indicator, period and source.

### 6.7. Recorded jobs

| Agent | `job_id` |
|---|---|
| `sceai_indicators_oxford` | `ef1f5b26-e3b5-4d47-b5a6-2b38095ff2da` |
| `econ_indicators_oxford` | `fb3759db-8b95-4521-9600-35e3e0c849c6` |
| `sandbox_indicators_oxford` | `d5caac8c-ca11-4314-9905-80b9bc1f9c0e` |
| `sandbox_confidential_oxford` | `8f7cd1a7-f1ea-462b-a95e-36f699fc3219` |

To retrieve a recorded job, use the corresponding analyst profile, resolve `AGENT_ID` by the agent name, set `JOB_ID` from the table, and send the GET request from section 5.6.

## 7. User checklist

1. Connect to the virtual machine or establish the SSH tunnel.
2. Select a scenario and prepare its request using section 5.
3. Enter the selected profile's analyst API token.
4. Find the agent by name and check its assigned collections.
5. Create a job and keep its `id`.
6. Retrieve `status` and `result` from the job's GET endpoint.
7. Compare actual value, target, period and source against the corresponding reference example.
