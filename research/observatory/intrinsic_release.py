"""Cross visual release with stored sensory histories, keeping all learning frozen."""

import argparse
import json
import os
import subprocess
import tarfile
import time
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from sensory_model.build import RESEARCH, REVISION

from . import intrinsic_duration as duration
from . import intrinsic_transfer as transfer
from . import journal
from . import line_information as info
from .intrinsic_evidence import ARCHIVE, check, fingerprint, read
from .intrinsic_information import SIZE, verify_models
from .intrinsic_line import HOUR

TARGET = RESEARCH / "target/intrinsic-release"
BINARY = TARGET / "release/examples/intrinsic_release"
RESULT = Path(__file__).with_name("intrinsic-release.json.gz")
OFFSETS = (14853, HOUR)
HISTORIES = ("C", "Cplain")
CONDITIONS = ("native", "on", "off", "warm_on", "warm_off")


def build():
    TARGET.mkdir(parents=True, exist_ok=True)
    archive = subprocess.check_output(
        ["git", "-C", RESEARCH.parents[1] / "NERVA", "archive", REVISION, "Cargo.toml", "src"]
    )
    with TemporaryDirectory(dir=TARGET, prefix="framework-") as src:
        with tarfile.open(fileobj=BytesIO(archive)) as files:
            files.extractall(src, filter="data")
        for action in ("build", "test"):
            subprocess.run(
                [
                    "cargo",
                    "--config",
                    "paths=" + json.dumps([src]),
                    action,
                    "--locked",
                    "--release",
                    "--offline",
                    "--example",
                    "intrinsic_release",
                    "--jobs",
                    "2",
                    "--target-dir",
                    TARGET,
                ],
                cwd=RESEARCH,
                env=os.environ | {"NERVA_OBSERVER_FRAMEWORK": REVISION, "RAYON_NUM_THREADS": "2"},
                check=True,
            )


def references():
    records = read(duration.RESULTS)
    duration.verify(records)
    endpoints = [read(ARCHIVE)["pilot"], records[-1]]
    guest = read(transfer.GUEST_RESULTS)
    retention = read(RESULT.with_name("intrinsic-retention-60.json.gz"))
    check(
        [x["probe"]["offset"] for x in endpoints] == list(OFFSETS)
        and retention["probe_sha256"] == [fingerprint(s["probe"]) for s in endpoints]
        and guest["models"] == [s["summary"]["hashes"] for s in endpoints]
        and endpoints[0]["panel"] == endpoints[1]["panel"]
        and endpoints[0]["panel"]["images"][:SIZE] == guest["panel"]["images"][:SIZE],
        "unmatched observations or calibration",
    )
    return endpoints, guest, retention


