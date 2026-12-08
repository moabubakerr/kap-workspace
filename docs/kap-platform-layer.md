# KAP platform layer: what KAP provides, what we build

Source: `openai.json` (Knowledge Analyze Platform API 1.1.0, 89 endpoints). Full endpoint list: `kap-openapi-endpoints.md`. Regenerate with `node scripts/openapi-summary.cjs openai.json docs/kap-openapi-endpoints.md`.

## 1. What the KAP API gives us

| Area | Endpoints | Notes |
|---|---|---|
| Tenants | CRUD, queue policies (`kap.agent`, `kap.pipeline`) | Quotas: `max_agents`, `max_collections`, `max_users` with usage counts |
| Users, groups, roles, grants | users CRUD + `/users/me`; groups create/update; add/remove members; create/revoke grants; list roles and permissions | `UserDetails` returns `groups` and `effective_roles` |
| Model providers | CRUD + `check` | Types: `openai`, `openai-api-compatible`, `azure-openai`; `chat` or `embedding`; `rpm`/`tpm` limits; API key write-only |
| Agents | CRUD; jobs: submit, list per agent, get, cancel | Two types (below). Jobs are async (RabbitMQ), polled every 2–5 s, or delivered to `callback_url` |
| Agent schemas | CRUD | JSON Schemas for agent input/output |
| Connectors | CRUD + `check` | Types: **`s3`, `fs` only** |
| Collections | CRUD; files (list, versions, content, reprocess, delete); indicator observations (list, get, correct) | Observations filterable by `external_id`, `period_type`, `period_start` range |
| Pipelines | CRUD; run over a collection; jobs list/get/cancel | Kinds: `document`, `indicators`; stages: parser, transformer, embedding, CSV loader |
| Entity types | CRUD | Metadata extraction specs for documents |
| MCP servers | CRUD + `check` | `streamable_http` or `sse` |
| Config versions | list, get, preview rollback, rollback | Whole-tenant configuration history |
| Audit | list (rich filters), get | 70 event types incl. `agent_job.*`, `auth.login`, `rbac.*` |
| Auth | `JWTAuth` (user bearer), `M2MAuth` (service bearer) | Every call except health needs one; most need `X-Tenant-ID` |

### The two agent types

- **`planner_and_executor`**: driven by `user_prompt`; loops over `allowed_tools` (built-in indicator tools, `hybrid_search`, MCP tools) within `request_limit` / `tool_calls_limit`.
- **`workflow`**: **one structured model call**, not a multi-step graph. Config: `input_schema_ref`, `output_schema_ref`, `user_prompt` (template). The job takes a `payload` matching the input schema and returns output matching the output schema.

KAP's `workflow` agent is exactly the building block Ask AI's single-purpose agents need (Intent, Picker, Composer, Follow-up, Reader). What KAP does **not** have is the orchestration that chains them with code steps.

## 2. What KAP does not provide

| Gap | Needed for | Who can close it |
|---|---|---|
| Multi-step orchestration (graph of agents + code + branches) | Ask AI-style apps | **Our layer** |
| Postgres / database connectors; live SQL tools | "Connect Postgres, load data" | **Our layer** (sync into KAP via S3/fs, or query live) |
| Code steps (resolvers, compute engine, verifier) | Deterministic numbers | **Our layer** |
| Deployments: chat/API endpoints, API keys, channels | Publishing a chatbot | **Our layer** |
| Run traces across a whole workflow | Trace / map screens | **Our layer** (for our runs) |
| Evaluations, feedback | Publish gate, quality | **Our layer** |
| Metrics (volumes, latency, success over time) | Overview, agent metrics | **Our layer**, derived from job lists, audit and our own runs |
| Console sign-in, users' passwords and sessions | Console login | **Our layer** — users stored in our DB |
| Listing grants and group members | Access matrix, permission checks | **Our layer** — grants and memberships stored in our DB |
| **Inside a KAP job**: plan, tool calls, tokens, timings | Step-level trace of KAP agents | **Our layer** — model gateway (§3a) |
| **Retrieval / search API** over a collection | RAG steps outside a planner agent | **Our layer** — own index from KAP files (§3b) |
| **Tool catalogue** | Agent editor tool picker | **Our layer** — registry (§3c) |
| Queue depth / in-flight per tenant | Queue screens, live map | **Our layer** — collector (§3d) |
| Streaming job output | Chat UX | **Our layer** — gateway tee (§3e) |

