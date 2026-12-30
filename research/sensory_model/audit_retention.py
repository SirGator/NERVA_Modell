"""Cross-check continuing learning against all observed impulses and projected weights."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import partial
from pathlib import Path
from statistics import mean

from sensory_organization.audit_temporal import assert_equal, scores
from sensory_organization.temporal import same_config
from sensory_organization.trials import read

from .audit_omission import joint
from .budget_replay import verify


def reread(row, counts):
    spec = row["description"]["spec"]
    for r in row["records"]:
        z = r["response"]
        if (
            not same_config(spec["config"], z["timed_visual"])
            or z["timed_visual"].get("maintenance") != spec["config"].get("maintenance")
            or z.get("retrieval", {}).get("caps") != spec["retrieval"]
        ):
            raise ValueError("unplanned training settings")
    run = partial(verify, active_until=spec["frozen_after"])
    s = scores(row, False, counts, run)
    prior = joint(row)
    data = {
        "seen": s["seen"]["full"],
        "pair": s["new"]["full"],
        "copy": s["new"]["exact"],
        "transfer": s["unfamiliar"]["exact"],
        "quiet": prior["quiet"],
        "present": prior["present"],
        "joint": prior["full"],
        "internal": prior["exact"],
        "reversed": joint(row, reverse=True)["full"],
        "remapped": joint(row, alternate=True)["full"],
    }
    return data


def unchanged(rows):
    # Runs compared at retrieval must have identical histories and
    # incoming weights before the intervention. Check both meanings.
    training = {}
    starts = defaultdict(dict)
    matches = 0
    for row in rows:
        meta = row["description"]
        spec = meta["spec"]
        policy = spec["config"].get("maintenance")
        if policy:
            continue
        for w, r in enumerate(row["records"]):
            observed = r["response"]
            starts[(meta["seed"], w)][meta["name"]] = observed
            k = meta["seed"], w, spec["program"], spec["frozen_after"]
            history = (observed["training"], observed["weights"])
            if k in training:
                if training[k] != history:
                    raise ValueError("altered practice in a retrieval control")
                matches += 1
            else:
                training[k] = history
    for runs in starts.values():
        if "trained" not in runs:
            continue
        ref = runs["trained"]
        if "frozen" in runs and any(runs["frozen"][k] != ref[k] for k in ("tests", "weights")):
            raise ValueError("practice while frozen changed the learned function")
        for z in runs.values():
            if len(z["training"]) >= 96 and z["training"][:96] != ref["training"]:
                raise ValueError("changed initial learning")
    return matches


def audit(rows, estimates, seeds=None):
    if seeds is not None and set(estimates["starts"]) != set(map(str, seeds)):
        raise ValueError("unexpected starts")
    counts = Counter()
    counts["matched_histories"] = unchanged(rows)
    todo = {(n, k) for n in estimates["starts"] for k in estimates["means"]}
    for row in rows:
        meta = row["description"]
        n, k = str(meta["seed"]), meta["name"]
        todo.remove((n, k))
        assert_equal(reread(row, counts), estimates["starts"][n][k])
    if todo or not counts["runs"]:
        raise ValueError("missing sensory tests")
    for k, out in estimates["means"].items():
        fields = {m: mean(s[k][m] for s in estimates["starts"].values()) for m in out}
        assert_equal(fields, out)
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument(
        "--switches", action="store_true", help="Check the separate four-start relearning series"
    )
    a = p.parse_args()
    print(
        audit(
            read(a.archive),
            read(a.estimates),
            range(30680, 30684) if a.switches else range(30671, 30677),
        )
    )