def collect(root, guest):
    started = time.monotonic()
    root = root.resolve()
    pilot = RESEARCH / "target/intrinsic-pilot"
    endpoints, future, _ = references()
    with TemporaryDirectory(dir=TARGET) as tmp:
        panel, meta, history, images = transfer.prepare(root, Path(tmp), BINARY, guest=guest)
        check(
            panel == future["panel"] | {"binary": journal.fingerprint(BINARY)},
            "changed guest panel",
        )
        original = endpoints[0]["panel"]
        check(original["journals"] == panel["journals"][:4], "changed sealed input")
        folder = root / "guarded/segment-0004"
        keys = {r["i"]: r["image"] for r in journal.entries(folder)}
        slots = [[name] for name in images[:SIZE]]
        for j, (index, _) in enumerate(original["images"][SIZE:], SIZE):
            path = Path(tmp) / f"original-{j}.ppm"
            journal.restore_frame(folder, keys[index], path)
            slots.append([str(path), images[j]])

        def one(which):
            offset = OFFSETS[which]
            directory = pilot / str(offset)
            parent, child = (meta[:2], meta[-2:])[which]
            ref = endpoints[which]["summary"]
            check(verify_models(directory, parent, child, offset) == ref, "checkpoint mismatch")
            native = child["native"]
            request = {
                "checkpoints": [str(directory / arm / "model.nvm") for arm in HISTORIES],
                "offset": offset,
                "feedback": native["last_sent"],
                "blocked": native.get("last_blocked_motion"),
                "images": slots,
                "background": history,
            }
            print("Reading", offset, flush=True)
            raw = json.loads(
                subprocess.check_output([BINARY], input=journal.compact(request).encode())
            )
            check(
                raw["framework"] == REVISION
                and raw["offset"] == offset
                and verify_models(directory, parent, child, offset) == ref
                and journal.fingerprint(BINARY) == panel["binary"],
                "source changed",
            )
            path = TARGET / f"{offset}.json.gz"
            journal.store(path, raw)
            print("Finished", offset, flush=True)
            return journal.fingerprint(path)

        with ThreadPoolExecutor(max_workers=2) as pool:
            outputs = list(pool.map(one, range(2)))
        journal.store(
            TARGET / "manifest.json",
            {
                "offsets": list(OFFSETS),
                "models": [{a: s["summary"]["hashes"][a] for a in HISTORIES} for s in endpoints],
                "panels": [fingerprint(x) for x in (original, future["panel"])],
                "binary": panel["binary"],
                "outputs": outputs,
                "seconds": round(time.monotonic() - started, 3),
            },
        )


def paired(slots, panel, guest):
    """Reuse the exact same calibration trials across both test sets, with bright-left first."""
    check(
        len(slots) == 2 * SIZE and [len(s) for s in slots] == [1] * SIZE + [2] * SIZE,
        "wrong panel split",
    )
    rows = []
    for i, (slot, (_, delta)) in enumerate(zip(slots, panel["images"], strict=True)):
        raw = slot[int(guest and i >= SIZE)]
        check(len(raw) == 2 and delta != 0, "missing orientation")
        rows.append(raw if delta > 0 else raw[::-1])
    return rows


def vectors(pairs, arm, mode):
    values = np.asarray(
        [[p["rows"][arm][mode]["core"] for p in pair] for pair in pairs], dtype=np.int64
    )
    check(values.shape == (2 * SIZE, 2, 256) and values.min() >= 0, "wrong cell inventory")
    return values


def decode(x, native, shared):
    test = x[SIZE:]
    # Keep the native discriminant. Only the scalar intercept is estimated
    # again from the pooled, unlabeled calibration responses after switching.
    direction = (native[:SIZE, 0] - native[:SIZE, 1]).sum(axis=0)
    pooled = x[:SIZE].sum(axis=(0, 1))
    margin = (2 * SIZE * test - pooled) @ direction
    return {
        "refit": info.classify(x[:SIZE], test),
        "fixed": info.classify(native[:SIZE], test),
        "shared": info.classify(shared, test),
        "recentered": (margin > 0).astype(int).tolist(),
    }


def panel_summary(raw, panel, guest):
    pairs = paired(raw["slots"], panel, guest)
    cues = [p for pair in pairs[SIZE:] for p in pair]
    sensory = np.asarray([[p["visual"] for p in pair] for pair in pairs], dtype=np.int64)
    result = {
        "visual": info.classify(sensory[:SIZE], sensory[SIZE:]),
        "arrivals": sum(p["arrivals"] for p in cues),
        "pending": sum(p["pending"] for p in cues),
        "changed": sum(p["changed"] for p in cues),
        "pending_changed": sum(p["pending_changed"] for p in cues),
        "reset_changes": sum(p["reset_changes"] for p in cues),
        "pending_trials": sum(p["pending"] > 0 for p in cues),
        "arms": {},
    }
    native = {a: vectors(pairs, a, "native") for a in HISTORIES}
    shared = np.concatenate([x[:SIZE] for x in native.values()])
    for arm in HISTORIES:
        rows = {}
        for mode in CONDITIONS:
            x = vectors(pairs, arm, mode)
            test = [p["rows"][arm][mode] for p in cues]
            rows[mode] = {
                "votes": decode(x, native[arm], shared),
                "fixed_rank": info.rank(native[arm][:SIZE], x[SIZE:]),
                "calibration": fingerprint(x[:SIZE].tolist()),
                "spikes": int(x[SIZE:].sum()),
                "drive": sum(p["drive"] for p in test),
                "gain": sum(p["gain"] for p in test) / len(test),
                "same": int(np.all(x[SIZE:] == native[arm][SIZE:], axis=-1).sum()),
            }
        result["arms"][arm] = rows
    return result


