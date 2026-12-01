"""The two flush knobs, and the reason there are two.

A flush rewrites the whole store — 149 MB on the live corpus — so how often it
happens is the difference between a pass that writes gigabytes and one that does
not. The document count is the trigger; the timer is only a crash net. Upstream
has no count at all, and its timer is 5 s, which at the measured ~142 ms per
document over the mount fires every ~35 documents: on a 2 h pass that is ~1,644
whole-store rewrites, ~245 GB, to record what the build already knows.

The regression to guard is not "the count fires" — at 142 ms/document a 60 s
timer still fires first, and that is fine, because it fires twelve times less
often than upstream's. The regression is the timer drifting back to 5 s, which
silently makes the count inert again.
"""
import importlib

core = importlib.import_module("silica_core.core")


def test_docs_defaults_to_500(monkeypatch):
    monkeypatch.delenv("SILICA_INDEX_FLUSH_DOCS", raising=False)
    assert core._flush_docs() == 500


def test_docs_reads_env(monkeypatch):
    monkeypatch.setenv("SILICA_INDEX_FLUSH_DOCS", "2000")
    assert core._flush_docs() == 2000


def test_docs_zero_or_malformed_is_safe(monkeypatch):
    monkeypatch.setenv("SILICA_INDEX_FLUSH_DOCS", "0")
    assert core._flush_docs() == 0
    monkeypatch.setenv("SILICA_INDEX_FLUSH_DOCS", "banana")
    assert core._flush_docs() == 500


def test_the_timer_is_not_upstreams_five_seconds():
    """If this reads 5.0 again, the count is inert at real document speeds and
    every pass is back to ~1,644 whole-store rewrites."""
    assert core._FLUSH_S >= 60.0, (
        f"_FLUSH_S is {core._FLUSH_S}: at ~142 ms/document that fires every "
        "~35 documents and the doc count never governs"
    )


def test_flush_s_follows_the_module_constant(monkeypatch):
    """The interruption tests patch `_FLUSH_S` to force a flush per document.
    `_flush_s()` must read it at call time or that seam silently stops working
    and builds stop being resumable mid-pass."""
    monkeypatch.delenv("SILICA_INDEX_FLUSH_S", raising=False)
    monkeypatch.setattr(core, "_FLUSH_S", 0.0)
    assert core._flush_s() == 0.0


def test_flush_s_reads_env(monkeypatch):
    monkeypatch.setenv("SILICA_INDEX_FLUSH_S", "120")
    assert core._flush_s() == 120.0


def test_flush_s_rejects_nonsense(monkeypatch):
    for bad in ("0", "-1", "later"):
        monkeypatch.setenv("SILICA_INDEX_FLUSH_S", bad)
        assert core._flush_s() == core._FLUSH_S


def test_the_count_governs_on_a_fast_corpus(monkeypatch):
    """A warm cache or small files make a document cheap; then the count, not
    the timer, has to be what bounds the write volume."""
    monkeypatch.delenv("SILICA_INDEX_FLUSH_S", raising=False)
    monkeypatch.delenv("SILICA_INDEX_FLUSH_DOCS", raising=False)
    assert core._flush_docs() * 0.05 < core._flush_s()   # 25 s for 500 docs
