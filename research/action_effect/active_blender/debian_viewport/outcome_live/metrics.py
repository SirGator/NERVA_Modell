"""Exterior scoring. No scores, positions, motion categories or RGB hashes enter learning."""

from baby0.vm import require

from . import capture, replay


def steps(session, pixels):
    replay.check(session)
    seed, arm = session["seed"], session["arm"]
    native = arm != "uniform"
    acquired = {(0, -1), (-1, 0)} if session["scene"] == "pilot" else set()
    known, history, prior = {0}, [], None
    for i, (row, obs) in enumerate(zip(session["rows"], pixels, strict=True), 1):
        a, b = row["before_pose"], row["after_pose"]
        key = row["key"]
        moved, wait = a != b, key == "wait"
        blocked = not moved and not wait
        repeated = blocked and prior and prior["blocked"] and prior["key"] == key
        returned = moved and prior and prior["before_pose"] == b and prior["moved"]
        record = {"seed": seed, "scene": session["scene"], "arm": arm, "free": i, "step": row["step"],
                  "before_pose": a, "after_pose": b, "key": key,
                  "moved": int(moved), "wait": int(wait), "blocked": int(blocked),
                  "repeat_blocked": int(bool(repeated)), "returned": int(bool(returned)),
                  "new_edge": int(moved and (a, b) not in acquired), "revisit": int(b in known),
                  "optical_match": int(replay.physical.check_movement(row, obs)),
                  "cyan_dx_px": obs["marker_dx_px"][0], "amber_dx_px": obs["marker_dx_px"][1],
                  "pixels": row["pixels"], "channel": obs["max_channel_step"],
                  "repeat_pixels": obs["different_pixels_from_first_view"],
                  "repeat_channel": obs["max_channel_from_first_view"],
                  "tonic": len(row["tonic"]), "pulses": len(row["pulse"]),
                  "elapsed_us": row["elapsed_us"], "display_us": row["display_us"]}
        if native:
            proposal = row["proposal"]
            trace = proposal["outcome"]
            receipt = row["receipt"]
            before, after = trace["weights"], receipt["outcome_weights"]
            require(len(before) == len(after) == 2, "wrong local memory width")
            record.update(weights_left=after[0], weights_right=after[1], brake=int(bool(trace["brake"])),
                          motor_trace_changed=int(before != after), changes=receipt["changes"],
                          quorum_left_us=proposal["quorum_us"][0], quorum_right_us=proposal["quorum_us"][1])
        if moved:
            acquired.add((a, b))
        known.add(b)
        history.append(record)
        prior = record
    return history


def summarize(records, session):
    positions = {r["after_pose"] for r in records} | {records[0]["before_pose"]}
    edges = {(r["before_pose"], r["after_pose"]) for r in records if r["moved"]}
    stats = {"seed": session["seed"], "scene": session["scene"], "arm": session["arm"],
             "first": records[0]["free"], "last": records[-1]["free"], "n": len(records),
             "views": len(positions), "edges": len(edges), "new_edges": sum(r["new_edge"] for r in records),
             **{k: sum(r[k] for r in records) for k in ("moved", "blocked", "repeat_blocked", "wait", "returned")},
             "left": sum(r["key"] == "left" for r in records), "right": sum(r["key"] == "right" for r in records),
             "moving_pulses": sum(r["moved"] and r["pulses"] > 0 for r in records),
             "static_pulses": sum(not r["moved"] and r["pulses"] > 0 for r in records),
             "static_pixels": sum(not r["moved"] and r["pixels"] > 0 for r in records),
             "elapsed_us": sum(r["elapsed_us"] for r in records), "display_us": sum(r["display_us"] for r in records)}
    require(stats["n"] == stats["moved"] + stats["blocked"] + stats["wait"], "denominator mismatch")
    if session["arm"] != "uniform":
        stats.update({k: sum(r[k] for r in records) for k in ("brake", "motor_trace_changed", "changes")})
        if len(records) == capture.FREE:
            stats["practice_changes"] = sum(r["changes"] for r in session["practice"])
    return stats


def divergence(active, cut):
    """Descriptive examination of the first divergent decision after a matched prefix."""
    require(active["practice"] == cut["practice"], "exposure differed between intact and cut")
    for a, b in zip(active["rows"], cut["rows"], strict=True):
        if a["key"] != b["key"]:
            return {"free": a["step"] - capture.live.WARM, "intact": a["key"], "cut": b["key"],
                    "same_tonic": a["tonic"] == b["tonic"], "same_before_rgb": a["before"] == b["before"],
                    "same_outcome": a["proposal"]["outcome"] == b["proposal"]["outcome"],
                    "brake": a["proposal"]["outcome"]["brake"],
                    "quorums": [a["proposal"]["quorum_us"], b["proposal"]["quorum_us"]]}
        if any(a[k] != b[k] for k in ("tonic", "pulse", "receipt")):
            return {"unmatched_prefix_at": a["step"] - capture.live.WARM}
    return None


def evaluate(bundle, observations):
    sessions = bundle["sessions"]
    require(bundle["binary"] == capture.BINARY and bundle["sources"] == capture.sources(), "modified acquisition")
    require(tuple((s["seed"], s["arm"]) for s in sessions) == capture.CASES, "wrong paired sessions")
    all_steps, scores, halves, diverged = [], {}, [], {}
    for session, pixels in zip(sessions, observations, strict=True):
        records = steps(session, pixels)
        all_steps.extend(records)
        scores[session["seed"], session["arm"]] = summarize(records, session)
        halves.extend(summarize(records[offset:offset + 16], session) for offset in (0, 16))
    detail = {}
    keyed = {(s["seed"], s["arm"]): s for s in sessions}
    for seed, scene in capture.FAMILIES.items():
        starts = {keyed[seed, arm]["camera_positions"]["0"] for arm in capture.ARMS}
        diverged[scene] = divergence(keyed[seed, "intact"], keyed[seed, "cut"])
        active, cut, frozen, uniform = (scores[seed, a] for a in capture.ARMS)
        detail[scene] = {"start_hashes": len(starts),
                         "adaptation": active["repeat_blocked"] < cut["repeat_blocked"]
                         and active["moved"] >= cut["moved"],
                         "exploration": all(active["new_edges"] > control["new_edges"] and
                                            active["moved"] >= control["moved"] for control in (frozen, uniform))}
    summary = {"guests": len(sessions), "free": len(all_steps),
               "native_free": sum(r["arm"] != "uniform" for r in all_steps),
               "practice": sum(len(s["practice"]) for s in sessions),
               "optical_match": sum(r["optical_match"] for r in all_steps),
               "keys": sum(1 - r["wait"] for r in all_steps), "moves": sum(r["moved"] for r in all_steps),
               "revisits": sum(r["revisit"] for r in all_steps),
               "repeat_drift": sum(r["repeat_pixels"] > 0 for r in all_steps),
               "max_repeat_channel": max(r["repeat_channel"] for r in all_steps),
               "per_scene": detail, "first_divergence": diverged,
               **{k: all(s[k] for s in detail.values()) for k in ("adaptation", "exploration")}}
    summary["technical"] = (summary["free"], summary["native_free"], summary["practice"],
                            summary["optical_match"]) == (256, 192, 96, 256)
    return {"steps.csv": all_steps, "sessions.csv": list(scores.values()), "halves.csv": halves}, summary