## 3. Our layer

```
KAP Console
   │  one API, one sign-in
   ▼
Platform API (FastAPI)  ─────────────►  KAP API  (tenants, RBAC, model providers, agents + jobs,
   │  · workflows, runs, steps                    connectors, collections, pipelines, MCP, audit)
   │  · data sources (Postgres), SQL tools
   │  · code steps (Python SDK registry)
   │  · deployments, API keys
   │  · evals, feedback, metrics
   ├──► Postgres (our resources + the job queue)
   ├──► Workers (run workflows; claim jobs from Postgres)
   └──► Langfuse / Phoenix (traces)
```

### Rules
1. KAP is the source of truth for what it owns. We store only new resources and reference KAP objects by UUID, always with `tenant_id`.
2. Same conventions as KAP: `X-Tenant-ID`, `Page_*` shape (`items`, `has_next`), `limit/offset/sort`, `name__contains`-style filters, 422/409 semantics.
3. Users, sessions, groups, memberships and grants live in **our DB**, using KAP's model (roles × resource type × `ALL`/`RESOURCE` grants) for both KAP resources and ours (`workflow`, `data_source`, `sql_tool`, `deployment`, …). When we create a group or grant, we also write it to KAP so the two stay aligned; our DB is what we read.
4. Our layer calls KAP with an **M2M service account** per tenant and **enforces permissions itself** before every call. The acting user is recorded in our audit log, since KAP's audit will show the service account.

### Job queue: Postgres-backed

One table, no broker. Workers claim with `FOR UPDATE SKIP LOCKED`, wake on `LISTEN/NOTIFY`.

```sql
create table job (
  id              uuid primary key default gen_random_uuid(),
  tenant_id       uuid not null,            -- KAP tenant
  kind            text not null,            -- workflow_run | sync_source | eval_run | ...
  payload         jsonb not null,
  status          text not null default 'queued',  -- queued | running | succeeded | failed | cancelled | dead
  priority        smallint not null default 0,
  run_after       timestamptz not null default now(),
  attempts        int not null default 0,
  max_attempts    int not null default 3,
  locked_by       text,
  lease_until     timestamptz,              -- crash recovery: expired lease → claimable again
  idempotency_key text,
  result          jsonb,
  error           text,
  created_at      timestamptz not null default now(),
  updated_at      timestamptz not null default now(),
  unique (tenant_id, idempotency_key)
);
create index job_claim on job (status, priority desc, run_after) where status = 'queued';
```

Claim:
```sql
update job set status = 'running', locked_by = $worker, lease_until = now() + interval '60 s',
               attempts = attempts + 1, updated_at = now()
where id = (
  select id from job
  where status = 'queued' and run_after <= now()
    and (select count(*) from job r where r.tenant_id = job.tenant_id and r.status = 'running') < $tenant_limit
  order by priority desc, run_after
  for update skip locked
  limit 1)
returning *;
```

- **Per-tenant concurrency**: the `count(*)` guard mirrors KAP's `max_in_flight_tasks` (tune per tenant from KAP queue policies). Two workers claiming at the same instant can both pass it; if the limit must be exact, take `pg_advisory_xact_lock(hashtext(tenant_id::text))` before the claim.
- **Retries**: on failure, `status='queued', run_after = now() + backoff(attempts)`; after `max_attempts` → `dead`.
- **Crash recovery**: a sweeper requeues `running` jobs whose `lease_until` has passed; workers extend leases while working.
- **Schedules** (data-source syncs, scheduled reports): a small scheduler inserts jobs from a `schedule` table.
- **Live updates**: `pg_notify('run_events', …)` per step → the API streams them to the console over SSE.
- Library option: **procrastinate** (Python, Postgres-only, async, retries, locks, periodic tasks) implements this pattern; use it unless we need full control.

### Closing KAP's gaps ourselves

KAP lets us choose where it sends model and MCP calls (`model_providers.base_url`, `mcp_servers.base_url`). We put our own components on those paths and around the API.

