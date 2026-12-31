"""Audit the compact comparison without a guest, screenshots or native binaries."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from . import journal
from .intrinsic_lesions import T, metrics
from .intrinsic_line import (
    ARMS,
    BLOCK,
    FRAMEWORK,
    START,
    STEPS,
    SYMMETRIC,
    hashes,
    verify_block,
)
from .line_evidence import check, verify_score
from .line_history import read
from .rate_evidence import ARCHIVE as PRIOR

ARCHIVE = Path(__file__).with_name("intrinsic-results.json.gz")
SEEDS = (33025, 33026)
DELTA = ("visual_signed", "visual_bounds", "visual_roundoff")


def fingerprint(data):
    return sha256(journal.compact(data).encode()).hexdigest()


def capture(path, offset, arms=ARMS, info=True):
    stage = path / str(offset)
    summary = read(stage / "summary.json")
    for field, name in (("hashes", "model.nvm"), ("branches", "branch.bin")):
        check(summary[field] == hashes(stage, name, arms), "changed saved state")
    bundle = {"summary": summary}
    if info:
        bundle["panel"] = read(path / "information/panel.json")
        bundle["probe"] = read(path / "information" / f"{offset}.json")
    return bundle


def collect(folder):
    result = {"pilot": capture(folder / "intrinsic-pilot", START + STEPS)}
    for seed in SEEDS:
        result[str(seed)] = {
            "first": capture(folder / f"intrinsic-seed-{seed}", BLOCK),
            "drift": capture(folder / f"intrinsic-drift-{seed}", BLOCK, info=False),
            "symmetric": capture(folder / f"intrinsic-symmetric-{seed}", BLOCK, SYMMETRIC),
        }
    result["lesions"] = {
        str(seed): read(folder / "intrinsic-lesions" / f"report-{seed}.json")
        for seed in (33024, *SEEDS)
    }
    return result


def verify_lesions(report, summary, seed, source):
    sizes = summary["initial"]["C"]["contacts"][1:3]
    check(
        report["seed"] == seed
        and report["offset"] == summary["offset"]
        and report["hashes"] == {a: summary["hashes"][a] for a in ("C", "E")}
        and report["framework"] == FRAMEWORK
        and report["windows"] == T
        and report["panel"]["journal"] == source["journal"]
        and report["panel"]["begin"] == (0 if seed == 33024 else BLOCK)
        and report["n_core"] == sizes
        and [sum(d) for d in report["direction"]] == sizes
        and all(len(d) == 3 and min(d) >= 0 for d in report["direction"]),
        "lesion provenance or inventory",
    )
    seen = set()
    groups = report["groups"]
    check(
        len(groups) == 4 and len({(g["inh"], g["up"]) for g in groups}) == 4, "missing lesion group"
    )
    for group in groups:
        direction = report["direction"][int(group["inh"])]
        n = group["n"]
        check(n == min(6, direction[2 if group["up"] else 0]), "lesion group size")
        if not n:
            continue
        for arm in ("tail", "matched"):
            rows = group[arm]["singles"]
            ids = {r["edge"]["id"] for r in rows}
            check(len(rows) == len(ids) == n and not seen.intersection(ids), "lesion overlap")
            seen.update(ids)
            for row in rows:
                edge = row["edge"]
                check(
                    edge["change"] == edge["e"] - edge["c"] and (edge["change"] > 0) == group["up"],
                    "weight contrast",
                )
            trials = [r["trial"] for r in rows] + [group[arm]["joint"]]
            for mode in ("local", "persistent"):
                for layer in ("core", "motor"):
                    metrics(trials, layer, mode)


def verify_probe(bundle, arms, seed, images):
    panel, data, summary = (bundle[name] for name in ("panel", "probe", "summary"))
    check(
        data["summary_sha256"] == fingerprint(summary)
        and data["panel_sha256"] == fingerprint(panel),
        "probe inputs changed",
    )
    check(
        data["models"] == summary["hashes"]
        and data["offset"] == summary["offset"]
        and data["seed"] == panel["seed"] == seed
        and panel["images"] == images
        and panel["freeze_background"] is True
        and panel["writer"] == FRAMEWORK
        and panel["test_pairs"] == panel["train_pairs"] == 24,
        "wrong checkpoints or images",
    )
    check(set(data["arms"]) == set(arms), "missing readout")
    for arm, row in data["arms"].items():
        policy = row["source_policy"]
        check(
            policy
            == {
                "pair": arm in ("A", "B", "intact"),
                "development": arm in ("G", "H", "intact"),
                "rate_us": 2000000 if arm == "B" else None,
                "visual_release": summary["initial"][arm]["release"],
            },
            "different stored policy",
        )
        scores = row["brightness"]["scores"]
        for score in scores.values():
            verify_score(score, 24)
        check(len(row["sequence"]) == 3, "missing temporal measurement")
        for lag in row["sequence"]:
            for name in ("visual", "core", "motor"):
                r = lag[name]
                check(
                    0 <= r["repetitions_correct"] <= 48
                    and 0 <= r["changes_correct"] <= 48
                    and r["correct"] == r["repetitions_correct"] + r["changes_correct"],
                    "wrong sequence score",
                )
        ref = data["arms"]["C"]
        check(
            scores["visual_pattern"] == ref["brightness"]["scores"]["visual_pattern"]
            and row["sequence"][0]["visual"] == ref["sequence"][0]["visual"],
            "unequal sensor readout",
        )
    for pair, gains in data["gains"].items():
        a, b = (data["arms"][arm] for arm in pair.split("_vs_"))
        for key, score in (
            ("brightness", lambda r: r["brightness"]["scores"]["core_pattern"]),
            ("sequence", lambda r: r["sequence"][0]["core"]),
        ):
            check(
                gains[key]["delta"] == score(a)["correct"] - score(b)["correct"],
                "wrong paired contrast",
            )


def verify_stage(summary, seed, prior, arms, *, previous=None):
    fresh = seed is not None
    start = previous["offset"] if previous else (0 if fresh else START)
    if previous:
        check(
            not fresh
            and summary["source"] == previous["hashes"]["intact"]
            and summary["parent_summary"] == fingerprint(previous)
            and summary["binary"] == previous["binary"]
            and summary["initial"]
            == {arm: row["structure"] for arm, row in previous["blocks"][-1]["arms"].items()},
            "broken continuation",
        )
    else:
        check(summary["parent_summary"] is None, "unexpected parent")
    check(
        summary["seed"] == seed
        and summary["journal"] == prior["journal"]
        and summary["source"] == (None if fresh else prior["source"])
        and summary["expected"] == (None if fresh else prior["expected"])
        and summary["framework"] == FRAMEWORK
        and summary["recorded_framework"] == prior["framework"]
        and summary["from"] == start
        and summary["offset"] == start + (BLOCK if fresh else STEPS)
        and summary["wall_seconds"] > 0,
        "invalid lineage",
    )
    if not fresh:
        check(summary["hashes"]["intact"] == prior["expected"], "archive replay differs")
    for field in ("initial", "hashes", "branches"):
        check(set(summary[field]) == set(arms), "missing branch")
    initial = summary["initial"]
    for arm, row in initial.items():
        check(
            row["release"] == (0 if arm in ("intact", "Cplain") else 1024)
            and (
                previous is not None
                or all(
                    row[k] == initial["intact"][k]
                    for k in ("weights", "contacts", "stored_utility")
                )
            ),
            "unmatched start",
        )
    before = initial
    for i, block in enumerate(summary["blocks"]):
        rows = block["arms"]
        check(
            set(rows) == set(arms)
            and block["offset"] == start + BLOCK * (i + 1)
            and block["phase"] == i // 2,
            "block ordering",
        )
        verify_block(rows, initial)
        for arm, r in rows.items():
            state = r["structure"]
            _, e, h, _ = before[arm]["contacts"]
            check(
                state["contacts"]
                == [
                    1024,
                    e + r["formed"] - r["inhibitory_births"] - r["removed"],
                    h + r["inhibitory_births"],
                    105,
                ],
                "contact inventory",
            )
            check(
                # HomeostasisChanged counts changes, not clock ticks.
                r["homeostasis"] >= 0
                and r["pulses"] == rows["intact"]["pulses"]
                and 0 <= r["motor_silent"] <= BLOCK,
                "unmatched inputs or maintenance",
            )
            if arm in ("D", "E", "F", "G", "Epos", "Esym") and "visual_signed" in r:
                diff = state["weights"][0] - before[arm]["weights"][0]
                check(
                    abs(diff - sum(r[k] for k in DELTA)) < 1e-8
                    and abs(r["visual_roundoff"]) < 0.001,
                    "unexplained visual weight change",
                )
        before = {a: r["structure"] for a, r in rows.items()}
    check(start + len(summary["blocks"]) * BLOCK == summary["offset"], "missing time")
    if previous is None:
        check(
            all(any(b["arms"][arm]["homeostasis"] > 0 for b in summary["blocks"]) for arm in arms),
            "no recorded maintenance changes over the entire run",
        )


def verify(data):
    reference = read(PRIOR)
    prior = reference["replays"][0]
    images = reference["frozen_panel"]["images"]
    pilot = data["pilot"]
    verify_stage(pilot["summary"], None, prior, ARMS)
    verify_probe(pilot, ARMS, 33024, images)
    verify_lesions(data["lesions"]["33024"], pilot["summary"], 33024, reference["replays"][1])
    for seed in SEEDS:
        branches = data[str(seed)]
        check(set(branches) == {"first", "drift", "symmetric"}, "incomplete interventions")
        verify_lesions(data["lesions"][str(seed)], branches["first"]["summary"], seed, prior)
        base = branches["first"]
        for name, run in branches.items():
            arms = SYMMETRIC if name == "symmetric" else ARMS
            other = run["summary"]
            verify_stage(other, seed, prior, arms)
            if name != "first":
                for a in set(arms) & {"D", "E", "F", "G", "Epos", "Esym"}:
                    check(set(DELTA).issubset(other["blocks"][0]["arms"][a]), "missing drift")
            if name != "drift":
                verify_probe(run, arms, seed, images)
            for a in set(ARMS) & set(arms):
                for key in ("hashes", "branches"):
                    check(other[key][a] == base["summary"][key][a], "non-identical repeat")
                if name == "symmetric":
                    check(
                        run["probe"]["arms"][a] == base["probe"]["arms"][a],
                        "changed repeat readout",
                    )
        row = branches["symmetric"]["summary"]["blocks"][0]["arms"]["Esym"]
        check(row["visual_bounds"] == 0, "asymmetric update in control")


def report(bundle):
    blocks = bundle["summary"]["blocks"]
    for a, r in bundle["probe"]["arms"].items():
        last = blocks[-1]["arms"][a]["structure"]
        core = sum(block["arms"][a]["core"] for block in blocks)
        print(
            a,
            round(last["weights"][0], 3),
            last["contacts"][1:3],
            round(core / (BLOCK * len(blocks)), 2),
            r["brightness"]["scores"]["core_pattern"]["correct"],
            r["sequence"][0]["core"]["correct"],
        )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--collect", type=Path, help="Local directory containing complete native runs"
    )
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    evidence = collect(args.collect) if args.collect else read(args.archive)
    verify(evidence)
    if args.collect:
        journal.store(args.archive, evidence)
    print("arm | visual sum | E/I | core/window | brightness /48 | repeat /96")
    report(evidence["pilot"])
    for seed in SEEDS:
        print(seed)
        report(evidence[str(seed)]["first"])
        report(evidence[str(seed)]["symmetric"])
