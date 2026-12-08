# Design brief: KAP Console (React + TypeScript)

Design and build a high-fidelity, clickable prototype of **KAP Console**, the admin console for **KAP**, a multi-tenant AI agent platform. The primary tenant is **SCEAI**, the Supreme Council for Economic Affairs and Investment (State of Qatar). SCEAI uses KAP agents to answer questions about economic indicators. Other tenants (Economic Affairs, sandbox) exist, so the console is multi-tenant, with SCEAI as the default and showcase tenant.

The console should feel like a modern cloud console (AWS Console / Azure Portal): easy to navigate, easy to find any resource, easy to create resources and tenants. It must also give a clear, visual picture of **how the AI agents are orchestrated and working together**, both live and after the fact.

It replaces an existing generic CRUD admin. That admin is a flat sidebar of 22 database tables (Users, Collections, Connectors, Model Providers, Agents, MCP Servers, Agent Jobs, Source Objects, Collection Items, File Versions, API Tokens, Roles, Permissions, Groups, User Groups, Access Grants, Authentication Audit, Tenants, Configuration Versions, Ingest Packages, Indicators, Indicator Observations), with raw IDs and timestamp strings. Do not reproduce that structure.

---

## 1. Users

1. **Tenant administrators** (e.g. the SCEAI tenant admin). They manage users, groups, access, data sources, collections and agents within their own tenant. They need clarity, guided creation flows and confidence that they won't break things.
2. **The AI team** (platform engineers). They work across all tenants, tune agents, debug failing jobs, inspect tool calls and monitor health. They need density, speed, search, traces and raw detail on demand.

English only, left-to-right. No Arabic/RTL needed.

---

## 2. Tech stack

- React 18 + TypeScript + Vite
- Tailwind CSS + shadcn/ui (Radix primitives) for components
- lucide-react icons
- React Router for routing (deep-linkable URLs per resource and tab)
- TanStack Table for data grids; TanStack Query for data fetching (mocked)
- React Flow (`@xyflow/react`) for the agents map
- Recharts for charts
- All data comes from a typed mock layer (`src/mocks/*.ts`) behind a small API client. Swapping to the real REST API later should only mean changing the client.

Structure: `src/app` (routes/layout), `src/features/<area>`, `src/components/ui` (shadcn), `src/components/common` (shared patterns), `src/mocks`, `src/types`.

---

## 3. Brand and visual identity

Use **Qatar's national visual identity**, because the console is delivered for SCEAI. Do NOT use navy and gold.

