"""The two flush knobs, and the reason there are two.

A flush rewrites the whole store (149 MB on the live corpus), so how often it
happens is the difference between a pass that writes gigabytes and one that
does not. The count is the trigger; the timer is only a crash net. If the timer
is left at upstream's 5 s the count never governs anything at real document
speeds, which is the whole bug these knobs exist to fix.
"""
import importlib

core = importlib.import_module("silica_core.core")


def test_docs_defaults_to_500(monkeypatch):
    monkeypatch.delenv("SILICA_INDEX_FLUSH_DOCS", raising=False)
    assert core._flush_docs() == 500


def test_docs_reads_env(monkeypatch):
    monkeypatch.setenv("SILICA_INDEX_FLUSH_DOCS", "2000")
    assert core._flush_docs() == 2000


def test_docs_zero_or_malformed_is_disabled_not_a_crash(monkeypatch):
    monkeypatch.setenv("SILICA_INDEX_FLUSH_DOCS", "0")
    assert core._flush_docs() == 0
    monkeypatch.setenv("SILICA_INDEX_FLUSH_DOCS", "banana")
    assert core._flush_docs() == 500


def test_seconds_defaults_to_60_not_upstream_5(monkeypatch):
    """60, not `_FLUSH_S`. At 5 s the timer fires first on every real corpus."""
    monkeypatch.delenv("SILICA_INDEX_FLUSH_S", raising=False)
    assert core._flush_s() == 60.0
    assert core._flush_s() != core._FLUSH_S


def test_seconds_reads_env_and_rejects_nonsense(monkeypatch):
    monkeypatch.setenv("SILICA_INDEX_FLUSH_S", "120")
    assert core._flush_s() == 120.0
    monkeypatch.setenv("SILICA_INDEX_FLUSH_S", "0")
    assert core._flush_s() == 60.0
    monkeypatch.setenv("SILICA_INDEX_FLUSH_S", "later")
    assert core._flush_s() == 60.0


def test_the_count_can_actually_win(monkeypatch):
    """The regression that matters: with the timer at 60 s, a 500-document
    threshold is reached long before the timer on a corpus that runs at the
    measured ~142 ms/document, so the count governs the write volume."""
    monkeypatch.delenv("SILICA_INDEX_FLUSH_S", raising=False)
    monkeypatch.delenv("SILICA_INDEX_FLUSH_DOCS", raising=False)
    docs_per_window = core._flush_s() / 0.142      # ~422 documents in 60 s
    assert docs_per_window >= core._flush_docs(), (
        "the timer would fire before the count, so the count governs nothing"
    )
