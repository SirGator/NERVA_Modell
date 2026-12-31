"""Cross-check the archived long replay, held-out readouts and motor interventions."""

import gzip
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from sensory_model.build import REVISION

from . import journal
from .attenuation_replay import PREFIX
from .line_evidence import ARCHIVE as BASE
from .line_evidence import check, verify_score
from .line_history import read
from .line_series import verify as verify_continuation
from .rate_comparison import ARMS, BLOCK, FIELDS, FINAL, START

ARCHIVE = Path(__file__).with_name("rate-results.json.gz")
HELD_OUT = 24


def verify_blocks(data, stage, before, previous):
    offset = stage["from_window"]
    check(data["from"] == offset and data["offset"] == stage["to_window"], "wrong replay horizon")
    check(
        data["journal"] == stage["journal_sha256"] and data["expected"] == stage["model_sha256"],
        "wrong recorded trajectory",
    )
    check(data["initial"] == before, "discontinuous replay")
    check(
        data["framework"] == REVISION and data["source"] == previous,
        "different starting conditions",
    )
    for block in data["blocks"]:
        offset += BLOCK
        phase = (offset - data["from"] - 1) // 2000
        check(
            block["offset"] == offset and block["phase"] == phase, "missing or out-of-order block"
        )
        check(set(block["arms"]) == set(ARMS), "incomplete comparison")
        after = {}
        for arm, row in block["arms"].items():
            check(
                all(type(row[k]) is int and row[k] >= 0 for k in FIELDS),
                "invalid observation counts",
            )
            check(row["inhibitory_births"] <= row["formed"], "inhibitory births exceed all births")
            a, b = before[arm]["contacts"], row["structure"]["contacts"]
            check(
                b
                == [
                    1024,
                    a[1] + row["formed"] - row["inhibitory_births"] - row["removed"],
                    a[2] + row["inhibitory_births"],
                    105,
                ],
                "wrong signed contact inventory",
            )
            check(
                0 <= row["proposals"] <= BLOCK - row["motor_silent"] <= BLOCK
                and row["motor"] >= BLOCK - row["motor_silent"],
                "inconsistent motor count",
            )
            after[arm] = row["structure"]
        before = after
    check(offset == data["offset"], "wrong total duration")
    for index, p in enumerate(stage["phases"]):
        blocks = [k for k in data["blocks"] if k["phase"] == index]
        for k in ("formed", "removed"):
            check(
                sum(b["arms"]["intact"][k] for b in blocks) == p[k],
                "different original graph changes",
            )
        check(
            sum(b["recorded_blocks"] for b in blocks) == p["blocked"],
            "different original pointer limits",
        )
        if not p["isolated"]:
            check(
                sum(b["arms"]["intact"]["proposals"] for b in blocks) == p["delivered"],
                "different original commands",
            )
    check(
        sum(before["intact"]["contacts"][1:3]) + 1759 == stage["synapses_at_end"],
        "different original network",
    )
    return before


def verify_information(info, panel, trajectory):
    panel_hash = sha256(journal.compact(panel).encode()).hexdigest()
    check(
        info["offset"] == trajectory["offset"]
        and info["models"] == trajectory["hashes"]
        and info["panel_sha256"] == panel_hash,
        "different probe source",
    )
    check(set(info["background"]) == {"active", "off"}, "missing background control")
    for mode in info["background"].values():
        check(set(mode["arms"]) == set(ARMS), "missing readout")
        for arm in mode["arms"].values():
            for score in (*arm["cue"].values(), arm["sham_calibrated_core"]):
                verify_score(score, HELD_OUT)
        contrast = mode["corrected_vs_sham"]
        scores = [
            mode["arms"][arm]["cue"]["core_pattern"]["correct"] for arm in ("sham", "corrected")
        ]
        check(contrast["delta"] == scores[1] - scores[0], "incorrect paired contrast")


def verify_motor(motor, stages):
    check(set(motor) == {"3", "4"}, "wrong motor checkpoint set")
    for i, probe in motor.items():
        n = int(i)
        check(
            probe["framework"] == REVISION
            and probe["windows"] == 300
            and probe["checkpoint"] == stages[n - 1]["model_sha256"]
            and probe["journal"] == stages[n]["journal_sha256"]
            and probe["start"] == stages[n - 1]["to_window"] * 50000 + 1,
            "different motor source",
        )
        arms = probe["arms"]
        check(
            set(arms) == {"Original", "Growth", "Matched", "Boost", "Split"},
            "missing motor control",
        )
        check(
            abs(arms["Matched"]["mass"] - arms["Boost"]["mass"]) < 1e-5
            and abs(arms["Split"]["mass"] - arms["Original"]["mass"]) < 1e-5,
            "different weight budget",
        )
        for a in arms.values():
            check(
                a["silent"] == arms["Original"]["silent"] + a["lost"] - a["gained"]
                and a["spikes"] >= 300 - a["silent"],
                "motor activity does not balance",
            )


