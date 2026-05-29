import pytest
from click.testing import CliRunner
from unittest.mock import patch
from nvme_spec_converter.cli import cli


def test_convert_local_file_success(tmp_path):
    pdf = tmp_path / "spec.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    out_html = tmp_path / "out.html"

    with patch("nvme_spec_converter.cli.fetch_pdf", return_value=str(pdf)), \
         patch("nvme_spec_converter.cli.convert_pdf_to_html", return_value="<h1>NVMe</h1>"), \
         patch("nvme_spec_converter.cli.prune_html", return_value="<h1>NVMe clean</h1>"):

        runner = CliRunner()
        result = runner.invoke(cli, ["convert", str(pdf), "-o", str(out_html)])

    assert result.exit_code == 0, result.output
    assert out_html.read_text() == "<h1>NVMe clean</h1>"
    assert "Saved" in result.output


def test_convert_prints_stage_messages(tmp_path):
    pdf = tmp_path / "spec.pdf"
    pdf.write_bytes(b"%PDF fake")
    out_html = tmp_path / "out.html"

    with patch("nvme_spec_converter.cli.fetch_pdf", return_value=str(pdf)), \
         patch("nvme_spec_converter.cli.convert_pdf_to_html", return_value="<p>text</p>"), \
         patch("nvme_spec_converter.cli.prune_html", return_value="<p>text</p>"):

        runner = CliRunner()
        result = runner.invoke(cli, ["convert", str(pdf), "-o", str(out_html)])

    assert "Fetching" in result.output
    assert "Converting" in result.output
    assert "Pruning" in result.output


def test_convert_fetch_failure_exits_with_code_1(tmp_path):
    out_html = tmp_path / "out.html"

    with patch("nvme_spec_converter.cli.fetch_pdf", side_effect=RuntimeError("download failed")):
        runner = CliRunner()
        result = runner.invoke(cli, ["convert", "https://bad.url/spec.pdf", "-o", str(out_html)])

    assert result.exit_code == 1
    assert "download failed" in result.output


def test_convert_saves_html_to_output_file(tmp_path):
    pdf = tmp_path / "spec.pdf"
    pdf.write_bytes(b"%PDF fake")
    out_html = tmp_path / "result.html"

    with patch("nvme_spec_converter.cli.fetch_pdf", return_value=str(pdf)), \
         patch("nvme_spec_converter.cli.convert_pdf_to_html", return_value="<p>content</p>"), \
         patch("nvme_spec_converter.cli.prune_html", return_value="<p>content clean</p>"):

        runner = CliRunner()
        result = runner.invoke(cli, ["convert", str(pdf), "-o", str(out_html)])

    assert result.exit_code == 0
    assert out_html.exists()
    assert out_html.read_text() == "<p>content clean</p>"
