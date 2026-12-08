// One-off: the live Runs list hides empty data source scans by default.
const fs = require('fs');
const f = process.argv[2];
let s = fs.readFileSync(f, 'utf8');
const rep = (a, b) => { if (!s.includes(a)) throw new Error('missing: ' + a.slice(0, 70)); s = s.replace(a, b); };
rep("import { liveRunsSection } from './LiveRunView';", "import { liveRunsSection } from './LiveRunView';\nimport { isConsoleRun } from './consoleRuns';\nimport { isEmptyScan } from './runView';");
rep("  const [f, setF] = React.useState<ListFilters>({});", "  const [f, setF] = React.useState<ListFilters>({});\n  /** KAP registers a run for every scan; scans that found nothing are hidden unless asked for */\n  const [showEmpty, setShowEmpty] = React.useState(false);");
rep("  const live = c.live && K;", `  const live = c.live && K;
  const emptyIds = new Set(live ? K!.jobs.filter((j) => isEmptyScan(j, isConsoleRun(j.id))).map((j) => j.id.slice(0, 8)) : []);`);
rep(`            ...liveRunsSection({
              runs,`, `            ...liveRunsSection({
              runs: showEmpty ? runs : runs.filter((r) => !emptyIds.has(r.id)),`);
rep(`            note: [
              'Newest first. A data source scan that finds new or changed files starts its own run; "Run now" processes files the data source has already found.',`, `            note: [
              'Newest first. A data source scan that finds new or changed files starts its own run; "Run now" processes files the data source has already found.',
              !showEmpty && emptyIds.size ? \`\${emptyIds.size.toLocaleString('en-US')} data source scans that found nothing new are hidden.\` : '',`);
rep(`      <LiveBanner live={c.liveState} what="ingestion runs (KAP pipeline jobs)" />`, `      <LiveBanner live={c.liveState} what="ingestion runs (KAP pipeline jobs)" />
      {live && (
        <label className="mb-2 flex w-fit cursor-pointer items-center gap-2 text-[13px] text-ink-body">
          <input type="checkbox" checked={showEmpty} onChange={(e) => setShowEmpty(e.target.checked)} />
          Show data source scans that found nothing new{emptyIds.size ? \` (\${emptyIds.size.toLocaleString('en-US')})\` : ''}
        </label>
      )}`);
fs.writeFileSync(f, s);
console.log('ok');
