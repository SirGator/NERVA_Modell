"""Join later sealed behavior, directed turnover and paired readouts to the fixed free01 study."""

import gzip
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import islice
from pathlib import Path

from . import (
    journal,
    line_evidence,
    line_history,
    open_followup,
    open_line,
    pair_turnover,
)
from .line_evidence import ARCHIVE, check, verify_age, verify_routes
from .line_history import read


def output_gaps(rows, boundaries):
    """Where does a missing external action first disappear? Exclude isolated windows."""
    causes = Counter()
    lengths = Counter()
    length = 0
    phase = None
    for row in rows:
        if row["phase"] != phase or row["i"] in boundaries or row["sent"]:
            if length:
                lengths[length] += 1
            length = 0
        phase = row["phase"]
        if phase == 2 or row["sent"]:
            continue
        length += 1
        check(sum(row["motor"]) == row["regions"][9][0], "motor counts disagree")
        if not any(row["motor"]):
            check(not row["keys"], "action without motor firing")
            causes["no_spikes"] += 1
        elif not row["keys"]:
            causes["no_decoded_key"] += 1
        else:
            causes["filtered"] += 1
    if length:
        lengths[length] += 1
    return {"causes": dict(causes), "runs": sorted(lengths.items())}


def gaps(folder):
    boundaries = {r["index"] for r in read(folder / "meta.json")["guest_returns"]}
    return output_gaps(journal.entries(folder), boundaries)


def light_controls(path):
    """Match both the images and indices after darkness to the unchanged light sequence."""
    phases = read(path)["phases"]
    controls = []
    for phase in (1, 3):
        arms = phases[open_line.APPS[phase]]["arms"]
        for arm in arms[1:]:
            begin = open_followup.BEGIN + arm["dark"]

            def trace(a, begin=begin):
                return [[r["action"], r["motor"]] for r in a["series"][begin : begin + 2]]

            controls.append(
                {
                    "phase": phase,
                    "dark": arm["dark"],
                    "control": trace(arms[0]),
                    "after": trace(arm),
                }
            )
    return controls


def verify(data):
    base = read(ARCHIVE)
    offset = line_evidence.verify(base)
    check(journal.fingerprint(ARCHIVE) == data["base"], "wrong original study")
    check(data["panel"] == base["information"]["panel"], "changed stimuli or binary")
    panel_hash = sha256(journal.compact(data["panel"]).encode()).hexdigest()
    prior = base["pairs"]["sealed"]["3"]
    routes = prior["hemispheres"]["end"]
    count = prior["core_contacts"] + pair_turnover.FIXED
    check(data["extension"], "no additional observations")
    check(
        data["preview"] == base["pairs"]["preview_segment_4"]["prefix_sha256"],
        "changed fourth segment prefix",
    )
    for n, row in enumerate(data["extension"], 4):
        s, pairs, info = row["history"], row["pairs"], row["information"]
        age = info["results"]
        check(
            s["segment"] == n
            and s["from_window"] == offset
            and s["to_window"] == age["offset"] == pairs["end_offset"]
            and s["to_window"] - offset
            == pairs["windows"]
            == sum(p["windows"] for p in s["phases"])
            and s["probes"] is not None,
            "incomplete continuation",
        )
        check(
            info["source"]
            == {"model": s["model_sha256"], "journal": s["journal_sha256"], "panel": panel_hash}
            and pairs["prefix_sha256"] == s["journal_sha256"],
            "mixed observations",
        )
        check(
            s["synapses_at_start"] == count
            and pairs["births"] == sum(p["formed"] for p in s["phases"])
            and pairs["removed"] == sum(p["removed"] for p in s["phases"])
            and count + pairs["births"] - pairs["removed"]
            == s["synapses_at_end"]
            == pairs["core_contacts"] + pair_turnover.FIXED,
            "unbalanced turnover",
        )
        doses = [(p["source_phase"], d) for p in s["probes"] for d in p["doses"] if d["dark"]]
        for (phase, d), control in zip(doses, row["light_controls"], strict=True):
            first = d["first_output_after"]
            check(
                phase == control["phase"]
                and d["dark"] == control["dark"]
                and len(control["control"]) == 2
                and len(control["after"]) == 2
                and next((i for i, (action, _) in enumerate(control["after"]) if action), None)
                == (first if first in (0, 1) else None),
                "inconsistent recovery window",
            )
        activity = s["active"]
        causes = row["output_gaps"]["causes"]
        check(
            causes.get("no_spikes", 0) == activity["motor_zero"]
            and sum(causes.values())
            == activity["windows"] - activity["delivered"]
            == sum(n * k for n, k in row["output_gaps"]["runs"]),
            "unaccounted output gaps",
        )
        routes = verify_routes(pairs, routes)
        verify_age(age)
        offset, count = s["to_window"], s["synapses_at_end"]
    return offset


def assemble(root, through):
    if through < 4:
        raise ValueError("the first continuation is segment 4")
    source = root / "information-next"
    for i in range(4, through + 1):
        for path in (
            source / f"segment-{i:04d}.json.gz",
            root / "probes" / f"segment-{i:04d}.json",
        ):
            if not path.is_file():
                raise ValueError(f"waiting for {path.name}")
    with (root / "guarded/segment-0004/journal.jsonl").open("rb") as stream:
        prefix = sha256(b"".join(islice(stream, pair_turnover.PREVIEW))).hexdigest()
    history = line_history.report(root, through)
    pairs = pair_turnover.report(root, through=through)
    return {
        "base": journal.fingerprint(ARCHIVE),
        "panel": read(source / "panel.json"),
        "preview": prefix,
        "extension": [
            {
                "history": s,
                "output_gaps": gaps(root / "guarded" / f"segment-{i:04d}"),
                "light_controls": light_controls(root / "probes" / f"segment-{i:04d}.json"),
                "pairs": pairs["sealed"][str(i)],
                "information": read(source / f"segment-{i:04d}.json.gz"),
            }
            for i, s in enumerate(history["segments"][3:], 4)
        ],
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--assemble", type=Path, help="private free01 root")
    parser.add_argument("--through", type=int, default=4)
    args = parser.parse_args()
    if args.assemble:
        if args.archive.resolve().is_relative_to(args.assemble.resolve()):
            parser.error("keep supplementary archives outside the primary series")
        data = assemble(args.assemble, args.through)
        verify(data)
        with args.archive.open("xb") as stream:
            stream.write(gzip.compress(journal.compact(data).encode(), mtime=0))
    print("verified continuation through", verify(read(args.archive)), "windows")
