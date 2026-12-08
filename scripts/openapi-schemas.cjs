// Print selected OpenAPI component schemas compactly: properties with types,
// required flags and enum values. Refs are shown by name, not expanded.
// Usage: node scripts/openapi-schemas.cjs <openapi.json> Name1 Name2 ...
const fs = require('fs');

const [src, ...names] = process.argv.slice(2);
const spec = JSON.parse(fs.readFileSync(src, 'utf8'));
const S = spec.components?.schemas ?? {};

const t = (s) => {
  if (!s) return '?';
  if (s.$ref) return s.$ref.split('/').pop();
  if (s.enum) return `enum(${s.enum.join('|')})`;
  if (s.const !== undefined) return `const(${JSON.stringify(s.const)})`;
  if (s.anyOf) return s.anyOf.map(t).join(' | ');
  if (s.oneOf) return s.oneOf.map(t).join(' | ');
  if (s.allOf) return s.allOf.map(t).join(' & ');
  if (s.type === 'array') return `${t(s.items)}[]`;
  if (s.type === 'object' && s.additionalProperties) return `map<${t(s.additionalProperties)}>`;
  return s.type ?? 'any';
};

for (const n of names) {
  const s = S[n];
  if (!s) {
    console.log(`## ${n}: (not found)\n`);
    continue;
  }
  console.log(`## ${n}${s.description ? ' — ' + s.description.split('\n')[0].slice(0, 160) : ''}`);
  if (s.enum) console.log(`  enum: ${s.enum.join(', ')}`);
  if (s.oneOf || s.anyOf) console.log(`  union: ${t(s)}`);
  const req = new Set(s.required ?? []);
  for (const [k, v] of Object.entries(s.properties ?? {})) {
    const d = v.description ? `  — ${v.description.split('\n')[0].slice(0, 110)}` : '';
    console.log(`  ${req.has(k) ? '*' : ' '} ${k}: ${t(v)}${d}`);
  }
  console.log('');
}
