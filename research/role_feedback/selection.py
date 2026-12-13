"""Choose on development only. Save outcomes at every threshold, including the silent route."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, save
from corroboration.evaluate import read as load, write
from .circuit import collect, respond, request, route, OPTIONS, GAINS, HOLDS
from .corpus import sample


def matches(line, answer, truth, names):
    y, z = truth[line.key]
    i, spans = answer
    return i is not None and names[i] == y and list(map(tuple, spans)) == z


def priority(row):
    return -row["full"], row["changes"], row["gain"], row["hold"]


def select(binary, lines, bundle, truth, names, options=OPTIONS):
    check(options[0] == "silent", "missing silent route")
    base = [matches(q, a, truth, names) for q, a in zip(lines, bundle["first"], strict=True)]
    second = [matches(q, a, truth, names) for q, a in zip(lines, bundle["second"], strict=True)]
    grid = {}
    silent = dict(gain=0, hold=0, changes=0, won=0, lost=0, full=sum(base))
    selected = {"silent": silent}
    for view in options[1:]:
        requests = [request(bundle, view, g, h) for g in GAINS for h in HOLDS]
        outputs = respond(binary, requests)
        results = []
        for req, bits in zip(requests, outputs, strict=True):
            flags = [b if on else a for a, b, on in zip(base, second, bits, strict=True)]
            won = sum(f and not init for f, init in zip(flags, base))
            lost = sum(init and not f for f, init in zip(flags, base))
            check(won - lost == sum(flags) - sum(base), "imbalance")
            results.append(
                dict(
                    gain=req["gain"],
                    hold=req["hold"],
                    changes=sum(bits),
                    won=won,
                    lost=lost,
                    full=sum(flags),
                )
            )
        grid[view] = results
        selected[view] = min(results, key=priority)
    deployed = min(
        options, key=lambda k: (-selected[k]["full"], selected[k]["changes"], options.index(k))
    )
    return dict(
        models=bundle["models"],
        inputs=bundle["inputs"],
        size=len(lines),
        selected=selected,
        grid=grid,
        deployed=deployed,
    )


def compute(binary, bundle, policy):
    check(policy["models"] == bundle["models"], "incompatible policy")
    chosen = policy["selected"]
    settings = {
        k: (k if k != "silent" else "typed", v["gain"], v["hold"]) for k, v in chosen.items()
    }
    for key in ("other", "neutral", "renamed", "shuffled", "stable"):
        settings[key + "_matched"] = (key, chosen["typed"]["gain"], chosen["typed"]["hold"])
    settings["fixed"] = ("typed", 8, 0)
    settings["other_fixed"] = ("other", 8, 0)
    jobs = [request(bundle, *args) for args in settings.values()]
    bits = dict(zip(settings, respond(binary, jobs), strict=True))
    check(not any(bits["silent"]), "silent relay fired")
    check(
        bits["stable_matched"]
        == [x and y for x, y in zip(bits["typed"], bits["other_matched"], strict=True)],
        "unexpected stability condition",
    )
    answers = {k: route(bundle, b) for k, b in bits.items()}
    answers["keep_roles"] = route(bundle, bits["typed"], False)
    answers["deployed"] = answers[policy["deployed"]]
    return dict(
        answers=answers,
        bits=bits,
        settings=settings,
        inputs=bundle["inputs"],
        models=bundle["models"],
        deployed=policy["deployed"],
    )


def run(binary, data, models, out, selection):
    info = load(models / "readers.json")
    check(info["corpus"] == ("mtop" if data.is_file() else "massive"), "corpus mismatch")
    dev = selection is None
    lines, truth, _ = sample(data, "eval" if dev else "test", dev)
    bundle = collect(binary, models, lines)
    save(out / "voltages.json.gz", bundle)
    if dev:
        policy = select(binary, lines, bundle, truth, info["intents"])
        write(out / "policy.json", policy)
        print(policy["deployed"], policy["selected"])
    else:
        check(truth is None, "test access")
        policy = load(selection / "policy.json")
        doc = compute(binary, bundle, policy)
        save(out / "answers.json.gz", doc)
        print("sealed", len(lines), {k: sum(v) for k, v in doc["bits"].items()})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "models", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--selection", type=Path)
    run(**vars(p.parse_args()))
