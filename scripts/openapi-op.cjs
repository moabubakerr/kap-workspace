// Print one operation in full (description, request body schema with refs
// expanded one level, responses). Usage:
//   node scripts/openapi-op.cjs <openapi.json> <METHOD> <path>
//   node scripts/openapi-op.cjs <openapi.json> grep <text>   (search descriptions)
const fs = require('fs');

const [src, method, path] = process.argv.slice(2);
const spec = JSON.parse(fs.readFileSync(src, 'utf8'));
const S = spec.components?.schemas ?? {};

const expand = (s, depth = 0) => {
  if (!s || depth > 3) return s;
  if (s.$ref) {
    const name = s.$ref.split('/').pop();
    return { [`<${name}>`]: expand(S[name], depth + 1) };
  }
  const out = Array.isArray(s) ? [] : {};
  for (const [k, v] of Object.entries(s)) out[k] = typeof v === 'object' && v !== null ? expand(v, depth) : v;
  return out;
};

if (method === 'grep') {
  const needle = path.toLowerCase();
  const text = JSON.stringify(spec);
  let i = 0;
  let n = 0;
  while ((i = text.toLowerCase().indexOf(needle, i)) !== -1 && n < 40) {
    console.log('…' + text.slice(Math.max(0, i - 160), i + 220).replace(/\\n/g, ' ') + '…\n');
    i += needle.length;
    n++;
  }
  process.exit(0);
}

const op = spec.paths?.[path]?.[method.toLowerCase()];
if (!op) {
  console.error('operation not found');
  process.exit(1);
}
console.log(`# ${method.toUpperCase()} ${path}\n`);
console.log(op.description ?? op.summary ?? '');
console.log('\n## Request body');
console.log(JSON.stringify(expand(op.requestBody?.content?.['application/json']?.schema), null, 1)?.slice(0, 12000));
