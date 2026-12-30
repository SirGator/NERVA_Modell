"""Separate changes in the visual choice from changes in motor memory after more practice."""

from statistics import mean

from sensory_organization.forecast_search import run
from sensory_organization.temporal import assess, build, inspect, simulate
from sensory_organization.trials import digest, targets

from .omission import joint
from .regulation import regulated

SEEDS = list(range(30671, 30677))
REVISION = "960cc7c21176487935b6edd7d7cd3e78d3415825"
# Incoming totals per cell in the three 128-contact plastic projections.
# Chosen near the initial observations after two full rounds on start 30670.
CAPS = {"gate": 1.075, "motor": 0.5, "prediction": 1.0}
GROUPS = ("gate", "motor", "prediction")


def condition(program, *, every=None, caps=CAPS, retrieval=None, frozen_after=None):
    if not program or set(program) - set("SNM"):
        raise ValueError("one symbol per block of 48 lessons")
    base = regulated()
    if every is not None:
        base["config"]["maintenance"] = {"every": every, "caps": caps.copy()}
    return base | {"program": program, "retrieval": retrieval, "frozen_after": frozen_after}


def designs():
    variants = {
        "first": condition("S"),
        "trained": condition("SS"),
        "frozen": condition("SSSS", frozen_after=96),
    }
    for program in ("SSS", "SSSS", "SSSSSS", "SSN", "SSM"):
        variants[program] = condition(program)
        variants[program + "-late"] = condition(program, retrieval=CAPS)
        variants[program + "-each"] = condition(program, every=1)
    variants["SSSS-12"] = condition("SSSS", every=12)
    variants["SSSS-48"] = condition("SSSS", every=48)
    for k in GROUPS:
        variants["SSS-only-" + k] = condition("SSS", retrieval={k: CAPS[k]})
        variants["SSS-save-" + k] = condition(
            "SSS", retrieval={h: CAPS[h] for h in GROUPS if h != k}
        )
    return variants


