# Handoff: KAP Console (React + TypeScript)

Build guide for Claude Code. Read this whole file before writing code.

---

## 1. Overview

**KAP** is a multi-tenant AI agent platform. **KAP Console** is its admin console.

- **KAP platform** = the shared runtime (model serving, `kap.agent` / `kap.pipeline` queues, MCP registry, identity, audit). Operated by the **AI team**.
- **Projects** run on KAP. Each project has its own agents, data, users and limits. Projects in the mock data: **SCEAI** (primary, Supreme Council for Economic Affairs and Investment, Qatar), **Economic Affairs**, **sandbox**, **Default** (system project).
- SCEAI's main product is **Ask AI**, a bilingual (EN/AR) chat assistant for economic indicators. Every Ask AI request enters the `kap.agent` queue and runs a **fixed, deterministic pipeline**: AI agents only extract fields, choose from a list, or write text; **code computes every number**; a **numeric verifier** checks every number before the answer is shown.

Two user groups:
1. **Project admins** (e.g. `sceai_admin`): manage users, access, data, agents in their own project. Need clarity and guided flows.
2. **AI team** (e.g. `m.alkuwari`, `r.haddad`): work across all projects; need density, traces, raw detail.

English only, LTR. Arabic text appears inside data (questions, aliases) only, left-aligned inside LTR cards.

---

## 2. About the design files

`KAP Console.html` in this folder is a **design reference built in HTML** (self-contained, opens in any browser, fully clickable with mock data). It is **not production code**. Recreate it in the stack below. Open it side by side while building; when this README and the HTML disagree on a visual detail, the HTML wins.

## 3. Fidelity

**High-fidelity.** Colours, type, spacing, copy and interactions are final. Recreate pixel-close using shadcn/ui + Tailwind, themed with the tokens in §6.

---

## 4. Tech stack (required)

- React 18 + TypeScript + Vite
- Tailwind CSS + shadcn/ui (Radix primitives)
- lucide-react icons (stroke 1.75)
- React Router (deep links per resource and tab, e.g. `/p/sceai/agents/:id/versions`)
- TanStack Table (grids), TanStack Query (data, mocked)
- Recharts for standard charts; hand-rolled SVG is fine for the tiny sparklines, gauges and the agents map
- Agents map: plain absolutely-positioned nodes + SVG edges is what the design does; `@xyflow/react` is acceptable if it reproduces the same look (fixed lanes, no free-drag needed)
- Mock layer: `src/mocks/*.ts` behind `src/api/client.ts`. Swapping to the real REST API must only change the client.

Folder structure:
```
src/
  app/            routes, AppShell, providers
  features/
    overview/  agents-map/  traces/  conversations/  feedback/  catalogue/
    agents/  providers/  mcp/  collections/  connectors/  pipelines/  indicators/
    packages/  jobs/  ingestion/  users/  groups/  roles/  grants/  tokens/
    audit/  configs/  reports/  settings/  platform/
  components/ui/       shadcn
  components/common/   ResourceListPage, DetailHeader, StatusPill, KpiCard, Sparkline,
                       HalfGauge, Ring, JsonViewer, Breadcrumbs, EmptyState, ConfirmDelete,
                       WizardLayout, SideDrawer, CommandPalette
  mocks/  types/  api/
```

---

## 5. Information architecture & routing

### Scope model
A **scope switcher** in the top bar chooses between:
- `Platform · KAP` → routes under `/platform/*`
- `Project · <name>` → routes under `/p/:projectId/*`

Sidebar contents change with scope. Breadcrumbs always start with `KAP`, e.g. `KAP / SCEAI / Orchestration / Agents map`, `KAP / Shared services / Model serving`.

