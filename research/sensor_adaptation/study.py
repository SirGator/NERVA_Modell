"""Measure six readouts of the same native local receptor state."""

import argparse
import hashlib
import itertools
import json
import random
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from ndm_choice.analysis import check
from neural_scaling import runner
from selectivity.tables import write

from .capture import STARTS

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
BIN = LAB / "target/release/examples/receptor_adaptation"
STEPS = (1, 16, 128)
SYNTHETIC = range(8801, 8809)
CONTRASTS = (4, 24, 90)
SIGNALS = ("absolute", "difference", "residual", "contrast", "centred_residual")
ARMS = (*SIGNALS[:-1], "mixed", "centred")
FLOOR = 0.001
EPSILON = 0.000001
THRESHOLD = 0.85


def digest(data):
    return hashlib.sha256(data).hexdigest()


def exposure(path, samples=()):
    return {"path": str(path), "ticks": 128, "samples": samples}


def responses(dimensions, background, paths, grid=(16, 16)):
    """Each separate request starts its own receptor state on the same prefix."""
    width, height = dimensions
    columns, rows = grid
    jobs = [
        {
            "width": width,
            "height": height,
            "columns": columns,
            "rows": rows,
            "series": [exposure(background), exposure(path, STEPS)],
        }
        for path in paths
    ]
    proc = subprocess.run(
        [BIN],
        input=b"\n".join(map(runner.encode, jobs)) + b"\n",
        cwd=LAB,
        capture_output=True,
        check=True,
        timeout=120,
    )
    batches = list(map(json.loads, proc.stdout.splitlines()))
    check(len(batches) == len(jobs), "output count")
    responses = []
    for batch in batches:
        check(
            [(r["exposure"], r["elapsed"], r["tick"]) for r in batch]
            == [(1, t, 128 + t) for t in STEPS],
            "receptor clock",
        )
        output = {}
        for record in batch:
            values = record["signals"]
            check(set(values) == set(SIGNALS), "missing signals")
            x, d, r, c, cr = (np.array(values[s], dtype=np.float64) for s in SIGNALS)
            check(
                all(
                    v.shape == (columns * rows * 3,) and np.all(np.isfinite(v))
                    for v in (x, d, r, c, cr)
                ),
                "invalid receptor arrays",
            )
            check(np.all((x >= 0) & (x <= 1)), "absolute bounds")
            output[record["elapsed"]] = dict(
                zip(ARMS, (x, d, r, c, c + r / 4, c + cr / 4), strict=True)
            )
        responses.append(output)
    return responses


def rms(x):
    return float(np.sqrt(np.mean(np.square(x))))


def cosine(u, v, au, av):
    if min(au, av) < FLOOR:
        return None
    return float(np.clip(np.dot(u, v) / (len(u) * au * av), -1, 1))


def evaluate(kind, session, contrast, trial, refs, probes):
    check(len(refs) == len(probes), "scene counts")
    for t, arm in itertools.product(STEPS, ARMS):
        reference = [p[t][arm] for p in refs]
        reference_rms = [rms(v) for v in reference]
        for scene, sampled in enumerate(probes):
            v = sampled[t][arm]
            strength = rms(v)
            scores = [
                cosine(v, prototype, strength, current)
                for prototype, current in zip(reference, reference_rms, strict=True)
            ]
            yield {
                "kind": kind,
                "session": session,
                "contrast": contrast,
                "condition": trial,
                "time": t,
                "arm": arm,
                "scene": scene,
                "rms": strength,
                "reference_rms": reference_rms,
                "scores": scores,
                "response_sha": digest(v.astype("<f8").tobytes()),
                "offset_max_error": float(np.max(np.abs(v - reference[scene])))
                if trial == "offset"
                else None,
            }


