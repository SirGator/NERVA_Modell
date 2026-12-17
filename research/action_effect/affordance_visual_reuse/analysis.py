"""Audit pairing, original-only acquisition and externally scored one-step decisions."""

import argparse
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import study
from .study import base, protection


def verify_probe(reply, signals, groups, arm, n):
    require(reply["op"] == "probe" and reply["opportunity"] == n, "unexpected probe state")
    require(reply["spikes"] == sorted(reply["spikes"])
            and all(0 <= t <= 64000 and 0 <= p < 32 for t, p in reply["spikes"]),
            "invalid motor spike")
    require(len(reply["brakes"]) == 4 and len(reply["features"]) == reply["feature_count"],
            "incomplete probe")
    checker = base.MotorChannels(lambda *a, **k: reply, arm, groups)
    _, selected = checker.propose(signals, n)
    return protection.key_for(selected)


def check_exposures(history, original):
    seed, arm = history["seed"], history["arm"]
    _, tonic, transitions = original
    pairs = study.schedule(seed, tonic)
    require(len(history["exposures"]) == 168, "incomplete exposure")
    require(history["init"] == {"op": "init", "cells": 43913, "contacts": 155552, "frame_us": 94000,
                                "quorum": 6}, "graph changed")
    _, motor = base.native_policy(lambda *args, **kwargs: None, seed, "local")
    require(history["groups"] == motor.groups, "motor assignment changed")
    summary = Counter()
    for n, (row, (image, action)) in enumerate(zip(history["exposures"], pairs, strict=True), 1):
        after, pulses = transitions[image, action]
        require((row["n"], row["image"], row["delivered"], row["target"], row["pulse_count"])
                == (n, image, action, after, len(pulses)), "nonoriginal or unpaired exposure")
        require(row["proposed"] in (*base.ACTIONS, "wait"), "unknown proposed key")
        require(arm not in ("frozen", "copy_off") or not row["changes"], "control plasticity")
        require(pulses or not row["observations"], "observation without pulses")
        summary.update(steps=1, visible=int(after != image), sensed=int(bool(row["observations"])),
                       matches=int(action == row["proposed"]), waits=int(row["proposed"] == "wait"),
                       changes=row["changes"])
    return {"seed": seed, "arm": arm, **summary}


def trials(bundle):
    require(bundle["sources"] == study.sources() and bundle["host"] == study.BINARY_HASH,
            "source or host mismatch")
    measured, mapped, labels = study.fixtures()
    original = measured["original"]
    images = sorted(original[1])
    all_images = {h for view in mapped.values() for h in view.values()}
    require(len(all_images) == 63, "probes must use different images")
    histories = {(run["seed"], run["arm"]): run for run in bundle["histories"]}
    require(len(histories) == len(bundle["histories"]) and
            set(histories) == set(product(study.SEEDS, study.ARMS[:-1])), "missing matched native case")
    require(bundle["uniform"] == {str(s): study.uniform(s, images) for s in study.SEEDS},
            "different uniform control")
    exposures = [check_exposures(run, original) for run in bundle["histories"]]
    decisions = []
    for seed, arm in product(study.SEEDS, study.ARMS):
        history = histories.get((seed, arm))
        if history:
            for stage in study.STAGES:
                require(set(history[stage]) == all_images, "incomplete one-step panel")
            require(history["before"] == histories[seed, "frozen"]["before"], "unequal initial state")
        for stage, view, origin in product(study.STAGES, study.APPEARANCES, images):
            image = mapped[view][origin]
            _, tonic, transitions = measured[view]
            if history:
                raw = history[stage][image]
                action = verify_probe(raw, tonic[image], history["groups"], arm,
                                      1 if stage == "before" else 169)
                brakes = {key for key, count in zip(base.ACTIONS, raw["brakes"], strict=True) if count}
            else:
                raw, brakes = {}, set()
                action = bundle["uniform"][str(seed)][origin]
            useful = {key for key in base.ACTIONS if transitions[image, key][0] != image}
            decisions.append({
                "seed": seed, "arm": arm, "stage": stage, "view": view, "state": labels[origin],
                "original": origin, "image": image, "action": action,
                "effective": int(action in useful), "wait": int(action == "wait"),
                "ineffective": int(action not in useful and action != "wait"),
                "possible": len(useful), "useful_braked": len(brakes & useful),
                "other_braked": len(brakes - useful),
                "all_useful_braked": int(useful <= brakes),
                "features": raw.get("feature_count"), "spikes": len(raw["spikes"]) if raw else None,
                "changes": raw.get("changes"),
            })
    return exposures, decisions


def aggregate(rows, by_seed):
    grouped = {}
    for r in rows:
        key = (r["view"], r["arm"], r["stage"]) + ((r["seed"],) if by_seed else ())
        tally = grouped.setdefault(key, Counter())
        tally.update(n=1)
        for field in ("effective", "wait", "ineffective", "possible", "useful_braked",
                      "other_braked", "all_useful_braked"):
            tally[field] += r[field]
        for action in base.ACTIONS:
            tally[action] += int(r["action"] == action)
    result = []
    for (view, arm, stage, *seeds), counts in grouped.items():
        require(counts["n"] == (21 if by_seed else 126)
                and counts["effective"] + counts["ineffective"] + counts["wait"] == counts["n"],
                "denominator changed")
        result.append({"view": view, "arm": arm, "stage": stage,
                       **({"seed": seeds[0]} if by_seed else {}), **counts})
    return result


