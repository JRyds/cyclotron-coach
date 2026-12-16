"""Static files carry a hash of their content in the URL, so an edited file is never served from an old cache."""

import hashlib
import re

from cyclotron.web import _common


def test_static_url_has_content_hash():
    url = _common.static("style.css")
    digest = hashlib.sha256((_common.HERE / "static" / "style.css").read_bytes()).hexdigest()[:10]
    assert url == f"/static/style.css?v={digest}"


def test_hash_changes_when_file_changes(tmp_path, monkeypatch):
    (tmp_path / "static").mkdir()
    file = tmp_path / "static" / "x.js"
    file.write_text("a")
    monkeypatch.setattr(_common, "HERE", tmp_path)
    first = _common.static("x.js")
    file.write_text("bb")
    assert _common.static("x.js") != first


def test_pages_use_hashed_urls(signed_in):
    html = signed_in.get("/").text
    urls = re.findall(r'/static/[\w./-]+\?v=([^"\']+)', html)
    assert urls
    assert all(re.fullmatch(r"[0-9a-f]{10}", u) for u in urls)
