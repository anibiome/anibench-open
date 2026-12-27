import base64
import io
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_release as guard  # noqa: E402


def test_scanner_detects_nested_modules_and_filenames(monkeypatch):
    token = "boundarycanary"
    monkeypatch.setattr(guard, "BLOCKED_DIGESTS", {guard._digest(token)})
    for variant in ("BÓUNDARYCANARY", "boundarycana\u0301ry", "boundarycan&aacute;ry"):
        assert guard.issues(variant) == [guard._digest(token)]
    prefix = "data:text/javascript;" + "base64,"
    module = base64.b64encode(token.upper().encode()).decode()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(
            "nested/page.html",
            f'<script type="importmap">{{"imports":{{"x":"{prefix}{module}"}}}}</script>',
        )
        z.writestr("nested/a.svg", f"<text>{token}</text>")
        z.writestr("nested/a.json", '{"x":"boundary\\u0063anary"}')
        z.writestr("nested/" + token + ".txt", "ok")
    hits = guard.inspect("pack.zip", buf.getvalue())
    assert len(hits) == 4 and any("#module" in name for name, _ in hits)
    assert guard.inspect("inline.html", prefix.encode() + b'@@"')
    assert guard.inspect("unexpected.txt", b"a" * 64)


def test_partial_or_corrupt_distribution_fails(tmp_path):
    (tmp_path / "anibench.zip").write_bytes(b"bad archive")
    assert guard.distribution(tmp_path)
    assert guard.inspect("bad.pdf", b"invalid pdf")
