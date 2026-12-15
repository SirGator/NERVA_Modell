"""One private JSON-lines connection. No stdout parsing from the guest."""
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
from observatory import journal

BINARY = Path(__file__).resolve().parents[1] / "target/release/examples/generalization"


@contextmanager
def process(binary, folder, tmp, *options):
    with subprocess.Popen([binary, *options], text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        def send(op, **payload):
            for name in ("cue", "frames"):
                if payload.get(name) is not None:
                    pair = []
                    for i, key in enumerate(payload[name]):
                        dest = tmp / f"eye{i}.ppm"
                        journal.restore_frame(folder, key, dest)
                        pair.append(str(dest))
                    payload[name] = pair
            print(journal.compact(dict(op=op, **payload)), file=proc.stdin, flush=True)
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError("native observer stopped before returning a decision")
            return json.loads(line)

        try:
            yield send
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError("failed native observer")
