"""Follow crossed saturation pulses through frozen Baby-1-Copy state forks."""

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from multiprocessing import get_context
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from action_effect.debian_goal_choice.saturation import study as physical
from baby0.state import fingerprint
from baby0.vm import require
from baby1_action_copy import study as old
from baby1_copy.paired_debian import relay
from baby1_copy.sensory_effect.analysis import spike_hash
from baby1_copy.temporal_transport.capture import quorum, regions
from context_desktop_loop import study as desktop
from ndm_desktop import model
from neural_scaling import runner
from selectivity.tables import write

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
RESULTS = HERE / "results"
BINARY = LAB / "target/release/nerva-saturation-baby1-transport"
CORPUS = physical.RESULTS / "observations.json.gz"
DETAIL = HERE.parent / "saturation_detail/results/observations.json.gz"
ROUTES = tuple((n, tonic) for n, tonic in product((2, 4, 6), (False, True)))
POINTS = ("sensor", "relay", "receiver", "association", "effect", "motor")
FIT_SEEDS = (94011, 94012, 94013)
TEST_SEEDS = (94021, 94022, 94023)
FIT = (("pattern", "a"),)
TEST = (("pattern", "b"), ("light", "a"), ("light", "b"))


def route_name(route):
    n, tonic = route
    return f"{'tonic' if tonic else 'phasic'}_{n}"


def sources():
    data = runner.load(CORPUS)["data"]
    physical.analyze(data)
    detail = runner.load(DETAIL)["audit"]["pairs"]
    rescue = {tuple(r["pair"]): r["calibrated_8"] for r in detail}
    result = defaultdict(list)
    for row in data["records"]:
        key = (row["scene"], row["context"])
        measured = rescue[row["before"], row["after"]]
        effect = row["before"] != row["after"]
        require(len(measured) == (6 if effect else 0), "Unexpected published rescue dose")
        result[key].append({
            "block": row["block"], "action": row["action"], "before": row["before"],
            "after": row["after"], "effect": effect, "calibrated": measured,
            "original_phasic": row["pulses"]["after"]["difference_8"],
            "original_contrast": row["pulses"]["after"]["contrast_1"],
            "tonic": row["pulses"]["before"]["contrast_1"],
        })
    return result


def packets(spikes):
    return [[t, address, 1.125] for t, address in sorted(spikes)]


def extend(original, n):
    first = {}
    for t, address in original:
        first.setdefault(address, t)
    initial = sorted([t + 1_200 * i, a] for a, t in first.items() for i in range(2))
    require(initial == original, "Published rescue is not an exact two-wave code")
    return sorted([t + 1_200 * i, a] for a, t in first.items() for i in range(n))


def send(host, codes, inspect):
    value = model.exchange(host.proc, {"packets": packets(codes), "inspect": inspect})
    require((value["cells"], value["contacts"]) == (1951, 38372), "Graph budget changed")
    return value


def reference(actual, observed):
    for stage, spikes in regions(actual).items():
        require(len(spikes) == relay.code(observed, stage, False)
                and spike_hash(spikes) == relay.code(observed, stage, True),
                f"Legacy physical RGB response mismatch for {stage}")
    require(quorum(regions(actual)["motor"]) == observed["quorum_us"], "Legacy motor quorum differs")


