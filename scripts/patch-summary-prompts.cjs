// One-off: separate default prompts for the per-document summary (pipeline)
// and the folder (document group) summary (collection), as verified on the stand.
const fs = require('fs');
const rep = (f, a, b, all = false) => {
  let s = fs.readFileSync(f, 'utf8');
  if (!s.includes(a)) throw new Error(`${f}: missing ${a.slice(0, 60)}`);
  s = all ? s.split(a).join(b) : s.replace(a, b);
  fs.writeFileSync(f, s);
};
const D = 'src/features/v35/data/search.ts';
rep(D, `export const SUMMARY_PROMPT =
  'Produce a concise, source-grounded summary of the documents in Markdown. Keep facts, figures, dates, names and document references exactly as written. Do not add facts, calculations or comparisons. When documents disagree, keep both claims and name their documents.';`,
`/**
 * Folder (document group) summary prompt for the collection. hybrid_search returns this one
 * summary per folder, so it must keep every document: a "concise" prompt dropped two of three
 * documents on the stand (25 Nov 2026); this one kept all three.
 */
export const SUMMARY_PROMPT =
  'Combine the document summaries into one Markdown text with one section per document, headed by its reference and title. Never drop a document and never merge two documents into one section. Keep every fact exactly as written: names, roles, dates, figures, units, table rows, decisions, risks and control phrases. When documents disagree, keep both claims and name their documents. Do not add facts, calculations or comparisons.';
/** Per-document summary prompt for the pipeline's Summarize step (input to the folder summary). */
export const DOC_SUMMARY_PROMPT =
  'Summarise this document in Markdown. Start with its reference and title. Keep every fact exactly as written: all names, roles, dates, figures, units, table rows (including empty or "not yet reported" values), decisions, risks and any control phrase. Do not shorten lists. Do not add facts, calculations or comparisons.';`);
// the Fix adds the pipeline stage with the per-document prompt
rep('src/features/v35/data/fromKap.ts', 'withSummarizeStage(pipe!.stages ?? [], model, set.prompt)', 'withSummarizeStage(pipe!.stages ?? [], model, DOC_SUMMARY_PROMPT)');
const I = 'src/features/v35/ingest/fromKap.ts';
rep(I, "import { DEFAULT_CHAT, SUMMARIZE_STAGE, SUMMARY_PROMPT, summaryTask } from '../data/search';", "import { DEFAULT_CHAT, DOC_SUMMARY_PROMPT, SUMMARIZE_STAGE, summaryTask } from '../data/search';");
rep(I, 'SUMMARY_PROMPT', 'DOC_SUMMARY_PROMPT', true);
// the replace-all above also hit the renamed import; fix the doubled prefix
rep(I, 'DOC_DOC_SUMMARY_PROMPT', 'DOC_SUMMARY_PROMPT', true);
const T = 'src/features/v35/ingest/fromKap.test.ts';
rep(T, "import { SUMMARY_PROMPT } from '../data/search';", "import { DOC_SUMMARY_PROMPT } from '../data/search';");
rep(T, 'SUMMARY_PROMPT', 'DOC_SUMMARY_PROMPT', true);
rep(T, 'DOC_DOC_SUMMARY_PROMPT', 'DOC_SUMMARY_PROMPT', true);
console.log('ok');
