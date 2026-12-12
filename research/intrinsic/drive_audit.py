"""H139. Tie every key and every pause to the actual desktop and measured motor activity."""
import argparse
from collections import defaultdict
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import drive_build as build, drive_replay as replay, drive_study as lab
from . import cue_audit as prior, cue_prepare, cue_score, local_audit
from . import long_audit as history, terminal_audit as k
from .pool_audit import stats


def continuity(batch):
    """The terminal remains visible between the release and the next observation."""
    for r, nxt in zip(batch, batch[1:]):
        require(r["after"] == nxt["image"], "unexplained change between windows")
    for r in batch:
        if not (r["sent"] or r["external"]):
            require(r["image"] == r["after"], "desktop changed during a pause")


def compare(first, second, prompt, old, extra):
    """Compare equal cues. Empty controls are always reported separately."""
    letters = []
    for a, b, d, z in zip(first, second, prompt, old, strict=True):
        cue = a["cue"]
        require(cue == b["cue"] == d["cue"] == z["cue"], "misaligned cue")
        if cue is not None:
            letters.append(dict(cue=cue, prior_added=cue in extra, old=z["once"],
                                muted=a["once"], active=b["once"], quiet=d["silent"],
                                joint=b["once"] and d["silent"], same=b["slots"] == d["slots"],
                                changed_by_contact=a["slots"] != b["slots"],
                                first_only=b["first"] and not b["once"]))
    require([r["cue"] for r in letters] == list(k.PORTS[:26]) and len(extra) == 9, "cohort")
    def counts(rows):
        return dict(n=len(rows), **{tag: sum(t[tag] for t in rows) for tag in
                    ("old", "muted", "active", "quiet", "joint", "same", "changed_by_contact", "first_only")})
    return dict(all=counts(letters), additional=counts([t for t in letters if t["prior_added"]]),
                rest=counts([t for t in letters if not t["prior_added"]]), letters=letters)


def paired_activity(left, right, first):
    """Count differing 10 ms vectors only while the prior actions still agree."""
    result = []
    for a, b in zip(left, right, strict=True):
        require(a["executed"] == b["executed"] and a["slot"] == b["slot"], "divergent inputs")
        x, y = a["net"], b["net"]
        different = {tag: sum(t[tag] != u[tag] for t, u in zip(x["bins"], y["bins"], strict=True))
                     for tag in ("core", "motor_arrivals", "relay", "motor")}
        different["visual"] = sum(t != u for t, u in zip(x["visual_trace"], y["visual_trace"], strict=True))
        different["local"] = x["local"] != y["local"]
        result.append(different)
        if a["slot"] == first:
            break
    return result


def reference(root):
    folder = root.parent/"H136/tests"
    audit = k.read(folder/"audit.json")
    meta = k.read(folder/"meta.json")
    require(audit["replayed"] and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json"),
            "H136 archive")
    rows = history.checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    inputs = {(r["task"], r["episode"], r["slot"]): (r["image"], r["sensor"], r["executed"])
              for r in rows if r["arm"] in ("damped", "quiet") and r["slot"] <= 1}
    require(len(inputs) == 108, "H136 first windows")
    arms = audit["arms"]
    extra = set(arms["coupled"]["score"]["letters"]["correct"]) - set(arms["muted"]["score"]["letters"]["correct"])
    return inputs, arms["damped"]["trials"], extra


def verify_screen(folder, batch, inputs, known):
    continuity(batch)
    for r in batch[:2]:
        require(inputs[r["task"], r["episode"], r["slot"]] == (r["image"], r["sensor"], r["executed"]),
                "changed initial stimulus or feedback")
    item = cue_score.trial(folder, batch, known)
    item["stable"] = batch[1]["after"] == batch[-1]["after"]
    item["no_spikes"] = sum(not any(r["net"]["motor"]) for r in batch[1:])
    item["ties"] = item["pauses"] - item["no_spikes"]
    require(item["ties"] >= 0 and (not (item["once"] or item["silent"]) or item["stable"]),
            "unconfirmed final image or invalid pause")
    return item


