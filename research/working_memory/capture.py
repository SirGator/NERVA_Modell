"""Run a fixed stream with no keyboard feedback through a private H100 process."""

import argparse
from contextlib import contextmanager
import json
import resource
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from .stimuli import Display, digest, read, require


def resources(n):
    if n < 100_000_000:
        return
    path = next(
        r[3:] for r in Path("/proc/self/cgroup").read_text().splitlines() if r.startswith("0::")
    )
    group = Path("/sys/fs/cgroup") / path.lstrip("/")
    limit = (group / "memory.max").read_text().strip()
    swap = (group / "memory.swap.max").read_text().strip()
    free = (
        int(
            next(
                line.split()[1]
                for line in Path("/proc/meminfo").read_text().splitlines()
                if line.startswith("MemAvailable:")
            )
        )
        * 1024
    )
    require(
        limit != "max"
        and 5 * (1 << 30) <= int(limit) <= 8 * (1 << 30)
        and swap == "0"
        and free >= 10 * (1 << 30),
        "large run requires free RAM and bounded group",
    )
    print("limits", limit, swap, free, file=sys.stderr, flush=True)


def validate(result, n, tick):
    require(
        result["neurons"] == n + 260
        and result["start"] == tick * 10000 + 1
        and result["end"] == (tick + 4) * 10000
        and len(result["bins"]) == 4,
        "incomplete core result",
    )
    for item in result["bins"]:
        require(not any(item["copy"]), "unexpected feedback")
        require(len(item["core"]) == 8 and sum(item["core"]) <= n, "impossible population count")
        if "population" in item:
            require(
                len(item["population"]) == len(item["receptors"]) == 256
                and sum(item["population"]) == sum(item["core"])
                and sum(item["receptors"]) == item["visual"],
                "inconsistent projection",
            )


@contextmanager
def process(binary, n, seed, policy=None, load=None, save=None, refocus=None):
    resources(n)
    args = [str(binary.resolve()), str(n), str(seed), str(load or "-"), str(save or "-")]
    if policy is not None:
        args.append(str(policy.resolve()))
    with tempfile.TemporaryDirectory() as work:
        frame = Path(work) / "window.ppm"
        cmd = json.dumps(dict(frame=str(frame), feedback=[])) + "\n"
        with subprocess.Popen(
            args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1
        ) as proc:
            try:
                head = json.loads(proc.stdout.readline())
                tick = head["tick"]
                probe_tick = 0
                require(head["n"] == n and head["seed"] == seed, "wrong core")

                def step(data):
                    nonlocal tick, probe_tick
                    frame.write_bytes(data)
                    proc.stdin.write(cmd)
                    proc.stdin.flush()
                    line = proc.stdout.readline()
                    require(line, "core exited without response")
                    result = json.loads(line)
                    if result == {"refocus": True}:
                        require(refocus is not None, "second camera unavailable")
                        image = refocus(data)
                        frame.write_bytes(image)
                        proc.stdin.write(cmd)
                        proc.stdin.flush()
                        result = json.loads(proc.stdout.readline())
                        validate(result["probe"], n, probe_tick)
                        result["probe"]["image"] = digest(image)
                        probe_tick += 4
                    else:
                        require("probe" not in result, "unsolicited second view")
                    validate(result, n, tick)
                    tick += 4
                    return result

                yield step
                proc.stdin.close()
                require(
                    proc.stdout.read() == "" and proc.wait() == 0,
                    "unexpected output after last image",
                )
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait()


def stream(binary, plan, out, policy=None):
    spec = read(plan)
    draw = Display(spec["font"])
    tmp = out.with_suffix(".part")
    require(not out.exists() and not tmp.exists(), "refusing to overwrite measurements")
    n = spec["n"]
    start = time.monotonic()
    with tmp.open("x") as f, process(binary, n, spec["core"], policy) as step:
        for i, args in enumerate(spec["frames"], 1):
            ppm = draw.render(*args)
            row = step(ppm)
            row["image"] = digest(ppm)
            require(all("population" in item for item in row["bins"]), "missing observer")
            print(json.dumps(row, separators=(",", ":")), file=f)
            if i % (20 if n == 100_000_000 else 250) == 0 or i == len(spec["frames"]):
                f.flush()
                print(i, len(spec["frames"]), round(time.monotonic() - start, 1), flush=True)
    tmp.rename(out)
    stats = resource.getrusage(resource.RUSAGE_CHILDREN)
    print("Maximum resident KiB", stats.ru_maxrss, flush=True)
    print("Elapsed seconds", round(time.monotonic() - start, 3), flush=True)


def canonical(row):
    return {
        **row,
        "bins": [
            {k: v for k, v in frame.items() if k not in ("us", "receptors", "population")}
            for frame in row["bins"]
        ],
    }


def audit(baseline, observer, plan, out, policy=None):
    spec = read(plan)
    n = spec["n"]
    core = spec["core"]
    display = Display(spec["font"])
    rows = []
    for name, binary, rule in (("reference", baseline, None), ("observation", observer, policy)):
        path = out / (name + ".state")
        with process(binary, n, core, rule, save=path) as step:
            results = [step(display.render(*args)) for args in spec["frames"]]
        values = [canonical(row) for row in results]
        for row in values:
            row.pop("response", None)
        rows.append(values)
        print(name, len(values), digest(path.read_bytes()), flush=True)
    require(rows[0] == rows[1], "modified core output")
    require(
        (out / "reference.state").read_bytes() == (out / "observation.state").read_bytes(),
        "different core states",
    )
    require(sum(sum(frame["core"]) for row in rows[0] for frame in row["bins"]) > 0, "all silent")
    print("identical", len(rows[0]), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="action", required=True)
    for fn, fields in ((stream, "binary plan out"), (audit, "baseline observer plan out")):
        s = subs.add_parser(fn.__name__)
        for field in fields.split():
            s.add_argument(field, type=Path)
        s.add_argument("--policy", type=Path)
    opt = vars(p.parse_args())
    {f.__name__: f for f in (stream, audit)}[opt.pop("action")](**opt)
