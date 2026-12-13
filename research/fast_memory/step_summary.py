"""Recompute the paired feedback control with the original model replies, offline."""
import argparse
from collections import Counter
import json
from pathlib import Path

from .evaluate import require, reference, summarize
from .local_reference import MODEL, OPTIONS
from .paths import SEEDS, ALPHABET, cases
from .step_reference import rollout


def usage(stats, reply):
    require(reply["model"] == MODEL and reply["done"], "incomplete response")
    stats["calls"] += 1
    stats["truncated"] += reply["done_reason"] != "stop"
    for key in ("total_duration", "prompt_eval_count", "eval_count"):
        stats[key] += reply[key]


def audit(work, direct):
    settings = json.loads((direct/"settings.json").read_text())
    require(settings["options"] == OPTIONS and settings["model"]["name"] == MODEL, "mismatched settings")
    model = settings["model"]["digest"]
    samples = {}
    stats = {k: Counter() for k in ("direct", "step")}
    for seed in SEEDS:
        samples[str(seed)] = {}
        for case in cases(seed):
            stem = f"{seed}-{case.condition}"
            original = json.loads((direct/(stem+".json")).read_text())
            usage(stats["direct"], original["metadata"])
            scores = reference(direct, case, model)

            def saved(t, prompt, n):
                row = json.loads((work/f"{stem}-{t}.json").read_text())
                schema = {"type": "array", "items": {"type": "string", "enum": list(ALPHABET)},
                          "minItems": n, "maxItems": n}
                require(row["request"] == dict(model=MODEL, prompt=prompt, format=schema, stream=False,
                                               options=OPTIONS, keep_alive="2m"), "changed step input")
                usage(stats["step"], row["reply"])
                return row["reply"]

            replay = rollout(case, saved)
            require(replay == json.loads((work/(stem+".json")).read_text()), "changed step response")
            stats["step"]["invalid"] += sum(not r["valid"] for r in replay["history"])
            scores["qwen_step"] = replay["scores"]
            samples[str(seed)][case.condition] = dict(scores=scores)
    return dict(model=model, totals=summarize(samples), usage=stats, samples=samples)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("reference", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.work, args.reference), allow_nan=False, indent=2))
