// One-off: live agent wizard defaults to entity_id "none" and accepts a preset
// (collection from a records dataset); Agents page opens it from ?create=1&collection=.
const fs = require('fs');
const rep = (f, a, b) => { let s = fs.readFileSync(f, 'utf8'); if (!s.includes(a)) throw new Error(`${f}: missing ${a.slice(0, 70)}`); fs.writeFileSync(f, s.replace(a, b)); };
const LF = 'src/features/v35/agents/liveForms.ts';
rep(LF, "  BLOCK_START, ENTITY_MODE_L, needsSearch,", "  BLOCK_START, ENTITY_MODE_L, NO_SOURCE_ENTITY, needsSearch,");
rep(LF, "opts: [ENTITY_MODE_L.group, ENTITY_MODE_L.fixed], val: ENTITY_MODE_L[c.mode], hint: `Collection document group:",
        "opts: [ENTITY_MODE_L.fixed, ENTITY_MODE_L.group], val: ENTITY_MODE_L[c.mode], hint: `Fixed value (default \"none\"): hybrid_search leaves out the entity given here, so a value that is no group searches everything. Collection document group:");
rep(LF, "export function liveAgentWizard(o: LiveOpts, names: string[], finish: (v: FormValues) => SaveResult): WizardSpec {",
        "/** Preset for a new agent, e.g. from a records dataset: its document collection, searched with hybrid_search. */\nexport interface AgentPreset {\n  colls?: string[];\n}\n\nexport function liveAgentWizard(o: LiveOpts, names: string[], finish: (v: FormValues) => SaveResult, preset?: AgentPreset): WizardSpec {");
rep(LF, "    initial: { type: TYPE_L.workflow, colls: [], tools: [], inSchema: NONE, outSchema: NONE, model: o.models[0] || '', eidMode: ENTITY_MODE_L.group, eidValue: '' },",
        "    initial: {\n      type: preset?.colls?.length ? TYPE_L.planner_and_executor : TYPE_L.workflow,\n      colls: preset?.colls ?? [],\n      tools: preset?.colls?.length ? [SEARCH_TOOL] : [],\n      inSchema: NONE,\n      outSchema: NONE,\n      model: o.models[0] || '',\n      // verified on the stand: entity_id is the entity hybrid_search leaves out, so the default is a non-group value\n      eidMode: ENTITY_MODE_L.fixed,\n      eidValue: NO_SOURCE_ENTITY,\n    },");
const B = 'src/features/v35/agents/build.ts';
rep(B, "  create: () => void;", "  /** opens the create wizard; `preset` pre-selects collections (live tenant) */\n  create: (preset?: { colls?: string[] }) => void;");
const U = 'src/features/v35/agents/useAgents.ts';
rep(U, "      a.create = () => {\n        const o = agentsLiveStore.get().opts;", "      a.create = (preset) => {\n        const o = agentsLiveStore.get().opts;");
rep(U, "          liveAgentWizard(o, DD().agents.map((x) => x.id), (v) => {", "          liveAgentWizard(o, DD().agents.map((x) => x.id), (v) => {");
const P = 'src/features/v35/agents/AgentsPage.tsx';
rep(P, "import * as React from 'react';", "import * as React from 'react';\nimport { useSearchParams } from 'react-router-dom';");
rep(P, "  useCrumbs([]);", `  useCrumbs([]);
  // ?create=1&collection=<name>: opened from a records dataset ("Create an agent that searches …")
  const [params, setParams] = useSearchParams();
  const started = React.useRef(false);
  React.useEffect(() => {
    if (started.current || params.get('create') !== '1') return;
    started.current = true;
    const coll = params.get('collection');
    setParams({}, { replace: true });
    c.a.create(coll ? { colls: [coll] } : undefined);
  }, [params, setParams, c.a]);`);
console.log('ok');