def reduce():
    source = read(TARGET / "manifest.json")
    check(source["binary"] == journal.fingerprint(BINARY), "changed native binary")
    endpoints, future, _ = references()
    result = {"source": source, "ages": []}
    for i, offset in enumerate(OFFSETS):
        path = TARGET / f"{offset}.json.gz"
        check(journal.fingerprint(path) == source["outputs"][i], "changed native output")
        raw = read(path)
        check(
            raw["offset"] == offset and raw["framework"] == REVISION and raw["contacts"] == 1024,
            "wrong framework, time or projection",
        )
        result["ages"].append(
            {
                "profile": raw["profile"],
                "original": panel_summary(raw, endpoints[i]["panel"], False),
                "guest": panel_summary(raw, future["panel"], True),
            }
        )
    return result


def contrasts(rows, readout="refit"):
    """Keep both histories and all conditions of one original image in one swap unit."""
    c, p = ({k: np.asarray(v["votes"][readout]) for k, v in rows[h].items()} for h in HISTORIES)

    def gain(x, y):
        return info.paired_gain(x.tolist(), y.tolist())

    result = {
        "native": gain(c["native"], p["native"]),
        "reset": gain(c["native"], c["on"]),
        "disable_C": gain(c["native"], c["off"]),
        "enable_Cplain": gain(p["native"], p["on"]),
        "refill_C": gain(c["native"], c["warm_on"]),
    }
    for timing in ("", "warm_"):
        on, off = timing + "on", timing + "off"
        result[timing + "factorial"] = {
            "history_on": gain(c[on], p[on]),
            "history_off": gain(c[off], p[off]),
            "off_C": gain(c[on], c[off]),
            "off_Cplain": gain(p[on], p[off]),
            "off_sum": gain(c[on] + p[on], c[off] + p[off]),
            "history_sum": gain(c[on] + c[off], p[on] + p[off]),
            "interaction": gain(c[off] - c[on], p[off] - p[on]),
        }
    return result


