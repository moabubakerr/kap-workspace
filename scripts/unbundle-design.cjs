// Unpack a Claude Design "Bundled Page" HTML into its parts, then split the
// page template into styles.css, markup.html and app.js (the view-model).
// Usage: node scripts/unbundle-design.cjs <bundled.html> <outDir>
const fs = require('fs');
const zlib = require('zlib');
const path = require('path');

const [src, out] = process.argv.slice(2);
const h = fs.readFileSync(src, 'utf8');
function block(t) {
  const open = '<script type="__bundler/' + t + '">';
  const i = h.indexOf(open);
  if (i < 0) return null;
  const s = i + open.length;
  return h.slice(s, h.indexOf('</script>', s));
}
fs.mkdirSync(out, { recursive: true });
const manifest = JSON.parse(block('manifest'));
const template = JSON.parse(block('template'));
fs.writeFileSync(path.join(out, 'template.html'), template);
fs.writeFileSync(path.join(out, 'ext_resources.json'), block('ext_resources') ?? '');

const MIME_EXT = { 'application/javascript': '.js', 'text/javascript': '.js', 'text/html': '.html', 'text/css': '.css' };
for (const [id, e] of Object.entries(manifest)) {
  if (e.mime.startsWith('font/')) continue; // fonts not needed for reading
  let b = Buffer.from(e.data, 'base64');
  if (e.compressed) b = zlib.gunzipSync(b);
  const head = b.slice(0, 120).toString('utf8').replace(/\s+/g, ' ');
  fs.writeFileSync(path.join(out, id + (MIME_EXT[e.mime] ?? '.bin')), b);
  console.log(id, e.mime, b.length, '|', head.slice(0, 80));
}

// Split the template: <style> blocks, markup between </helmet> and the
// data-dc-script, and the dc script itself (the app's view-model).
const styles = [...template.matchAll(/<style>([\s\S]*?)<\/style>/g)].map((m) => m[1]).filter((s) => !s.includes('@font-face'));
fs.writeFileSync(path.join(out, 'styles.css'), styles.join('\n'));
const helmetEnd = template.indexOf('</helmet>');
const scriptStart = template.indexOf('<script type="text/x-dc"');
if (helmetEnd >= 0 && scriptStart >= 0) {
  fs.writeFileSync(path.join(out, 'markup.html'), template.slice(helmetEnd, scriptStart));
  fs.writeFileSync(path.join(out, 'app.js'), template.slice(scriptStart).replace(/^<script[^>]*>/, ''));
}
console.log('template', template.length, 'markup', scriptStart - helmetEnd, 'app.js', template.length - scriptStart);
