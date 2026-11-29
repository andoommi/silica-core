import os, subprocess, sys, textwrap, time
from pathlib import Path

def test_a_bounded_wait_gives_up_loudly(tmp_path):
    from silica_core.kernel.recall import paths
    holder = subprocess.Popen([sys.executable, "-c", textwrap.dedent(f"""
        import fcntl, os, time
        from pathlib import Path
        d = Path({str(tmp_path)!r}) / "locks"; d.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(d / "build.lock"), os.O_CREAT | os.O_RDWR, 0o644)
        fcntl.flock(fd, fcntl.LOCK_EX)
        time.sleep(30)
    """)])
    time.sleep(1.0)
    try:
        t0 = time.monotonic()
        try:
            with paths.index_lock(tmp_path / "build", blocking=True, timeout=1.0):
                raise AssertionError("took a lock somebody else holds")
        except paths.IndexLockTimeout:
            pass
        waited = time.monotonic() - t0
        assert 0.9 < waited < 5, f"waited {waited:.2f}s, not ~1s"
    finally:
        holder.kill(); holder.wait()

def test_no_timeout_still_does_not_wait_when_asked_not_to(tmp_path):
    from silica_core.kernel.recall import paths
    with paths.index_lock(tmp_path / "build", blocking=False) as held:
        assert held is True
