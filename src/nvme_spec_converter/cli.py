import sys
from pathlib import Path

import click

from nvme_spec_converter.fetcher import fetch_pdf
from nvme_spec_converter.converter import convert_pdf_to_html
from nvme_spec_converter.pruner import prune_html

_DEFAULT_OUTPUT = Path(__file__).resolve().parent.parent.parent.parent / "output" / "nvme-spec.html"


@click.group()
def cli() -> None:
    """NVMe PDF to HTML converter."""


@cli.command()
@click.argument("source")
@click.option("--output", "-o", default=str(_DEFAULT_OUTPUT), show_default=True, help="Output HTML path")
def convert(source: str, output: str) -> None:
    """Convert a NVMe PDF (URL or local path) to clean HTML."""
    out_path = Path(output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        click.echo(f"[1/4] Fetching: {source}")
        pdf_path = fetch_pdf(source)

        click.echo("[2/4] Converting PDF with MinerU...")
        raw_html = convert_pdf_to_html(pdf_path)

        click.echo("[3/4] Pruning HTML...")
        clean = prune_html(raw_html)

        out_path.write_text(clean, encoding="utf-8")
        click.echo(f"[4/4] Saved → {out_path}")

    except Exception as exc:
        click.echo(f"Error: {exc}", err=True)
        raise SystemExit(1)
