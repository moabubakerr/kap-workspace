// One-off: fold empty scan runs in the run page's related-runs panel.
const fs = require('fs');
const f = process.argv[2];
let s = fs.readFileSync(f, 'utf8');
const rep = (a, b) => { if (!s.includes(a)) throw new Error('missing: ' + a.slice(0, 70)); s = s.replace(a, b); };
rep(`  const fs = rel.after.map((x) => followUp(x, connName(D, x.connector_id), D.ours(x.id)));
  const before = rel.before.map((x) => followUp(x, connName(D, x.connector_id), D.ours(x.id)));`,
`  const fs = rel.after.map((x) => followUp(x, connName(D, x.connector_id), D.ours(x.id)));
  const before = foldEmptyScans(rel.before, D.ours);
  const after = foldEmptyScans(rel.after, D.ours);
  const row = (g: RunGroup) =>
    g.kind === 'run' ? <FollowRow key={g.job.id} f={followUp(g.job, connName(D, g.job.connector_id), D.ours(g.job.id))} D={D} /> : <EmptyScansRow key={g.jobs[0].id} jobs={g.jobs} name={connName(D, g.jobs[0].connector_id)} />;`);
rep(`            {before.map((f) => (
              <FollowRow key={f.job.id} f={f} D={D} />
            ))}`, `            {before.map(row)}`);
rep(`        {fs.map((f) => (
          <FollowRow key={f.job.id} f={f} D={D} />
        ))}`, `        {after.map(row)}`);
rep(`        ) : !fs.some((f) => f.job.connector_id) ? (`, `        ) : !fs.some((f) => f.job.connector_id && !isEmptyScan(f.job, D.ours(f.job.id))) ? (`);
rep(`function FollowRow({ f, D }: { f: FollowUp; D: LiveRunData }) {`, `function EmptyScansRow({ jobs, name }: { jobs: KapJob[]; name: string }) {
  return (
    <li className="flex flex-wrap items-center gap-2 text-[13px] text-ink-muted">
      <MinusCircle size={16} className="text-ink-subtle" />
      {emptyScansLabel(jobs, name)}
    </li>
  );
}

function FollowRow({ f, D }: { f: FollowUp; D: LiveRunData }) {`);
rep("  earlierWork, followUp,", "  earlierWork, emptyScansLabel, foldEmptyScans, followUp, isEmptyScan,");
rep("  type FollowUp, type KapFileItem,", "  type FollowUp, type KapFileItem, type RunGroup,");
fs.writeFileSync(f, s);
console.log('ok');
