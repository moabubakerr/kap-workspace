// Print the full JSON schema of one property of one oneOf variant of an
// operation's JSON request body.
// Usage: MSYS_NO_PATHCONV=1 node scripts/openapi-body-field.cjs <openapi.json> <METHOD> <path> <variantIndex> <property>
const fs = require('fs');

const [src, method, path, idx, prop] = process.argv.slice(2);
const spec = JSON.parse(fs.readFileSync(src, 'utf8'));
const body = spec.paths?.[path]?.[method.toLowerCase()]?.requestBody?.content?.['application/json']?.schema;
const variant = (body?.oneOf ?? body?.anyOf ?? [body])[Number(idx)];
const value = variant?.properties?.[prop];
const strip = (o) =>
  JSON.parse(JSON.stringify(o, (k, v) => (k === 'title' || k === 'examples' ? undefined : v)));
console.log(JSON.stringify(strip(value ?? null), null, 1));