### Project sidebar (SCEAI)
| Group | Items (route) |
|---|---|
| Home | Overview (`/p/:id`) |
| Orchestration | Agents map (`/map`), Traces (`/traces/:jobId`), Conversations (`/conversations`, `/conversations/:msgId`), Feedback (`/feedback`), Catalogue (`/catalogue`, `/catalogue/:code`, `/catalogue/publish`) |
| AI | Agents (`/agents`, `/agents/:id/:tab`, `/agents/new`), Model providers, Tools & MCP servers |
| Data | Collections (`/collections/:id`), Connectors, Pipelines, Indicators, Ingest packages |
| Operations | Agent jobs, Ingestion jobs |
| Identity & access | Users (`/users/:id/:tab`), Groups, Roles, Access grants, API tokens |
| Governance | Audit log, Configuration versions, Scheduled reports |
| Project | Project settings |
| KAP platform | Platform overview (link to `/platform`) |

There is **no** "Live activity" page (removed). Join tables (User Groups, Collection Items, File Versions, Source Objects, Indicator Observations, Permissions) are never menu items; they are tabs/sections inside parents.

### Platform sidebar
KAP platform: Overview, Projects · Shared services: Model serving, MCP registry, Queues & workers · Platform access: AI team & admins · Governance: Platform audit · Open a project: SCEAI, Default · system.

### Default project
Selecting **Default** shows a system-project overview (3 service identities, default model providers, default queue policies, projects created from defaults). Every other page under Default shows an empty state: "No {resource} in the Default project", with "Switch to SCEAI" and "Default overview" buttons. Economic Affairs and sandbox appear greyed out in the switcher ("Not in this prototype").

---

## 6. Design tokens

The base is the Single Window design system, **re-themed to Qatar maroon** (no navy, no gold). Light theme only in this version.

### Colour
| Token | Hex | Use |
|---|---|---|
| brand | `#8A1538` | primary buttons, active nav, links, focus, selected |
| brand-strong / top bar | `#6B0F2B` | hover/pressed, top bar background |
| brand-tint | `#F6E8EC` | selected rows, active nav bg, AI icon bg |
| brand-tint-2 | `#EBD0D8` | subtle highlights |
| page | `#F7F5F3` | app background |
| surface | `#FFFFFF` | cards |
| surface-sunken | `#F3F0EE` | table headers, wells |
| surface-hover | `#F0ECEA` | row/item hover |
| text-strong | `#1F1A1C` | headings |
| text-body | `#2E2729` | body |
| text-muted | `#5C5457` | secondary |
| text-subtle | `#766E71` | eyebrows, axis labels |
| border-subtle | `#E4DFDD` | card borders, row dividers |
| border-default | `#D2CBC9` | inputs, chips |
| border-strong | `#A8A0A3` | checkboxes |
| sand (accent) | `#C8B49A`, ink `#6E5A38`, tint `#F4EEE6` | documents/articles, secondary series |
| teal (external) | `#0F766E`, tint `#E3F1EF` | Oxford Economics, external |
| success | `#1E7B4F` fg `#17633F` bg `#E8F3ED` border `#C9E4D5` |
| warning | `#B7791F` fg `#8A5A12` bg `#FBF3E3` border `#F1DDB4` |
| danger | `#C0352B` fg `#A12B23` bg `#FBECEA` border `#F2CBC7` |
| info | `#2B6CB0` bg `#EAF1F9` |
| neutral/queued | `#6B7280` |
| platform dark | `#1F1A1C` | KAP mark background |

Never use maroon for errors. Data-source colour coding everywhere: **local indicator data = maroon**, **documents/articles = sand**, **Oxford = teal**, **model/code = grey `#8C8487`**.

### Typography
- UI: **IBM Plex Sans** 400/500/600/700. Codes, IDs, numbers in tables: **IBM Plex Mono** 400/500/600.
- `font-variant-numeric: tabular-nums` on the app root.
- Base 14px. Page h1 24px/600 (`-0.01em` on big headlines). Section h2 15px/600. Card titles 12.5–13px/500. Big metric 22–26px/600. Eyebrows 11px/600 uppercase `letter-spacing:.08em`. Helper 11.5–12px.
- Sentence case everywhere. No emoji anywhere (feedback uses thumbs icons).

