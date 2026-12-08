// For an operation whose JSON body is a oneOf, list each variant's properties
// (name, type, description) and any $defs-local definitions it uses.
// Usage: MSYS_NO_PATHCONV=1 node scripts/openapi-variants.cjs <openapi.json> <METHOD> <path>
const fs = require('fs');

const [src, method, path] = process.argv.slice(2);
const spec = JSON.parse(fs.readFileSync(src, 'utf8'));
const body = spec.paths?.[path]?.[method.toLowerCase()]?.requestBody?.content?.['application/json']?.schema;
if (!body) {
  console.error('no JSON body');
  process.exit(1);
}

const t = (s) => {
  if (!s) return '?';
  if (s.$ref) return s.$ref.split('/').pop();
  if (s.enum) return `enum(${s.enum.join('|')})`;
  if (s.const !== undefined) return `const(${JSON.stringify(s.const)})`;
  if (s.anyOf) return s.anyOf.map(t).join(' | ');
  if (s.oneOf) return s.oneOf.map(t).join(' | ');
  if (s.type === 'array') return `${t(s.items)}[]`;
  return s.type ?? 'any';
};

const variants = body.oneOf ?? body.anyOf ?? [body];
variants.forEach((v, i) => {
  const title = v.title ?? v.properties?.type?.const ?? `variant ${i}`;
  console.log(`## ${title}${v.description ? ' — ' + v.description.replace(/\n/g, ' ').slice(0, 600) : ''}`);
  const req = new Set(v.required ?? []);
  for (const [k, p] of Object.entries(v.properties ?? {})) {
    const d = p.description ? ` — ${p.description.replace(/\n/g, ' ').slice(0, 260)}` : '';
    console.log(`  ${req.has(k) ? '*' : ' '} ${k}: ${t(p)}${d}`);
  }
  console.log('');
});

const defs = body.$defs ?? {};
for (const [name, d] of Object.entries(defs)) {
  if (name.endsWith('AgentSpec')) continue;
  console.log(`## $def ${name}${d.description ? ' — ' + d.description.replace(/\n/g, ' ').slice(0, 400) : ''}`);
  if (d.enum) console.log(`  enum: ${d.enum.join(', ')}`);
  for (const [k, p] of Object.entries(d.properties ?? {})) {
    const desc = p.description ? ` — ${p.description.replace(/\n/g, ' ').slice(0, 200)}` : '';
    console.log(`    ${k}: ${t(p)}${desc}`);
  }
  console.log('');
}