def verify(result):
    endpoints, future, prior = references()
    source = result["source"]
    check(
        source["offsets"] == list(OFFSETS)
        and len(result["ages"]) == 2
        and source["seconds"] > 0
        and source["models"]
        == [{a: s["summary"]["hashes"][a] for a in HISTORIES} for s in endpoints]
        and source["panels"] == [fingerprint(s) for s in (endpoints[0]["panel"], future["panel"])]
        and len(source["outputs"]) == 2
        and all(len(k) == 64 for k in [source["binary"], *source["outputs"]]),
        "changed model or panel identity",
    )
    for age, endpoint, key in zip(result["ages"], endpoints, ("early", "late"), strict=True):
        check(
            age["profile"]
            == {
                "utilization": float(np.float32(0.9)),
                "facilitation_increment": 0.0,
                "recovery_tau_us": 8000.0,
                "facilitation_tau_us": 8000.0,
            },
            "changed release profile",
        )
        for which in ("original", "guest"):
            panel = age[which]
            guest = which == "guest"
            expected = (
                future["arms"]["C"]["visual"][key] if guest else prior["votes"]["visual"][key]
            )
            check(
                panel["visual"] == expected
                and set(panel["arms"]) == set(HISTORIES)
                and 0 < panel["changed"] <= panel["arrivals"]
                and 0 <= panel["pending_changed"] <= panel["pending"]
                and 0 <= panel["pending_trials"] <= 2 * SIZE
                and 0 <= panel["reset_changes"] <= panel["pending"] + panel["arrivals"],
                "inconsistent receptor raster or release",
            )
            for arm, modes in panel["arms"].items():
                expected = future["arms"][arm]["core"][key] if guest else prior["votes"][arm][key]
                native = modes["native"]
                check(
                    set(modes) == set(CONDITIONS)
                    and native["votes"]["refit"]
                    == native["votes"]["fixed"]
                    == native["votes"]["recentered"]
                    == expected
                    and native["same"] == 2 * SIZE,
                    "native observation did not reproduce",
                )
                if not guest:
                    check(
                        native["spikes"]
                        == endpoint["probe"]["arms"][arm]["brightness"]["spikes"]["core"],
                        "changed native spike count",
                    )
                if arm == "Cplain":
                    check(native == modes["off"] == modes["warm_off"], "non-neutral sham")
                for name, row in modes.items():
                    check(
                        set(row["votes"]) == {"refit", "fixed", "shared", "recentered"}
                        and min(row["fixed_rank"].values()) >= 0
                        and sum(row["fixed_rank"].values()) <= SIZE
                        and all(
                            len(v) == SIZE
                            and all(len(pair) == 2 and set(pair) <= {0, 1} for pair in v)
                            for v in row["votes"].values()
                        )
                        and 0 <= row["same"] <= 2 * SIZE
                        and row["spikes"] >= 0
                        and row["drive"] > 0
                        and row["calibration"] == age["original"]["arms"][arm][name]["calibration"]
                        and len(row["calibration"]) == 64,
                        "changed calibration or predictions",
                    )
                check(
                    modes["off"]["gain"] == modes["warm_off"]["gain"] == 1.0
                    and abs(modes["on"]["gain"] - 0.9) < 1e-6
                    and 0 < modes["warm_on"]["gain"] <= modes["on"]["gain"],
                    "incorrect release initialization",
                )
            for mode in CONDITIONS[1:]:
                c, p = (panel["arms"][h][mode] for h in HISTORIES)
                check(
                    (c["drive"], c["gain"]) == (p["drive"], p["gain"]),
                    "unequal matched visual drive",
                )


def report(data):
    verify(data)
    print("history mode refit fixed shared recentered rank spikes drive gain")
    for offset, age in zip(OFFSETS, data["ages"], strict=True):
        for which in ("original", "guest"):
            panel = age[which]
            print(
                offset,
                which,
                "new, pending, changed pending, changed after reset",
                *(panel[k] for k in ("arrivals", "pending", "pending_changed", "reset_changes")),
            )
            for arm, modes in panel["arms"].items():
                for name, row in modes.items():
                    print(
                        arm,
                        name,
                        *(
                            info.stats(row["votes"][k])["correct"]
                            for k in ("refit", "fixed", "shared", "recentered")
                        ),
                        row["fixed_rank"]["correct"],
                        row["spikes"],
                        round(row["drive"], 3),
                        round(row["gain"], 4),
                    )
            for key, contrast in contrasts(panel["arms"]).items():
                if key.endswith("factorial"):
                    print(key, {k: (x["delta"], x["swap_tail"]) for k, x in contrast.items()})
                else:
                    print(key, contrast["delta"], contrast["swap_tail"])
            fixed = panel["arms"]["Cplain"]["warm_on"]["votes"]
            print("Cplain warm_on, fixed pairs", info.stats(fixed["fixed"])["counts"])
            print(
                "Cplain warm_on, shift only", info.paired_gain(fixed["fixed"], fixed["recentered"])
            )
            shared = contrasts(panel["arms"], "shared")["warm_factorial"]
            print("Shared readout, conditioned histories", shared["history_sum"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", nargs=3, type=Path, metavar=("ROOT", "PAIRED", "RECOVERY"))
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    if args.build:
        build()
    if args.collect:
        collect(args.collect[0], args.collect[1:])
        data = reduce()
        verify(data)
        journal.store(RESULT, data)
    else:
        data = read(RESULT)
    report(data)