def gates(grouped):
    scores = {(r["seed"], r["arm"], r["stage"], r["view"]): r["effective"] for r in grouped}
    require(len(scores) == len(grouped) == 180, "unbalanced seed table")
    output, changes = {}, []
    for learner in study.LEARNERS:
        panels = {}
        for view in study.APPEARANCES:
            panel = []
            for seed in study.SEEDS:
                after = scores[seed, learner, "after", view]
                deltas = {control: after - scores[seed, control, "after", view]
                          for control in study.CONTROLS}
                panel.append({"seed": seed, "view": view, "arm": learner, "after": after,
                              "self_gain": after - scores[seed, learner, "before", view],
                              **deltas, "win": int(min(deltas.values()) > 0),
                              "vs_standard": after - scores[seed, "standard", "after", view]})
            changes.extend(panel)
            medians = {c: median(r[c] for r in panel) for c in ("self_gain", *study.CONTROLS)}
            wins = sum(r["win"] for r in panel)
            panels[view] = {"wins": wins, "medians": medians,
                            "passed": wins >= 5 and min(medians.values()) >= 2}
        output[learner] = {"views": panels, "passed": all(p["passed"] for p in panels.values())}
    return output, changes


def paired_behaviour(rows):
    by_key = {(r["seed"], r["arm"], r["stage"], r["view"], r["original"]): r for r in rows}
    pairs = {}
    for r in rows:
        if r["view"] == "original":
            continue
        base_row = by_key[r["seed"], r["arm"], r["stage"], "original", r["original"]]
        counts = pairs.setdefault((r["arm"], r["stage"], r["view"]), Counter())
        counts.update(n=1, same_action=int(r["action"] == base_row["action"]),
                      effective_both=int(r["effective"] and base_row["effective"]),
                      lost=int(not r["effective"] and base_row["effective"]),
                      gained=int(r["effective"] and not base_row["effective"]))
    return [{"arm": arm, "stage": stage, "view": view, **summary}
            for (arm, stage, view), summary in pairs.items()]


def action_baselines(rows):
    """Post hoc diagnostics. Preserve the observed action frequencies, including wait."""
    measured, _, _ = study.fixtures()
    fixed, strata, expected = [], {}, {}
    for view, (_, images, edges) in measured.items():
        counts = {key: sum(edges[img, key][0] != img for img in images) for key in base.ACTIONS}
        for action, hits in counts.items():
            fixed.append({"view": view, "action": action, "n": len(images), "effective": hits,
                          "best": int(hits == max(counts.values()))})
        for row in rows:
            if row["view"] != view:
                continue
            image, action = row["image"], row["action"]
            escape_works = int(edges[image, "esc"][0] != image)
            key = row["arm"], row["stage"], view
            stratum = strata.setdefault((*key, escape_works), Counter())
            stratum.update(n=1, escape=int(action == "esc"), effective=row["effective"],
                           wait=row["wait"], non_escape_effective=int(action != "esc" and row["effective"]),
                           possible=row["possible"], braked=row["useful_braked"], all_braked=row["all_useful_braked"])
            # Under independent uniform permutation within each 21-view panel a
            # fixed action succeeds on exactly its key-specific fraction of views.
            null = expected.setdefault((*key, row["seed"]), Counter())
            null.update(n=1, effective=row["effective"], numerator=counts.get(action, 0))
    panels = [{"arm": arm, "stage": stage, "view": view, "escape_works": value, **tally}
              for (arm, stage, view, value), tally in strata.items()]
    margins = [{"arm": arm, "stage": stage, "view": view, "seed": seed, **tally,
                "denominator": 21} for (arm, stage, view, seed), tally in expected.items()]
    return {"fixed.csv": fixed, "strata.csv": panels, "marginals.csv": margins}


def analyze(bundle):
    acquisition, decisions = trials(bundle)
    seed_table = aggregate(decisions, True)
    decision, deltas = gates(seed_table)
    return {"exposures.csv": acquisition, "trials.csv.gz": decisions, "seeds.csv": seed_table,
            "summary.csv": aggregate(decisions, False), "paired.csv": paired_behaviour(decisions),
            "deltas.csv": deltas, **action_baselines(decisions)}, decision


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    args = parser.parse_args()
    tables, result = analyze(runner.load(study.ARCHIVE))
    if args.command == "write":
        for name, rows in tables.items():
            write(study.OUT / name, rows)
        runner.save(study.OUT / "gates.json", result)
    else:
        with TemporaryDirectory() as work:
            for name, rows in tables.items():
                target = Path(work) / name
                write(target, rows)
                require(target.read_bytes() == (study.OUT / name).read_bytes(), "changed " + name)
            require(result == runner.load(study.OUT / "gates.json"), "changed criteria")
    print(result)


if __name__ == "__main__":
    main()
