import pytest
from nvme_spec_converter.pruner import prune_html


SAMPLE_HTML = """<html><body>
<h1>NVMe Base Specification</h1>
<p>Introduction text.</p>
<p>42</p>
<p>  </p>
<table><tr><th>Field</th><th>Value</th></tr><tr><td>Size</td><td>4KB</td></tr></table>
<script>alert('noise')</script>
<style>.noise { display: none; }</style>
<pre><code>struct nvme_command { uint32_t cdw0; };</code></pre>
<p>   </p>
<p>43</p>
</body></html>"""


def test_removes_script_tags():
    result = prune_html(SAMPLE_HTML)
    assert "<script>" not in result
    assert "alert('noise')" not in result


def test_removes_style_tags():
    result = prune_html(SAMPLE_HTML)
    assert "<style>" not in result


def test_removes_standalone_page_numbers():
    result = prune_html(SAMPLE_HTML)
    assert "<p>42</p>" not in result
    assert "<p>43</p>" not in result


def test_preserves_table():
    result = prune_html(SAMPLE_HTML)
    assert "<table>" in result
    assert "4KB" in result


def test_preserves_heading():
    result = prune_html(SAMPLE_HTML)
    assert "NVMe Base Specification" in result


def test_preserves_code_block():
    result = prune_html(SAMPLE_HTML)
    assert "nvme_command" in result


def test_returns_string():
    result = prune_html(SAMPLE_HTML)
    assert isinstance(result, str)
    assert len(result) > 0


def test_empty_input_returns_empty_or_minimal():
    result = prune_html("")
    assert isinstance(result, str)
