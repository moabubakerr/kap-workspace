# Handover: Ask AI on KAP (SCEAI tenant)

State as of the evening of 8 Dec 2026. Read this, then `CLAUDE.md` (this folder) and `kap-console/CLAUDE.md`.

## Goal

The Ask AI chatbot (`scai-chatbot`) answers through **KAP workflows** in the **SCEAI** tenant:
- tenant `a81e92d4-9541-433a-b295-c869b5dbaf17`;
- data in **S3** (bucket `askai-poc`), not Postgres;
- not based on the sandbox tenant.

This is already working end to end. Current work is polish: speed, console usability, answer quality.

## Repositories and where they run

| Local folder | GitHub | On the VM (`~/`) | Deploy on the VM |
|---|---|---|---|
| `platform-api/` | moabubakerr/kap-platform-api | `~/platform-api` | `cd ~/platform-api && git pull && docker compose -f docker-compose.stand.yml up -d --build` |
| `kap-console/` | moabubakerr/kap-platform-frontend | `~/kap-console` | `cd ~/kap-console && git pull && docker compose up -d --build`, then hard-refresh |
| `scai-chatbot (1)/` | moabubakerr/askAI-api-v2, branch `kap-engine` | `~/scai-chatbot` | `cd ~/scai-chatbot && git pull origin kap-engine && docker compose -f docker-compose.yml -f docker-compose.kap.yml up -d --build api`; its `.env` points it at the SCEAI tenant and the `askai_workflow` workflow |
| `askai-frontned/` | (Ask AI web), branch `kap-engine` | `~/askai-frontned` | `cd ~/askai-frontned && git pull origin kap-engine && VITE_SHOW_KAP_TRACE=true docker compose -f docker-compose.frontend.yml build && docker compose -f docker-compose.frontend.yml up -d --force-recreate` (port 17000; `--force-recreate` is required; `VITE_SHOW_KAP_TRACE=true` keeps the "Open the run in KAP" link, a build-time switch that is off by default for client builds) |

- **KAP itself:** a separate product. Never edit KAP's files and never use `local_operator`.
- **Where to commit:** inside `platform-api/` and `kap-console/` (on `main`) and `scai-chatbot (1)/scai-chatbot` (on `kap-engine`), then push. The KAP root is a git repo too, with the four repos as submodules.
- **Commit trailer:** the one the session's system reminder gives (9 Dec 2026: `Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>`).
- **Deploying:** the user runs every VM command themselves. Give them the commands; you cannot reach the VM. When they paste output, read it carefully.

## Rules (from the user and CLAUDE.md)

