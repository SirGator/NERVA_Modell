"""H108. Contrast a passive motor forecast with actual closed-loop choices.

First run 'predict' on H105 alone. Once balance has finished run 'compare'
with the same private forecast. No connection to a VM in either step.
"""
import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .long_build import equivalent
from .terminal_audit import read, N

ARMS = (("watch", "balanced"), ("fixed", "hold"))


def read_arms(folder, arms):
    meta = read(folder/"meta.json")
    log = folder/"journal.jsonl"
    require(meta["completed"] and journal.fingerprint(log) == meta["hashes"]["journal.jsonl"],
            "unsealed recording")
    groups = {arm: [] for arm in arms}
    with log.open() as src:
        for i, line in enumerate(src):
            row = json.loads(line)
            require(row["i"] == i, "unordered journal")
            if row["arm"] in arms and row["episode"] < 12:
                target = groups[row["arm"]]
                require(divmod(len(target), 16) == (row["episode"], row["slot"]), "unexpected episode")
                target.append(row)
    require(all(len(r) == 192 for r in groups.values()), "incomplete first half")
    return groups


def core(net):
    return {**net, "motor": [], "keys": [],
            "bins": [{k: v for k, v in b.items() if k not in ("motor_arrivals", "motor")} for b in net["bins"]]}


def predict(root, output):
    old = root.parent/"H105/train"
    data = read_arms(old, [arm for arm, _ in ARMS])
    audit = read(old/"audit.json")
    study = read(root/"study.json")
    require(audit["replayed"] and audit["manifest_sha256"] == journal.fingerprint(old/"meta.json"),
            "H105 verification")
    for path, digest in study["artifacts"].items():
        require(journal.fingerprint(root/path) == digest, "changed model or start")
    predictions = {}
    peak = 0
    with TemporaryDirectory() as work:
        tmp = Path(work)
        for previous, arm in ARMS:
            dest = tmp/(arm+".nvm")
            screen = tmp/"input.ppm"
            guard = budget(root, N, sizes(root/arm), peak)
            echo = []
            forecast = []
            with process(root/arm, N, root/"start.nvm", dest, expected_tick=48) as (info, query):
                for i, row in enumerate(data[previous]):
                    require(row["executed"] == echo, "invalid previous key")
                    journal.restore_frame(old, row["sensor"], screen)
                    net = query(screen, echo)
                    require(exact(core(net), core(row["net"])), f"core changed at {arm} {i}")
                    forecast.append(dict(choice=net["keys"], sent=net["keys"] if row["role"] == "own" else [],
                                         motor=net["motor"], trace=[(b["motor_arrivals"], b["motor"])
                                                                   for b in net["bins"]]))
                    # The next sensor and the copy are both from the archived physical run.
                    echo = row["sent"]
            require(info["peak"] < guard["reserve"], "unexpected memory usage")
            peak = max(peak, info["peak"])
            equivalent(old/f"states/{previous}-1.nvm", dest)
            predictions[arm] = forecast
            print("forecast", arm, len(forecast), flush=True)
    require(not output.exists(), "preserve existing forecast")
    journal.store(output, dict(h105=audit["manifest_sha256"], study=journal.fingerprint(root/"study.json"),
                  peak=peak, arms=predictions))


def earliest(a, b):
    return next((i for i, (x, y) in enumerate(zip(a, b, strict=True)) if x != y), None)


def compare(root, forecast, output):
    prior = root.parent/"H105/train"
    old = read_arms(prior, [a for a, _ in ARMS])
    live = read_arms(root/"balance", [b for _, b in ARMS])
    prediction = read(forecast)
    require(prediction["h105"] == journal.fingerprint(prior/"meta.json") and
            prediction["study"] == journal.fingerprint(root/"study.json"), "forecast binding")
    results = {}
    for previous, arm in ARMS:
        a, b, p = old[previous], live[arm], prediction["arms"][arm]
        require(len(p) == 192 and all((x["role"], x["task"], x["external"]) ==
                (y["role"], y["task"], y["external"]) for x, y in zip(a, b, strict=True)), "schedule")
        def diff(left, right, key):
            return earliest([r[key] for r in left], [r[key] for r in right])
        physical, sensor, echo = [diff(a, b, k) for k in ("sent", "sensor", "executed")]
        limit = min(v for v in (sensor, echo, 192) if v is not None)
        for i in range(limit):
            net = b[i]["net"]
            require(p[i]["choice"] == net["keys"] and p[i]["motor"] == net["motor"]
                    and p[i]["trace"] == [[t["motor_arrivals"], t["motor"]] for t in net["bins"]]
                    and exact(core(a[i]["net"]), core(net)), "divergence on matched inputs")
        own = [i for i in range(limit, 192) if a[i]["role"] == "own"]
        results[arm] = dict(first_different_action=physical, first_different_sensor=sensor,
                            first_different_copy=echo, equal_inputs=limit, first_predicted=diff(a, p, "sent"),
                            first_forecast_error=diff(p, b, "sent"), later_opportunities=len(own),
                            later_errors=sum(p[i]["sent"] != b[i]["sent"] for i in own),
                            first_suppressed=next((i for i in range(limit) if a[i]["role"] == "observe" and
                                                  a[i]["net"]["keys"] != b[i]["net"]["keys"]), None),
                            at_split=None if physical is None else [x[physical]["sent"] for x in (a, p, b)])
    journal.store(output, dict(arms=results, zero_based=True, forecast=journal.fingerprint(forecast),
                  recording=journal.fingerprint(root/"balance/meta.json")))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("mode", choices=("predict", "compare"))
    cli.add_argument("directory", type=Path)
    args = cli.parse_args()
    file = args.directory/"prediction.json"
    if args.mode == "predict":
        predict(args.root, file)
    else:
        compare(args.root, file, args.directory/"history.json")
