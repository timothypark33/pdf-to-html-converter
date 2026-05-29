import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import markdown as md_lib


def convert_pdf_to_html(pdf_path: str) -> str:
    """Convert pdf_path to HTML string using MinerU.

    Uses the Python API with ocr=False to avoid the broken OCR model path in
    magic-pdf 1.3.x (batch_doc_analyze hardcodes apply_ocr=True even for
    text-based PDFs). Falls back to CLI subprocess if the Python API fails.
    """
    tmpdir = tempfile.mkdtemp(prefix="mineru_")
    try:
        try:
            md_content = _run_mineru_api(pdf_path, tmpdir)
        except Exception as api_exc:
            # Fall back to CLI if Python API is unavailable
            try:
                _run_mineru_cli(pdf_path, tmpdir)
                md_path = _find_markdown_file(tmpdir)
                md_content = Path(md_path).read_text(encoding="utf-8")
            except subprocess.CalledProcessError as cli_exc:
                raise RuntimeError(
                    f"MinerU conversion failed (API: {api_exc}, CLI: {cli_exc})"
                ) from cli_exc
        return _markdown_to_html(md_content)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def _run_mineru_api(pdf_path: str, output_dir: str) -> str:
    """Use MinerU Python API with ocr=False (text-based PDF path, no OCR model)."""
    from magic_pdf.data.data_reader_writer import FileBasedDataWriter
    from magic_pdf.data.dataset import PymuDocDataset
    from magic_pdf.model.doc_analyze_by_custom_model import doc_analyze

    pdf_bytes = Path(pdf_path).read_bytes()
    ds = PymuDocDataset(pdf_bytes)

    image_dir = os.path.join(output_dir, "images")
    os.makedirs(image_dir, exist_ok=True)
    image_writer = FileBasedDataWriter(image_dir)

    # ocr=False bypasses OCR model loading — safe for text-based PDFs
    infer_result = ds.apply(doc_analyze, ocr=False)
    pipe_result = infer_result.pipe_txt_mode(image_writer)
    return pipe_result.get_markdown(os.path.basename(image_dir))


def _run_mineru_cli(pdf_path: str, output_dir: str) -> None:
    subprocess.run(
        ["magic-pdf", "-p", pdf_path, "-o", output_dir, "-m", "auto"],
        check=True,
        capture_output=False,
    )


def _find_markdown_file(output_dir: str) -> str:
    md_files = list(Path(output_dir).rglob("*.md"))
    if not md_files:
        raise RuntimeError(f"No markdown output found in {output_dir}")
    return str(md_files[0])


def _markdown_to_html(md_content: str) -> str:
    return md_lib.markdown(
        md_content,
        extensions=["tables", "extra", "sane_lists", "toc"],
    )
