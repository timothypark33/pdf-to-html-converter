#!/usr/bin/env python3
"""Convert locally downloaded NVMe specification PDFs to repository HTML files.

Input:
  spec_pdfs/*.pdf
Output:
  output/spec_html/*.html
  output/spec_html/index.html

The source PDFs stay local and are ignored by Git. The HTML files are intended
for the repository.
"""
from __future__ import annotations

import csv
import html
import re
import sys
from pathlib import Path

import fitz  # PyMuPDF

ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = ROOT / "spec_pdfs"
OUT_DIR = ROOT / "output" / "spec_html"
MANIFEST = PDF_DIR / "manifest.csv"
HTML_MANIFEST = OUT_DIR / "manifest.csv"


def slugify(name: str) -> str:
    stem = Path(name).stem
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip("-._")
    return stem or "spec"


def load_titles() -> dict[str, dict[str, str]]:
    if not MANIFEST.exists():
        return {}
    with MANIFEST.open(newline="", encoding="utf-8") as f:
        return {row["filename"]: row for row in csv.DictReader(f)}


def pdf_to_html(pdf_path: Path, title: str, source_url: str = "") -> str:
    parts: list[str] = []
    with fitz.open(pdf_path) as doc:
        page_count = doc.page_count
        for i in range(1, page_count + 1):
            page = doc.load_page(i - 1)
            body = page.get_text("html")
            parts.append(
                f'<section class="page" id="page-{i}">\n'
                f'<h2>Page {i}</h2>\n'
                f'{body}\n'
                f'</section>'
            )
    source_block = (
        f'<p class="source"><a href="{html.escape(source_url, quote=True)}">Original PDF URL</a></p>'
        if source_url else ""
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
  body {{ max-width: 1100px; margin: 2rem auto; padding: 0 1rem; font-family: system-ui, -apple-system, Segoe UI, sans-serif; line-height: 1.5; }}
  header {{ border-bottom: 1px solid #ddd; margin-bottom: 2rem; padding-bottom: 1rem; }}
  .meta {{ color: #555; font-size: 0.95rem; }}
  .source a {{ overflow-wrap: anywhere; }}
  .page {{ margin: 2rem 0; padding-top: 1rem; border-top: 1px solid #eee; }}
  .page h2 {{ color: #444; font-size: 1.1rem; }}
  img {{ max-width: 100%; height: auto; }}
</style>
</head>
<body>
<header>
<h1>{html.escape(title)}</h1>
<p class="meta">Source PDF: {html.escape(pdf_path.name)} · Pages: {page_count}</p>
{source_block}
</header>
<main>
{''.join(parts)}
</main>
</body>
</html>
"""


def write_index(records: list[dict[str, str]]) -> None:
    groups: dict[str, list[dict[str, str]]] = {}
    for rec in records:
        groups.setdefault(rec.get("source", "unknown"), []).append(rec)

    sections = []
    for source in sorted(groups):
        items = []
        for rec in sorted(groups[source], key=lambda r: r["title"].lower()):
            items.append(
                f'<li><a href="{html.escape(rec["html_filename"], quote=True)}">'
                f'{html.escape(rec["title"])}</a> '
                f'<span class="meta">({html.escape(rec["pdf_filename"])}, {rec["pages"]} pages)</span></li>'
            )
        sections.append(f'<h2>{html.escape(source.title())}</h2>\n<ul>\n' + "\n".join(items) + "\n</ul>")

    index = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NVMe Specification HTML Index</title>
<style>
  body {{ max-width: 1000px; margin: 2rem auto; padding: 0 1rem; font-family: system-ui, -apple-system, Segoe UI, sans-serif; line-height: 1.5; }}
  a {{ overflow-wrap: anywhere; }}
  .meta {{ color: #666; font-size: 0.9rem; }}
</style>
</head>
<body>
<h1>NVMe Specification HTML Index</h1>
<p>Generated from local PDFs downloaded from nvmexpress.org. PDF originals are intentionally not tracked in Git.</p>
<p>Total HTML specs: {len(records)}</p>
{''.join(sections)}
</body>
</html>
"""
    (OUT_DIR / "index.html").write_text(index, encoding="utf-8")


def main() -> int:
    if not PDF_DIR.exists():
        print(f"Missing PDF directory: {PDF_DIR}", file=sys.stderr)
        return 1
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    titles = load_titles()
    pdfs = sorted(PDF_DIR.glob("*.pdf"))
    if not pdfs:
        print(f"No PDFs found in {PDF_DIR}", file=sys.stderr)
        return 1

    records: list[dict[str, str]] = []
    for idx, pdf_path in enumerate(pdfs, start=1):
        meta = titles.get(pdf_path.name, {})
        title = meta.get("title") or pdf_path.stem.replace("-", " ")
        source = meta.get("source") or "local"
        url = meta.get("url") or ""
        html_filename = slugify(pdf_path.name) + ".html"
        out_path = OUT_DIR / html_filename
        try:
            content = pdf_to_html(pdf_path, title=title, source_url=url)
            out_path.write_text(content, encoding="utf-8")
            with fitz.open(pdf_path) as doc:
                pages = str(doc.page_count)
            size = str(out_path.stat().st_size)
            print(f"[{idx:03d}/{len(pdfs):03d}] OK {html_filename} ({pages} pages, {size} bytes)")
            records.append({
                "source": source,
                "title": title,
                "url": url,
                "pdf_filename": pdf_path.name,
                "html_filename": html_filename,
                "pages": pages,
                "html_bytes": size,
            })
        except Exception as exc:
            print(f"[{idx:03d}/{len(pdfs):03d}] FAIL {pdf_path.name}: {exc}", file=sys.stderr)

    with HTML_MANIFEST.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["source", "title", "url", "pdf_filename", "html_filename", "pages", "html_bytes"])
        writer.writeheader()
        writer.writerows(records)
    write_index(records)
    print(f"\nConverted {len(records)} / {len(pdfs)} PDFs")
    print(f"HTML output: {OUT_DIR}")
    print(f"HTML manifest: {HTML_MANIFEST}")
    return 0 if len(records) == len(pdfs) else 1


if __name__ == "__main__":
    raise SystemExit(main())
