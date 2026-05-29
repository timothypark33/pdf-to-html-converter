import re
import warnings

from bs4 import BeautifulSoup


def prune_html(html: str) -> str:
    """Remove PDF noise from HTML. Tries HtmlRAG first, falls back to BeautifulSoup."""
    if not html.strip():
        return html
    try:
        from htmlrag import clean_html  # noqa: PLC0415
        cleaned = clean_html(html)
        return _remove_page_numbers(cleaned)
    except Exception:
        warnings.warn(
            "HtmlRAG not available or failed — using BeautifulSoup fallback",
            stacklevel=2,
        )
        return _bs4_prune(html)


def _remove_page_numbers(html: str) -> str:
    """Remove standalone page number elements from HTML."""
    soup = BeautifulSoup(html, "html.parser")

    # Remove elements that contain only a page number (1-4 digit number, optional whitespace)
    _page_number = re.compile(r"^\s*\d{1,4}\s*$")
    for tag in soup.find_all(["p", "span", "div"]):
        text = tag.get_text()
        if _page_number.match(text) and not tag.find(["table", "h1", "h2", "h3", "h4", "h5", "h6", "pre", "code"]):
            tag.decompose()

    return str(soup)


def _bs4_prune(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")

    # Remove non-content tags entirely
    for tag in soup(["script", "style", "meta", "link", "noscript"]):
        tag.decompose()

    # Remove elements that contain only a page number (1-4 digit number, optional whitespace)
    _page_number = re.compile(r"^\s*\d{1,4}\s*$")
    for tag in soup.find_all(["p", "span", "div"]):
        text = tag.get_text()
        if _page_number.match(text) and not tag.find(["table", "h1", "h2", "h3", "h4", "h5", "h6", "pre", "code"]):
            tag.decompose()

    # Remove whitespace-only block elements
    for tag in soup.find_all(["p", "div", "span"]):
        if not tag.get_text(strip=True):
            tag.decompose()

    return str(soup)
