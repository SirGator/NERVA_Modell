"""Use the four real initial screens for a frozen counterfactual on a CPU save."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import tempfile

from . import delayed, delay_pixels, journal


BINARY = Path(__file__).resolve().parents[1] / "target/release/examples/motor_mass"


def audit(branches, binary):
    images = delay_pixels.audit(branches)
    parent = Path(journal.validated(branches[0])["parent"])
    meta = journal.validated(parent)
    checkpoint = parent / "model.nvm"
    checksum = journal.fingerprint(binary)
    with tempfile.TemporaryDirectory() as work:
        plan = dict(settings=meta["config"], checkpoint=str(checkpoint),
                    stimuli=delayed.stimuli(branches, Path(work)), pending=images["pending"],
                    horizon=delay_pixels.LOOK)
        data = json.loads(subprocess.check_output([binary], text=True, input=journal.compact(plan)))
    if (checksum != journal.fingerprint(binary)
            or images["source_checkpoint"] != journal.fingerprint(checkpoint)):
        raise ValueError("binary or saved state changed")
    if (set(data) != {"intact", "sham", "initial", "rescaled", "uniform"}
            or not data["intact"]["valid"] or data["intact"] != data["sham"]):
        raise ValueError("missing intervention or failed sham")
    for arm, result in data.items():
        if not result["valid"]:
            continue
        if set(result["targets"]) != {"a", "d"}:
            raise ValueError("expected both motor cells")
        for row in result["targets"].values():
            ref = row["prior_mass"] if arm in ("intact", "sham") else row["initial_mass"]
            if not math.isclose(row["mass"], ref, rel_tol=1e-6) or row["total"] != 102:
                raise ValueError("contact count or restored mass differs")
            if arm != "initial" and row["positive"] != row["prior_positive"]:
                raise ValueError("number of positive contacts changed")
        result["score"] = delayed.readings(result["responses"])
    return dict(binary=checksum, checkpoint=images["source_checkpoint"], pending=images["pending"],
                journals=images["journals"], arms=data)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("branches", type=Path, nargs=4)
    p.add_argument("--binary", type=Path, default=BINARY)
    args = p.parse_args()
    print(json.dumps(audit(args.branches, args.binary), indent=2, allow_nan=False))