def audit(root, setup, quick):
    folder = root/"tests"
    study, meta = build.verify(root), k.read(folder/"meta.json")
    iso, bands, _, _ = cue_prepare.setup(root.parent/"H136")
    require(meta.get("completed") and (meta["protocol"], meta["role"], meta["iso"]) == ("H139", "tests", iso)
            and meta["study"] == journal.fingerprint(root/"study.json") and sorted(meta["devices"]) == k.DEVICES
            and meta["setup"] == journal.fingerprint(root.parent/"H136/setup/meta.json"), "provenance")
    require(meta["sources"] == {p: journal.fingerprint(Path(__file__).parent/p) for p in lab.SOURCES}
            and meta["hashes"] == {p: journal.fingerprint(folder/p) for p in
                                 ("guest.mp4", "journal.jsonl", "clock.jsonl", "actions.jsonl")}, "sources")
    rows = history.checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == 405 and len(meta["runs"]) == 81, "trial count")
    inputs, old, extra = reference(root)
    events = k.Events(folder, meta["clock"])
    last, peak = meta["clock"], 0
    known = prior.seen(root)
    groups, expected, pairs = defaultdict(list), {}, []
    for entry, condition in zip(meta["runs"], lab.schedule(), strict=True):
        arm, ep, trial, task, cue = condition
        batch = rows[trial*5:trial*5+5]
        replay.validate(study, entry, batch, condition)
        last, peak, end = prior.verify_trial(folder, entry, batch, study, task, cue, events, last, peak)
        expected[entry["save"]] = end
        groups[arm].append(verify_screen(folder, batch, inputs, known))
        if arm == "quiet":
            other = rows[(trial-27)*5:(trial-26)*5]
            pair = prior.compare_prompt(folder, other, batch)
            require(all(pair["inside"]) and not any(pair["outside"]), "change outside instruction")
            pair["activity"] = paired_activity(other, batch, pair["first"])
            pairs.append(pair)
    events.finish()
    require(set(expected) == {str(p.relative_to(root)) for p in (folder/"states").iterdir()}, "state files")
    screens = k.images(folder, rows, bands)
    require(screens["matching_task_band"] == len(rows), "task visibility")
    camera = k.camera(folder, meta["clock"], rows[0]["t"], rows[-1]["captured"], (r["decided"] for r in rows))
    arms = {}
    for arm, group in groups.items():
        subset = [r for r in rows if r["arm"] == arm]
        own = stats([r for r in subset if r["role"] == "own"])
        require(own["silent_motor"] == sum(t["no_spikes"] for t in group)
                and own["unresolved_tie"] == sum(t["ties"] for t in group), "pause classification")
        arms[arm] = dict(trials=group, score=cue_score.score(group), all_windows=stats(subset), own=own)
        print(arm, arms[arm]["score"]["letters"], flush=True)
    paired = compare(groups["muted"], groups["damped"], groups["quiet"], old, extra)
    print(paired["all"], flush=True)
    out = dict(protocol="H139", role="tests", manifest_sha256=journal.fingerprint(folder/"meta.json"),
               arms=arms, known=sorted(known), peak_acquisition=peak, camera=camera, paired=paired,
               screens=screens, windows=len(rows), trials=len(meta["runs"]), pairs=pairs, replayed=False)
    if not quick:
        require(out == k.read(folder/"audit-quick.json"), "quick audit changed")
        checks = replay.receipts(setup/"replay", "replay", meta["runs"], rows)
        sensors = replay.receipts(setup/"sensors", "sensors", meta["runs"], rows)
        endpoints = {}
        for run in meta["runs"]:
            path = run["save"]
            end = local_audit.state(root, path, run["after"], "coupled", build.START+160, run["pending"])
            require(all(end[k] == v for k, v in expected[path].items())
                    and end["weights"] == study["parent"]["weights"], "core end")
            endpoints[path] = end
        out.update(replayed=True, endpoints=endpoints, suppressed=[r["blocked"] for r in sensors],
                   peak=max(r["peak"] for r in checks))
    journal.store(folder/("audit-quick.json" if quick else "audit.json"), out)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("checks", type=Path)
    cli.add_argument("--quick", action="store_true")
    args = cli.parse_args()
    audit(args.archive.resolve(), args.checks.resolve(), args.quick)
