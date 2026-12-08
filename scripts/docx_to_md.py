#!/usr/bin/env python3
"""
Convert a .docx to rough Markdown: headings, paragraphs, list items and tables.
Standard library only.

    python scripts/docx_to_md.py "docs/KAPv1.1 Architecture.docx" docs/kap-architecture.md
"""
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def text_of(el):
    parts = []
    for node in el.iter():
        if node.tag == W + "t" and node.text:
            parts.append(node.text)
        elif node.tag == W + "tab":
            parts.append("\t")
        elif node.tag in (W + "br", W + "cr"):
            parts.append("\n")
    return "".join(parts)


def style_of(p):
    ppr = p.find(W + "pPr")
    if ppr is None:
        return "", False
    st = ppr.find(W + "pStyle")
    is_list = ppr.find(W + "numPr") is not None
    return (st.get(W + "val") if st is not None else ""), is_list


def para_md(p):
    txt = text_of(p).strip()
    if not txt:
        return ""
    style, is_list = style_of(p)
    m = re.match(r"(?i)heading\s*(\d)|^(\d)$", style or "")
    if m:
        level = int(m.group(1) or m.group(2))
        return "#" * min(level + 1, 6) + " " + txt
    if (style or "").lower() == "title":
        return "# " + txt
    if is_list or (style or "").lower().startswith("list"):
        return "- " + txt
    return txt


def table_md(tbl):
    rows = []
    for tr in tbl.findall(W + "tr"):
        cells = [" ".join(text_of(tc).split()) for tc in tr.findall(W + "tc")]
        rows.append("| " + " | ".join(c.replace("|", "/") for c in cells) + " |")
    if not rows:
        return ""
    ncol = rows[0].count("|") - 1
    rows.insert(1, "|" + "---|" * ncol)
    return "\n".join(rows)


def main():
    src, dst = sys.argv[1], sys.argv[2]
    with zipfile.ZipFile(src) as z:
        root = ET.fromstring(z.read("word/document.xml"))
        media = [n for n in z.namelist() if n.startswith("word/media/")]
    body = root.find(W + "body")
    out = []
    for el in body:
        if el.tag == W + "p":
            md = para_md(el)
            if md:
                out.append(md)
        elif el.tag == W + "tbl":
            out.append(table_md(el))
    text = "\n\n".join(out)
    if media:
        text += "\n\n<!-- %d embedded images not converted: %s -->\n" % (len(media), ", ".join(media))
    with open(dst, "w", encoding="utf-8") as f:
        f.write(text)
    print("%s -> %s (%d blocks, %d chars, %d images)" % (src, dst, len(out), len(text), len(media)))


if __name__ == "__main__":
    main()
