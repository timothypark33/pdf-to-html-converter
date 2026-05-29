import os
import tempfile
import time
import requests


def fetch_pdf(source: str) -> str:
    """Return a local PDF path. Downloads if source is a URL."""
    if source.startswith("http://") or source.startswith("https://"):
        return _download(source)
    path = os.path.abspath(source)
    if not os.path.exists(path):
        raise FileNotFoundError(f"PDF not found: {path}")
    return path


def _download(url: str, max_retries: int = 3) -> str:
    for attempt in range(max_retries):
        try:
            with requests.get(url, stream=True, timeout=60) as r:
                r.raise_for_status()
                tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
                for chunk in r.iter_content(chunk_size=8192):
                    tmp.write(chunk)
                tmp.close()
                return tmp.name
        except (requests.RequestException, ConnectionError) as exc:
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)
            else:
                raise RuntimeError(f"Failed to download {url} after {max_retries} attempts: {exc}") from exc
