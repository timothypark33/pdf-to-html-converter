# PDF to HTML Converter

NVMe specification PDFs are kept locally and converted into HTML files that can be committed to this repository.

## Repository policy

- `spec_pdfs/*.pdf` are **local-only** and ignored by Git.
- `spec_pdfs/manifest.csv` records downloaded PDF metadata and is tracked.
- `output/spec_html/*.html` are parsed HTML outputs and are tracked.
- `output/spec_html/index.html` is the generated index page.

## Download NVMe PDFs locally

```bash
python scripts/download_nvme_specs.py
```

This downloads PDFs from the NVMe specifications pages into `spec_pdfs/` and writes `spec_pdfs/manifest.csv`.

## Convert local PDFs to repository HTML

```bash
python scripts/parse_local_pdfs_to_html.py
```

This converts `spec_pdfs/*.pdf` to `output/spec_html/*.html`, and generates:

- `output/spec_html/index.html`
- `output/spec_html/manifest.csv`

## Test

```bash
pytest -q
```
