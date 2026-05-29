import pytest
import subprocess
from pathlib import Path
from unittest.mock import patch, MagicMock
from nvme_spec_converter.converter import (
    convert_pdf_to_html,
    _markdown_to_html,
    _find_markdown_file,
)


def test_markdown_to_html_headings():
    md = "# NVMe Spec\n\nIntroduction text."
    html = _markdown_to_html(md)
    assert "<h1" in html and ">NVMe Spec</h1>" in html
    assert "Introduction text." in html


def test_markdown_to_html_tables():
    md = "| A | B |\n|---|---|\n| 1 | 2 |"
    html = _markdown_to_html(md)
    assert "<table>" in html
    assert "<td>1</td>" in html


def test_find_markdown_file(tmp_path):
    # MinerU creates nested structure
    md_dir = tmp_path / "myspec" / "auto"
    md_dir.mkdir(parents=True)
    md_file = md_dir / "myspec.md"
    md_file.write_text("# Hello")
    result = _find_markdown_file(str(tmp_path))
    assert result == str(md_file)


def test_find_markdown_file_raises_when_missing(tmp_path):
    with pytest.raises(RuntimeError, match="No markdown output"):
        _find_markdown_file(str(tmp_path))


def test_convert_pdf_to_html_calls_mineru(tmp_path):
    fake_md = "# Section 1\n\nContent here.\n\n| Col | Val |\n|-----|-----|\n| A | 1 |"
    md_file = tmp_path / "spec.md"
    md_file.write_text(fake_md)

    with patch("nvme_spec_converter.converter.subprocess.run") as mock_run, \
         patch("nvme_spec_converter.converter._find_markdown_file", return_value=str(md_file)), \
         patch("nvme_spec_converter.converter.tempfile.mkdtemp", return_value=str(tmp_path)), \
         patch("nvme_spec_converter.converter.shutil.rmtree"):
        mock_run.return_value = MagicMock(returncode=0)
        html = convert_pdf_to_html("/fake/spec.pdf")

    assert "<h1" in html and ">Section 1</h1>" in html
    assert "<table>" in html
    mock_run.assert_called_once()
    args = mock_run.call_args[0][0]
    assert "magic-pdf" in args
    assert "/fake/spec.pdf" in args


def test_convert_pdf_to_html_raises_on_mineru_failure(tmp_path):
    with patch("nvme_spec_converter.converter.subprocess.run",
               side_effect=subprocess.CalledProcessError(1, "magic-pdf")), \
         patch("nvme_spec_converter.converter.tempfile.mkdtemp", return_value=str(tmp_path)), \
         patch("nvme_spec_converter.converter.shutil.rmtree"):
        with pytest.raises(RuntimeError, match="MinerU conversion failed"):
            convert_pdf_to_html("/fake/spec.pdf")