**a. Job internals — model gateway.** Point each KAP model provider at our gateway (LiteLLM + request logging), one provider per agent: `http://gateway/kap/{tenant}/{agent}/v1`. The gateway records every request/response: plan steps, `tool_calls` and their arguments, tool results (they come back as `tool` messages in the next request, including built-in tools), tokens and latency. Correlation to a job: for jobs we submit, a `trace_id` field in the agent's input schema and prompt template appears in the request (exact); for others, match the job's `user_prompt` in the first request and the shared message prefix after it, within `running_at`–`finished_at`. The same pattern for MCP: register the MCP server's `base_url` as our MCP proxy, which logs each call and runs the data-leak check.

**b. Retrieval — own index.** A queue job syncs collection files from `GET /collections/{id}/files[/{file_id}/content|versions]` (incremental by `content_changed_at`), chunks and embeds them through the gateway with the same embedding model, into pgvector. We expose a deterministic hybrid `search` step. Indicators use `indicator-observations`. Fallback without a copy: a KAP planner agent whose only tool is `hybrid_search`.

**c. Tool catalogue — registry.** Built-in tools: seeded list plus the union of `allowed_tools` from `GET /agents`; argument schemas taken from the tool definitions KAP sends the model (seen at the gateway). MCP tools: `tools/list` through the MCP proxy. Our code and SQL tools register in the same table.

**d. Queue status — collector.** A scheduled job polls `GET /agents/{id}/jobs?status__in=waiting,running` (all agents per tenant), pipeline jobs, and `queue-policies`; stores snapshots: in flight vs limit, waiting, wait time (`running_at − created_at`), run time, success. The gateway adds model-side numbers (RPM, tokens, p95 per model).

**e. Streaming — gateway tee.** The gateway calls vLLM with `stream=true`, publishes tokens to `pg_notify` keyed by `trace_id` (→ SSE to the console) and returns the normal full response to KAP. If KAP's queue overhead is still too slow for chat, run the Composer step directly through the gateway instead of as a KAP job.

Caveats: correlation of jobs we did not submit is heuristic; gateway logs contain data and follow tenant access rules; changing KAP's providers is a production change (check with `POST /model-providers/{id}/check`, keep the old `base_url` for rollback); if KAP changes its prompt or tool-message format, the trace parser must follow (keep it in one module with replay tests).

### From the KAP v1.1 Architecture and Developer Guide (`docs/converted/`)

- **Metrics and queue status already exist**: with monitoring enabled, `api`, `worker` and `worker-beat` expose Prometheus `/metrics` (HTTP latency/errors, time from publication to start, admission wait, tasks by state, file processing, model requests, tenant usage vs quotas). Read these instead of building a collector (§3d becomes a fallback only).
- **Callbacks are retried**: 10 s, 30 s, 60 s, then doubling to 1 h, max 25 attempts; connect timeout 10 s, request 30 s. A failed delivery does not change the job.
- **Auth modes**: SSO (OIDC) and M2M (`/oauth/token`, `/api/oauth-clients`) are off by default and are off on this stand (absent from its spec). Without M2M our layer uses a legacy user API token. Regular and service accounts are bound to their own tenant; only the installation superuser can act across tenants via `X-Tenant-ID`. So: one KAP account per tenant, or the superuser.
- **Secrets**: credentials are only references to secret versions in Vault / Azure Key Vault; in `required` mode plaintext is rejected (422). Creating providers, connectors or MCP servers from the console therefore means writing the secret to Vault first.
- **Pagination** returns `total`; list `limit` max 200. Rate limits: reads 20/s, writes and runs 5/s per caller and route.
- **Deletes deactivate**; creating with a deactivated name revives it with the same ID. Resources reference each other by **name**.
- **Admin panel** is SQLAdmin; the application ships as PyInstaller binaries (no readable source).

### Verified on the test stand (24 Nov 2026, sandbox tenant, `scripts/kap-probe`)

