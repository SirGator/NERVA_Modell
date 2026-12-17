"""Verify physical candidate attribution in replay of the known native motor prefixes."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from action_effect.active_blender.debian_viewport.parallax import prospective_choice as study
from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner


REFERENCE = "1bef02c78d717b2a2685122c1852e51b64c6a39aa8ca45865ef5790905690207"
ARMS = (("isolated", "learned"), ("isolated", "swapped"), ("pooled", "learned"), ("isolated", "frozen"))
PATHS = ("amount", "carry")
PORTS = (0, 1)
SILENT = {"forecast": [], "early": {"fast": [], "slow": []}, "routed_events": 0}
INVENTORY = ("cells", "contacts", "regions")


def simulate(binary, training, probes, reference):
    def replay(arm):
        mode, role = arm
        comparison = reference["arms"][role]
        with study.host(binary) as request:
            init = request({"op": "init", "ports": PORTS, "training": training["swapped" if role == "swapped" else "learned"],
                            "motor_readout": "balanced", "bank_fields": mode,
                            "control": "frozen" if role == "frozen" else "intact"})
            require(init["completed"] == comparison["init"]["completed"] == 24 and init["bank_fields"] == mode and
                    all(init[key] == comparison["init"][key] for key in ("training_changes", "training_observations")),
                    "the optional pathway changed the authoritative training record")
            rows = []
            for prefix, before in zip(probes, comparison["cases"], strict=True):
                normal = request({"op": "probe", **prefix})
                cut = request({"op": "probe", **prefix, "cut": True})
                singles = [request({"op": "probe", **prefix, "prepare_port": port}) for port in PORTS]
                require(all(row["completed"] == 24 for row in [normal, cut, *singles]),
                        "probe changed the authoritative sequence")
                joint = normal["proposal"].pop("banked_fields")
                severed = cut["proposal"].pop("banked_fields")
                require(normal["proposal"] == before["intact"] and cut["proposal"] == before["cut"] and
                        joint == severed, "the older motor path changed or produced the additional banks")
                alone = [row["proposal"]["banked_fields"] for row in singles]
                require([row["port"] for row in joint] == list(PORTS) and
                        all([slot["port"] for slot in read] == list(PORTS) for read in alone),
                        "the declared port order changed")
                for i, port in enumerate(PORTS):
                    view = singles[i]["proposal"]
                    require(all(view["prepared_us"][candidate] == (20_000 if candidate == port else None)
                                for candidate in range(4)), "individual preparation also drove another efference")
                    for kind in PATHS:
                        if mode == "isolated":
                            require(alone[i][i][kind] == joint[i][kind] and alone[i][1-i][kind] == SILENT,
                                    "joint preparation changed an isolated waveform or leaked into its inactive bank")
                        else:
                            require(joint[i][kind] == joint[1-i][kind] and
                                    alone[i][i][kind] == alone[i][1-i][kind],
                                    "the pooled graph did not produce identical traces in the two reported banks")
                        if role == "frozen":
                            require(joint[i][kind] == SILENT, "unlearned bank made a forecast")
                rows.append({"physical": before["physical"], "joint": joint, "single": alone, "motor": normal["proposal"]})
            state = request({"op": "status"})
            require(state["completed"] == 24 and not state["pending"], "diagnostic probe changed lifecycle state")
        return mode + "/" + role, {"init": init, "rows": rows}

    with ThreadPoolExecutor(max_workers=2) as pool:
        return dict(pool.map(replay, ARMS))


def compare(binary, source, confirmation, reference):
    training, probes, _, _ = study.prepare(source, confirmation)
    arms = simulate(binary, training, probes, reference)
    budgets = {tuple(run["init"][key] for key in INVENTORY) for run in arms.values()}
    require(len(budgets) == 1, "pooled or frozen anatomy differs from isolation")
    normal, swapped, pooled = [arms[arm]["rows"] for arm in ("isolated/learned", "isolated/swapped", "pooled/learned")]
    counts = {kind: {"active_matched": 0, "pooled_cross_talk": 0, "reassigned": 0} for kind in PATHS}
    for paired, crossed, shared in zip(normal, swapped, pooled, strict=True):
        for i in PORTS:
            for kind in PATHS:
                intact = paired["joint"][i][kind]
                counts[kind]["active_matched"] += bool(intact["forecast"])
                counts[kind]["pooled_cross_talk"] += bool(shared["single"][i][1-i][kind]["forecast"])
                counts[kind]["reassigned"] += bool(intact["forecast"] and intact == crossed["joint"][1-i][kind])
    return {"inventory": dict(zip(INVENTORY, budgets.pop(), strict=True)), "counts": counts, "arms": arms}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "confirmation", "reference", "binary", "output"):
        parser.add_argument(f"--{field}", type=Path, required=True)
    parser.add_argument("--binary-sha256", required=True)
    parser.add_argument("--verify-against", type=Path)
    args = parser.parse_args()
    pins = ((args.source, study.SOURCE_SHA), (args.confirmation, study.CONFIRMATION_SHA),
            (args.reference, REFERENCE), (args.binary, args.binary_sha256))
    require(not args.output.exists() and all(fingerprint(path) == digest for path, digest in pins),
            "unexpected native binary, capture provenance or existing destination")
    result = compare(args.binary.resolve(), runner.load(args.source), runner.load(args.confirmation),
                     runner.load(args.reference)) | {"inputs": [digest for _, digest in pins]}
    require(all(fingerprint(path) == digest for path, digest in pins), "inputs changed during replay")
    if args.verify_against:
        require(runner.encode(result) == runner.encode(runner.load(args.verify_against)),
                "candidate bank replay differs")
    runner.save(args.output, result)
    print(result["inventory"], result["counts"], flush=True)


if __name__ == "__main__":
    main()
