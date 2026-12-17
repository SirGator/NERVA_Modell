"""Check whether an actual previous motion resolves a static sensor collision."""

import json

from baby0.vm import require
from neural_scaling import runner

from . import sensor


def compare(bundle):
    rows = {(r["scene"], r["condition"], r["pose"], r["key"]): r for r in bundle["rows"]}
    paired = []
    for mode in sensor.CONDITIONS:
        for key in ("left", "right"):
            previous_pose = -sensor.ACTIONS[key]
            previous = [rows[scene, mode, previous_pose, key] for scene in sensor.SCENES]
            following = [rows[scene, mode, 0, key] for scene in sensor.SCENES]
            require(all(p["after_sha256"] == f["before_sha256"] for p, f in zip(previous, following, strict=True)),
                    "camera history does not end at the prediction origin")
            past_effect = sensor.compare(*previous)
            future_effect = sensor.compare(*following)
            require(future_effect["same_tonic"], "central scene does not have the same current code")
            paired.append({"condition": mode, "arrival_action": key, "candidate_action": key,
                           "same_current_rgb": following[0]["before_sha256"] == following[1]["before_sha256"],
                           "same_current_tonic": future_effect["same_tonic"],
                           "previous_effect_same_carriers": past_effect["same_effect_carriers"],
                           "previous_effect_same_timed": past_effect["same_timed_effect"],
                           "previous_effect_exclusive_carriers": past_effect["exclusive_carriers"],
                           "next_effect_same_carriers": future_effect["same_effect_carriers"],
                           "next_effect_exclusive_carriers": future_effect["exclusive_carriers"]})
    return paired


if __name__ == "__main__":
    print(json.dumps(compare(runner.load(sensor.ARCHIVE)), indent=2))
