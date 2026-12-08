// Summarise an OpenAPI file: endpoints grouped by tag, security schemes, and
// schema names. Usage: node scripts/openapi-summary.cjs <openapi.json> [out.md]
const fs = require('fs');

const [src, out] = process.argv.slice(2);
const spec = JSON.parse(fs.readFileSync(src, 'utf8'));
const lines = [];
const p = (s = '') => lines.push(s);

p(`# ${spec.info?.title} ${spec.info?.version}`);
p();
p('## Security schemes');
p('```json');
p(JSON.stringify(spec.components?.securitySchemes ?? {}, null, 2));
p('```');
p();

const byTag = {};
let count = 0;
for (const [path, ops] of Object.entries(spec.paths ?? {})) {
  for (const [method, op] of Object.entries(ops)) {
    if (!['get', 'post', 'put', 'patch', 'delete'].includes(method)) continue;
    count++;
    const tag = (op.tags && op.tags[0]) || 'untagged';
    const params = (op.parameters ?? [])
      .filter((x) => x.in === 'query')
      .map((x) => x.name)
      .join(',');
    const headers = (op.parameters ?? [])
      .filter((x) => x.in === 'header')
      .map((x) => x.name)
      .join(',');
    const body = op.requestBody?.content ? Object.keys(op.requestBody.content).join('|') : '';
    const bodyRef = op.requestBody?.content?.['application/json']?.schema?.$ref?.split('/').pop() ?? '';
    const resp = op.responses?.['200'] ?? op.responses?.['201'];
    const respRef = resp?.content?.['application/json']?.schema?.$ref?.split('/').pop() ?? '';
    const sec = op.security ? op.security.map((s) => Object.keys(s).join('+')).join('|') : '';
    (byTag[tag] ??= []).push(
      `${method.toUpperCase().padEnd(6)} ${path}  — ${op.summary ?? ''}` +
        (params ? `  [q: ${params}]` : '') +
        (headers ? `  [h: ${headers}]` : '') +
        (bodyRef ? `  [body: ${bodyRef}]` : body ? `  [body: ${body}]` : '') +
        (respRef ? `  [→ ${respRef}]` : '') +
        (sec ? `  [sec: ${sec}]` : ''),
    );
  }
}

p(`## Endpoints (${count})`);
for (const [tag, ops] of Object.entries(byTag).sort()) {
  p();
  p(`### ${tag} (${ops.length})`);
  for (const o of ops) p(`- ${o}`);
}

p();
const schemas = Object.keys(spec.components?.schemas ?? {});
p(`## Schemas (${schemas.length})`);
p(schemas.join(', '));

const text = lines.join('\n');
if (out) fs.writeFileSync(out, text);
else process.stdout.write(text);
