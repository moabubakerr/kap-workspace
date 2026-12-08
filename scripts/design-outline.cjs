// Outline a Claude Design markup.html: every <sc-if value="{{ X }}"> block with
// its nesting depth, size and position, so screens and shared templates can be
// found. Usage: node scripts/design-outline.cjs <markup.html> [maxDepth] [minSizeKB]
const fs = require('fs');

const [src, maxDepthArg, minKbArg] = process.argv.slice(2);
const maxDepth = Number(maxDepthArg ?? 3);
const minKb = Number(minKbArg ?? 1);
const h = fs.readFileSync(src, 'utf8');

const re = /<(\/?)sc-if(?:\s+value="\{\{\s*([^}]*?)\s*\}\}")?[^>]*>/g;
const stack = [];
const blocks = [];
let m;
while ((m = re.exec(h))) {
  if (m[1] === '/') {
    const open = stack.pop();
    if (open) {
      open.end = m.index;
      blocks.push(open);
    }
  } else {
    stack.push({ cond: m[2] || '?', start: m.index, depth: stack.length });
  }
}
blocks.sort((a, b) => a.start - b.start);
for (const b of blocks) {
  const kb = (b.end - b.start) / 1000;
  if (b.depth > maxDepth || kb < minKb) continue;
  const line = h.slice(0, b.start).split('\n').length;
  console.log(`${'  '.repeat(b.depth)}${b.cond}  ${kb.toFixed(1)}k  (line ${line})`);
}
