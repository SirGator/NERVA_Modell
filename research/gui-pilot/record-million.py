"""Aufnahme einer vollständigen Messung in der separaten Debian-Test-VM."""
import sys
import time
import subprocess as sp
from datetime import datetime
from pathlib import Path

pilot = Path(__file__).resolve().parent
from pilot_qmp import session, request

state, out = map(Path, sys.argv[1:])
def note(s):
    with (out / "timeline.log").open("a") as f:
        print(datetime.now().astimezone().isoformat(), s, file=f)
    print(s, flush=True)

def wait_for(filename, timeout):
    deadline = time.monotonic() + timeout
    while not (out / filename).exists():
        if time.monotonic() > deadline:
            raise TimeoutError(filename)
        time.sleep(0.1)

wait_for("ready", 420)
done = out / "finished"
assert not (out / "desktop.mp4").exists() and not done.exists()
note("Aufnahme beginnt")
with sp.Popen([sys.executable, pilot / "record-desktop.py", state / "record.sock", out / "desktop.mp4",
               "--seconds", "8", "--stop-file", done]) as recorder:
    try:
        time.sleep(2)
        assert recorder.poll() is None
        with session(state / "qmp.sock") as stream:
            def press(*keys):
                request(stream, "send-key", keys=[{"type": "qcode", "data": k} for k in keys],
                        **{"hold-time": 70})
                time.sleep(0.15)
            press("alt", "f2")
            time.sleep(0.8)
            for k in 'nerva-task':
                press('minus' if k == '-' else k)
            press('ret')
            time.sleep(2.5)
            request(stream, "screendump", filename=str((out / 'first.ppm').resolve()))
        note("Start der Erkundung")
        (out / "start").touch(exist_ok=False)
        wait_for("test_ids.txt", 7200)
        note("Testende")
        time.sleep(3)
    finally:
        done.touch()
    if recorder.wait():
        raise RuntimeError("Fehler bei der Aufnahme")
note("Aufnahme beendet")