### Shape & elevation ("refined" look)
- Radius: cards **4px**, small controls/chips **3px**, avatars/dots 50%.
- Borders 1px hairlines; **no resting shadows** on cards. Menus `0 6px 16px rgba(31,26,28,.12)`. Modal/palette `--shadow-xl`.
- Primary button is **flat** maroon (no gradient).
- Accent stripes: 3px top border on status/health cards, 4px left border on AI-agent nodes.
- Focus ring `0 0 0 3px rgba(138,21,56,.3)`.
- No decorative infinite animation (only live particles on the map and a spinner where work is in progress).

### Spacing
4px grid. Page padding `16px 32px 48px`; content max-width 1320–1440px. Card padding 14–20px. Grid gaps 10–16px. Tables: cell padding `9px 12px`, 13px text.

---

## 7. App shell

### Top bar (56px, `#6B0F2B`, bottom border `rgba(0,0,0,.25)`)
Left → right:
1. Sidebar toggle icon button (34×34, hover `rgba(255,255,255,.12)`).
2. Logo placeholder: 32×32 dashed white box reading "LOGO" (do not draw any emblem) + "KAP Console" 15px/600.
3. Divider (1×28, `rgba(255,255,255,.18)`).
4. **Scope switcher** (40px tall): icon tile (28px, `rgba(255,255,255,.14)`) + two-line label (`PROJECT`/`PLATFORM` 10px uppercase 65% white, name 13.5px/600) + chevron. Dropdown (340px, white card): section "Platform" → KAP platform; section "Projects on KAP" → SCEAI, Economic Affairs (disabled), sandbox (disabled), Default. Each row: 28px initials tile, name, description, check on current.
5. **Search** (centred, flex, min-width 200, max 560, 38px, bg `rgba(0,0,0,.18)`): placeholder "Search agents, conversations, traces, indicators" + `Ctrl K` key chip. Opens the command palette.
6. **Create** split button (white, maroon text) → menu: Agent (Guided wizard), Collection, Connector, Pipeline, User, API token, Project (AI team).
7. Divider, **Notifications** icon (sand badge "4", list of failed jobs / MCP degraded / tool-call limit / ingestion skip), **Help** icon, **user chip** (MK avatar + chevron; tooltip "Mariam Al-Kuwari · AI team · admin").

No environment badge.

### Command palette (Ctrl/⌘+K, Esc closes)
640px centred modal, 12px radius. Sections: Actions (Create agent, Go to Agent jobs, Open agents map), Resources (agents, collection, users), Recent jobs. Each row icon + name (mono for resource names) + description + type. Footer hint row.

### Sidebar (232px, white, right border)
Top identity block: 34px tile (`SC` maroon on tint for SCEAI; `KAP` white on `#1F1A1C` for platform; `DF` for Default), eyebrow (`PROJECT ON KAP` / `PLATFORM`), name, one-line description. Then groups with 11px uppercase labels and 32px items (icon 16 + label 13.5). Active item: `brand-tint` bg, maroon text, 600.

### Breadcrumbs
12.5px muted, chevron separators, last crumb strong/600. Padding `14px 32px 0`.

---

## 8. Screens

Reproduce copy exactly from the HTML. Highlights below.

### 8.1 SCEAI Overview (`/p/sceai`)
1. **Header**: 48px `SC` tile, h1 "SCEAI", subtitle "Project on KAP · Supreme Council for Economic Affairs and Investment", search button (opens palette).
2. **This week** (h2 + "13 – 19 Nov 2026 · compared with the previous week"), 4-up auto-fit grid (min 230):
   - **Questions answered** (spans 2 columns): 508 `+21%`. SVG line chart, 7 points (Thu…Today: 64, 67, 50, 75, 82, 88, 82), maroon 2.5px line + 10% maroon area, labelled point markers (white fill, maroon 2px ring, value above), previous week dashed grey (`#A8A0A3`). Below: "How they were answered" split bar (SCEAI indicators 61% maroon, Articles 18% sand, Oxford 10% teal, Chat/out of scope 11% `#A8A0A3`) + legend + "Previous week · 420".
   - **Answer time**: "3.1 s median · p95 3.9 s", target `< 6 s`. Small SVG: p50 line maroon, p95 line `#D08AA0`, band between them maroon 10%, target dashed red line.
   - **User feedback**: half-circle gauge (r=50, 12px stroke; red track then green arc = 86/93), "92% helpful" centred, legend 86 helpful / 7 not helpful / "+2 pp vs last week". Below: "Why answers were not helpful" with red 8px squares per count (Not answered (template) 2, Wrong indicator 2, Wrong period 1, Wrong source 1, Too long 1) and "4 open".
   - **Language**: ring donut EN 62% maroon / AR 38% sand, "Arabic +4 pp".
