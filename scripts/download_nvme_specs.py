#!/usr/bin/env python3
"""Download NVMe specification PDFs from nvmexpress.org.

Sources:
- https://nvmexpress.org/specifications/ latest-spec PDF links rendered in the browser
- https://nvmexpress.org/nvm-express-specification-archives/ archive PDF links in page HTML
"""
from __future__ import annotations

import csv
import re
import time
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "spec_pdfs"
MANIFEST = OUT_DIR / "manifest.csv"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"

LATEST_LINKS = [
    ("latest", "NVM Express Revision Changes", "https://nvmexpress.org/wp-content/uploads/NVM-Express-Revision-Changes-2026.02.05.pdf"),
    ("latest", "NVM Express Base Specification", "https://nvmexpress.org/wp-content/uploads/NVM-Express-Base-Specification-Revision-2.3-2025.08.01-Ratified.pdf"),
    ("latest", "NVM Command Set Specification", "https://nvmexpress.org/wp-content/uploads/NVM-Express-NVM-Command-Set-Specification-Revision-1.2-2025.08.01-Ratified.pdf"),
    ("latest", "NVMe Zoned Namespaces (ZNS) Command Set Specification", "https://nvmexpress.org/wp-content/uploads/NVM-Express-Zoned-Namespace-Command-Set-Specification-Revision-1.4-2025.08.01-Ratified.pdf"),
    ("latest", "Key Value Command Set Specification", "https://nvmexpress.org/wp-content/uploads/NVM-Express-Key-Value-Command-Set-Specification-Revision-1.3-2025.08.01-Ratified.pdf"),
    ("latest", "Subsystem Local Memory Command Set", "https://nvmexpress.org/wp-content/uploads/NVM-Express-Subsystem-Local-Memory-Command-Set-Specification-Revision-1.2-2025.08.01-Ratified.pdf"),
    ("latest", "Computational Programs Command Set", "https://nvmexpress.org/wp-content/uploads/NVM-Express-Computational-Programs-Command-Set-Specification-Revision-1.2-2025.08.01-Ratified.pdf"),
    ("latest", "NVMe over PCIe Transport Specification", "https://nvmexpress.org/wp-content/uploads/NVM-Express-NVMe-over-PCIe-Transport-Specification-Revision-1.3-2025.08.01-Ratified.pdf"),
    ("latest", "NVMe over RDMA Transport Specification", "https://nvmexpress.org/wp-content/uploads/NVM-Express-NVMe-over-RDMA-Transport-Specification-Revision-1.2-2025.08.01-Ratified.pdf"),
    ("latest", "NVMe over TCP Transport Specification", "https://nvmexpress.org/wp-content/uploads/NVM-Express-NVMe-over-TCP-Transport-Specification-Revision-1.2-2025.08.01-Ratified.pdf"),
    ("latest", "NVM Express Management Interface Specification", "https://nvmexpress.org/wp-content/uploads/NVM-Express-Management-Interface-Specification-Revision-2.1-2025.08.01-Ratified.pdf"),
    ("latest", "NVMe Boot Specification", "https://nvmexpress.org/wp-content/uploads/NVM-Express-Boot-Specification-Revision-1.3-2025.08.01-Ratified.pdf"),
    ("latest", "Changes in NVM Express Revision 2.0", "https://nvmexpress.org/wp-content/uploads/NVM-Express-Revision-2.0-Changes.pdf"),
    ("latest", "Changes in NVM Express Revision 2.1", "https://nvmexpress.org/wp-content/uploads/NVM-Express-Revision-2.1-Changes-09_05_24.pdf"),
    ("latest", "NVMe over Fabrics (oF) Specification (historical reference only)", "https://nvmexpress.org/wp-content/uploads/NVMe-over-Fabrics-1.1a-2021.07.12-Ratified.pdf"),
]


def archive_links() -> list[tuple[str, str, str]]:
    url = "https://nvmexpress.org/nvm-express-specification-archives/"
    html = requests.get(url, headers={"User-Agent": UA}, timeout=60).text
    soup = BeautifulSoup(html, "html.parser")
    rows: list[tuple[str, str, str]] = []
    for a in soup.find_all("a", href=True):
        href = str(a["href"]).strip()
        if ".pdf" not in href.lower():
            continue
        title = " ".join(a.get_text(" ", strip=True).split()) or Path(urlparse(href).path).name
        rows.append(("archive", title, href))
    return rows


def safe_filename(url: str) -> str:
    name = Path(urlparse(url).path).name
    name = re.sub(r"[^A-Za-z0-9._()\-]+", "_", name)
    return name or "download.pdf"


def download(session: requests.Session, url: str, path: Path) -> tuple[bool, int, str]:
    if path.exists() and path.stat().st_size > 0:
        return True, path.stat().st_size, "exists"
    tmp = path.with_suffix(path.suffix + ".part")
    try:
        with session.get(url, stream=True, timeout=120) as r:
            r.raise_for_status()
            ctype = r.headers.get("content-type", "")
            if "pdf" not in ctype.lower() and not url.lower().endswith(".pdf"):
                return False, 0, f"not-pdf content-type={ctype}"
            size = 0
            with tmp.open("wb") as f:
                for chunk in r.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        f.write(chunk)
                        size += len(chunk)
        tmp.replace(path)
        return True, size, "downloaded"
    except Exception as exc:
        if tmp.exists():
            tmp.unlink()
        return False, 0, repr(exc)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    links = LATEST_LINKS + archive_links()
    seen: set[str] = set()
    deduped: list[tuple[str, str, str]] = []
    for source, title, url in links:
        if url in seen:
            continue
        seen.add(url)
        deduped.append((source, title, url))

    session = requests.Session()
    session.headers.update({"User-Agent": UA})

    records = []
    failures = []
    for i, (source, title, url) in enumerate(deduped, start=1):
        fname = safe_filename(url)
        path = OUT_DIR / fname
        ok, size, status = download(session, url, path)
        records.append({
            "source": source,
            "title": title,
            "url": url,
            "filename": fname,
            "bytes": size,
            "status": status,
            "ok": ok,
        })
        print(f"[{i:03d}/{len(deduped):03d}] {'OK' if ok else 'FAIL'} {fname} ({size} bytes) {status}")
        if not ok:
            failures.append((url, status))
        time.sleep(0.15)

    with MANIFEST.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["source", "title", "url", "filename", "bytes", "status", "ok"])
        writer.writeheader()
        writer.writerows(records)

    print(f"\nManifest: {MANIFEST}")
    print(f"PDF directory: {OUT_DIR}")
    print(f"Total links: {len(deduped)} | OK: {len(deduped) - len(failures)} | FAIL: {len(failures)}")
    if failures:
        print("Failures:")
        for url, status in failures:
            print(f"- {url}: {status}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