- **Primary, Qatar maroon:** `#8A1538` (the flag's maroon). Use it for the primary buttons, active nav item, focus rings, key links and selected states.
  - Darker maroon `#6B0F2B` for hover/pressed and the top bar.
  - Tints `#F6E8EC` and `#EBD0D8` for selected rows, active-tab underline backgrounds and subtle highlights.
- **White** `#FFFFFF` for surfaces. Use a warm off-white page background `#F7F5F3`.
- **Neutrals:** warm greys (`#1F1A1C` text, `#5C5457` secondary text, `#8C8487` muted, `#E4DFDD` borders, `#F0ECEA` hover).
- **Accent (sparingly):** a desert sand / beige `#C8B49A` for secondary highlights, charts and illustrations.
- **Status colours:** success `#1E7B4F`, warning `#B7791F`, error `#C0352B`, info `#2B6CB0`, neutral/queued `#6B7280`. Never use maroon for errors, so errors stay distinct from brand.
- **Data-source colour coding**, used consistently everywhere (map, traces, answers):
  - Local indicator data: maroon
  - Word documents: sand
  - Oxford Economics (external): teal `#0F766E`
- **Typography:** "IBM Plex Sans" for UI and "IBM Plex Mono" for IDs, JSON and numbers in tables. Use tabular numerals for all figures.
- **Feel:** sober, institutional, governmental, trustworthy. Generous whitespace on overview pages, compact density on tables. Use 8px radius and subtle 1px borders over heavy shadows.
- **Logo:** a placeholder slot top-left reading "KAP Console". Do not draw or imitate any official emblem; leave a neutral square placeholder where a client logo can go later.
- Light theme is primary. Include a dark theme toggle (dark warm greys, maroon lightened to `#C2456B` for contrast).

---

## 4. App shell (cloud-console pattern)

**Top bar** (dark maroon):
- Logo/product name.
- **Tenant switcher** (`SCEAI ▾`), like Azure's subscription picker. The AI team sees all tenants (SCEAI, Economic Affairs, sandbox, Default); tenant admins see only theirs and the control is read-only. Everything below is scoped to the selected tenant.
- **Global search / command palette** (Ctrl+K). Search any resource by name or ID (agents, jobs, collections, users) and offer quick actions ("Create agent", "Go to Agent Jobs").
- "+ Create" button with a dropdown of resource types.
- Environment badge (`TEST`), notifications bell (failed jobs, MCP down), help, user avatar menu.

**Left sidebar**: collapsible, grouped, with icons:
- **Home**: Overview dashboard
- **Orchestration**: Agents Map · Live Activity · Traces · Conversations · Feedback · Catalogue
- **AI**: Agents · Model Providers · Tools & MCP Servers
- **Data**: Collections · Connectors · Pipelines · Indicators · Ingest Packages
- **Operations**: Agent Jobs · Ingestion Jobs
- **Identity & Access**: Users · Groups · Roles · Access Grants · API Tokens
- **Governance**: Audit Log · Configuration Versions
- **Settings**: Tenants (AI team only) · Tenant settings

Join tables (User Groups, Collection Items, File Versions, Source Objects, Indicator Observations, Permissions) must NOT be menu items. They appear as tabs or sections inside their parent resource.

**Breadcrumbs** on every page: `SCEAI / AI / Agents / sceai_indicators_oxford / Jobs`.

---

## 5. Shared patterns (build once, reuse everywhere)

- **Resource list page:**
  - Header with title, short description, item count and a primary "Create" button.
  - Toolbar with search, filter chips (status, created by, date range: Today / 24h / 7d / custom) and a column chooser.
  - TanStack table with sortable columns, row selection, bulk actions, status badges, relative times ("12 min ago", exact time in a tooltip), and IDs shortened with copy-to-clipboard.
  - Pagination and an empty state with a clear call to action.
- **Resource detail page** (Azure "blade"):
  - Header with name, type icon, status badge, key facts (ID with copy, tenant, created, last modified), and action buttons (Edit, Run test, Duplicate, Delete under a ⋯ menu).
  - Tabs below the header. Related resources are always clickable chips that link to their detail pages.
- **Create wizard:**
  - A full-page stepper with a left step list, a form on the right and a "Review + create" final step (Azure style).
  - Inline validation, sensible defaults, and a summary of what will be created.
- **Side drawer** for quick inspection without leaving a list or the map.
- **JSON viewer** with syntax highlighting, collapse/expand and copy, for raw configs and tool payloads.
- **Status badges:** waiting, running (animated), succeeded, failed, cancelled; healthy, degraded, down.
- **Confirmation dialogs** for destructive actions; the user types the resource name to delete.
- **Toasts** for success and error; skeleton loaders.

---

## 6. Screens to design

### 6.1 Home / Overview (SCEAI tenant)
- **KPI cards:**
  - Jobs today
  - Job success rate
  - p95 job duration
  - Average tool calls per job
  - Active agents
  - Oxford MCP status (healthy/degraded/down)
- **Charts:**
  - Jobs over time (stacked by status)
  - Duration trend
  - Jobs by agent
  - Top tools by call count and error rate
- **"Needs attention" list:** failed jobs, timeouts, jobs that hit the tool-call or request limit, MCP errors, slow jobs, ingestion failures. Each row links to its trace.
- **Mini agents map preview** linking to the full map.
- **Resource summary tiles:** agents, collections, connectors, users, with counts and quick "Create" links.

### 6.2 Orchestration → Agents Map (the centrepiece)
A React Flow canvas with a view switcher at the top: **`KAP Agents` | `SCEAI Assistant pipeline`**. The SCEAI Assistant pipeline view is specified in 6.2.1.

The **KAP Agents** view shows how the tenant's KAP agents and their tools are wired and how traffic flows through them. Lay it out in **left-to-right swim-lanes**:

1. **Callers:** API clients and users/groups who run jobs (e.g. `sceai_analyst` via the `catalog_readers` group).
2. **Job queue:** `kap.agent` queue with depth, in-flight count and the tenant's max in-flight limit.
3. **Agents** (type `planner_and_executor`, each a node):
   - `sceai_indicators_agent` (local data only)
   - `sceai_indicators_oxford` (local + Oxford Economics)
   - Expanding an agent node reveals its execution loop: Plan → Tool calls (repeat, up to 15) → Compose answer.
4. **Tools:**
   - Local indicator tools: `find_indicator`, `get_indicator_value`, `actual_vs_target`, `get_time_series`, `get_change`, `compare_indicators`, `top_movers`, `get_status`, `get_narratives`, `get_achievements`, `query_indicators`
   - `hybrid_search` (documents)
   - Oxford MCP tools: `EconomicData`, `EconomicAnalysis`
   - Tools can be grouped into collapsible clusters.
5. **Data and models:**
   - Collection `sceai_indicators` (with its connector → pipeline lineage on hover)
   - Oxford Economics MCP server (external, teal, outside a dashed "tenant boundary")
   - Model providers: `agent_default` (Qwen2.5-32B-Instruct), `embed_default` (qwen3-embedding 1024-d), `chat_default`

The map follows the tenant switcher. The AI team can also pick "All tenants", which shows each tenant as a labelled group: SCEAI (2 agents), Economic Affairs (2) and sandbox (4, incl. the confidential pair with its own collections). The sandbox public and confidential groups must be shown as visibly separated.

Behaviour:
- **Mode toggle: `Live` | `Last 1h / 24h / 7d`.**
  - **Live:** animated particles travel along edges as requests flow. A node pulses while active. A live counter shows in-flight jobs. New requests appear in a small ticker at the bottom ("Job 93c7… · sceai_analyst · composing…"). Pause/resume button.
  - **Historical:** edge thickness = call volume, edge colour = error rate (grey → amber → red). Node badges show calls, p95 latency and error %.
- **Node card:** icon, name, type, health dot, and one key metric.
- **Click a node** → right-side drawer with tabs:
  - **Overview:** config summary, model, assigned collections, allowed tools, and limits such as timeout 180s, max retries 1, request limit 20, tool-call limit 15, task priority 3, max in-flight 3
  - **Metrics:** sparkline charts
  - **Recent runs:** links to traces
  - **Connections:** upstream/downstream
- **Click an edge** → call stats between the two nodes and sample traces.
- **Filters:** by agent, by data source (local / documents / Oxford), and errors only. "Highlight path" mode: select a single job and the map dims everything except the path that job took.
- Minimap, zoom controls, fit-to-view, auto-layout button and a legend for the data-source colours.

### 6.2.1 Agents Map → SCEAI Assistant pipeline view

SCEAI also runs **"Ask AI"**, a chat assistant for Qatar's economic indicators (English and Arabic answers). Its backend orchestrates several narrow AI agents in a **fixed, deterministic pipeline**: the models never calculate numbers. They only extract fields, choose from a list, or write text. Numbers come from plain code and are checked by a numeric verifier. The map must make this split obvious.

**Node types, visually distinct:**
- **AI agent** (rounded card, maroon left border, sparkle icon, shows which model it uses)
- **Deterministic code step** (square card, grey, gear icon)
- **Data store** (cylinder icon)
- **Model** (chip icon)

**Lanes, left to right:**
1. **Channels:** Ask AI web chat, `/ask` API.
2. **Understand:**
   - **Intent Agent** (AI, Qwen2.5-7B). Turns the question into structured fields: indicator, countries, periods, frequency, and a computation type (latest value, trend, period comparison, country comparison, country ranking, period ranking, min/max, difference, growth rate, general chat, out of scope).
3. **Resolve:**
   - Indicator / country / period resolvers (code, embedding match with BAAI/bge-m3).
   - **Indicator Picker** (AI, Qwen2.5-72B). A fallback branch, drawn with a dashed edge: it runs only when the resolver is unsure, and must choose a real indicator name from the catalogue or NONE.
4. **Compute:** compute engine (code) reads the Postgres indicators DB.
   - A parallel branch for article questions goes to retrieval from the SCEAI articles store (vector DB), then to the **Article Agent** (AI, 72B), which answers only from the retrieved passages and names its sources.
5. **Compose and verify:**
   - **Composer Agent** (AI, Qwen2.5-72B, streaming). The only agent that writes the final numeric answer, restating the computed facts.
   - Numeric verifier (code). Checks every number in the answer against the facts. On failure, a dashed edge goes to a "Template answer" fallback node.
6. **After the answer** (side agents, drawn below the main flow):
   - **Follow-up Agent** (AI, 7B). Suggests up to 3 next questions; never blocks the answer.
   - **Reader Agent** (AI, 72B). Runs on demand when a user presses "Read this for me" and rewrites the same facts in plain language. It is checked by the same numeric verifier.
7. **Models:**
   - Qwen2.5-72B-Instruct (main)
   - Qwen2.5-7B-Instruct (fast/router)
   - BAAI/bge-m3 (embeddings)

   Each model node shows requests/min, p95 latency and which agents use it.

**Behaviour:** same as the KAP view.
- Live particles; historical volume and error rates; a click opens a drawer.
- For an AI agent, the drawer shows its purpose, model, system-prompt preview (read-only), calls, p95 latency and failure rate.
- Highlight path for one conversation message.
- Show branch rates on edges: e.g. "Indicator Picker used on 6% of questions", "Verifier rejected 2.1% → template".
- A "Show deprecated agents" toggle (off by default) reveals the retired v1 agents greyed out with a "Deprecated" badge: Router, SQL, Analyst, Chart, Verifier (LLM). They were replaced because free-form SQL plus model arithmetic produced wrong numbers.

**Related pages to add under Orchestration:**
- **Conversations:**
  - A list of Ask AI sessions and messages, showing answer type (numeric, article, refusal, template fallback), language, latency and user feedback (👍/👎).
  - The message detail is a trace in the same style as 6.4. Stages: understanding → routed → resolved → retrieving → composing → verifying → (replace). Each stage shows the agent or code step that ran it, its inputs and outputs, and the provenance of every number (indicator, period, source, catalogue version).
- **Feedback:** negative feedback queue linked to the message trace.
- **Catalogue:** indicators the assistant can answer about, with version history.

Mock data: around 100 Ask AI messages over 7 days in English and Arabic. Arabic text in mock data is shown left-aligned inside LTR cards; no RTL layout needed. Mix answer types, with a few verifier rejections → template answers, a few Indicator Picker fallbacks, and some negative feedback.

### 6.3 Orchestration → Live Activity
- A streaming table/feed of jobs in progress and just finished. Each row shows:
  - User, agent and question (truncated)
  - Current phase (Queued → Planning → Calling tools → Composing) plus the tool currently being called and a tool-call counter against its limit (e.g. "4 / 15 tool calls")
  - Elapsed time against the 180s timeout, and status
- Queue panel: depth and in-flight count per queue (`kap.agent`, `kap.pipeline`) against the tenant's max in-flight limit.
- Clicking a row opens its trace.

### 6.4 Orchestration → Trace detail (one agent job, end to end)
An AWS X-Ray / distributed-tracing style view.

- **Header:**
  - Job ID, agent, user, status, total duration, created/updated times, retries
  - The submitted `user_prompt`
  - The final answer rendered nicely
- **Waterfall timeline:** horizontal bars for queue wait, each planning step (model call), each tool call and the final answer composition, with durations, colour-coded by data source. Failed or retried steps are marked clearly. Example:
  - queued 0.8s
  - plan (model call) 2.2s
  - `find_indicator` 310ms
  - `get_indicator_value` 180ms
  - `actual_vs_target` 150ms
  - Oxford `EconomicData` 2.4s
  - compose answer (model call) 3.1s
- **Limits meter:** model requests used (e.g. 5 / 20), tool calls used (6 / 15), elapsed vs the 180s timeout.
- **Selecting a bar** shows: input arguments (JSON), output (JSON), duration, and for model calls the model and token counts.
- **Answer provenance panel.** Every number in the final answer is linked to its source, kept in three separated sections:
  - **Local data:** indicator, period, actual vs target, unit, source organisation, file and row
  - **Document context:** document group
  - **External (Oxford Economics):** the exact public question sent
- **Data-leak guard check:** confirm that no local identifiers, values or tenant information were sent to Oxford.
- Tabs: Timeline · Answer & Provenance · Raw JSON · Logs. Actions: Re-run job, Copy link, Open in Agents Map (highlight path).

### 6.5 Agents (list + detail + create wizard)
- **List** columns: name, type (`planner_and_executor`), model, collections, tools count, Oxford enabled (yes/no), jobs in the last 24h, success rate and status.
- **Detail tabs:**
  - Overview (with a mini topology of this agent's tools and collections)
  - Configuration (form + JSON)
  - Tools & Collections
  - Access (which groups can run it)
  - Jobs
  - Metrics
  - Versions (configuration history with diff)
- **"Test agent" panel:** type a prompt, run it, and watch the planning steps and tool calls stream, with a link to the trace.
- **Create wizard steps:**
  1. Basics (name, description, type)
  2. Model (pick provider, limits)
  3. Knowledge (attach collections)
  4. Tools (local tools checklist, document search, MCP tools with an external-data warning)
  5. System instructions (editor with a template)
  6. Access (groups)
  7. Review + create

### 6.6 Tools & MCP Servers
- List MCP servers (e.g. `oxford_economics` → `https://services.oxfordeconomics.com/mcp`) with health, last check, latency and registered tools.
- "Check connection" action with an inline result.
- MCP server detail: tools exposed, which agents use them, call volume and error rate.

### 6.7 Data: Collections, Connectors, Pipelines, Indicators
- **Collection detail tabs:**
  - Overview (item count, last ingestion, source)
  - Items (replaces "Collection Items")
  - Source files and versions (replaces "Source Objects" and "File Versions")
  - Lineage: a small flow of Connector → Pipeline → Collection → Agents using it
  - Access
- **Indicator detail:**
  - Metadata (external ID, frequency Q/M/A, unit, source org)
  - Time-series chart of actual vs target
  - Observations table (replaces "Indicator Observations")
  - Quality warnings
- **Pipelines:** run history with status, rows ingested and errors, plus a "Run now" action.
- **Connector create wizard:** type (bucket / CSV / DOCX), source location, credentials (masked), test connection, then review.

### 6.8 Operations: Agent Jobs
- A redesigned version of the existing table. Columns:
  - Status badge
  - Short job ID with copy
  - Agent (link)
  - User (link)
  - Question preview
  - Duration
  - Retries
  - Created (relative time)
- Filter chips for status, agent, user and date range. Saved views ("My failed jobs", "Oxford jobs today").
- A summary strip above: total, succeeded, failed, running, avg duration.
- Row click opens the trace.

### 6.9 Identity & Access
- **Users:** list and detail. Detail tabs: Profile, Groups (replaces "User Groups"), Effective permissions, API tokens, Sign-in activity.
- **Groups:** members plus grants.
- **Access Grants:** a matrix view. Groups as rows, resources (agents, collections) as columns, role badges in cells. Also an "Effective access" checker: pick a user and a resource, and see whether they have access and why (which group, which grant).
- **Roles:** administrator / analyst / viewer, showing the permissions each includes.
- **API tokens:** create with an expiry date; show the token once with a copy button and warning; revoke.
- **Create user wizard:** details → groups → review.

### 6.10 Tenants (AI team only)
- Tenant cards: name, users, agents, collections, jobs today and health.
- **Create tenant wizard:**
  1. Name and ID
  2. Queue policies (`kap.agent`, `kap.pipeline`), priority, max in-flight
  3. Default model providers
  4. Initial admin user
  5. Review

  On completion, show a checklist of what was provisioned.

### 6.11 Governance: Audit log and Configuration versions
- Audit log as a filterable timeline (who, what, when, resource, before/after diff).
- Configuration versions with a side-by-side diff and "restore version" action.

---

## 7. Mock data (use realistic content)

Tenants:
- SCEAI (primary)
- Economic Affairs
- sandbox
- Default (system)

Users:
- `sceai_admin` (tenant admin)
- `sceai_analyst` (analyst)
- A few AI-team users

Agents (SCEAI):
- `sceai_indicators_agent`
- `sceai_indicators_oxford`

Collection: `sceai_indicators`, with about 8,100 observations from 3 CSV files.

Sample indicators:
- *Sector Contribution to GDP (Tourism)*, quarterly. Q4 2024: actual 8.8%, target 7.6%. Source: Qatar Tourism.
- *Consumer Price Inflation (YoY)*, monthly. Jan 2019: actual −0.5%, target −0.3%.
- *Non-Hydrocarbon Exports (share of total exports)*, annual. 2019: actual 32.04%, target 50%.
- *Strategic Food Reserve Coverage*, annual. 2024: 84 days, no target.

Sample Oxford answer: Qatar real GDP growth 2023 = 1.56%.

Generate around 50 jobs over the past 7 days: mostly succeeded, some failed (timeout, tool-call limit reached, MCP error, indicator not found) and a few running. Each job needs a full trace (planning steps + tool calls + durations) so the trace view and the map are populated. Provide a mock live-event generator (setInterval) that emits job events (queued, planning, tool call started/finished, composing, done) so the Live mode animates.

---

## 8. Quality bar

- Every list row and every related-resource mention navigates somewhere meaningful. No dead ends.
- Never show a raw UUID without a human name next to it. Use relative times with exact times in tooltips.
- Keyboard accessible, visible focus states, WCAG AA contrast (check maroon on tints).
- Responsive down to 1280px wide (primary) and usable at tablet width. The sidebar collapses to icons.
- Polished empty, loading and error states for every page.
- Start by building: the app shell, Home, Agents Map (both views, Live + historical), Trace detail, Conversations, Agent Jobs, Agent detail and the Create Agent wizard. Then the remaining screens.
