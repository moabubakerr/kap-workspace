// One-off: run page shows the run just before a zero-file run (and runs after).
const fs = require('fs');
const f = process.argv[2];
let s = fs.readFileSync(f, 'utf8');
const rep = (a, b) => { if (!s.includes(a)) throw new Error('missing: ' + a.slice(0, 70)); s = s.replace(a, b); };
// ZeroBox gets the earlier run
rep("      {zero && <ZeroBox D={D} srcs={srcs} />}", "      {zero && <ZeroBox D={D} srcs={srcs} />}");
rep(`function ZeroBox({ srcs }: { D: LiveRunData; srcs: { name: string; interval: string | null }[] }) {
  const z = zeroExplanation(srcs);`, `function ZeroBox({ D, srcs }: { D: LiveRunData; srcs: { name: string; interval: string | null }[] }) {
  const e = D.later ? earlierWork(D.job, D.later) : null;
  const ef = e ? followUp(e, connName(D, e.connector_id), D.ours(e.id)) : null;
  const z = zeroExplanation(srcs, ef);`);
rep(`        {z.lines.map((l) => (
          <p key={l}>{l}</p>
        ))}`, `        {z.lines.map((l) => (
          <p key={l}>{l}</p>
        ))}
        {e && (
          <div>
            <LinkBtn onClick={() => D.go.run(runId(e.id))}>
              Open run {runId(e.id)}
              <ChevronRight size={14} />
            </LinkBtn>
          </div>
        )}`);
// WhatNext: before + after
rep(`  const later = D.later;
  const fs = (later ?? []).map((x) => followUp(x, connName(D, x.connector_id), D.ours(x.id)));`, `  const later = D.later;
  const rel = later ? splitRelated(D.job, later) : { before: [], after: [] };
  const fs = rel.after.map((x) => followUp(x, connName(D, x.connector_id), D.ours(x.id)));
  const before = rel.before.map((x) => followUp(x, connName(D, x.connector_id), D.ours(x.id)));`);
rep(`      <div className="mb-1 text-[15px] font-semibold text-ink-strong">What happened next</div>
      <div className="mb-3 text-[13px] text-ink-muted">Later runs of the collection {D.collection?.name ?? ''}, checked every 10 seconds while this page is open.</div>`, `      <div className="mb-1 text-[15px] font-semibold text-ink-strong">Other runs of {D.collection?.name ?? 'this collection'}</div>
      <div className="mb-3 text-[13px] text-ink-muted">Runs from 15 minutes before this one onwards, checked every 10 seconds while this page is open.</div>
      {before.length > 0 && (
        <>
          <div className="mb-1.5 text-[12px] font-semibold uppercase tracking-wide text-ink-muted">Just before</div>
          <ul className="mb-3 flex flex-col gap-2">
            {before.map((f) => (
              <FollowRow key={f.job.id} f={f} D={D} />
            ))}
          </ul>
        </>
      )}
      <div className="mb-1.5 text-[12px] font-semibold uppercase tracking-wide text-ink-muted">After</div>`);
rep(`        {fs.map((f) => (
          <li key={f.job.id} className="flex flex-wrap items-center gap-2 text-[13.5px]">
            {f.active ? <Loader2 size={16} className="animate-spin text-info" /> : f.outcome === 'found nothing new' ? <MinusCircle size={16} className="text-ink-subtle" /> : <CheckCircle2 size={16} className={f.job.state === 'failed' ? 'text-danger' : 'text-success'} />}
            <span className="text-ink-strong">
              {f.label} {f.outcome}
            </span>
            <LinkBtn onClick={() => D.go.run(runId(f.job.id))}>
              Open run {runId(f.job.id)}
              <ChevronRight size={14} />
            </LinkBtn>
          </li>
        ))}`, `        {fs.map((f) => (
          <FollowRow key={f.job.id} f={f} D={D} />
        ))}`);
rep(`// ------------------------------------------------------------------ run page: processed items`, `function FollowRow({ f, D }: { f: FollowUp; D: LiveRunData }) {
  return (
    <li className="flex flex-wrap items-center gap-2 text-[13.5px]">
      {f.active ? <Loader2 size={16} className="animate-spin text-info" /> : f.outcome === 'found nothing new' ? <MinusCircle size={16} className="text-ink-subtle" /> : <CheckCircle2 size={16} className={f.job.state === 'failed' ? 'text-danger' : 'text-success'} />}
      <span className="text-ink-strong">
        {f.label} {f.outcome}
      </span>
      <LinkBtn onClick={() => D.go.run(runId(f.job.id))}>
        Open run {runId(f.job.id)}
        <ChevronRight size={14} />
      </LinkBtn>
    </li>
  );
}

// ------------------------------------------------------------------ run page: processed items`);
fs.writeFileSync(f, s);
console.log('ok');