- **Python:** no inline Python (`python -c`). Write a script in `scripts/` and run that.
- **Servers:** don't start uvicorn or the dev server; ask the user.
- **Executables:** don't install or run new executables (no `uvx`, `pipx`, new venvs).
- **platform-api tests:** `.\.venv\Scripts\python.exe -m pytest -q` (Windows; about 305 tests, all pass).
- **chatbot tests on this machine:** no venv of its own; its KAP tests run with the platform venv: `..\..\platform-api\.venv\Scripts\python.exe -m pytest -q --noconftest tests\test_kap_workflow.py tests\test_kap_facts.py tests\test_kap_chart.py` (one test that imports `app.api.main` fails here for lack of the chatbot's dependencies; the rest pass). The full suite runs on the VM.
- **frontend checks:** `npx.cmd tsc --noEmit`, `npm.cmd test -- --run` (157 tests) in `askai-frontned`.
- **kap-console checks:** `npx.cmd tsc --noEmit`, `npm.cmd test -- --run` (504 tests), `npm.cmd run build`, in PowerShell.
- **Editing files:** never use PowerShell 5.1 `Set-Content`/`Get-Content` rewrites on source files; they corrupt UTF-8. Use the Edit tool.
- **PowerShell 5.1 commit messages:** use a single-quoted here-string with no double quotes inside.
- **Secrets:** keep the stand access document (`kap-platform/*TEST-STAND-ACCESS*.md`, it holds passwords) out of git, and never repeat its passwords.
- **Ingestion:** never restart or re-run it without being asked. Article ingestion takes about an hour, and the user was angry when a rerun restarted it. `setup_sceai_askai.py` only starts ingestion with `--ingest`.
- **CLI help:** when the user is mid-run, give the minimal commands, not a full redo.

## Architecture in one page

- **platform-api** (FastAPI, port 8180 on the VM) sits between the apps and KAP.
  - **Auth:** `Authorization: Bearer <first key of PLATFORM_API_KEYS>`. `.env` holds the keys as a JSON list.
  - **KAP passthrough:** `/api/t/{tid}/kap/{path}`.
  - **Workflows:** `/api/t/{tid}/workflows`; runs `/api/t/{tid}/workflow-runs` (`?workflow_id=&trigger=&session_id=&job_id=`). Cancel: `POST .../workflow-runs/{id}/cancel`.
  - **Evaluations:** `/api/t/{tid}/eval-sets`, `/api/t/{tid}/eval-runs`.
  - **Prompt history:** `/api/t/{tid}/prompt-versions/{agent}`.
  - **Traces:** `/api/traces/{job_id}`.
- **Workflow runner** (`src/kap_platform/workflows/runner.py`):
  - **Router and review steps** call the model directly from the platform. They are not KAP jobs and don't wait in KAP's queue.
  - **Agent steps** are KAP agent jobs and wait in KAP's `kap.agent` queue.
  - **Output step** waits for all incoming edges.
  - **Versions:** runs use the Published version unless one is given.
  - **Stopping:** when a run is cancelled, hits its time limit, or ends, the KAP jobs of its running steps are cancelled. Evaluations do the same for their questions.
- **Model:** SCEAI's model provider `agent_default` goes through the platform gateway:
  - base_url `http://platform-gateway:8090/t/{tid}/p/agent_default/v1`;
  - the gateway forwards to `PLATFORM_GATEWAY_DEFAULT_UPSTREAM` = `http://sceai-stand-vllm:8000`.
  - KAP's model-provider check says "unreachable" for the gateway, but jobs work. Ignore it.
- **KAP limits:**
  - Data-source (connector) sync interval at most `P1D`.
  - Queue concurrency is `max_in_flight_tasks` per tenant queue policy (`kap.agent`, `kap.pipeline`). Only the KAP superuser can change it.
  - KAP job cancel: `POST agents/{aid}/jobs/{jid}/cancel` (202, or 409 if finished).

## What is set up in SCEAI (by `platform-api/scripts/setup_sceai_askai.py`)

- **Agents** (named as in the customer document since 9 Dec 2026, with underscores because KAP allows only `^[a-zA-Z0-9_]+$`; see "Names as in the customer document" below): `Economic_Indicator_Data_Agent`, `Composer_Agent`, `Article_Agent`, `Fallback_Agent`, `Follow_up_Suggestions`, `Oxford_Economics_Connector`. Until then: `askai_data_agent`, `askai_composer_agent`, `askai_articles_agent`, `askai_about_agent`, `askai_followup_agent`, `askai_oxford_agent`; the setup script renames an agent it finds under its old name (`RENAMED_FROM`).
  - The Oxford agent's tools: `oxford_economic_analysis`, `oxford_economic_data`.
  - Each agent's prompt is saved in the platform's prompt history (`prompt-versions/{agent}`; the history follows a rename).
- **Data sources:**
  - `askai_ind_s3`: `indicators/**/*.csv`.
  - `askai_art_s3`: `articles/**/*.docx`.
  - Both check the bucket once a day (`P1D`); a manual pipeline run also checks.
  - Collections: `askai_indicators`, `askai_articles`.
- **Workflows:**
  - `askai_workflow` ("ASK AI Orchestration Agent"; "Ask AI" until 9 Dec 2026) is the main one. Intent Agent (router) → data / articles / fallback / out of scope. After data, the composer and the follow-up agent run in parallel, then the Answer Checker, then the Reader and the answer; after articles, the Citation Checker (10 Dec 2026).
  - Also `askai_combined` ("ASK AI Orchestration Agent · combined") and `askai_oxford` ("… · Oxford").
- **Script options:**
  - `--use-gateway [URL]`;
  - `--ingest` (start ingestion runs);
  - `--finish` (background: waits for ingestion, then evaluation and smoke test; with `--ingest-wait 0` it doesn't wait);
  - `--draft`.
  - Reruns never restart ingestion and never change existing data sources.
- **Timings:** `platform-api/scripts/run_timings.py --tenant <tid> --workflow askai_workflow -n 1 --trace` prints step times and the queue/model/tool split of each step.

## Console features added recently (kap-console)

- **Platform steps (9–10 Dec 2026):** the steps the platform runs itself (Question rewrite, Indicator series, Indicator details, Economy overview) are rows of the tool table on the Tools page (AI Agent Tools · Tools), source "Native", capability "Platform step": purpose, how it works, reads, produces, settings, the workflows and step labels that use it ("Open designer"), and "What it does". No "Rule · code" / "AI · one model call" tags and no code module (user decision, 10 Dec 2026). Data: `GET /api/t/{tid}/platform-tools` (platform-api `workflows/tooldocs.py`, texts there; `used_by` from each workflow's published version; "Did you mean?" is hidden there). The workflow designer's palette lists the same steps under "Orchestration" (live tenants), each by what it does: dropping one adds a `tool` node whose sub field is the step id, and the properties panel offers the step's settings (`np[<setting key>]`, the keys the runner reads) with their defaults and hints. The top bar no longer shows the logo placeholder or the notification bell.
- **Agents and collections (10 Dec 2026):** the agent Configuration tab no longer shows "How it searches documents" and "Search filter (advanced)" (the entity-id setting still exists in `useAgents`/`liveForms`, reachable from the instructions form). The collection form's "Entity type" is a multi-select; KAP keeps one `entity_type_ref` per collection, so the first chosen type is written and none chosen means automatic. The setup script publishes a seventh KAP agent, `Reader_Agent` ("Read this for me": the checked answer again in plain language, figures unchanged), a platform-run step `rd` after the Answer Checker in `askai_workflow` and in the SCEAI path of `askai_combined` (never on Oxford's half), optional (`Continue without this result`). It answers `{"reading": "..."}`; the chatbot keeps it out of the answer text, puts it in `facts_payload.kap.reading` (`kap_workflow.reading_of`), marks the answer `readable`, and stores the reading with the turn (`conversations.record(reading=…)`). Ask AI then shows "Read this for me"; `/read` on the KAP engine (`main._kap_read`) returns that reading as the narration from the stored turn, without a second run (no headline, evidence or Council analysis: those belong to the code engine's reading view, `reading.py`, still used when the engine is `code`).
- **Citation Checker, Oxford scope, Business entities (10 Dec 2026):** after `Article_Agent` both workflows run a **Citation Checker** (`c1`, a review step, `rt: validate`, check "Every statement has a citation", `decide.check_answer` with the model); a failed check goes to the Template Fallback like the Answer Checker's. The combined workflow's router now tells a **forecast** question (Oxford answers alone, SCEAI's half is "Not covered by SCEAI data") from one **not about the economy** (`f5`: SCEAI's out-of-scope text, and Oxford is skipped via `except f5` on the router-to-Oxford edge, with `fo` "Oxford out of scope" feeding Oxford's half a template answer so the app still shows both panels); `runner.fallback` credits a router that chose the fallback's predecessor when picking `text_<step>`. The console's "Live data · Refresh" lines are gone (`LiveBanner` and the workflow pages' `WfLiveBanner` render only a problem). On a **combined** answer the chatbot's SCEAI half carries its side parts too (`half_of`: the reading, follow-ups) and is reported only once its Reader step has finished (`side_steps_pending`), otherwise "Read this for me" was never offered on the combined source. A live agent's Overview has a **Business entities** row: the entity types its collections extract (`CollSearchInfo.entity`, from each collection's `entity.entity_type_ref`, chips open the collection) and its entity tools (`entity_get`, `related_entities`; a hint to add one when the collections extract entities but the agent has no tool), or "None" when no collection of the agent extracts entities (`agentEntities` in `agents/liveBuild.ts`).
- **Drafts (9 Dec 2026):** "Discard draft" in the designer toolbar and "Discard" on the Versions tab delete a draft version (confirmation first); the published version opens instead. A draft older than the published version (`staleDraft`: the setup script published past it) no longer opens by default, the published version does. Workflow card titles wrap to two lines. Platform Overview no longer offers "Create tenant" (Tenants page still does).

- **Prompt history:** an agent's Instructions page shows the shared prompt history (platform, not only the browser).
- **Data source intervals:** the wizard defaults to once a day and rejects anything longer than `P1D`.
- **Run history:** the Designer's "Replay" mode was renamed **Run history**.
  - Runs are listed by their question and open at the end of the run.
  - Clicking a step shows its prompt, output and KAP job, with Open trace and Open run.
- **Width:** workflow pages use the full window width (`ScreenModel.wide`).
- **Monitoring:** a job that is a workflow step shows **Open workflow run**, found with `workflow-runs?job_id=`.

## Current state of data

- **Indicators:** loaded.
- **Articles:** about 67 files, partly processed.
  - Last known: 4 embedded, 24 transformed, 16 parsed, 3 transforming, 20 failed_transform. The user asked KAP to reprocess the 20.
  - The user said they are fine with the processed articles for now. Don't re-ingest; check progress only if asked.

## Open items

*Morning list, for history. By the evening of 8 Dec, items 1 and 3–5 were done: see "Changes of 8 Dec 2026 (afternoon)". From item 2, only KAP's `max_in_flight_tasks` is still open; articles are deliberately not reprocessed.*

1. **Confirm deploys.** The last pushed changes need the user to deploy both repos:
   - job-cancel fix and `job_id` filter (platform-api);
   - Run history, full width and the Monitoring link (console).
2. **Speed.** About 15–30 s per question when KAP's queue is empty.
   - The data agent step takes about 10 s; the composer and follow-up about 1–2 s.
   - Queue waits grow when evaluations run, because KAP runs only a few SCEAI jobs at once.
   - Recommendation given: the KAP admin raises the `kap.agent` `max_in_flight_tasks` for SCEAI (for example 16) via `PUT /api/tenants/{id}/queue-policies/kap.agent`.
   - Offered, not decided: a platform-side composer, to skip one KAP job.
3. **Period labels in answers.**
   - "Latest Real GDP" was answered as "736.64 QAR, as of January 2025": an annual total labelled with its start date. Then "previous quarter" compared Q4 2025 (185.17) with Q3 2025.
   - Also "April 2026" was written where the facts said Q2 2026.
   - Fix: the data agent and composer prompts, or the indicator tool, should say "2025 (annual)" or "Q4 2025" (not a month), use "QAR billion", and use the latest quarter for "latest".
   - Offered to the user, not started.
4. **Trends:** a `get_time_series` fix is still pending.
5. **Evaluation:** rerun it (`setup_sceai_askai.py --finish --ingest-wait 0`) once the articles are done.

## Changes of 8 Dec 2026 (afternoon): speed and answer quality

**Infra**
- vLLM `sceai-stand-vllm` was recreated by hand (it is a `docker run`, not compose) with `--max-num-seqs 16` (was 2). The old run command is in this session's notes: same image id, `--gpus device=0`, `--shm-size 2g`, network `sceai-stand_default`, the HF cache bind mount, `HF_HUB_OFFLINE=1`.
- Platform Postgres source `scai_indicators` (login `scai_ro`, host `scai-chatbot-postgres-1`): SCEAI's catalogue for units, decimals, definitions and published changes.
- Still open, KAP team only: SCEAI's `kap.agent` `max_in_flight_tasks` is 1. It is the main remaining delay when two questions overlap.

**KAP facts learned**
- `get_indicator_value` refuses a period the user did not write ("Do not guess a year").
- KAP fails an indicator agent's job whose final reply used no value tool.
- An agent's `max_retries` also covers its own tool retries: at 0 the first objection fails the job (keep 1).

**Ask AI workflow now** (`askai_workflow` v19+, `askai_combined`; built by `setup_sceai_askai.py`; the labels in bold are the customer document's, see "Names as in the customer document"):
Request queue → **Conversation Memory** (`rewrite_question`: the follow-up as a standalone question, stored as `wf_run.question`) → **Intent Agent** (router, model, with 22 examples) →
- data: `Economic Indicator Data Agent` (KAP: find_indicator, the value tools) → **Data Retrieval and Calculation** (`indicator_series`: whole series from KAP observations; summary computed in code; "latest" forced to the finest frequency) → **Facts, Provenance, Chart** (`indicator_details`: catalogue unit "Bn QAR", decimals, definitions; SCEAI's published YoY/QoQ only for change questions) → `Composer Agent` (streamed) → **Answer Checker** (in code, one rewrite; a points figure written with "%" fails) → **Display Answers**;
- overview: **Economy overview** (7 headline indicators, any year or quarter, no KAP job) → details → composer;
- articles (`Article_Agent`), greetings (`Fallback_Agent`), out of scope.
- **Template Fallback** (`facts: 1`): a plain bilingual template written from the facts (`workflows/template.py`) instead of the fixed "could not confirm"; the fixed text only when there are no facts.

**Names as in the customer document (9 Dec 2026, management's request).** The workflow and the agents carry the names of `docs/ASK AI POC - how it works [previously shown to Customer].docx` (Figures 3 and 4). Mapping, and what the platform cannot draw:
- **KAP's rule:** an agent's name must match `^[a-zA-Z0-9_]+$` (its create and update forms answered 422 on 9 Dec 2026 to "Composer Agent"), so the six agents carry the document's names with underscores (`Composer_Agent`); the Ask AI web app shows them with spaces (`agentLabel`), the platform's own steps carry the document's labels as written. KAP's PATCH does take `name`, so the rename in place works.
- Agent #1 "ASK AI Orchestration Agent" = the workflow itself (its name). Agent #2 `Economic_Indicator_Data_Agent` = one KAP agent: its "Indicator, Country, Period Matchers", "Indicator Picker" and the database reads are its tool calls (find_indicator, get_indicator_value…), visible in the run's trace, not separate steps. KAP runs a tool only inside an agent, so they cannot be separate steps.
- "Intent Agent" and "Routing" are one router step: the model reads the intent, the step's conditional paths are the routing. "Article Retrieval" is the Article Agent's `hybrid_search` call. "Request queue" is the entry step, "Display Answers" the output step.
- Not drawn: **Source Attribution** (the provenance travels inside the facts and the app prints the sources), **Leak Guard** (the Oxford agent is handed only the rewritten question; there is no separate guard step), **Reader Agent** was not drawn until 10 Dec 2026; now `Reader_Agent` runs after the Answer Checker (`rd`, SCEAI path only), while the chatbot's `/read` endpoint still uses its own `app/agents/reader_agent.py`, **Chart Builder** (the chatbot builds the chart from the facts, `kap_chart.py`). "Economy overview" and "Out of scope" are additions after the document.
- The chatbot matches steps by `kind` and by the words "oxford", "compos", "verif" in labels, not by exact names. The platform's `prompt-versions` API also accepts names with spaces (`prompts.AGENT`), should KAP ever allow them; the setup script URL-encodes the name.
- The first publish with spaced names (v20/v22/v3, 9 Dec 2026) failed on every agent and left the workflows pointing at agents that did not exist; the next run of the script (underscore names) renamed the agents and published v21/v23/v4.

Composer, follow-ups and about run **on the platform** (`run: platform`, one model call, no KAP job, reply language forced; retried when in another script or mostly in the other language: `graph.wrong_language`, over half Arabic for an English message, under 30% Arabic for an Arabic one. A stricter rule on 9 Dec 2026, any Arabic word, sent every English greeting to the fallback because the about agent writes SCEAI's Arabic name). **These steps never appear in KAP's Monitoring page**: only KAP jobs do (data, articles, Oxford). The composer has `stream: 1`: its words are published as it writes them.

**"Did you mean?" was removed from the workflows on 9 Dec 2026** (user decision) after its first stand run offered "Inflation (Singapore)" (a country benchmark) and asked in Arabic under an English answer. The tool (`indicator_choice`, `workflows/choice.py`, now excluding benchmarks and Demo/Test names) stays available in the designer; the chatbot and frontend still pass `facts.candidates` through if a workflow ever sets it. Combined: Oxford after the router on every question, greetings included (the `except a5` skip was dropped on 9 Dec 2026, user decision), "Oxford unavailable" fallback (`text_a5`: when the request was a greeting and the Oxford step failed, the fallback introduces the Oxford agent instead of "could not be reached"; a template fallback's `text_<step>` is the text for requests the router sent to that step, `runner.fallback`).

**Live events of a run** (9 Dec 2026): `GET /api/t/{tid}/workflow-runs/{id}/events` is Server-Sent Events (`run`, `step`, `delta`, `replace`, `end`), carried by Postgres `pg_notify` on channel `wf_run_events` (`WfStore.publish` / `subscribe`), so the worker and the API can be different processes. Ask AI (`KapWorkflowClient.follow`, `KAP_STREAM=true` by default) relays the composer's `delta`/`replace` events into its own `/chat` and `/ask` streams while still polling the run for the answer. The frontend already handled `delta`/`replace`.

**Also new:** feedback from Ask AI is stored per run (`POST …/workflow-runs/feedback`, run page and Run history); the run page's "Show in run history" and Ask AI's "Open the run in KAP" open the designer's Run history on that run. **Where feedback shows in the console (9 Dec 2026):** AI Confidence Hub · **Feedback** lists every rating of a live tenant (`GET …/workflow-runs/feedback`, `store.list_feedback`, newest first, with the question, answer, workflow, version, source and message; "Open run" goes to the run), the workflow run page has a "User feedback" section, and the designer's Run history shows the rating. The chatbot sends feedback best-effort after its own `message_feedback` insert: a rating of a message whose run the platform does not know (the answer came from a fallback before the run, or the chatbot ran without KAP) is logged as "feedback for message … not linked to a KAP run" and stays in the chatbot only.

**AI Confidence Hub (9 Dec 2026, live on the SCEAI tenant):** when a run succeeds the platform measures its answer in code, with no model call (`workflows/grounding.py`, `Tick.ground`, stored in `wf_run.grounding`, migration 0014): every figure of the answer is looked for in the question and the earlier steps' results and traces (the writer's own text excluded), every indicator of the facts the answer uses must carry a `source` (the provenance from SCEAI's observations), and a failed check, the fallback or a reply in the wrong language flag the answer. Assessments: `supported`, `partly` (an indicator without a source), `flagged`, `none` (a greeting or refusal: no figures and no facts). The console reads it from the run list: Overview (grounded rate, sources on indicators, flagged answers, ratings, by workflow, 7-day feedback trend), Answer Evidence (every finished run, filters by assessment and workflow, "Open run"), the run page's "Grounding" row. Runs before the migration show "Not measured". Sample tenants keep the prototype's data. "Did you mean?" is no longer listed on the Tools page (`tooldocs.HIDDEN`); it still runs if a workflow uses it.

**Ask AI panels:** both halves of a combined answer carry `facts_payload.kap` (the chatbot's `kap_workflow.kap_ref`), so the frontend's "Open the run in KAP" line (`VITE_SHOW_KAP_TRACE=true`) shows under the SCEAI and the Oxford panel, not only on a SCEAI-only answer. Oxford is asked greetings too since 9 Dec 2026 (the router-to-Oxford edge has no `except`); should a workflow version skip the Oxford step, the half comes back `skipped: true` (`main.py`), the frontend shows no Oxford panel and the joined answer has no Oxford part.

**Evaluation:** test sets "Ask AI · questions" (37), "Ask AI · regression" (23) and, new on 9 Dec 2026, "Ask AI · 9 Dec features" (20, `samples/askai_poc/eval_askai_features.csv`). Last (v17, 9 Dec 2026, exported JSONs in the KAP root, read with `scripts/eval_export_failures.py`): regression 21/23 and questions 24/37, where every non-article failure was the greeting/about questions answered with the "could not confirm" fallback (the language check, fixed in platform-api `1245beb`), the rest article questions; features 14/20: the "Did you mean" cases (removed since), "What is inflation?" gave the yearly 2025 value (data prompt fixed: a definition takes the finest frequency), and "By how many points … from 2019 to 2025?" gave the 2024→2025 change (0.3 pp) instead of 2019→2025 (still open: the data agent does not treat "from X to Y" as a range for a change question).
- Articles are deliberately not reprocessed for now (user's decision): most of the 67 files are not embedded.
- Run only Ask AI's sets: `setup_sceai_askai.py --finish --ingest-wait 0 --eval-workflow askai_workflow`. **`--finish` does not publish workflows**: after a change to `setup_sceai_askai.py` run it **without** `--finish` (`python3 scripts/setup_sceai_askai.py --ingest-wait 0 --eval-workflow askai_workflow`), which publishes the new version in the foreground and then starts the test run and the evaluation in the background itself. (9 Dec 2026: the first evaluation of the features set ran against v15, the old version, for this reason: 15/20; regression 23/23.)
- Then: `python3 scripts/eval_failures.py --workflow askai_workflow`.
- The features set (tags `plain`, `points`, `template`, `about`, `arabic`): bare indicator names ("What is GDP?", Arabic GDP) answered plainly with no question back; changes in percentage points (the exports share 2024→2025 and 2019→2025, inflation year-on-year and month-on-month) that must be written as points, and growth of a Bn QAR indicator that stays a %; figures the template from the facts also satisfies, so a fallback still passes. The numeric checks ignore "%" vs "points" (a number term matches either), so the points cases require the words and the judge reads the expected text.
- Streaming is not visible in an answer: `python3 scripts/stream_check.py "What is GDP?"` starts a run, follows its events and reports when the first words arrived, the pieces, replaced drafts, and that the streamed text equals the final answer (exit 0); `--show` prints every event.

**Done on 9 Dec 2026** (deployed as v17 on the stand; the fixes after v17 need platform-api `1245beb` deployed and the setup script run without `--finish`):
1. **Streaming the answer** (above). "Read this for me" with the KAP engine still needs the client's decision: the app answers `readable: false` for KAP answers because the reading view was built on the code engine's analysis texts.
2. **Template from the facts** and the **percentage-point rule** (above).
3. Scripts: `stream_check.py` (does the composer stream), `stop_runs.py` (cancel every active evaluation and workflow run to free KAP's queue), `run_timings.py --notes` (each step's note), root `scripts/eval_export_failures.py` (failures in exported evaluation JSONs).
4. "salam" showing "Still working" in the web app was the greeting fallback plus the browser not reaching the VM (use the VM's host or an SSH tunnel for port 17000); fixed with the language check.
5. Monitoring showed a new Ask AI question only after the next one: the console's live job list now refreshes while its tab is in the background and on focus (kap-console `src/api/core.ts`). It also lists the Ask AI runs that had no KAP job (greetings, template answers) as rows labelled `askai_workflow · platform` that open the workflow run (`runToJob` in `src/api/platformLive.ts`); the Traces tab still shows only jobs with linked model calls.

**Not done: the next features** (each a few hours, across repos):
1. **Comparisons with other countries** ("Qatar vs Saudi Arabia inflation", GCC rankings). The data has benchmark series (ids ending `.<country>` instead of `.overall`), but every path reads Qatar only.
   - Data agent names the countries; the series step reads each country's series.
   - A composer rule for comparisons; a table or bar chart in the app.

Smaller ideas: "why" questions answered from data plus articles (after articles are processed and KAP's concurrency is raised); a step cache for repeated questions (data 30 min, Oxford 24 h).

## Commands the user always uses (on the VM)

Give the user commands in these exact forms; they are proven on the VM. Every block below assumes the session setup has been run in the same shell.

**Session setup**, run first in every new shell:

```bash
cd ~/platform-api
KEY=$(grep ^PLATFORM_API_KEYS .env | cut -d= -f2- | python3 -c "import sys,json; print(json.loads(sys.stdin.read().strip().strip(\"'\"))[0])")
T=a81e92d4-9541-433a-b295-c869b5dbaf17
K="localhost:8180/api/t/$T/kap"
H="Authorization: Bearer $KEY"
id_of() { curl -s -G -H "$H" "$K/$1" --data-urlencode "name__contains=$2" | python3 -c "import sys,json; print(json.load(sys.stdin)['items'][0]['id'])"; }
```

`id_of <resource> <name>` gives a KAP ID by name, for example `id_of agents Composer_Agent`, `id_of collections askai_articles`, `id_of pipelines askai_art_pipe`, `id_of connectors askai_art_s3`.

**Deploy:**

```bash
cd ~/platform-api && git pull && docker compose -f docker-compose.stand.yml up -d --build
cd ~/kap-console && git pull && docker compose up -d --build
```

**Setup script in the background**, and its log:

```bash
pgrep -af "setup_sceai_askai.py --finish"        # is one running already?
pkill -f "setup_sceai_askai.py --finish"         # stop it
nohup python3 -u scripts/setup_sceai_askai.py --finish --ingest-wait 0 > ~/setup_sceai_askai.log 2>&1 &   # test run + evaluation only
tail -f ~/setup_sceai_askai.log
```

**Publishing a changed workflow** (agents, prompts, test sets too) is the foreground run, without `--finish`; it starts the background part itself:

```bash
cd ~/platform-api && python3 scripts/setup_sceai_askai.py --ingest-wait 0 --eval-workflow askai_workflow
tail -f ~/setup_sceai_askai.log
```

**Answer timings** (step times, and queue / model / tool time per step):

```bash
python3 scripts/run_timings.py --tenant a81e92d4-9541-433a-b295-c869b5dbaf17 --workflow askai_workflow -n 1 --trace
```

**Clear KAP's agent queue**: cancel the waiting and running jobs of every Ask AI agent:

```bash
for name in Economic_Indicator_Data_Agent Composer_Agent Follow_up_Suggestions Fallback_Agent Article_Agent Oxford_Economics_Connector; do
  A=$(id_of agents $name)
  for J in $(curl -s -H "$H" "$K/agents/$A/jobs?limit=100&sort=-created_at" | python3 -c "
import sys,json; print(' '.join(j['id'] for j in json.load(sys.stdin)['items'] if j.get('status') in ('waiting','running')))"); do
    curl -s -o /dev/null -w "$name $J: %{http_code}\n" -X POST -H "$H" "$K/agents/$A/jobs/$J/cancel"
  done
done
```

**Article files: progress by state**, refreshed every 30 s:

```bash
CID=$(id_of collections askai_articles)
watch -n 30 "curl -s -H '$H' '$K/collections/$CID/files?limit=200' | python3 -c \"import sys,json,collections; print(collections.Counter(f.get('state') for f in json.load(sys.stdin)['items']))\""
```

**Reprocess the failed article files:**

```bash
for F in $(curl -s -H "$H" "$K/collections/$CID/files?limit=200" | python3 -c "
import sys,json; print(' '.join(f['id'] for f in json.load(sys.stdin)['items'] if str(f.get('state','')).startswith('failed')))"); do
  curl -s -o /dev/null -w "reprocess $F: %{http_code}\n" -X POST -H "$H" "$K/collections/$CID/files/$F/reprocess"
done
```

**Pipeline runs: list them, and cancel the waiting or running ones:**

```bash
P=$(id_of pipelines askai_art_pipe)
curl -s -H "$H" "$K/pipelines/$P/jobs?sort=-created_at&limit=5" | python3 -c "
import sys,json
for j in json.load(sys.stdin)['items']: print(j['id'], j['state'], (j.get('progress') or {}).get('completed'))"
J=$(curl -s -H "$H" "$K/pipelines/$P/jobs?sort=-created_at&limit=5" | python3 -c "
import sys,json; print(' '.join(j['id'] for j in json.load(sys.stdin)['items'] if j['state'] in ('waiting','running')))")
for j in $J; do curl -s -o /dev/null -w "cancel $j: %{http_code}\n" -X POST -H "$H" "$K/pipelines/$P/jobs/$j/cancel"; done
```

**Data source: how often it checks the bucket** (KAP allows at most `P1D`):

```bash
C=$(id_of connectors askai_ind_s3)     # or askai_art_s3
curl -s -X PATCH -H "$H" -H "Content-Type: application/json" "$K/connectors/$C" \
  -d '{"settings":{"sync":{"interval":"P1D"}}}' | python3 -c "import sys,json; print(json.load(sys.stdin)['settings']['sync'])"
```

**Model provider through the gateway, then a test job:**

The first command needs `PID`, the ID of SCEAI's `agent_default` model provider (from `$K/model-providers`).

```bash
curl -s -X PATCH -H "$H" -H "Content-Type: application/json" "$K/model-providers/$PID" \
  -d "{\"settings\":{\"base_url\":\"http://platform-gateway:8090/t/$T/p/agent_default/v1\"}}" >/dev/null

AID=$(id_of agents Fallback_Agent)
JID=$(curl -s -X POST -H "$H" -H "Content-Type: application/json" "localhost:8180/api/t/$T/agents/$AID/jobs" \
  -d '{"user_prompt":"Hello, what can you do?"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")
sleep 40
curl -s -H "$H" "$K/agents/$AID/jobs/$JID" | python3 -c "import sys,json; j=json.load(sys.stdin); print(j.get('status'), '|', str(j.get('result') or j.get('error'))[:300])"
docker logs --since 2m kap-platform-platform-gateway-1 2>&1 | grep "/t/$T/" | tail -3
```

**Gateway container status and logs:**

```bash
docker compose -f docker-compose.stand.yml ps platform-gateway
docker compose -f docker-compose.stand.yml logs --tail 20 platform-gateway
```

**KAP queue concurrency** (KAP superuser only; `$KAP` is KAP's base URL, `$SU` a superuser token, `$TID` the tenant ID):

```bash
for q in kap.agent kap.pipeline; do
  curl -s -X PUT $KAP/api/tenants/$TID/queue-policies/$q -H "Authorization: Bearer $SU" -H 'Content-Type: application/json' \
    -d '{"scheduling_weight":1,"max_in_flight_tasks":16,"priority_ceiling":3}'; echo
done
```

## Gotchas

- **Background runs:** run the script with `nohup python3 -u ...`, otherwise the log looks empty (buffering). The script refuses to start a second `--finish` if one is already running.
- **API key in shell commands:** get it from `.env` by parsing the JSON list (`json.loads`), not with `cut`.
- **Python on the VM:** the user runs scripts with `python3`; this Windows machine uses `.\.venv\Scripts\python.exe`.
- **Workflow versions:** the console writes workflow changes back to the platform automatically. Published versions are read-only; Ask AI uses the Published one.