| Check | Result |
|---|---|
| KAP model provider → our gateway | **Works**, after adding the gateway host to `OUTBOUND_PRIVATE_ALLOWLIST` (KAP's SSRF guard; default `["s3"]`, set in `sceai-stand/docker-compose.yml` line 82, needs a restart of `api`, `worker-agent`, `worker-pipeline`, `worker-beat`). Without it KAP refuses to connect (`base_url_unreachable`, no request reaches the gateway). |
| What KAP sends the model | Standard OpenAI chat completions via the OpenAI Python SDK, **`stream=false`**. The job's `user_prompt` arrives **verbatim** as the `user` message in every call. Tool calls/results in OpenAI format, linked by `tool_call_id`. Full arguments and results visible (incl. provenance). `usage` tokens per call. **No job ID** in headers or body. |
| Callbacks to our service | **Work**, delivered in the same second as `finished_at`. Body keys: `job_id`, `status`, `result`, `error`, `user_id`, `request_id`. |

Observed on one `sandbox_indicators_agent` job: 4 model calls, ~9,000 prompt tokens each (system prompt + 12 tool definitions resent every call), ~38k tokens total; model time 9.4 s of a 10.2 s run; queue wait 0.2 s.

Implications:
- **Deployment requirement:** every host our layer exposes to KAP (gateway, MCP proxy, callback endpoint) must be on `OUTBOUND_PRIVATE_ALLOWLIST`, and run on KAP's Docker network (`sceai-stand_default`) so KAP reaches it by name.
- **Correlation:** by `user_prompt` text (all jobs) or a `trace_id` placed in the prompt/payload (jobs we submit).
- **Streaming:** KAP does not stream; the gateway must call vLLM with `stream=true`, publish tokens, and return a non-streamed response to KAP.
- **Timing:** gateway timestamps must be millisecond-precise to derive tool durations from the gaps between model calls.
- **Cost:** tool definitions dominate prompt size; agents should offer only the tools they need.
- The model served as `qwen72b` is **Qwen2.5-32B-Instruct** (vLLM `root`); `qwen72b` is only the served name.

### How a workflow uses KAP

| Step type | Executed by |
|---|---|
| `agent` (structured / writer / chooser) | KAP `workflow` agent job: submit with `payload`, receive via `callback_url` (no polling) |
| `planner` | KAP `planner_and_executor` agent job |
| `code` | Our worker (registered Python function) |
| `sql` | Our worker, parameterised read-only query against a data source |
| `observations` | KAP `GET /collections/{id}/indicator-observations` (filter by `external_id`, period) |
| `branch` / `gate` / `parallel` | Our runtime |

Latency note: every KAP job is queued (RabbitMQ) and asynchronous. An Ask AI answer uses 2–4 model calls, so queue wait adds up. Measure first; if too slow for chat, ask KAP for a synchronous or streaming invoke for `workflow` agents.

## 4. Ask AI on KAP

| Ask AI part | On the platform |
|---|---|
| Intent Agent (7B) | KAP `workflow` agent; input schema `{question, history}`, output schema = intent JSON |
| Indicator / country / period resolvers | `code` steps |
| Indicator Picker (72B) | KAP `workflow` agent; candidates in payload, output schema enum incl. `NONE` |
| Observations | `sql` step on Ask AI Postgres, or KAP `indicator-observations` once data is loaded there |
| Compute engine | `code` step |
| Composer (72B) | KAP `workflow` agent (facts in payload) |
| Numeric verifier → template | `gate` step with fallback |
| Article Agent | KAP `planner` agent with `hybrid_search` on the articles collection |
| Oxford | KAP `planner` agent with `EconomicData` (leak guard as a `code` step before it) |
| Follow-up, Reader | KAP `workflow` agents (side branch / on demand) |
| The chat endpoint | Our `deployment` (askai-frontned calls it) |

## 5. Questions for the KAP team

Not blockers — §3 works around each gap — but these would simplify our layer:

1. Can a model provider and an MCP server point at our gateway/proxy (any `base_url` restrictions, TLS requirements)?
2. Is `callback_url` reachable to a service on the same VM (loopback), and are callbacks retried?
3. Does KAP call the model with the job's `user_prompt` verbatim, and does it pass any request ID we could use for correlation?
4. A synchronous or streaming invoke for `workflow` agents, for chat latency.
5. An M2M service account for our layer, with which permissions.
