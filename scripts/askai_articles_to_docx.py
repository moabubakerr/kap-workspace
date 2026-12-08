"""Ask AI articles (Articles.csv) -> one Word document per article, one folder per article, for a KAP
document collection fed from S3.

    python scripts/askai_articles_to_docx.py <Articles.csv> <output dir> [--limit N]

Kept: Published = 1, IsActive = 1, IsDeleted = 0, IsDraft = 0, with English or Arabic content.
Each document: English title, date, English content, then the Arabic title and content (KAP's parser
reads both; questions in either language find the article). HTML is reduced to paragraphs.
Output:
  <out>/articles/<slug>-<id8>/article.docx   (one folder per article: KAP groups and summarises per folder)
  <out>/articles_manifest.csv                (id, folder, English title, Arabic title, date)
"""
from __future__ import annotations

import argparse
import csv
import html
import re
import sys
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt

csv.field_size_limit(sys.maxsize if sys.maxsize < 2**31 else 2**31 - 1)

TAG = re.compile(r"<[^>]+>")
BLOCK_END = re.compile(r"</(p|div|li|h[1-6])>|<br\s*/?>", re.IGNORECASE)


def paragraphs(fragment: str | None) -> list[str]:
    if not fragment or fragment.strip().upper() == "NULL":
        return []
    text = BLOCK_END.sub("\n", fragment)
    text = html.unescape(TAG.sub("", text)).replace("\xa0", " ")
    out = []
    for line in text.split("\n"):
        line = re.sub(r"[ \t]+", " ", line).strip()
        if line:
            out.append(line)
    return out


def clean(v: str | None) -> str:
    v = (v or "").strip()
    return "" if v.upper() == "NULL" else html.unescape(TAG.sub("", v)).strip()


def slug(text: str, n: int = 60) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:n].rstrip("-") or "article"


def rtl(paragraph) -> None:
    """Mark a paragraph right-to-left (Arabic) so Word shows it correctly."""
    ppr = paragraph._p.get_or_add_pPr()
    bidi = ppr.makeelement(qn("w:bidi"), {})
    ppr.append(bidi)
    for run in paragraph.runs:
        rpr = run._r.get_or_add_rPr()
        rpr.append(rpr.makeelement(qn("w:rtl"), {}))


def write_doc(path: Path, row: dict[str, str], date: str) -> None:
    doc = Document()
    doc.core_properties.title = clean(row.get("TitleSimpleEN")) or clean(row.get("TitleEN"))
    doc.core_properties.identifier = row["Id"]
    style = doc.styles["Normal"]
    style.font.size = Pt(11)
    title_en = clean(row.get("TitleSimpleEN")) or clean(row.get("TitleEN"))
    title_ar = clean(row.get("TitleSimpleAR")) or clean(row.get("TitleAR"))
    if title_en:
        doc.add_heading(title_en, level=1)
    if date:
        doc.add_paragraph(f"Date: {date}")
    for p in paragraphs(row.get("ContentEN")):
        doc.add_paragraph(p)
    ar = paragraphs(row.get("ContentAR"))
    if title_ar or ar:
        if title_ar:
            rtl(doc.add_heading(title_ar, level=1))
        for p in ar:
            rtl(doc.add_paragraph(p))
    # deterministic bytes for unchanged articles: fixed timestamps
    from datetime import datetime

    fixed = datetime(2026, 1, 1)
    doc.core_properties.created = fixed
    doc.core_properties.modified = fixed
    doc.core_properties.last_modified_by = "askai-export"
    doc.core_properties.author = "Ask AI"
    doc.save(path)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv_path")
    ap.add_argument("out_dir")
    ap.add_argument("--limit", type=int, default=0, help="only the first N kept articles (0 = all)")
    a = ap.parse_args()

    out = Path(a.out_dir)
    art_dir = out / "articles"
    art_dir.mkdir(parents=True, exist_ok=True)
    kept = skipped = 0
    reasons: dict[str, int] = {}
    manifest = []
    with open(a.csv_path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            why = None
            if row.get("IsDeleted") == "1":
                why = "deleted"
            elif row.get("Published") != "1":
                why = "not published"
            elif row.get("IsActive") == "0":
                why = "inactive"
            elif row.get("IsDraft") == "1":
                why = "draft"
            elif not paragraphs(row.get("ContentEN")) and not paragraphs(row.get("ContentAR")):
                why = "no content"
            if why:
                skipped += 1
                reasons[why] = reasons.get(why, 0) + 1
                continue
            if a.limit and kept >= a.limit:
                break
            title = clean(row.get("TitleSimpleEN")) or clean(row.get("TitleEN")) or clean(row.get("TitleSimpleAR"))
            date = clean(row.get("ArticleDate")) or clean(row.get("PublishedDate")) or clean(row.get("CreatedAt"))
            date = date[:10]
            folder = f"{slug(title)}-{row['Id'][:8].lower()}"
            (art_dir / folder).mkdir(exist_ok=True)
            write_doc(art_dir / folder / "article.docx", row, date)
            manifest.append({"id": row["Id"], "folder": folder, "title_en": title, "title_ar": clean(row.get("TitleSimpleAR")), "date": date})
            kept += 1
    with open(out / "articles_manifest.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "folder", "title_en", "title_ar", "date"])
        w.writeheader()
        w.writerows(manifest)
    print(f"articles written: {kept}")
    print(f"skipped: {skipped} " + ", ".join(f"{k}: {v}" for k, v in sorted(reasons.items())))
    print(f"output: {art_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
