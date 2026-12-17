"""Probe motor paths at the same physically observed decision states."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path

from baby0.vm import require
from neural_scaling import runner

from .. import live


ARCHIVE_HASH = "452a4b6f00af03005d40164ae6f464382f2b6e8fd80fec0eaffc0378c18b3d36"
RESULTS = Path(__file__).parent / "results"
MODES = ("intact", "cut_inhibition", "empty_trace", "opposite_trace")


def probe(request, row, preceding):
    base = {"op": "probe", "tonic": row["tonic"]}
    motor = live.as_motor(preceding["key"])
    opposite = sorted([time, address ^ 1] for time, address in preceding["pulse"])
    arms = {
        "intact": {},
        "cut_inhibition": {"relay": False},
        "empty_trace": {"trace": [], "trace_motor": motor},
        "opposite_trace": {"trace": opposite, "trace_motor": motor},
    }
    outputs = {mode: request(base | arms[mode]) for mode in MODES}
    original = row["proposal"].copy()
    original["op"] = "probe"
    require(outputs["intact"] == original, "diagnostic copy changes archived decision")
    for mode, output in outputs.items():
        require(output["op"] == "probe" and output["opportunity"] == row["step"] and
                output["changes"] == 0, f"invalid diagnostic copy in {mode}")
        require(output["trace_copy"] == original["trace_copy"], "motor copy changed")
        require(output["forecast"] == original["forecast"], "intervention changed forecast")
    require(outputs["cut_inhibition"]["trace_latches"] == original["trace_latches"],
            "inhibition cut lost predecessor signal")
    require(not outputs["empty_trace"]["trace_latches"], "removed signal still latched")
    require({address for _, address in outputs["opposite_trace"]["trace_latches"]} ==
            {address ^ 1 for _, address in original["trace_latches"]}, "wrong trace polarity")
    return outputs


def destination(position, action):
    offset = 0 if action == "wait" else (-1, 1)[action]
    return min(4, max(0, position + offset))


def replay(session, binary, images):
    seed, arm = session["seed"], session["arm"]
    rows = session["rows"]
    data = []
    with live.engine.host(binary) as request:
        require(request(live.initial(seed, arm)) == session["init"], "startup mismatch")
        for index, row in enumerate(rows):
            step = row["step"]
            if step > live.WARM:
                previous = rows[index - 1]
                position = images.index(row["before"])
                predecessor = images.index(previous["before"])
                outputs = probe(request, row, previous)
                outcome = {}
                for mode, output in outputs.items():
                    target = destination(position, output["action"])
                    outcome[mode] = {
                        "moves": target != position,
                        "return": target == predecessor and predecessor != position,
                    }
                require(request({"op": "propose", "tonic": row["tonic"]}) == row["proposal"],
                        "intervened on live branch")
                require(outcome["intact"]["moves"] == (row["before"] != row["after"]),
                        "geometry disagrees with feedback")
                data.append({"seed": seed, "arm": arm, "step": step, "position": position,
                             "predecessor": predecessor, "outcome": outcome, "outputs": outputs})
            payload = live.sensory_request(step, row["key"], row["tonic"], row["pulse"])
            require(request(payload) == row["receipt"], "acknowledged experience is not reproducible")
    return data


def summarize(rows):
    result = {}
    for arm in ("gated", "frozen"):
        panel = [row for row in rows if row["arm"] == arm]
        result[arm] = {}
        for mode in MODES:
            data = [row["outcome"][mode] for row in panel]
            result[arm][mode] = {
                "moves": sum(row["moves"] for row in data),
                "returns": sum(row["return"] for row in data),
                "changed_action": sum(row["outputs"][mode]["action"] !=
                                      row["outputs"]["intact"]["action"] for row in panel),
                "changed_quorum": sum(row["outputs"][mode]["quorum_us"] !=
                                      row["outputs"]["intact"]["quorum_us"] for row in panel),
            }
    result["first_exits"] = [
        {"seed": row["seed"], "step": row["step"], "position": row["position"],
         "outputs": {mode: {key: row["outputs"][mode][key] for key in
                            ("action", "ready_us", "opponent_us", "quorum_us")}
                     for mode in MODES}}
        for row in rows if row["arm"] == "gated" and row["step"] == 21
    ]
    result["states"] = len(rows)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    parser.add_argument("--binary", type=Path, required=True)
    args = parser.parse_args()
    require(live.fingerprint(live.ARCHIVE) == ARCHIVE_HASH, "changed physical archive")
    require(live.fingerprint(args.binary) == live.BINARY, "changed native executable")
    bundle = runner.load(live.ARCHIVE)
    images = [row["rgb"] for row in runner.load(live.display.ARCHIVE)["inputs"]]
    sessions = [session for session in bundle["sessions"] if session["arm"] != "uniform"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        series = pool.map(lambda session: replay(session, args.binary, images), sessions)
        rows = [row for group in series for row in group]
    require(len(rows) == 64, "incomplete decision states")
    summary = summarize(rows)
    raw = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()
    summary_json = json.dumps(summary, indent=2, sort_keys=True) + "\n"
    if args.command == "write":
        RESULTS.mkdir(exist_ok=True)
        with (RESULTS / "probes.json.gz").open("xb") as output:
            output.write(gzip.compress(raw, mtime=0))
        with (RESULTS / "summary.json").open("x") as output:
            output.write(summary_json)
    else:
        require(gzip.decompress((RESULTS / "probes.json.gz").read_bytes()) == raw,
                "changed native probes")
        require((RESULTS / "summary.json").read_text() == summary_json, "changed summary")
    print(summary_json, end="")


if __name__ == "__main__":
    main()
