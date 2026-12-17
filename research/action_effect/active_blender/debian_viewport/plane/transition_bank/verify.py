"""External qualification of the signed physical bank and history-dependent collisions."""

import argparse
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import capture as c, export

FIELDS = {"coarse": 64, "stimuli": 640}
KINDS = ("move", "bound", "wait")


def coding(table, images):
    packets = [table[key] for key in images]
    return {"timed": len({tuple(map(tuple, values)) for values in packets}),
            "support": len({tuple(sorted({i for _, i in values})) for values in packets})}


def check_inputs(bundle):
    require(bundle["plan"] == fingerprint(c.HERE / "PLAN.md") and
            bundle["capture"] == fingerprint(Path(c.__file__)) and
            bundle["export"] == fingerprint(Path(export.__file__)) and
            bundle["reference"] == fingerprint(c.optics.ARCHIVE) and
            bundle["guest"]["sources"] == c.plane.sources() and
            bundle["encoding"] == c.optics.encoding_sources() and bundle["fine"] == c.optics.known.SENSOR,
            "changed study sources")
    pilot = runner.load(c.optics.ARCHIVE)
    require(all(pilot[k] == v for k, v in bundle["guest"].items()), "changed baseline")
    require(tuple(s["order"] for s in bundle["sessions"]) == c.ORDERS and
            bundle["orders"] == {order: c.route(order) for order in c.ORDERS}, "unexpected circuit")
    pairs = {(r["before"], r["after"]) for session in bundle["sessions"] for r in export.history(session)}
    effects = {tuple(e["pair"]): e for e in bundle["phasic"]}
    require(len(effects) == len(bundle["phasic"]) and set(effects) == pairs, "missing or duplicated effects")
    for effect in effects.values():
        for key in ("old", "pulse"):
            c.optics.packets(effect[key], 64)
    for name, count in FIELDS.items():
        require(set(bundle[name]) == set().union(*pairs), "missing or extra tonic input")
        for digest, code in bundle[name].items():
            require(len(bytes.fromhex(digest)) == 32, "invalid image hash")
            c.optics.packets(code, count)
    return effects


def one_lap(bundle, session, pixels, effects, views):
    first = export.audit(session)
    records, lookup, seen = [], {}, {c.CENTER}
    prior = None
    for row, obs in zip(export.history(session), pixels, strict=True):
        a, b = tuple(row["before_pose"]), tuple(row["after_pose"])
        x, y = a
        target_x, target_y = b
        key = row["key"]
        pair = row["before"], row["after"]
        effect = effects[pair]
        require(row["step"] == obs["step"] and effect["pixels"] == obs["changed_pixels"] and
                (obs["changed_pixels"] == 0) == (pair[0] == pair[1]) == (obs["max_channel"] == 0) and
                (obs["repeat_pixels"] == 0) == (pair[1] == first[b]) == (obs["repeat_channel"] == 0) and
                set(obs["marker_xy_px"]) == set(c.optics.MARKERS), "inconsistent external measurement")
        views[a].add(pair[0])
        views[b].add(pair[1])
        kind = "wait" if key == "wait" else "move" if a != b else "bound"
        movement = c.optics.optics_match(row, obs["marker_xy_px"])
        records.append({"order": session["order"], "step": row["step"], "key": key, "kind": kind,
                        "x": x, "y": y, "after_x": target_x, "after_y": target_y,
                        "display_us": row["display_us"], "changed_pixels": effect["pixels"],
                        "max_channel": obs["max_channel"], "revisit": int(b in seen),
                        "repeat_pixels": obs["repeat_pixels"], "repeat_channel": obs["repeat_channel"],
                        "optical": int(movement), **{f"{name}_{axis}": value
                            for name, offsets in obs["marker_xy_px"].items()
                            for axis, value in zip(("dx", "dy"), offsets, strict=True)},
                        "tonic8": len(bundle["coarse"][pair[0]]), "tonic32": len(bundle["stimuli"][pair[0]]),
                        "old": len(effect["old"]), "pulse": len(effect["pulse"])})
        lookup[a, key] = {"pair": pair, "prior": prior, "step": row["step"], "kind": kind}
        prior = key
        seen.add(b)
    require(len(lookup) == 125 and seen == set(c.POSES), "incomplete physical transitions")
    return records, lookup


