"""Reproducible schedules with opposite associations on the very same visual inputs."""

import gzip
import json
import random
import resource
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

from .inputs import HASHES, SYMBOLS, TEST, TRAIN, load

NOVEL = TEST[1:]
WORLDS = (0, 1, 2, 3)
NETWORK = "a8a1e06530fc619e8b5e3244dd52b9dc3773a0bc"
SIMPLE = {"parts": 1, "bridges": 0}
bank = cache(load)


def encode(x):
    return json.dumps(x, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


def digest(x):
    return sha256(encode(x)).hexdigest()


def read(path):
    return json.loads(gzip.decompress(Path(path).read_bytes()))


def write(path, x):
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    data = gzip.compress(encode(x), compresslevel=6, mtime=0)
    if dest.exists():
        if read(dest) != x:
            raise ValueError(f"refusing to overwrite different evidence in {dest}")
        return
    with NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
        tmp.write(data)
    Path(tmp.name).replace(dest)


def targets(seed, world):
    # The low bit swaps i/m and the next bit swaps c/x.
    ids = list(range(4))
    random.Random(f"ports/{seed}").shuffle(ids)
    if world not in WORLDS:
        raise ValueError("unrecognized association")
    return [ids[i ^ ((world >> (i // 2)) & 1)] for i in range(4)]


def schedule(seed, turns, pair):
    if pair not in (0, 1) or turns <= 0:
        raise ValueError("invalid association block")
    rng = random.Random(f"presentation/{seed}/{pair}")
    cells = [(v, 2 * pair + i) for v in TRAIN for i in range(2)]
    return [item for _ in range(turns) for item in rng.sample(cells, len(cells))]


def questions(source, symbols=SYMBOLS, views=TRAIN + NOVEL):
    return [{"cue": bank(source)[v, k]} for v in views for k in symbols] + [{"cue": ()}]


def build(seed, world, spec):
    turns = spec.get("turns", 6)
    source = spec.get("source", "still")
    symbols = spec.get("symbols", SYMBOLS)
    if len(set(symbols)) != 4 or len(symbols) != 4:
        raise ValueError("four different cues required")
    values = targets(seed, world)
    lessons = []
    first = spec.get("first", 0)
    if first not in (0, 1):
        raise ValueError("unrecognized first pair")
    for pair in (first, 1 - first):
        for v, k in schedule(seed, turns, pair):
            cue = bank(source)[v, symbols[k]]
            lessons.append(
                {"cue": cue, "effect": values[k], "frozen": pair in spec.get("frozen", [])}
            )
    panel = questions(source, symbols)
    for spread in spec.get("stagger", []):
        panel.extend(p | {"stagger": spread} for p in questions(source, symbols, NOVEL)[:-1])
    return {
        "seed": seed,
        "layout": spec.get("layout", SIMPLE),
        "settings": spec["settings"],
        "lessons": lessons,
        "probes": panel,
        "at": [0, 6 * turns, 12 * turns],
        **({"intervention": spec["intervention"]} if "intervention" in spec else {}),
        **({"trace": True} if spec.get("trace") else {}),
        **({"development": spec["development"]} if "development" in spec else {}),
        **({"calibration": spec["calibration"]} if "calibration" in spec else {}),
    }


def validate(job, result):
    if (
        result["seed"] != job["seed"]
        or result["cells"] != 640
        or result["contacts"] != 11520
        or any(result["layout"][k] != v for k, v in job["layout"].items())
        or any(abs(result["settings"][k] - v) > 1e-6 for k, v in job["settings"].items())
        or [m["step"] for m in result["series"]] != job["at"]
    ):
        raise ValueError("inconsistent experiment")
    if "calibration" in job:
        selected = result["calibrated"]
        if selected != sorted(set(selected)) or any(
            type(i) is not int or not 0 <= i < 5760 for i in selected
        ):
            raise ValueError("invalid calibration selection")
    elif "calibrated" in result:
        raise ValueError("unrequested calibration")
    if "development" in job:
        cfg = job["development"]
        if [entry["step"] for entry in result["development"]] != cfg["at"] or any(
            len(entry["decisions"]) != cfg["quartets"] * len(cfg["parts"])
            for entry in result["development"]
        ):
            raise ValueError("incorrect schedule of local exchanges")
    elif "development" in result:
        raise ValueError("unexpected local exchange")
    if job.get("trace"):
        for _, observed in zip(job["lessons"], result["practice_trace"], strict=True):
            validate_trace(observed, job["layout"])
    elif "practice_trace" in result:
        raise ValueError("unexpected recording of learning")
    if "prime" in result["settings"]:
        for lesson, (off, early, on_time) in zip(job["lessons"], result["practice"], strict=True):
            targets = 8 if lesson["effect"] is not None else 0
            if not (
                0 <= off <= 32 - targets
                and 0 <= early <= 32
                and 0 <= on_time <= targets
                and early + on_time <= targets + off
            ):
                raise ValueError("unexpected practice response")
    for record in result["series"]:
        treatment = job.get("intervention", {})
        if record["step"] in treatment.get("at", []):
            cut = record["intervention"]
            if (
                cut["release"] != record["responses"]
                or cut["n"] != len(treatment["contacts"])
                or not 0 <= cut["magnitude"] <= cut["n"]
            ):
                raise ValueError("invalid intervention or incomplete release")
            key = "initial" if treatment.get("baseline") else "muted"
            if ({"initial", "muted"} & set(cut)) != {key}:
                raise ValueError("unexpected treatment mode")
            validate_responses(job, cut[key])
            if key == "initial" and treatment["practice"] and cut[key] != record["responses"]:
                raise ValueError("a fixed contact changed the response on restoration")
        elif "intervention" in record:
            raise ValueError("unexpected treatment")
        validate_responses(job, record["responses"])


def validate_trace(observed, layout):
    """Reconstruct every population total independently from unique first-spike times."""
    h = layout["parts"]
    totals = {k: [0] * h for k in ("spikes", "late", "inhibitory")}
    previous = -1
    for cell, t in observed:
        if not (type(cell) is int and previous < cell < 480 and type(t) is int and 0 < t <= 64000):
            raise ValueError("invalid or duplicate inner spike")
        previous = cell
        edge = layout.get("split_at", 0)
        group = int(cell >= edge) if edge else cell // (480 // h)
        totals["spikes"][group] += 1
        totals["late"][group] += int(t > 351)
        totals["inhibitory"][group] += int(cell % 5 == 4)
    return totals


def validate_responses(job, responses):
    if len(responses) != len(job["probes"]):
        raise ValueError("different panel size")
    split = job["layout"].get("split_at", 0)
    h = job["layout"]["parts"]
    widths = [split, 480 - split] if split else [480 // h] * h
    for r, q in zip(responses, job["probes"], strict=True):
        if job.get("trace"):
            totals = validate_trace(r.get("trace", []), job["layout"])
            if any(r[k] != v for k, v in totals.items()):
                raise ValueError("spike trace does not match regional counts")
        elif "trace" in r:
            raise ValueError("unexpected recording of test")
        if (
            r["extra"]
            or len(r["motor"]) != 32
            or len(r["spikes"]) != job["layout"]["parts"]
            or any(type(t) != int or not 0 <= t <= 64000 for t in r["motor"])
            or any(
                not (0 <= i <= n <= width and 0 <= l <= n)
                for i, n, l, width in zip(
                    r["inhibitory"], r["spikes"], r["late"], widths, strict=True
                )
            )
            or not q["cue"]
            and not q.get("second")
            and not q.get("frames")
            and (any(r["spikes"]) or any(r["motor"]))
        ):
            raise ValueError("invalid response or non-silent blank")


def run(binary, job):
    record = subprocess.run([binary], input=encode(job) + b"\n", stdout=subprocess.PIPE, check=True)
    value = json.loads(record.stdout)
    validate(job, value)
    return {"request": digest(job), "response": value}


def check_family(seed, spec, records):
    rows = []
    for w, row in zip(WORLDS, records, strict=True):
        job = build(seed, w, spec)
        if row["request"] != digest(job):
            raise ValueError("different inputs, mapping or schedule")
        validate(job, row["response"])
        rows.append(row["response"]["series"])
    future = 1 << (1 - spec.get("first", 0))
    for w in WORLDS:
        if rows[w][0] != rows[0][0] or rows[w][1] != rows[w ^ future][1]:
            raise ValueError("effect before the associated lesson")
        if sorted(spec.get("frozen", [])) == [0, 1]:
            for stage in rows[w]:
                if stage["responses"] != rows[0][0]["responses"] or any(
                    c["absolute"] != 0 for c in stage["change"]
                ):
                    raise ValueError("frozen run differs from initial response")
    return rows


def capture(binary, seed, spec):
    records = [run(binary, build(seed, w, spec)) for w in WORLDS]
    check_family(seed, spec, records)
    return records


def collect(binary, folder, seeds, variants, jobs, *, revision=NETWORK, runner=capture):
    """Cache completed families. Never mix a new binary or altered condition into a run."""
    root = Path(folder)
    fingerprint = sha256(Path(binary).read_bytes()).hexdigest()
    roster = [(s, k) for s in seeds for k in variants]
    if not roster or len(set(roster)) != len(roster):
        raise ValueError("empty or duplicated cohort")

    def one(pair):
        seed, name = pair
        spec = variants[name]
        description = {
            "seed": seed,
            "name": name,
            "spec": spec,
            "engine": fingerprint,
            "revision": revision,
            "inputs": HASHES,
        }
        path = root / f"{name}-{seed}.json.gz"
        if path.exists():
            if read(path)["description"] != description:
                raise ValueError("different cached condition")
            return False
        start = time.perf_counter()
        records = runner(binary, seed, spec)
        write(
            path,
            {"description": description, "records": records, "wall": time.perf_counter() - start},
        )
        return True

    start = time.perf_counter()
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        count = 0
        for i, executed in enumerate(pool.map(one, roster), 1):
            count += int(executed)
            if i % len(variants) == 0:
                print("completed", roster[i - 1][0], i, "of", len(roster), flush=True)
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return {
        "complete": len(roster),
        "executed": count,
        "wall": time.perf_counter() - start,
        "cpu": usage.ru_utime + usage.ru_stime - before.ru_utime - before.ru_stime,
        "peak_kib": usage.ru_maxrss,
        "engine": fingerprint,
        "jobs": jobs,
    }


def assemble(folder, seeds, variants, *, revision=NETWORK, checker=check_family):
    """Require one complete factorial panel, one binary and the intended branch schedule."""
    trials = [read(Path(folder) / f"{name}-{seed}.json.gz") for seed in seeds for name in variants]
    verify(trials, seeds, variants, revision=revision, checker=checker)
    return trials


def verify(trials, seeds, variants, *, revision=NETWORK, checker=check_family):
    roster = [(s, k) for s in seeds for k in variants]
    if not roster or len(set(roster)) != len(roster):
        raise ValueError("empty or duplicated cohort")
    engines = set()
    for (s, k), item in zip(roster, trials, strict=True):
        desc = item["description"]
        if desc != {
            "seed": s,
            "name": k,
            "spec": variants[k],
            "engine": desc["engine"],
            "revision": revision,
            "inputs": HASHES,
        }:
            raise ValueError("unexpected study assignment")
        engines.add(desc["engine"])
        checker(s, variants[k], item["records"])
    if len(engines) != 1:
        raise ValueError("mixed or missing binaries")