def verify_pruning(data, stages):
    for i, seal in data["seals"].items():
        s = stages[int(i) - 1]
        check(
            seal["offset"] == s["to_window"] and seal["journal_sha256"] == s["journal_sha256"],
            "different signed contact census",
        )
    contacts = [data[sign] for sign in ("excitatory", "inhibitory")]
    check(
        sum(d["contacts"] for d in contacts) + 1759 == stages[3]["synapses_at_end"],
        "wrong recurrent inventory",
    )
    check(
        sum(d["actual_removals_during_4"] for d in contacts)
        == sum(p["removed"] for p in stages[3]["phases"]),
        "wrong number of actual removals",
    )
    for age, prefix, part in zip(
        (START, *FINAL, 38853), PREFIX, data["boundary_replay"], strict=True
    ):
        check(
            part["offset"] == age and part["prefix"] == prefix and 0 <= part["windows"] <= 200,
            "unmatched recorded direction limit",
        )
        check(
            set(part["arms"]) == {"frozen", "cut_added", "cut_inhibitory", "cut_excitatory"}
            and all(
                set(c) == {"repeat", "other", "none"}
                and min(c.values()) >= 0
                and sum(c.values()) == part["windows"]
                for c in part["arms"].values()
            ),
            "unbalanced direction counts",
        )
    for d in contacts:
        for c in d["lookback_s"].values():
            check(
                0 <= c["active_again_sources"] <= c["quiet_sources"] <= c["quiet"]
                and 0
                <= c["active_again"]
                <= c["retained"]
                <= c["quiet"]
                <= c["eligible"]
                <= d["contacts"],
                "invalid quiet cohort",
            )


def verify(data):
    base = read(BASE)
    stages = base["history"]["segments"]
    line = data["observed"]
    check(verify_continuation(line) == 50853, "wrong latest observation")
    stages = stages + [e["history"] for e in line["extension"]]
    panel = data["panel"]
    original = base["information"]["panel"]
    check(
        panel["groups"] == original["groups"]
        and panel["source"] == original["source"]
        and panel["images"][:HELD_OUT] == original["images"][:HELD_OUT],
        "changed calibration",
    )
    held = panel["images"][HELD_OUT:]
    check(
        len(held) == HELD_OUT
        and len({i for i, _ in held}) == HELD_OUT
        and all(0 <= i < 12000 and i % 10 == 0 and i // 2000 != 2 for i, _ in held)
        and all(sum(d * sign >= 12 for _, d in held) == HELD_OUT // 2 for sign in (-1, 1)),
        "invalid held-out pairs",
    )
    check(
        panel["framework"] == REVISION
        and panel["journals"] == [s["journal_sha256"] for s in stages[:4]]
        and panel["calibration_segment"] == 2
        and panel["test_segment"] == 4
        and panel["novel_rgb_orientations"] == 2 * HELD_OUT,
        "wrong stimuli",
    )
    before = data["replays"][0]["initial"]
    check(
        set(before) == set(ARMS) and all(v == before["intact"] for v in before.values()),
        "unequal starting point",
    )
    check(
        len(panel["images"]) == 2 * HELD_OUT and len({d["binary"] for d in data["replays"]}) == 1,
        "wrong panel or executable",
    )
    frozen = data["frozen_panel"]
    check(
        frozen["freeze_background"] is True
        and {k: v for k, v in frozen.items() if k not in ("freeze_background", "binary")}
        == {k: v for k, v in panel.items() if k != "binary"},
        "frozen comparison uses different stimuli",
    )
    for off, run, info, fix in zip(
        FINAL, data["replays"], data["information"], data["frozen_information"], strict=True
    ):
        check(run["offset"] == off and run["from"] >= START, "wrong branch")
        before = verify_blocks(run, stages[FINAL.index(off) + 1], before, stages[0]["model_sha256"])
        verify_information(info, panel, run)
        verify_information(fix, frozen, run)
        check(
            fix["freeze_background"] is True
            and not any(fix["active_background_changes"].values())
            and fix["background"]["active"] == fix["background"]["off"],
            "frozen background diverged",
        )
    verify_motor(data["motor"], stages)
    verify_pruning(data["pruning"], stages)
    return data["replays"][-1]["offset"]


def assemble(folder):
    directory = folder / "information"
    frozen = folder / "information-frozen"
    return {
        "replays": [read(folder / str(o) / "summary.json") for o in FINAL],
        "information": [read(directory / f"{o}.json") for o in FINAL],
        "panel": read(directory / "panel.json"),
        "frozen_panel": read(frozen / "panel.json"),
        "frozen_information": [read(frozen / f"{o}.json") for o in FINAL],
        "motor": read(Path("target/motor-growth/report.json")),
        "pruning": read(Path("target/pruning-candidates/boundary.json")),
        "observed": read(Path("target/line-05.json.gz")),
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--assemble", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    if args.assemble:
        result = assemble(args.assemble)
        verify(result)
        payload = journal.compact(result).encode()
        with args.archive.open("xb") as file:
            file.write(gzip.compress(payload, mtime=0))
    print("verified experimental replays through", verify(read(args.archive)))
