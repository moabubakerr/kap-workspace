// One-off: trace logs say when a tool call returned nothing.
const fs = require('fs');
const f = process.argv[2];
let s = fs.readFileSync(f, 'utf8');
const a = "m: `${s.rawName} · ${s.error ?? `ok · ${Math.round(s.durMs)} ms`}` });";
if (!s.includes(a)) throw new Error('missing log line');
s = s.replace(a, "m: `${s.rawName} · ${s.error ?? (s.result?.startsWith('returned nothing') ? `returned nothing · ${Math.round(s.durMs)} ms` : `ok · ${Math.round(s.durMs)} ms`)}` });");
fs.writeFileSync(f, s);
console.log('ok');
