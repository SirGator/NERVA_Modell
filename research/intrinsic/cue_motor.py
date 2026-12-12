"""H136. Independent replay of the 29 motors from the same frozen H135 state.

Run python -B -m intrinsic.cue_motor H136 PRIVATE. The H135 private build is
reused if present under the sibling setup-H135-motors directory. Otherwise
the same Rust example is built locally. The --reference option checks the
frozen H135 trajectory before H136 is sealed.

Interventions last one window. Each uses the observed pre-window state, the
measured sensory activity, old arrivals and the actual previous own action.
No alternative choice reaches the guest. The motor report counts emitted
keys, not visible effects in the guest.
"""
import argparse
import gzip
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from . import local_motor as m
from .terminal_audit import N, PORTS, read


START = 24_624
PARENT = "train/states/coupled-1.nvm"
ARMS = ("muted", "coupled", "damped", "quiet")
CASES = (*PORTS[:26], None)
WINDOWS = 5


def prepare(root, dest):
    """Reuse the archived H135 executable, without editing that archive."""
    old = root.parent/"setup-H135-motors"
    if not (dest/"build.json").exists():
        if (old/"build.json").exists():
            expected = read(old/"build.json")
            require(expected == m.provenance(old), "H135 build changed")
            shutil.copy2(old/m.NAME, dest/m.NAME)
            journal.store(dest/"build.json", expected)
        else:
            m.build(dest)
    require(read(dest/"build.json") == m.provenance(dest), "motor build identity")
    prior = root.parent/"H135"
    audit = read(prior/"train/audit.json")
    parent = audit["endpoints"][PARENT]
    study = read(root/"study.json")
    require(audit["replayed"] and audit["manifest_sha256"] == journal.fingerprint(prior/"train/meta.json")
            and study["study"] == "H136" and study["parent"] == parent and parent["tick"] == START and
            journal.fingerprint(prior/PARENT) == parent["sha256"] == study["artifacts"]["start.nvm"],
            "training origin")
    for profile in ARMS[:3]:
        binary = profile+"/hold"
        require(journal.fingerprint(root/binary) == study["artifacts"][binary], "test model")
    start = root/"start.nvm"
    state = m.motors(start, parent["sha256"], START, N)
    m.verify_state(state, m.anchor(START))
    with start.open("rb") as stream:
        magic, size = struct.unpack("<8sI", stream.read(12))
        require(magic == b"NV135C01" and size < 32*2**20, "start header")
        field = json.loads(stream.read(size))["reentry"]
    weights = field["weights"]
    require(len(weights) == len(PORTS) and all(len(w) == 1024 and all(0 <= v <= 4 for v in w)
            for w in weights), "contact table")
    contacts = [{i for i, v in enumerate(w) if v > 0} for w in weights]
    return parent, state, contacts


def local_input(row, contacts, damped):
    """Compute drive via symmetric difference, separately from the simulator."""
    bins = row["net"]["bins"]
    local = row["net"]["local"]
    active = set(local["active"])
    require(sorted(active) == local["active"] and active <= set(range(1024))-{0, 512} and
            all(local[k] == 0 for k in ("up", "down", "formed", "removed")) and
            local["contacts"] == sum(map(len, contacts)), "non-frozen or malformed local inputs")
    previous = row["executed"]
    copied = [p in previous for p in PORTS]
    require(bins[0]["copy"] == copied and not any(any(b["copy"]) for b in bins[1:]), "copy timing")
    plain = [len(active)-16*len(c ^ active) for c in contacts]
    inhibited = [v-128*int(b) for v, b in zip(plain, copied, strict=True)]
    actual, other = (inhibited, plain) if damped else (plain, inhibited)
    require(local["drive"] == actual and local["fired"] == [j for j, v in enumerate(actual) if v >= 8],
            f"local drive or threshold at {row['i']}")
    return [j for j, v in enumerate(other) if v >= 8]


