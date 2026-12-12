"""H139. Integer interval checks for the ideal motor dynamics in CheckMotorDrive.

Run python -B -m intrinsic.drive_bounds H139 PRIVATE. The optional --prefix N
tests the first N completed trials before the journal has been sealed. It never
interprets that partial result as a complete recording. No model or VM starts.
"""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import struct

from observatory import journal
from .audit import require
from .route_regulation import motors
from .terminal_audit import PORTS, N, read

START = 24_624
ARMS = ("muted", "damped", "quiet")
S = 25 * 2**72
UNIT = S * 3 // 320
RELAY = S * 13 // 20
P = len(PORTS)


def damping():
    # The alternating series for exp(-1/2) has decreasing term magnitudes.
    # Odd and even partial sums enclose the true value. Round outwards.
    total = term = Fraction(1)
    for k in range(1, 26):
        term /= -2*k
        total += term
    low = int(total*S)
    high = -((-(total-term/52)*S)//1)
    require(Fraction(6065, 10000)*S < low < high < Fraction(6066, 10000)*S, "decay")
    return low, high


QL, QH = damping()


def fixed(x):
    # Recover the exact f32 value serialized by serde_json, then scale exactly.
    value, = struct.unpack("<f", struct.pack("<f", x))
    num, den = value.as_integer_ratio()
    require(S % den == 0, "increase precision for this checkpoint")
    return S//den * num


def initial(root, study):
    path = root/"start.nvm"
    parent = study["parent"]
    require(study["study"] == "H139" and study["gain"] == "0.009375" and parent["tick"] == START and
            study["artifacts"]["start.nvm"] == parent["sha256"] and
            journal.fingerprint(root.parent/"H135/train/states/coupled-1.nvm") == parent["sha256"],
            "unexpected parent or gain")
    for profile in ARMS[:2]:
        binary = profile+"/hold"
        require(journal.fingerprint(root/binary) == study["artifacts"][binary], "model identity")
    cells = motors(path, parent["sha256"], START, N)
    require([c["id"] for c in cells] == [N+256, N+257]+[N+256+2*k for k in range(2, P)], "order")
    for c in cells:
        params = c["params"]
        require(c["last_update"] == START*10_000 and c["refractory_until"] <= START*10_000 and
                (params["resting_potential"], params["reset_potential"], c["threshold"],
                 params["membrane_tau_us"], params["refractory_period_us"]) == (0, 0, 1, 20000, 5000) and
                all(x == 0 for k, x in params["intrinsic"].items() if not k.endswith("_tau_us")) and
                not any(c[k] for k in ("burst_drive", "adaptation_drive", "rebound_drive", "threshold_adaptation"))
                and c["modulation"]["threshold_shift"] == c["modulation"]["intrinsic_drive"] == 0 and
                c["modulation"]["transmission_gain"] == 1, "unexpected motor dynamics")
    start = [fixed(c["membrane_potential"]) for c in cells]
    current = [fixed(c["intrinsic_current"]) for c in cells]
    require(all(0 <= v < S for v in start) and all(-14*S <= i <= 10*S and i % 50 == 0
            for i in current), "initial voltage or current")
    eq = [i//50 for i in current]
    # The uniform guarantee has to hold even for an initial potential close to one.
    def caps(q):
        return [(S-q)*(S-e)//(S*UNIT) for e in eq]
    require(caps(QL) == caps(QH) and min(caps(QH)) >= 33, "ambiguous integer cap")
    return start, current, eq, caps(QH)


def step(lo, hi, e, drive):
    # q*(v-e) changes direction in q for v below the equilibrium e.
    a, b = lo-e, hi-e
    lower = e + drive + a*(QL if a >= 0 else QH)//S
    upper = e + drive - ((-b)*(QH if b >= 0 else QL)//S)
    require(lower <= upper and (lower >= S or upper < S), "undecidable threshold")
    return lower, upper


def window(row, params, low, high):
    _, current, eq, cap = params
    net = row["net"]
    bins, local = net["bins"], net["local"]
    active = local["fired"] if row["arm"] != "muted" else []
    tick = START+32*row["slot"]
    require(len(bins) == 32 and (net["start"], net["end"]) == (tick*10000+1, (tick+32)*10000) and
            local["coupled"] is (row["arm"] != "muted") and sorted(set(local["fired"])) == local["fired"] and
            all(0 <= j < P for j in local["fired"]), "window or local outputs")
    hits = [[] for _ in PORTS]
    peak, total = [0]*P, [0]*P
    margin, width = None, 0
    applied = 0
    for sub, b in enumerate(bins):
        arr = b["motor_arrivals"]
        require(len(arr) == P and all(type(n) is int and 0 <= n <= 256 for n in arr) and
                [fixed(i) for i in b["current"]] == current and
                b["relay"] == [int(p in active and 1 <= sub <= 8) for p in range(P)], "arrivals or current")
        flags = []
        for p, n in enumerate(arr):
            peak[p] = max(n, peak[p])
            total[p] += n
            drive = n*UNIT + b["relay"][p]*RELAY
            a, z = step(low[p], high[p], eq[p], drive)
            width = max(width, z-a)
            spike = int(a >= S)
            flags.append(spike)
            applied += int(drive > 0)
            item = (a-S if spike else S-z, sub, PORTS[p], spike, n, b["relay"][p])
            if margin is None or item < margin:
                margin = item
            if spike:
                require(drive > 0, "spontaneous spike")
                hits[p].append(sub)
                low[p] = high[p] = 0
            else:
                low[p], high[p] = a, z
        require(b["motor"] == flags, f"binary motor disagreement {row['i']} sub {sub}")
    counts = list(map(len, hits))
    ranks = [(len(h), -h[0] if h else -32, n) for h, n in zip(hits, total, strict=True)]
    best = max(ranks)
    keys = [PORTS[ranks.index(best)]] if best[0] and ranks.count(best) == 1 else []
    require(counts == net["motor"] and net["keys"] == keys and row["sent"] == (keys if row["slot"] else []),
            "output mismatch")
    for p in active:
        length = 2 if current[p] >= -2*S else 3
        require(any(1 <= i <= 5 for i in hits[p]) and
                all(any(lo <= i < lo+length for i in hits[p]) for lo in range(1, 10-length, length)),
                "relay block did not fire")
    other = [p for p in range(P) if p not in active]
    simple = [p for p in other if peak[p] <= 33]
    precise = [p for p in other if peak[p] <= cap[p]]
    require(all(not hits[p] for p in precise), "unexpected spike below uniform cap")
    if len(active) <= 1 and len(precise) == len(other):
        require(keys == [PORTS[p] for p in active], "guaranteed output")
    return dict(i=row["i"], arm=row["arm"], trial=row["trial"], slot=row["slot"], cue=row["cue"],
                active=[PORTS[p] for p in active], peaks=peak, counts=counts, keys=keys, applied=applied,
                other=len(other), simple=len(simple), precise=len(precise),
                silent_other=sum(not hits[p] for p in other), width=width, margin=margin,
                relay_counts=[sum(1 <= t <= 8 for t in hits[p]) for p in active])


def summary(rows):
    least = min(((r["margin"], r["i"]) for r in rows if r["margin"] is not None), default=None)

    def certified(key, number):
        return sum(len(r["active"]) == number and r[key] == r["other"] for r in rows)

    return dict(windows=len(rows), ticks=len(rows)*32*P, integrated=sum(r["applied"] for r in rows),
                peak=max((max(r["peaks"]) for r in rows), default=0),
                relay_ports=dict(Counter(k for r in rows for k in r["active"])),
                relay_spikes=dict(Counter(n for r in rows for n in r["relay_counts"])),
                relays=sum(len(r["active"]) for r in rows), single=sum(len(r["active"]) == 1 for r in rows),
                spikes=sum(sum(r["counts"]) for r in rows), silent=sum(not any(r["counts"]) for r in rows),
                tie=sum(bool(any(r["counts"])) and not r["keys"] for r in rows),
                margin=least, width=max((r["width"] for r in rows), default=0),
                **{k: dict(port_windows=sum(r[k] for r in rows), without_relay=certified(k, 0),
                           single_relay=certified(k, 1)) for k in ("other", "simple", "precise", "silent_other")})


def audit(root, dest, prefix):
    folder = root/"tests"
    study, meta = read(root/"study.json"), read(folder/"meta.json")
    require((meta["protocol"], meta["role"], meta["study"]) ==
            ("H139", "tests", journal.fingerprint(root/"study.json")), "archive identity")
    count = prefix if prefix is not None else 81
    if prefix is None:
        require(meta.get("completed") and len(meta["runs"]) == count, "unsealed tests")
    require(0 < count <= min(len(meta["runs"]), 81), "only use completed trials")
    params = initial(root, study)
    start, current, _, cap = params
    rows, digest = [], sha256()
    with (folder/"journal.jsonl").open("rb") as stream:
        for trial, run in enumerate(meta["runs"][:count]):
            group, episode = divmod(trial, 27)
            arm = ARMS[group]
            binary = "muted/hold" if arm == "muted" else "damped/hold"
            cue = [PORTS[episode]] if episode < 26 else []
            previous = study["parent"]["last_action"]
            require((run["first"], run["arm"], run["part"], run["count"], run["tick"], run["binary"],
                     run["old"], run["before"], run["save"], run["previous"]) ==
                    (trial*5, arm, episode, 5, START, binary, "start.nvm", study["parent"]["sha256"],
                     f"tests/states/{arm}-{episode}.nvm", previous), "origin")
            if prefix is not None:
                require(journal.fingerprint(root/run["save"]) == run["after"], "unfinished trial")
            low, high = start.copy(), start.copy()
            for slot in range(5):
                line = stream.readline()
                digest.update(line)
                r = json.loads(line)
                require((r["i"], r["arm"], r["trial"], r["slot"], r["episode"], r["cue"], r["task"],
                         r["role"], r["executed"], r["external"]) ==
                        (len(rows), arm, trial, slot, episode, cue, 14+int(arm == "quiet"),
                         "own" if slot else "observe", previous, [] if slot else cue), "trial history")
                rows.append(window(r, params, low, high))
                previous = r["sent"]
            require(run["pending"] == previous, "trial end")
        if prefix is None:
            require(not stream.read(1) and meta["hashes"]["journal.jsonl"] == digest.hexdigest(), "journal")
    totals = summary(rows)
    groups = {}
    for name in (*ARMS, "all"):
        series = [r for r in rows if r["arm"] == name or name == "all"]
        groups[name] = {key: summary([r for r in series if r["slot"] in indices]) for key, indices in
                        (("preview", [0]), ("first", [1]), ("later", [2, 3, 4]), ("own", [1, 2, 3, 4]))}
    result = dict(protocol="H139", prefix=prefix, source_sha256=journal.fingerprint(Path(__file__)),
                  study=meta["study"], journal_sha256=digest.hexdigest(), parent=study["parent"],
                  meta_sha256=journal.fingerprint(folder/"meta.json") if prefix is None else None,
                  ports=PORTS, scale=S, q=[QL, QH], start=start, current=current, caps=cap,
                  summary=totals, groups=groups, windows=rows)
    path = dest/("bounds.json" if prefix is None else f"prefix-{prefix}.json")
    require(not path.exists(), "preserve existing results")
    journal.store(path, result)
    print(path, journal.compact(totals), flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("private", type=Path)
    cli.add_argument("--prefix", type=int)
    args = cli.parse_args()
    args.private.mkdir(mode=0o700, parents=True, exist_ok=True)
    audit(args.archive.resolve(), args.private.resolve(), args.prefix)