def raster(root):
    root.mkdir()
    outcomes = []
    images = []
    for seed, strength in itertools.product(SYNTHETIC, CONTRASTS):
        blocks = random.Random(seed).sample(range(256), k=112)
        shared = blocks[:48]
        dims = (64, 64)
        base = root / "base.rgb"
        base.write_bytes(bytes([24]) * (64 * 64 * 3))
        refs, tests = [], []
        for scene in range(4):
            sites = shared + blocks[48 + 16 * scene : 64 + 16 * scene]
            refs.append(root / f"{scene}-ref.rgb")
            tests.append(root / f"{scene}-test.rgb")
            for light, path in zip((24, 165), (refs[-1], tests[-1]), strict=True):
                x = np.full((16, 16), light, dtype=np.uint8)
                for i in sites:
                    x[i // 16, i % 16] += strength
                raw = np.repeat(np.repeat(x, 4, axis=0), 4, axis=1)
                raw = np.repeat(raw[:, :, np.newaxis], 3, axis=2).tobytes()
                path.write_bytes(raw)
                images.append(
                    {
                        "seed": seed,
                        "contrast": strength,
                        "scene": scene,
                        "light": light,
                        "sha256": digest(raw),
                    }
                )
        reference = responses(dims, base, refs)
        probes = responses(dims, base, tests)
        outcomes.extend(
            evaluate("raster", seed, strength, "equal", reference, reference)
        )
        outcomes.extend(evaluate("raster", seed, strength, "offset", reference, probes))
    return outcomes, images


def desktop(private, root):
    root.mkdir()
    outcomes = []
    manifests = []
    for seed in STARTS:
        folder = private / str(seed)
        info = runner.load(folder / "capture.json")
        check(
            info["seed"] == seed and info["dimensions"] == [1280, 800], "wrong capture"
        )
        check(len(info["scenes"]) == 6, "incomplete capture")
        manifests.append(info)
        refs, tests, half, offsets = [], [], [], []
        for scene in info["scenes"]:
            i = scene["state"]
            refs.append(folder / f"{i}-reference.rgb")
            tests.append(folder / f"{i}-probe.rgb")
            half.append(root / f"{i}-low.rgb")
            offsets.append(root / f"{i}-high.rgb")
            x, y = [file.read_bytes() for file in (refs[-1], tests[-1])]
            for role, raw in (("reference", x), ("probe", y)):
                check(
                    digest(raw) == scene["images"][role]["sha256"],
                    "changed capture",
                )
            reduced = np.frombuffer(x, dtype=np.uint8) // 2
            half[-1].write_bytes(reduced.tobytes())
            offsets[-1].write_bytes((reduced + 96).tobytes())
        reference = responses(info["dimensions"], refs[0], refs)
        captured = responses(info["dimensions"], refs[0], tests)
        outcomes.extend(evaluate("desktop", seed, 0, "cursor", reference, captured))
        reference = responses(info["dimensions"], half[0], half)
        shifted = responses(info["dimensions"], half[0], offsets)
        outcomes.extend(evaluate("desktop", seed, 0, "offset", reference, shifted))
    return outcomes, manifests


def counterexamples(root):
    root.mkdir()
    dim = 64
    frames = {
        "dark": bytes([64]) * (dim * dim * 3),
        "light": bytes([160]) * (dim * dim * 3),
        "left": bytes([0, 0, 0, 255, 0, 0]) * (dim * dim // 2),
        "right": bytes([255, 0, 0, 0, 0, 0]) * (dim * dim // 2),
    }
    paths = {}
    for key, raw in frames.items():
        path = root / (key + ".rgb")
        path.write_bytes(raw)
        paths[key] = path
    dark, light, left, right = responses(
        (dim, dim), paths["dark"], list(paths.values())
    )
    return {
        "absolute_change_uniform": rms(light[128]["absolute"] - dark[128]["absolute"]),
        "rise_difference": rms(light[1]["difference"]),
        "uniform_contrast": rms(light[128]["contrast"]),
        "uniform_centred": rms(light[128]["centred"]),
        "uniform_residual_at_128": rms(light[128]["residual"]),
        "different_physical_frames": digest(frames["left"]) != digest(frames["right"]),
        "pooled_collision": bool(
            np.array_equal(left[128]["absolute"], right[128]["absolute"])
        ),
    }


def decision(row):
    scores = row["scores"]
    own = scores[row["scene"]]
    rival = max(
        (x for i, x in enumerate(scores) if i != row["scene"] and x is not None),
        default=-2,
    )
    return (
        int(own is not None and own - rival > EPSILON),
        int(own is not None and own >= THRESHOLD > rival),
        int(own is None),
    )


def summarize(data):
    counters = {}
    keys = ("kind", "condition", "session", "contrast", "time", "arm")
    seen = set()
    for r in data["rows"]:
        key = tuple(r[k] for k in keys)
        case = (*key, r["scene"])
        check(case not in seen, "duplicate response")
        seen.add(case)
        row = counters.setdefault(
            key,
            {
                **dict(zip(keys, key, strict=True)),
                "trials": 0,
                "strict": 0,
                "separated": 0,
                "silent": 0,
                "max_error": 0.0,
            },
        )
        hit, sep, silent = decision(r)
        row["strict"] += hit
        row["separated"] += sep
        row["silent"] += silent
        row["trials"] += 1
        row["max_error"] = max(row["max_error"], r["offset_max_error"] or 0.0)
    groups = []
    for kind, trials, seeds, strengths in (
        ("raster", 4, SYNTHETIC, CONTRASTS),
        ("desktop", 6, STARTS, (0,)),
    ):
        for condition, strength, time, arm in itertools.product(
            ("equal" if kind == "raster" else "cursor", "offset"),
            strengths,
            STEPS,
            ARMS,
        ):
            rows = [counters[kind, condition, s, strength, time, arm] for s in seeds]
            check(all(r["trials"] == trials for r in rows), "incomplete pairs")
            out = {k: v for k, v in rows[0].items() if k != "session"}
            for metric in ("trials", "strict", "separated", "silent"):
                out[metric] = sum(r[metric] for r in rows)
            out["max_error"] = max(r["max_error"] for r in rows)
            groups.append(out)
    expected = sum(r["trials"] for r in groups)
    check(expected == len(data["rows"]), "extra trials")
    gates = []
    for group in groups:
        if group["time"] != 128 or group["arm"] != "centred":
            continue
        if (
            group["kind"] == "raster"
            and group["condition"] == "offset"
            and group["contrast"] in (24, 90)
        ):
            gates.append(
                {
                    "name": f"raster-{group['contrast']}",
                    "strict": group["strict"],
                    "separated": group["separated"],
                    "wins": None,
                    "passed": group["strict"] >= 28 and group["separated"] >= 24,
                }
            )
        if group["kind"] == "desktop" and group["condition"] == "cursor":
            wins = sum(
                counters["desktop", "cursor", s, 0, 128, "centred"]["separated"]
                > counters["desktop", "cursor", s, 0, 128, "absolute"]["separated"]
                for s in STARTS
            )
            gates.append(
                {
                    "name": "desktop-cursor",
                    "strict": group["strict"],
                    "separated": group["separated"],
                    "wins": wins,
                    "passed": group["strict"] >= 20
                    and group["separated"] >= 12
                    and wins >= 3,
                }
            )
    check(len(gates) == 3, "missing success criteria")
    return {"groups": groups, "sessions": list(counters.values()), "gates": gates}


def provenance():
    model = LAB.parent
    workspace = model.parent
    commits = {
        repo: subprocess.check_output(
            ["git", "-C", workspace / repo, "rev-parse", "HEAD"], text=True
        ).strip()
        for repo in ("NERVA", "NERVA_Modell", "NERVA_Math")
    }
    files = [
        HERE / "PLAN.md",
        HERE / "capture.py",
        Path(__file__),
        HERE / "receptors.rs",
        LAB / "examples/receptor_adaptation.rs",
        LAB / "baby0/guest.py",
        LAB / "baby0/vm.py",
        LAB / "Cargo.lock",
    ]
    return {
        "commits": commits,
        "source": {str(p.relative_to(LAB)): digest(p.read_bytes()) for p in files},
        "binary": digest(BIN.read_bytes()),
        "rustc": subprocess.check_output(["rustc", "-V"], text=True).strip(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path)
    parser.add_argument("--output", type=Path, default=HERE / "results")
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    file = args.output / "observations.json.gz"
    if args.capture or args.replay:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            synthetic, images = raster(root / "raster")
            limits = counterexamples(root / "limits")
            if args.replay:
                data = runner.load(file)
                check(
                    [r for r in data["rows"] if r["kind"] == "raster"] == synthetic,
                    "raster replay differs",
                )
                check(
                    data["synthetic_images"] == images and data["limits"] == limits,
                    "native replay differs",
                )
                if args.capture:
                    natural, sources = desktop(args.capture, root / "vm")
                    check(
                        [r for r in data["rows"] if r["kind"] == "desktop"] == natural
                        and sources == data["captures"],
                        "desktop replay differs",
                    )
                print(
                    "Identical native replays",
                    "including raw Debian frames" if args.capture else "synthetic only",
                )
            else:
                natural, sources = desktop(args.capture, root / "vm")
                args.output.mkdir(exist_ok=False, parents=True)
                data = {
                    "manifest": provenance(),
                    "rows": synthetic + natural,
                    "synthetic_images": images,
                    "captures": sources,
                    "limits": limits,
                }
                runner.save(file, data)
                for name, table in summarize(data).items():
                    write(args.output / (name + ".csv"), table)
    data = runner.load(file)
    for name, expected in data["manifest"]["source"].items():
        check(digest((LAB / name).read_bytes()) == expected, "source mismatch: " + name)
    tables = summarize(data)
    with TemporaryDirectory() as tmp:
        for name, table in tables.items():
            dest = Path(tmp) / (name + ".csv")
            write(dest, table)
            check(
                dest.read_bytes() == (args.output / dest.name).read_bytes(),
                "changed table: " + name,
            )
    print(tables["gates"])
    print(data["limits"])


if __name__ == "__main__":
    main()