3. **Quick actions**: outline 36px buttons with maroon icon: Ask a test question, Publish catalogue version, Run ingestion, Create agent, Invite user, Schedule report.
4. **Resources** tiles (auto-fill min 210): icon tile, name, health dot, big count, one-line status: Agents 8, Conversations 508, Catalogue 214, Collections 1, Pipelines 2, MCP servers 1, Users 6, Scheduled reports 4.
5. Two columns:
   - **Needs your attention**: header chips "1 critical", "2 warnings". Alert cards: 34px round severity icon, `CRITICAL`/`WARNING` label + time, title 14/600, explanation, tag chips, outlined maroon action button (Open trace / Check connection / Open catalogue).
   - **Health**: "3 of 5 services healthy" + 5-segment bar; tiles with 3px top stripe: Ask AI pipeline 97.9% verified, kap.agent queue 6/8 in flight, Oxford MCP 16% errors, Model serving 62% capacity, Pipelines 6 h since last run; each with sparkline + status line.

### 8.2 Agents map (`/p/sceai/map`) — centrepiece
Header: h1 "Agents map" (nowrap) + "Live · 6 in flight" green badge; mode switch **Live | Last 1 h | 24 h | 7 d**.

Map card:
- **Toolbar**: "Ask AI pipeline · 8 AI agents · 8 code steps · 3 models", Highlight path toggle ("Highlighting message 7f21a9"), Deprecated v1 toggle, zoom group (− / 100% / + / fit; steps 50–125%, fit = 60%).
- **Canvas** 1840px wide, scrollable, background `#FCFBFA`, alternating column stripes `rgba(240,236,234,.35)`. Numbered lane headers (maroon mono number chip): 01 Channels · 02 Queue · 03 Understand & route · 04 Resolve · 05 Compute · 06 Compose & verify · 07 Models. Dashed vertical line between Channels and Queue labelled "Runs on the KAP platform · SCEAI project".
- **Nodes** (190px wide): header (26px icon tile + name 12.5/600 + health dot + subtitle 11px), chips (model chip mono maroon-on-tint; tag e.g. Fallback/Side agent/planner_and_executor), footer metric line above a hairline. Node types:
  - AI agent: white, **4px maroon left border**, round icon tile with mono "AI" mark.
  - Code step: `surface-sunken`, square corners, gear icon.
  - Data store: database icon. Model: sand tint, chip icon. External: teal tint, **dashed** teal border, globe icon. Queue: layers icon.