def measure(private, case, rows, tested):
    seed, scene, context = case
    frames = private / "frames"
    before = rows[0]["before"]
    tonic = rows[0]["tonic"]
    require(all(r["before"] == before and r["tonic"] == tonic for r in rows),
            "Mixed physical starting contexts")
    inspect = sorted({i for r in rows for _, i in r["calibrated"]})
    model.BIN = BINARY
    with TemporaryDirectory(prefix="nerva-saturation-transport-") as work:
        root = Path(work)
        cut = root / "start.ndm"
        image = desktop.read_rgb(frames, before)
        with old.organism(root / "start", seed, "frozen") as host:
            first = host.step(image)
            state = host.save(cut)
        with model.connected(root, [cut]) as host:
            neutral = {
                "empty": send(host, [], inspect),
                "tonic": send(host, tonic, inspect),
            }
            unique = {}
            archived = []
            for row in rows:
                after = row["after"]
                if after not in unique:
                    with old.organism(root / f"prior-{len(unique)}", seed, "frozen", cut) as baseline:
                        observed = baseline.step(desktop.read_rgb(frames, after))
                    contrast = send(host, row["original_contrast"], inspect)
                    reference(contrast, observed)
                    unique[after] = {
                        "legacy_contrast": contrast,
                        "legacy_phasic": send(host, row["original_phasic"], inspect),
                        **{
                            route_name((n, add_tonic)): send(
                                host, extend(row["calibrated"], n) + (tonic if add_tonic else []), inspect
                            )
                            for n, add_tonic in tested
                        },
                    }
                archived.append({
                    **row, "contrast_ref": after,
                    "trial": runner.digest((row["calibrated"], row["original_phasic"], row["original_contrast"])),
                })
    return {"seed": seed, "scene": scene, "context": context, "state": state,
            "first": first, "neutral": neutral, "responses": unique, "trials": archived}


def run_panel(private, seeds, contexts, data, tested):
    with ProcessPoolExecutor(max_workers=3, mp_context=get_context("spawn")) as pool:
        jobs = [
            pool.submit(measure, private, (seed, scene, context), data[scene, context], tested)
            for seed, (scene, context) in product(seeds, contexts)
        ]
        return [job.result() for job in jobs]


def effect_stats(response, neutral):
    active = regions(response)
    prior = regions(neutral)
    result = []
    for stage in POINTS:
        measured = active[stage]
        baseline = prior[stage]
        old_ids = {address for _, address in baseline}
        new = [t for t, address in measured if address not in old_ids]
        result.append({
            "stage": stage, "spikes": len(measured),
            "new_cells": len({address for _, address in measured} - old_ids),
            "first_new_us": min(new, default=None), "raster_differs": int(measured != baseline),
            "active": int(bool(measured)),
        })
    return result


def tag(row, suffix):
    return "useful" if row["effect"] else (row["action"] if row["action"] in ("wait", "idle") else suffix)


def trials(records, split):
    rows = []
    for record in records:
        neutral = record["neutral"]
        for trial in record["trials"]:
            outputs = record["responses"][trial["contrast_ref"]]
            for name in sorted(outputs):
                response = outputs[name]
                reference = neutral["tonic" if name.startswith("tonic") or name == "legacy_contrast" else "empty"]
                for stats in effect_stats(response, reference):
                    rows.append({
                        "split": split, "seed": record["seed"], "scene": record["scene"],
                        "context": record["context"], "block": trial["block"], "action": trial["action"],
                        "kind": tag(trial, "no_effect"), "route": name, **stats,
                    })
    return rows


def select(rows):
    ranks = []
    for route in ROUTES:
        items = [r for r in rows if r["stage"] == "association" and r["route"] == route_name(route)]
        hits = sum(r["new_cells"] >= 2 for r in items if r["kind"] == "useful")
        false = sum(r["new_cells"] >= 2 for r in items if r["kind"] != "useful")
        rank = (false > 0, -hits, route[0], route[1])
        ranks.append((rank, route))
    return min(ranks)[1]


def verify_case_list(records, seeds, groups, data):
    require(
        [(r["seed"], (r["scene"], r["context"])) for r in records] == list(product(seeds, groups)),
        "Missing native trials",
    )
    for record in records:
        key = record["scene"], record["context"]
        require(
            [{k: r[k] for k in data[key][0]} for r in record["trials"]] == data[key],
            "Case stimulus labels changed",
        )
        for row in record["trials"]:
            require(
                row["trial"] == runner.digest((row["calibrated"], row["original_phasic"], row["original_contrast"])),
                "Physical pulses changed",
            )