def switch_inhibition(dest, state, window, result, tick, other):
    """Re-evaluate the single packet with the opposite local inhibition setting."""
    if other == window["fired"]:
        return result
    payload = dict(initial=state, tick=tick, learning=False, coupled=True,
                   windows=[dict(arrivals=window["arrivals"], fired=other)])
    alternative, = json.loads(subprocess.check_output([dest/m.NAME], input=journal.compact(payload).encode()))
    # Normalize both pairs to observed = coupled, switched = disconnected.
    require(m.same_state(result["switched"], alternative["switched"]) and
            m.same_state(result["switched_end"], alternative["switched_end"]),
            "inhibition changed disconnected motors")
    for sub, b in enumerate(alternative["observed"]):
        require(b["tick"] == tick+sub+1 and not b["maintenance"] and
                b["relay"] == [int(p in other and 1 <= sub <= 8) for p in range(len(PORTS))],
                "alternate relay timing")
    return alternative


def assess(dest, raw, rows, reports, contacts, damped):
    """Save both local alternatives. No alternate state propagates across windows."""
    inputs = raw["inputs"]
    state = inputs["initial"]
    extra = {}
    for i, (row, report, win, pair) in enumerate(zip(rows, reports, inputs["windows"], raw["pairs"], strict=True)):
        other = local_input(row, contacts, damped)
        norm = pair if inputs["coupled"] else dict(observed=pair["switched"], switched=pair["observed"],
                 observed_end=pair["switched_end"], switched_end=pair["observed_end"])
        alt = switch_inhibition(dest, state, win, norm, report["tick"], other)
        if other != win["fired"]:
            extra[str(i)] = dict(fired=other, coupled=alt["observed"], end=alt["observed_end"])
        opposite = m.decode(m.matrix(alt["observed"], "motor", 1),
                            m.matrix(row["net"]["bins"], "motor_arrivals", 256))
        on = report["keys"]["coupled"]
        plain, inhibited = (opposite, on) if damped else (on, opposite)
        report.update(previous=row["executed"], active=len(row["net"]["local"]["active"]),
                      muted=report["keys"]["muted"], plain=plain, inhibited=inhibited,
                      changed_inhibition=plain != inhibited, alternate_fired=[PORTS[p] for p in other])
        state = pair["observed_end"]
    raw["changed_local_inputs"] = extra


def reference(root, dest, parent, state, contacts):
    """H135 full endpoint and feedback regression from the H136 start state."""
    prior = root.parent/"H135"
    meta = read(prior/"tests/meta.json")
    run = meta["runs"][4]
    require(run["old"] == PARENT and run["before"] == parent["sha256"] and run["tick"] == START and
            run["previous"] == parent["last_action"], "reference start")
    rows = m.checked_lines(prior/"tests/journal.jsonl", meta["hashes"]["journal.jsonl"],
                           lambda i: run["first"] <= i < run["first"]+run["count"])
    end = m.motors(prior/run["save"], run["after"], START+len(rows)*m.TICKS, N)
    with TemporaryDirectory(dir=dest) as tmp:
        path = Path(tmp)/"check.json.gz"
        reports = m.replay(dest, run, rows, state, end, False, True, path)
        with gzip.open(path) as stream:
            raw = json.load(stream)
        assess(dest, raw, rows, reports, contacts, False)
        require(len(rows) == 17 and any(r["changed_inhibition"] for r in reports), "uninformative reference")
        print("verified H135 frozen reference and switched inhibition", len(rows), flush=True)


def schedule(run, rows, trial, parent):
    group, episode = divmod(trial, len(CASES))
    arm, cue = ARMS[group], CASES[episode]
    keys = [cue] if cue else []
    binary = ("damped" if arm == "quiet" else arm)+"/hold"
    previous = parent["last_action"]
    require((run["first"], run["arm"], run["part"], run["count"], run["tick"], run["binary"],
             run["old"], run["before"], run["save"], run["previous"]) ==
            (trial*WINDOWS, arm, episode, WINDOWS, START, binary, "start.nvm", parent["sha256"],
             f"tests/states/{arm}-{episode}.nvm", previous), "independent trial origin")
    for slot, r in enumerate(rows):
        role, sent, external = ("own", r["net"]["keys"], []) if slot else ("observe", [], keys)
        require((r["arm"], r["episode"], r["trial"], r["slot"], r["task"], r["role"], r["cue"],
                 r["external"], r["executed"], r["sent"]) ==
                (arm, episode, trial, slot, 14+int(arm == "quiet"), role, keys,
                 external, previous, sent), f"history at {r['i']}")
        previous = sent
    require(previous == run["pending"], "last action")
    return arm, cue