- **Nodes and flow**: Ask AI web chat, `/ask` API → `kap.agent` queue → **Intent Agent** (Qwen2.5-7B) → (a) `sceai_indicators_agent` (Qwen2.5-72B, planner_and_executor) → Indicator/country/period resolvers (code, bge-m3) → [dashed fallback] **Indicator Picker** (72B) → Compute engine (code) ↔ Indicators DB (Postgres, catalogue v2026.11.3) → **Composer Agent** (72B, streaming) → Numeric verifier (code) → [dashed] Template answer; (b) articles: Intent → Article retrieval (code) ↔ SCEAI articles (vector store) → **Article Agent** (72B); (c) Oxford: Intent → `sceai_indicators_oxford` (72B) → **Leak guard** (code, strips local data) → **Oxford Economics MCP** (external) → Composer; (d) chat/out of scope: Intent → Composer. "After the answer" dashed box: **Follow-up Agent** (7B) and **Reader Agent** (72B, re-checked by the verifier). Models column: Qwen2.5-72B-Instruct, Qwen2.5-7B-Instruct, BAAI/bge-m3.
- **Edge labels** (pill, white, sit in gaps, never over nodes): "SCEAI indicators 61%", "Articles 18%", "General chat / out of scope 11% → Composer", "Indicator Picker used on 6% of questions" (amber), "Verifier rejected 2.1% → template" (amber), "Oxford Economics 10%", "0 blocked · 7 d" (green), "Errors 16% · retried once" (amber), "Same numeric check".
- **Live mode**: active edges maroon (teal for Oxford) with particles (`<animateMotion>` 3.5px dots); idle edges `#CFC8C6`. **Historical**: edge width = volume, fallback edges amber, external errors red; node metrics switch to 7-day stats.
- **Highlight path** dims nodes/edges not on the selected message's route to 30% / 15%.
- **Deprecated v1** toggle adds a dashed band below the map with greyed, struck-through cards: Router, SQL Agent, Analyst Agent, Chart Agent, Verifier (LLM), each with why it was retired.
- **Side drawer** (opens only when a node is clicked; has an **X** close button; canvas takes full width when closed): icon + name + kind + health dot; purpose; 3 stats (calls, p95, failed/rejected); 7-day sparkline; key/value details; **Connections** list (From/To, click jumps to that node); read-only system prompt (mono, v2.4 lock); footer buttons "Recent conversations", "Sample trace".
- **Footer strip**: legend (AI agent, Code step, Data store, Model, External, Fallback) + live ticker of in-progress messages.

### 8.3 Trace detail (`/p/sceai/traces/93c7a1f2`)
Header (ID, status pill, agent, user, duration, created/updated, retries, queue) + actions Copy link / Open in agents map / Re-run job. Cards: `user_prompt`, rendered answer with provenance chips (maroon = local `L1`, teal = Oxford `X1`); Limits meters (model requests 3/20, tool calls 4/15, elapsed 9.8 s / 180 s) + green "Data-leak guard passed". Tabs: **Timeline** (waterfall: queued, plan, find_indicator, get_indicator_value, plan step 2, actual_vs_target, Oxford EconomicData, compose; bars coloured by source; selected span shows input/output JSON), **Answer & provenance** (3 separate cards: Local data, Document context, External with exact question sent and leak checks), **Raw JSON**, **Logs** (time / level / message).

### 8.4 Conversations, message detail, Feedback
- **Conversations**: summary strip (messages 508, numeric 61%, article 18%, refusal/chat 17%, template fallback 8, Arabic 38%, negative feedback 7), filters, table (message, user, lang chip, question, answer-type badge, pipeline path, latency, thumbs icon, when). Row → message detail.
- **Message detail**: question, answer with numbered number chips, suggested follow-ups (wrap, 8px radius), Understanding card (computation, indicator "via Indicator Picker", countries, periods, frequency), verifier pass banner; **pipeline trace** stages (understanding → routed → resolved → retrieving → composing → verifying → replace) with bars, clickable to show input/output; **Number provenance** table (value, indicator, period, source, produced by, catalogue version, verifier).
- **Feedback**: summary strip, filter chips, negative feedback table (reason, comment, status, Open trace).

### 8.5 Catalogue
- **List**: header "Catalogue 214 indicators" + "Publish new version". Table (name maroon link + Arabic name, code, freq, coverage, periods, aliases EN/AR, status) + Version history card.
- **Indicator page** (`/catalogue/:code`): back link; EN + AR names; code, version, source, updated; KPIs (latest, target or "No target", questions 7 d, accuracy 98%); Metadata grid; **Actual vs target** chart built from that indicator's own series (y-axis fitted to its unit; no target → title "Actual values", no dashed line, "No target defined"); latest 8 observations; aliases EN/AR chips; "How Ask AI answers about it" (direct vs Picker bar, top questions); entry history.
- **Publish flow** (`/catalogue/publish`): strip v2026.11.3 → v2026.11.4 with chips (+1 added, ~7 changed, −1 retired, +12 Arabic aliases). Left step list: 1 Changes (table with before struck/red, after green), 2 Checks (5 pass + 1 warning "Arabic alias coverage"; regression results 120 EN + 80 AR: correct numbers 99.0%, resolved directly 94%, Arabic 97.5%, median 3.1 s), 3 Review and publish (version, rollout select: immediately / staged 10% 24 h / scheduled 02:00, release notes, info box, acknowledge checkbox). Footer: Save as draft / Back / Next / "Publish v2026.11.4" → success banner "v2026.11.4 is live".

