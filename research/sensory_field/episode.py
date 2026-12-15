"""Audit the live session and replay each of the three histories using only RGB changes."""
import argparse
from contextlib import ExitStack
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from generalization import native
from observatory import journal
from .inputs import BINARY, PAIRS, setup
from .online import ARMS, choose
from .study import fired, write


def pack(folder, archive):
    from generalization import debian
    meta = debian.verify(folder)
    rows = [json.loads(line) for line in (folder / "journal.jsonl").read_text().splitlines()]
    actions = map(json.loads, (folder / "actions.jsonl").read_text().splitlines())
    taps = [(a["origin"], a["values"]) for a in actions
            if a["origin"] != "extern" and a["type"] == "keys" and a["values"]]
    if taps != [(r["kind"], r["keys"]) for r in rows if r["keys"]]:
        raise ValueError("unmatched physical actions")
    packets = []
    with TemporaryDirectory() as work, native.process(BINARY, folder, Path(work)) as send:
        previous = rows[0]["frames"][0]
        for row in rows:
            if row["frames"][0] != previous:
                raise ValueError("break in stream")
            previous = row["frames"][1]
            record = send("encode", frames=row["frames"])
            size = dict(width=record["width"], height=record["height"])
            packets.append(dict(stimulus=record["stimulus"],
                                **{k: row[k] for k in ("kind", "keys", "motor", "intervention")}))
    data = dict(size=size, meta=meta, packets=packets)
    replay(data, rows)
    journal.store(archive, data)


def replay(data, original=None):
    rows = []
    meta = data["meta"]
    with ExitStack() as stack:
        systems = {a: stack.enter_context(native.process(BINARY, None, None)) for a in ARMS}
        start = {a: send("start", setup=setup(meta["seed"], a, data["size"], meta["doses"]))
                 for a, send in systems.items()}
        if start != meta["start"]:
            raise ValueError("initial state mismatch")
        cue = None
        for n, packet in enumerate(data["packets"]):
            kind, motor, mode = packet["kind"], packet["motor"], packet["intervention"]
            if kind == "output":
                if cue is None or motor != choose(cue):
                    raise ValueError("output did not follow neural choice")
                keys = [] if motor is None or mode == "omit" else [PAIRS[motor ^ int(mode == "swap")]]
                if packet["keys"] != keys:
                    raise ValueError("intervention mismatch")
                cue = None
            for arm, send in systems.items():
                answer = send("step", stimulus=packet["stimulus"], motor=motor, plastic=arm != "frozen")
                if original and answer != original[n]["response"][arm]:
                    raise ValueError(f"spike mismatch in {arm} at {n}")
                if kind == "cue" and arm == "regulated":
                    cue = answer
                if n in (11, 23, 35) and send("inspect") != meta["ABC"[n//12]][arm]:
                    raise ValueError("checkpoint mismatch")
                rows.append(dict(step=n, kind=kind, arm=arm, mode=mode,
                                 intended=PAIRS[motor] if motor is not None else "-",
                                 sent="+".join(packet["keys"]) or "-",
                                 pixels=len(packet["stimulus"]["changes"]),
                                 active=len(fired(answer)), spikes=len(answer["spikes"])))
        end = {a: send("inspect") for a, send in systems.items()}
        if end != meta["end"] or end["frozen"] != start["frozen"]:
            raise ValueError("final state mismatch")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--pack", type=Path)
    args = parser.parse_args()
    if args.pack:
        pack(args.pack, args.archive)
    write(args.output, replay(json.loads(gzip.decompress(args.archive.read_bytes()))))
