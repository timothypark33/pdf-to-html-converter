import os
import pytest
from unittest.mock import patch, MagicMock
from nvme_spec_converter.fetcher import fetch_pdf


def test_local_path_returned_as_is(tmp_path):
    pdf = tmp_path / "spec.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    result = fetch_pdf(str(pdf))
    assert result == str(pdf)


def test_local_path_not_found_raises():
    with pytest.raises(FileNotFoundError, match="not found"):
        fetch_pdf("/nonexistent/spec.pdf")


def test_url_downloads_to_temp_file():
    mock_response = MagicMock()
    mock_response.headers = {"content-length": "12"}
    mock_response.iter_content.return_value = [b"%PDF-1.4 ok"]
    mock_response.__enter__ = lambda s: s
    mock_response.__exit__ = MagicMock(return_value=False)

    with patch("nvme_spec_converter.fetcher.requests.get", return_value=mock_response) as mock_get:
        result = fetch_pdf("https://example.com/nvme.pdf")

    mock_get.assert_called_once()
    assert result.endswith(".pdf")
    assert os.path.exists(result)
    os.unlink(result)  # cleanup


def test_url_retries_on_connection_error():
    with patch("nvme_spec_converter.fetcher.requests.get", side_effect=ConnectionError("timeout")) as mock_get, \
         patch("nvme_spec_converter.fetcher.time.sleep"):
        with pytest.raises(RuntimeError, match="Failed to download"):
            fetch_pdf("https://example.com/nvme.pdf")

    assert mock_get.call_count == 3