### 8.6 Agents
- **List** (8): sceai_indicators_agent, sceai_indicators_oxford (planner_and_executor, Qwen2.5-72B, sceai_indicators), Intent, Indicator Picker, Composer, Article, Follow-up, Reader (pipeline steps). Columns: name+desc, type+group, model, data, tools, Oxford badge, calls 24 h, success, status.
- **Detail** (`sceai_indicators_oxford`): header with ID copy, tenant, type, created, modified v6; actions Edit / Test agent / ⋯. Tabs: Overview (KPIs, topology strip model → agent → tools → collection/MCP, recent jobs, **Test agent** panel streaming plan + tool steps), Configuration (form + JSON), Tools & collections, Access, Jobs, Metrics (jobs/day, time breakdown by source, failure reasons), Versions (list + side-by-side diff + Restore).
- **Create agent wizard** (`/agents/new`): left step list (Basics, Model, Knowledge, Tools, System instructions, Access, Review + create); shown at step 4 Tools with local tools checklist, hybrid_search, Oxford MCP tools and amber warning "Calls leave the SCEAI project boundary…".

### 8.7 Data
- **Collections** (`sceai_indicators`): KPIs, Lineage (connector → pipeline → collection → agents), Source files & versions table.
- **Indicators**: list + detail (metadata, actual vs target, quality warnings, observations).
- **Pipelines**: KPI strip (pipelines 2, runs 9, rows 32,310, success 88.9%, kap.pipeline 0/2); one card per pipeline with a **step flow** (Read → Parse/Extract → Validate/Chunk → Upsert/Embed → Publish; each step status dot, detail, output; warning steps amber), schedule / last / next / output, **last 12 runs** strip of coloured squares, warning bar for skipped file; **Run history** table (step segment strip, rows, errors, duration bar, triggered by, failure reason under status).
- **Tools & MCP servers**: oxford_economics card with "Check connection" → spinner → green result (handshake 412 ms, TLS valid, 2 tools); tools table; built-in tools table.

### 8.8 Identity, governance, settings
Users (list + detail tabs Profile / Groups / API tokens / Sign-in), Access grants (group × resource role matrix + **Effective access checker** with path chips user → group → grant → permission), Roles (permission checklist cards), API tokens (show-once card with copy + warning, table with Revoke), Audit log (timeline with before/after diffs), Configuration versions (side-by-side diff + Restore), **Scheduled reports** (list; edit panel with section checkboxes, frequency/range/format/delivery segmented controls, recipients; live PDF page-1 preview; delivery history), Project settings (generic table).

### 8.9 KAP platform overview (`/platform`)
1. Header: 48px `KAP` tile (`#1F1A1C`), "KAP platform", "4 projects on shared infrastructure · 2 services need attention", Open SCEAI / Create project.
2. **How KAP is organised** card: eyebrow + title "Projects run their own agents and data on shared services". Project cards (3px top stripe in project colour: SCEAI maroon, Economic Affairs sand, sandbox teal, Default grey): initials tile, name, description, health badge, 3 metrics (agents, requests, success), kap.agent bar. Connector lines with label "all projects use". **Shared services** panel (sunken): Model serving 62% capacity, Queues & workers 8/10 busy, MCP registry 16% Oxford errors, Identity 23 active users, Audit 1,982 events.
3. **Requests per day** card: 1,240 `+14% on last week`; **small multiples** — one card per project (SCEAI 508 45% +21%, Economic Affairs 412 36% +6%, sandbox 270 19% −4%) each with 7 daily bars (today full colour, others 60% alpha), dashed average line, day labels, footer "Peak N Day · Avg N/day".
4. Other platform pages: Projects (cards + last-provisioned checklist), Model serving, MCP registry, Queues & workers, AI team & admins, Platform audit (generic tables).

