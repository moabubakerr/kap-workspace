// Turn a plain-text file into a simple text PDF (Helvetica, A4, wraps long
// lines, adds pages as needed). For KAP ingestion tests: KAP document
// pipelines read pdf/doc/docx, not txt.
//   node scripts/make-sample-pdf.cjs samples/qa_sample_doc.txt samples/qa_sample_doc.pdf
const fs = require('fs');

const [src, out] = process.argv.slice(2);
if (!src || !out) throw new Error('usage: make-sample-pdf.cjs <in.txt> <out.pdf>');

const SIZE = 11, LEAD = 15, LEFT = 56, TOP = 790, BOTTOM = 56, WRAP = 92;
const esc = (s) => s.replace(/\\/g, '\\\\').replace(/\(/g, '\\(').replace(/\)/g, '\\)').replace(/[^\x20-\x7e]/g, '?');

// wrap lines, keeping indentation
const lines = [];
for (const raw of fs.readFileSync(src, 'utf8').replace(/\r/g, '').split('\n')) {
  const indent = raw.match(/^\s*/)[0];
  let rest = raw;
  while (rest.length > WRAP) {
    let cut = rest.lastIndexOf(' ', WRAP);
    if (cut <= indent.length) cut = WRAP;
    lines.push(rest.slice(0, cut));
    rest = indent + rest.slice(cut).trimStart();
  }
  lines.push(rest);
}

const perPage = Math.floor((TOP - BOTTOM) / LEAD) + 1;
const pages = [];
for (let i = 0; i < lines.length; i += perPage) pages.push(lines.slice(i, i + perPage));

// objects: 1 catalog, 2 pages, 3 font, then (page, content) per page
const objs = [];
const pageIds = pages.map((_, i) => 4 + i * 2);
objs[1] = '<< /Type /Catalog /Pages 2 0 R >>';
objs[2] = `<< /Type /Pages /Kids [${pageIds.map((id) => `${id} 0 R`).join(' ')}] /Count ${pages.length} >>`;
objs[3] = '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>';
pages.forEach((pl, i) => {
  const pid = pageIds[i], cid = pid + 1;
  const body = `BT /F1 ${SIZE} Tf ${LEAD} TL ${LEFT} ${TOP} Td\n` + pl.map((l) => `(${esc(l)}) Tj T*`).join('\n') + '\nET';
  objs[pid] = `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents ${cid} 0 R >>`;
  objs[cid] = `<< /Length ${Buffer.byteLength(body, 'latin1')} >>\nstream\n${body}\nendstream`;
});

let pdf = '%PDF-1.4\n';
const offsets = [];
for (let id = 1; id < objs.length; id++) {
  offsets[id] = Buffer.byteLength(pdf, 'latin1');
  pdf += `${id} 0 obj\n${objs[id]}\nendobj\n`;
}
const xref = Buffer.byteLength(pdf, 'latin1');
pdf += `xref\n0 ${objs.length}\n0000000000 65535 f \n` + offsets.slice(1).map((o) => `${String(o).padStart(10, '0')} 00000 n \n`).join('');
pdf += `trailer\n<< /Size ${objs.length} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`;
fs.writeFileSync(out, pdf, 'latin1');
console.log(`${out}: ${pages.length} page(s), ${lines.length} lines`);