def align(bundle, effects, lookups):
    aligned = []
    left, right = lookups
    for (x, y), key in sorted(left):
        a, b = left[(x, y), key], right[(x, y), key]
        p, q = a["pair"], b["pair"]
        record = {"x": x, "y": y, "key": key, "kind": a["kind"], "forward_step": a["step"],
                  "reverse_step": b["step"], "different_prior_key": int(a["prior"] != b["prior"]),
                  "before_rgb": int(p[0] == q[0]), "after_rgb": int(p[1] == q[1]),
                  "same_rgb": int(p == q)}
        for name, field in (("tonic8", "coarse"), ("tonic32", "stimuli")):
            table = bundle[field]
            record[name] = int(all(table[u] == table[v] for u, v in zip(p, q, strict=True)))
        for channel in ("old", "pulse"):
            record[channel] = int(effects[p][channel] == effects[q][channel])
        aligned.append(record)
    return aligned


def groups(records):
    output = {}
    for kind, size in zip(KINDS, (160, 40, 50), strict=True):
        rows = [r for r in records if r["kind"] == kind]
        require(len(rows) == size, "changed physical denominators")
        output[kind] = {"total": len(rows), "rgb_changed": sum(r["changed_pixels"] > 0 for r in rows),
                        "max_pixels": max(r["changed_pixels"] for r in rows),
                        "max_channel": max(r["max_channel"] for r in rows),
                        "matches": sum(r["optical"] for r in rows),
                        **{k: {"present": sum(r[k] > 0 for r in rows),
                               "range": [min(r[k] for r in rows), max(r[k] for r in rows)]}
                           for k in ("old", "pulse")}}
    return output


def evaluate(bundle):
    effects = check_inputs(bundle)
    records, lookups, views = [], [], defaultdict(set)
    for session, pixels in zip(bundle["sessions"], bundle["pixels"], strict=True):
        steps, lookup = one_lap(bundle, session, pixels, effects, views)
        records.extend(steps)
        lookups.append(lookup)
    paired = align(bundle, effects, lookups)
    poses = []
    for (x, y), images in sorted(views.items()):
        poses.append({"x": x, "y": y, "rgb": len(images),
                      **{f"{field}_{key}": value for field in FIELDS
                         for key, value in coding(bundle[field], images).items()}})
    stats = groups(records)
    stats.update({"poses": len(poses), "keys": sum(r["key"] != "wait" for r in records),
                  "distinct_images": len(bundle["coarse"]), "distinct_pairs": len(effects),
                  "revisits": sum(r["revisit"] for r in records),
                  "repeat_drift": sum(r["repeat_pixels"] > 0 for r in records),
                  "max_repeat_pixels": max(r["repeat_pixels"] for r in records),
                  "max_repeat_channel": max(r["repeat_channel"] for r in records),
                  "distinct_codes": {k: coding(bundle[k], bundle[k]) for k in FIELDS},
                  "stable_poses": {k: sum(row[k] == 1 for row in poses)
                                   for k in poses[0] if k not in ("x", "y")},
                  "matched": {k: {col: sum(r[col] for r in paired if r["kind"] == k)
                                  for col in ("different_prior_key", "same_rgb", "before_rgb", "after_rgb",
                                              "tonic8", "tonic32", "old", "pulse")} for k in KINDS}})
    stats["optical_gate"] = all(r["optical"] for r in records)
    stats["phasic_gate"] = all(bool(r["pulse"]) == (r["kind"] == "move") for r in records)
    stats["fixed_coarse_transitions"] = all(p["coarse_timed"] == 1 for p in poses) and all(
        r["pulse"] and r["tonic8"] for r in paired)
    return {"steps.csv": records, "comparisons.csv": paired, "poses.csv": poses}, stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    args = parser.parse_args()
    tables, summary = evaluate(runner.load(c.ARCHIVE))
    result = c.RESULTS / "summary.json"
    if args.command == "write":
        require(not result.exists(), "preserve existing results")
        runner.save(result, summary)
        for name, rows in tables.items():
            write(c.RESULTS / name, rows)
    require(runner.load(result) == summary, "changed analysis")
    with TemporaryDirectory() as work:
        for name, rows in tables.items():
            output = Path(work) / name
            write(output, rows)
            require(output.read_bytes() == (c.RESULTS / name).read_bytes(), "changed table")
    print(summary)


if __name__ == "__main__":
    main()