---

## 9. Shared patterns & behaviour

- **ResourceListPage**: title + count + description + primary Create; toolbar (search, filter chips, date range Today/24 h/7 d/Custom, Columns); TanStack table (sortable, row selection with bulk bar "2 selected · Re-run · Cancel · Export", status pills, relative times with exact time tooltip, short IDs with copy); pagination; empty state.
- **Detail header**: icon tile, name, status, facts (ID copy, project, created, modified), actions, then tabs (deep-linked).
- **WizardLayout**: left step list (done = filled maroon ✓, current = tint bg + maroon ring, todo = grey ring), right card with sunken footer (Cancel left; Back / Next right).
- **StatusPill** mapping: running→info, succeeded/approved→green, failed/rejected→red, waiting/queued→neutral, partial/hold/degraded→amber.
- **JSON viewer**: keys maroon, strings teal, numbers `#2B6CB0`, literals amber, punctuation muted; copy button.
- **Confirm delete**: type the resource name.
- **Toasts** success/error; skeletons on load; every page has empty and error states.
- Every list row and related-resource mention navigates somewhere. Never show a UUID without a human name.
- Responsive: primary 1280px+, usable at ~900px (grids use `auto-fit/minmax`, long labels ellipsize, headers wrap). Watch for: no text overlap, labels never clipped inside fixed bars, sidebar never covered.
- Keyboard: Ctrl/⌘+K palette, Esc closes menus/palette/drawer, visible focus rings, AA contrast.

## 10. State (client)
`scope` (`platform` | `project`), `projectId`, map: `mode` (`live|1h|24h|7d`), `selectedNodeId | null`, `highlightPath`, `showDeprecated`, `zoom`; trace `tab`, `selectedSpanId`; agent `tab`; catalogue `selectedCode`, publish `step`, `published`; reports form state; open menus. Server data via TanStack Query hooks per resource; a mock live-event generator (setInterval) drives map particles and in-flight counts.

## 11. Mock data (in `src/mocks`)
Use the exact names, numbers and copy visible in the HTML: projects, users (`sceai_admin`, `sceai_analyst`, `m.alkuwari`, `r.haddad`, `j.thomas`, `api:dashboards-svc`), 8 agents, models, tools (11 local indicator tools + `hybrid_search` + `EconomicData`, `EconomicAnalysis`), collection `sceai_indicators` (8,104 observations, 3 CSV + 12 DOCX), indicators (Tourism share of GDP Q4 2024 8.8% vs 7.6%; CPI Jan 2019 −0.5% vs −0.3%; Non-hydrocarbon exports 2019 32.04% vs 50%; Food reserve 2024 84 days no target), ~50 jobs and ~100+ Ask AI messages (EN/AR, with template fallbacks, Picker fallbacks, negative feedback), each with full trace spans.

## 12. Assets
- Icons: lucide-react only. The "AI" mark on AI agents is mono text "AI", not a sparkle.
- Logo: placeholder slot only. No official emblems, no imagery.
- Fonts: IBM Plex Sans / Mono (Google Fonts or self-hosted).

## 13. Files
- `KAP Console.html` — the complete clickable design reference (self-contained). Use the sidebar and scope switcher to visit every screen.

## 14. Suggested build order
1. Tokens + Tailwind theme + shadcn setup; AppShell (top bar, scope switcher, sidebar, breadcrumbs, palette).
2. Mock layer + types + API client.
3. SCEAI Overview, Agents map, Trace detail, Conversations + message detail.
4. Agents list/detail/wizard, Catalogue (list, indicator, publish), Pipelines.
5. Remaining resource pages via the shared list/detail patterns.
6. Platform overview + platform pages, Default project states.
7. Polish: empty/loading/error states, responsiveness, keyboard and contrast pass.
