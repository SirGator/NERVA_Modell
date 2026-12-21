from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from ..adaptive_layout_live import study as live

binary = Path("target/release/nerva-contextual-motor").resolve(strict=True)
refs = live.room.reference()

def screen(case):
    seed, swapped = case
    letter = "a"
    seq = []
    with TemporaryDirectory() as work, live.host_process(binary, Path(work), "screen") as host:
        live.ask(host, "init", seed=seed, mode="local", motor_groups=live.groups(seed))
        tonic = refs["pattern", letter, "wait"]["tonic"]
        for _ in range(16):
            action = live.ask(host, "propose", tonic=tonic)["action"]
            out = refs["pattern", letter, live.mapped(action, swapped)]
            receipt = live.ask(host, "feedback", motor=action, pulses=out["feedback"])
            seq.append([action, bool(receipt["observations"]), out["pixels"] > 0])
            if receipt["observations"]:
                break
    return [seed, swapped, seq]

if __name__ == "__main__":
    import json
    jobs = product(range(94600, 94664), (False, True))
    with ThreadPoolExecutor(max_workers=12) as pool:
        for record in pool.map(screen, jobs):
            print(json.dumps(record), flush=True)