def case_result(cue, windows):
    own = windows[1:]
    first = own[0]
    own_keys = [next(iter(r["sent"]), None) for r in own]
    for r in windows:
        r["cue"] = cue
        r["target"] = cue if r["slot"] == 1 else None
    return dict(trial=first["trial"], cue=cue, keys=own_keys, local=first["fired"],
                first={k: first[k] for k in ("muted", "plain", "inhibited")},
                matched=bool(cue) and own_keys[0] == cue,
                once=bool(cue) and own_keys == [cue, None, None, None],
                silent=not any(own_keys),
                repeated=sum(bool(r["sent"]) and r["sent"] == r["previous"] for r in own),
                opportunities=sum(bool(r["previous"]) for r in own),
                changed_coupling=sum(r["changed_choice"] for r in own),
                changed_inhibition=sum(r["changed_inhibition"] for r in own),
                repeats_by_input={k: sum(bool(r["previous"]) and r[k] == r["previous"][0] for r in own)
                                  for k in ("muted", "plain", "inhibited")})


def summarize(cases):
    letters, empty = cases[:-1], cases[-1]
    require(tuple(c["cue"] for c in cases) == CASES, "cue order")
    totals = {k: sum(c[k] for c in letters) for k in
              ("matched", "once", "silent", "repeated", "opportunities",
               "changed_coupling", "changed_inhibition")}
    totals.update(first_matches={k: sum(c["first"][k] == c["cue"] for c in letters)
                                 for k in ("muted", "plain", "inhibited")},
                  repeats_by_input={k: sum(c["repeats_by_input"][k] for c in letters)
                                    for k in ("muted", "plain", "inhibited")},
                  unique_local=sum(c["local"] == [c["cue"]] for c in letters),
                  matched_cues=[c["cue"] for c in letters if c["matched"]],
                  empty_sequence=empty["keys"])
    return totals


def audit(root, dest, parent, state, contacts):
    output = dest/"tests.json"
    folder = root/"tests"
    meta = read(folder/"meta.json")
    trials = len(ARMS)*len(CASES)
    require(not output.exists() and meta.get("completed") and (meta["protocol"], meta["role"]) ==
            ("H136", "tests") and meta["study"] == journal.fingerprint(root/"study.json") and
            meta["setup"] == journal.fingerprint(root/"setup/meta.json") and len(meta["runs"]) == trials,
            "unsealed or wrong archive, missing trials or report already exists")
    rows = m.checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == trials*WINDOWS, "missing windows")
    summaries, cases, reports, archives = {}, {arm: [] for arm in ARMS}, [], []
    for trial, run in enumerate(meta["runs"]):
        segment = rows[trial*WINDOWS:(trial+1)*WINDOWS]
        arm, cue = schedule(run, segment, trial, parent)
        end = m.motors(root/run["save"], run["after"], START+WINDOWS*m.TICKS, N)
        path = dest/f"tests-{arm}-{run['part']}.json.gz"
        windows = m.replay(dest, run, segment, state, end, False, arm != "muted", path)
        with gzip.open(path) as stream:
            raw = json.load(stream)
        assess(dest, raw, segment, windows, contacts, arm in ("damped", "quiet"))
        raw.update(arm=arm, trial=trial, cue=cue)
        journal.store(path, raw)
        archives.append(dict(name=path.name, sha256=journal.fingerprint(path),
                             before=run["before"], after=run["after"], first=run["first"], count=WINDOWS))
        cases[arm].append(case_result(cue, windows))
        reports.extend(windows)
        if cue is None:
            summaries[arm] = summarize(cases[arm])
            print(arm, journal.compact(summaries[arm]), flush=True)
    journal.store(output, dict(protocol="H136", build=m.provenance(dest),
                  source=journal.fingerprint(Path(__file__)), motor_source=journal.fingerprint(Path(m.__file__)),
                  study_sha256=meta["study"], meta_sha256=journal.fingerprint(folder/"meta.json"),
                  journal_sha256=meta["hashes"]["journal.jsonl"], parent=parent, ports=PORTS,
                  archives=archives, summary=summaries, cases=cases, windows=reports))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("private", type=Path)
    cli.add_argument("--reference", action="store_true")
    args = cli.parse_args()
    m.memory_limit(100_000_000)
    root, dest = args.archive.resolve(), args.private.resolve()
    dest.mkdir(mode=0o700, parents=True, exist_ok=True)
    run = reference if args.reference else audit
    run(root, dest, *prepare(root, dest))