def summarize(fit, heldout, chosen, data):
    verify_case_list(fit, FIT_SEEDS, FIT, data)
    verify_case_list(heldout, TEST_SEEDS, TEST, data)
    first, second = trials(fit, "selection"), trials(heldout, "heldout")
    require(select(first) == chosen, "Held-out routing choice changed")
    combined = first + second
    grouped = defaultdict(list)
    for row in combined:
        grouped[row["split"], row["route"], row["stage"], row["kind"]].append(row)
    summary = []
    for (split, route, stage, kind), group in sorted(grouped.items()):
        latencies = [r["first_new_us"] for r in group if r["first_new_us"] is not None]
        summary.append({
            "split": split, "route": route, "stage": stage, "kind": kind, "n": len(group),
            "active": sum(r["active"] for r in group),
            "raster_changed": sum(r["raster_differs"] for r in group),
            "any_new_cells": sum(r["new_cells"] > 0 for r in group),
            "two_new_cells": sum(r["new_cells"] >= 2 for r in group),
            "max_recruited": max(r["new_cells"] for r in group),
            "median_first_new_us": median(latencies) if latencies else None,
        })
    selected = [r for r in second if r["route"] == route_name(chosen) and r["stage"] == "association"]
    positives = [r for r in selected if r["kind"] == "useful"]
    hits = sum(r["new_cells"] >= 2 for r in positives)
    false = sum(r["new_cells"] >= 2 for r in selected if r["kind"] != "useful")
    contexts = {(r["scene"], r["context"]) for r in positives if r["new_cells"] >= 2}
    gate = {
        "selected_route": route_name(chosen),
        "heldout_cortex_hits": hits, "heldout_useful": len(positives),
        "heldout_cortex_false": false, "heldout_controls": len(selected) - len(positives),
        "contexts_with_any_cortex_hit": len(contexts),
        "passed": hits * 4 >= 3 * len(positives) and not false and len(contexts) == len(TEST),
    }
    return {"summary.csv": summary, "trials.csv": combined}, gate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "replay"))
    parser.add_argument("--private", type=Path)
    opt = parser.parse_args()
    archive = RESULTS / "observations.json.gz"
    data = sources()
    if opt.command == "run":
        require(not archive.exists(), "Use a fresh result archive")
    else:
        saved = runner.load(archive)
        for path, digest in saved["sources"].items():
            require(fingerprint(LAB / path) == digest, f"Source changed {path}")
    if opt.command == "verify":
        fit, heldout, chosen = saved["fit"], saved["heldout"], tuple(saved["chosen"])
    else:
        require(opt.private is not None, "Original private RGB directory required")
        hashes = [fingerprint(p) for p in (BINARY, old.binary("frozen"))]
        fit = run_panel(opt.private, FIT_SEEDS, FIT, data, ROUTES)
        chosen = select(trials(fit, "selection"))
        print("Pattern/a screen selected", route_name(chosen), flush=True)
        tested = tuple(sorted({(2, False), (2, True), chosen}))
        heldout = run_panel(opt.private, TEST_SEEDS, TEST, data, tested)
        require(hashes == [fingerprint(p) for p in (BINARY, old.binary("frozen"))], "Native binary changed")
        if opt.command == "replay":
            require(fit == saved["fit"] and heldout == saved["heldout"]
                    and chosen == tuple(saved["chosen"]), "Native transport replay differs")
    tables, gate = summarize(fit, heldout, chosen, data)
    if opt.command == "run":
        RESULTS.mkdir(exist_ok=True)
        paths = (CORPUS, DETAIL, HERE / "PLAN.md", HERE / "Cargo.toml", HERE / "Cargo.lock",
                 HERE / "build.rs", HERE / "src/main.rs", HERE / "src/saturation.rs", HERE / "study.py",
                 LAB / "examples/baby1_transport.rs")
        runner.save(archive, {
            "fit": fit, "heldout": heldout, "chosen": chosen, "binaries": hashes,
            "sources": {str(p.relative_to(LAB)): fingerprint(p) for p in paths},
        })
        runner.save(RESULTS / "decision.json", gate)
        for name, rows in tables.items():
            write(RESULTS / name, rows)
    else:
        require(gate == runner.load(RESULTS / "decision.json"), "Transport gate changed")
        with TemporaryDirectory() as work:
            for name, rows in tables.items():
                target = Path(work) / name
                write(target, rows)
                require(target.read_bytes() == (RESULTS / name).read_bytes(), f"Table changed {name}")
    print("Saturation transport:", gate)


if __name__ == "__main__":
    main()