def job(seed, w, spec):
    curriculum = spec["program"]
    # S teaches the original visual rule. N exchanges the two meanings
    # without changing the order, stimuli or number of demonstrations.
    # M only exchanges the two motor addresses within each of two pairs.
    request = build(seed, w, spec | {"program": curriculum.replace("M", "S")})
    alternate = dict(zip(targets(seed, 0), targets(seed, 3), strict=True))
    for i, lesson in enumerate(request["lessons"]):
        if curriculum[i // 48] == "M" and lesson["effect"] is not None:
            lesson["effect"] = alternate[lesson["effect"]]
        lesson["frozen"] = spec["frozen_after"] is not None and i >= spec["frozen_after"]
    if spec["retrieval"] is not None:
        request["retrieval"] = spec["retrieval"]
    return request


def verify_caps(weights, caps, sources=None, questions=None):
    if not caps or set(caps) - {*GROUPS, "code", "question"}:
        raise ValueError("invalid contact limit")
    if len(weights) != 3:
        raise ValueError("missing learned pathway")
    for group, values in zip(GROUPS, weights, strict=True):
        if len(values) != 4096 or any(not 0.0000999 <= z <= 1 for z in values):
            raise ValueError("invalid learned weight")
        if group in caps and any(
            sum(values[i : i + 128]) > caps[group] + 1e-6 for i in range(0, 4096, 128)
        ):
            raise ValueError("unsatisfied local budget")
    if "question" in caps:
        for i in range(128):
            sums = [0.0, 0.0]
            for idx, k in enumerate((0, 2)):
                for j, w in enumerate(weights[k][i::128]):
                    sums[0 if questions is None else int(questions[idx][i][j])] += w
            if max(sums) > caps["question"] + 1e-6:
                raise ValueError("unsatisfied question output budget")
    if "code" in caps:
        for i in range(128):
            sums = [0.0, 0.0]
            for j, w in enumerate(weights[1][i::128]):
                sums[0 if sources is None else int(sources[i][j])] += w
            if max(sums) > caps["code"] + 1e-6:
                raise ValueError("unsatisfied motor output budget")


def check_boundary(report, step, caps, sources=None, questions=None):
    code_cells = 128 if sources is None else 256
    question_cells = 128 if questions is None else 256
    if (
        report["step"] != step
        or report["cells"]
        != 32 * len(caps)
        + (code_cells - 32) * ("code" in caps)
        + (question_cells - 32) * ("question" in caps)
        or not 0 <= report["limited"] <= report["cells"]
        or not report["limited"] <= report["changed"] <= 128 * report["limited"]
        or not 0 <= report["removed"] <= report["changed"]
        or bool(report["limited"]) != bool(report["removed"])
    ):
        raise ValueError("unexpected projection")


def verify_limits(request, data):
    sources = None
    inputs = None
    if dual := request["timed_visual"].get("dual"):
        from sensory_organization.visual_routes import questions, routes

        sources = routes(request["seed"], dual)
        inputs = questions(request["seed"], dual)
    maintenance = request["timed_visual"].get("maintenance")
    n = 5 if "onset" in request["timed_visual"].get("clock", {}) else 3
    if len(data["weights"]) != n:
        raise ValueError("unexpected projection count")
    if ("boundaries" in data) != bool(maintenance) or ("retrieval" in data) != (
        "retrieval" in request
    ):
        raise ValueError("missing or unexpected budget")
    count = len(request["lessons"])
    if maintenance:
        steps = [
            i
            for i, x in enumerate(request["lessons"], 1)
            if i % maintenance["every"] == 0 and not x["frozen"]
        ]
        for step, rep in zip(steps, data["boundaries"], strict=True):
            check_boundary(rep, step, maintenance["caps"], sources, inputs)
        if steps and steps[-1] == count:
            verify_caps(data["weights"][:3], maintenance["caps"], sources, inputs)
    if "retrieval" in request:
        extra = data["retrieval"]
        if extra["caps"] != request["retrieval"]:
            raise ValueError("wrong retrieval treatment")
        if extra["weights"][3:] != data["weights"][3:]:
            raise ValueError("budget changed the timing circuit")
        verify_caps(extra["weights"][:3], extra["caps"], sources, inputs)
        check_boundary(extra["boundary"], count, extra["caps"], sources, inputs)
        for group, orig, new in zip(GROUPS, data["weights"][:3], extra["weights"][:3], strict=True):
            if (
                group not in extra["caps"]
                and not (group == "motor" and "code" in extra["caps"])
                and not (group in ("gate", "prediction") and "question" in extra["caps"])
                and new != orig
            ):
                raise ValueError("non-targeted projection changed")
            if any(y > x for x, y in zip(orig, new, strict=True)):
                raise ValueError("a budget increased a weight")


def check(seed, spec, records):
    inputs = []
    result = []
    for w, row in zip(range(2), records, strict=True):
        request = job(seed, w, spec)
        if row["request"] != digest(request):
            raise ValueError("different sensory or motor sequence")
        data = row["response"]
        result.append(inspect(request, data))
        verify_limits(request, data)
        inputs.append((request["probes"], [(x["cue"], x["frames"]) for x in request["lessons"]]))
    if inputs[0] != inputs[1]:
        raise ValueError("visual inputs differ between meanings")
    return result, inputs[0][0]


def capture(binary, seed, spec):
    result = [simulate(binary, job(seed, w, spec)) for w in range(2)]
    check(seed, spec, result)
    return result


def swapped(values, seed):
    ports = targets(seed, 0)
    exchange = dict(zip(ports, targets(seed, 3), strict=True))

    def remap(cells):
        out = cells & ~(((1 << 32) - 1) << 608)
        for k, r in exchange.items():
            out |= ((cells >> (608 + 8 * k)) & 255) << (608 + 8 * r)
        return out

    return [[remap(m) for m in r] for r in values]


def metrics(seed, values, probes):
    s = assess(seed, values, probes)
    old = joint(seed, values, probes)
    different = swapped(values, seed)
    return {
        "seen": s["seen"]["full"],
        "pair": s["new"]["full"],
        "copy": s["new"]["exact"],
        "transfer": s["unfamiliar"]["exact"],
        "quiet": old["quiet"],
        "present": old["present"],
        "joint": old["full"],
        "internal": old["exact"],
        "reversed": joint(seed, values[::-1], probes)["full"],
        "remapped": joint(seed, different, probes)["full"],
    }


def describe(rows):
    results = {}
    for row in rows:
        meta = row["description"]
        n = meta["seed"]
        values, probes = check(n, meta["spec"], row["records"])
        results.setdefault(str(n), {})[meta["name"]] = metrics(n, values, probes)
    means = {
        k: {m: mean(s[k][m] for s in results.values()) for m in fields}
        for k, fields in next(iter(results.values())).items()
    }
    return {"starts": results, "means": means}


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check)
