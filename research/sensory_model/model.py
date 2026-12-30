"""An offline pair of native NERVA circuits. Only physical measurements cross the boundary."""

import json
import os
import subprocess
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from sensory_organization.alignment import config
from sensory_organization.competition import gated
from sensory_organization.temporal import choose, inspect, pack
from sensory_organization.trials import encode

FORMAT = 1
FIELD = "field.nerva"
VISUAL = "selection.nerva"
META = "model.json"


def executable():
    target = Path(os.environ.get("CARGO_TARGET_DIR", "target"))
    return Path(
        os.environ.get("NERVA_SENSORY_BINARY", target / "release/examples/sensory_organization")
    )


def compute(binary, mode, request, *, load=None, save=None):
    if not binary.is_file():
        raise ValueError(
            f"{binary} fehlt. In research zuerst cargo build --locked --release --example sensory_organization ausführen."
        )
    args = [binary.resolve(), mode]
    if load is not None:
        args.extend(("--load", load))
    if save is not None:
        args.extend(("--save", save))
    raw = subprocess.run(args, input=encode(request) + b"\n", capture_output=True, check=False)
    if raw.returncode:
        raise ValueError(
            raw.stderr.decode(errors="replace").strip()
            or f"Simulation abgebrochen ({raw.returncode})"
        )
    return json.loads(raw.stdout)


def field(exposure, tests):
    return {
        "width": 1280,
        "height": 800,
        "settings": config(0.1)["settings"],
        "exposure": exposure,
        "tests": tests,
    }


def selection(seed, lessons, tests):
    settings = gated(threshold=1.08, span=0.08, inhibition=0.75)["config"]
    return {"seed": seed, "timed_visual": settings, "lessons": lessons, "probes": tests}


def validate(items, train):
    if not isinstance(items, list) or not items:
        raise ValueError("Erwartet wird eine nichtleere Liste von Bildfolgen.")
    for case in items:
        if not isinstance(case, dict) or set(case) != (
            {"frames", "effect"} if train else {"frames"}
        ):
            raise ValueError("Nur Übungen haben ein Feld effect.")
        if (
            train
            and case["effect"] is not None
            and not (type(case["effect"]) is int and 0 <= case["effect"] < 4)
        ):
            raise ValueError("Das Übungsziel muss null oder ein Ausgang von 0 bis 3 sein.")
        if not isinstance(case["frames"], list):
            raise TypeError("frames muss eine Liste sein.")
        previous = -1
        for frame in case["frames"]:
            if (
                not isinstance(frame, dict)
                or set(frame) != {"at", "changes"}
                or type(frame["at"]) is not int
                or not previous < frame["at"] <= (6199 if train else 10000)
                or not isinstance(frame["changes"], list)
            ):
                raise ValueError(
                    "Bilder brauchen steigende Zeitpunkte in µs und vorzeichenbehaftete Pixeländerungen."
                )
            previous = frame["at"]


def transduce(binary, path, items, train=False):
    """Deduplicate identical changes. Every distinct frame is a fresh frozen probe."""
    validate(items, train)
    images = []
    index = {}
    streams = []
    for case in items:
        schedule = []
        for f in case["frames"]:
            key = encode(f["changes"])
            if key not in index:
                index[key] = len(images)
                images.append(f["changes"])
            schedule.append((f["at"], index[key]))
        streams.append(schedule)
    response = compute(binary, "--foreground", field([], images + [[]]), load=path)
    samples = response["tests"]
    if (
        len(samples) != len(images) + 1
        or any(samples[-1].values())
        or any(t["changes"] for t in samples)
    ):
        raise ValueError("Unerwartete Aktivität in der eingefrorenen Vorstufe.")
    trials = []
    for case, timeline in zip(items, streams, strict=True):
        trial = {"cue": [], "frames": []}
        for t, i in timeline:
            cue = samples[i]["cue"]
            if t == 0:
                trial["cue"] = cue
            elif cue:
                trial["frames"].append({"at": t, "cue": cue})
        if train:
            trial["effect"] = case["effect"]
        trials.append(trial)
    return trials


def decode(cells):
    port = choose(cells)
    return {
        "motor": port if port >= 0 else None,
        "state": {-2: "silent", -1: "tie"}.get(port, "active"),
        "votes": [(cells >> (608 + 8 * j) & 255).bit_count() for j in range(4)],
        "electrodes": [i for i in range(128) if cells & (1 << (480 + i))],
    }


def fingerprint(path):
    return sha256(path.read_bytes()).hexdigest()


@dataclass(frozen=True)
class Model:
    folder: Path
    seed: int
    binary: Path

    @classmethod
    def load(cls, folder, binary):
        meta = json.loads((folder / META).read_bytes())
        if (
            not isinstance(meta, dict)
            or set(meta) != {"format", "seed", "files"}
            or type(meta["format"]) is not int
            or meta["format"] != FORMAT
            or type(meta["seed"]) is not int
        ):
            raise ValueError("Unbekannter Modellstand.")
        if meta["files"] != {f: fingerprint(folder / f) for f in (FIELD, VISUAL)}:
            raise ValueError("Dateien gehören nicht zum gespeicherten Stand.")
        return cls(folder, meta["seed"], binary)

    @classmethod
    def fit(cls, binary, folder, seed, items, exposure, *, parent=None):
        """Fit both parts or resume only selection, carrying over the learned sensor."""
        validate(items, True)
        if folder.exists():
            raise ValueError(
                f"{folder} existiert bereits. Der ursprüngliche Stand bleibt erhalten."
            )
        if parent and (seed != parent.seed or exposure):
            raise ValueError("Beim Weiterlernen bleiben Netzstart und Vorstufe erhalten.")
        folder.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=folder.parent) as tmp:
            work = Path(tmp)
            if parent:
                (work / FIELD).write_bytes((parent.folder / FIELD).read_bytes())
            else:
                compute(binary, "--foreground", field(exposure, []), save=work / FIELD)
            lessons = transduce(binary, work / FIELD, items, True)
            request = selection(seed, lessons, [{"cue": []}])
            result = compute(
                binary,
                "--timed-visual",
                request,
                load=parent.folder / VISUAL if parent else None,
                save=work / VISUAL,
            )
            inspect(request, pack(result))
            tag = {
                "format": FORMAT,
                "seed": seed,
                "files": {f: fingerprint(work / f) for f in (FIELD, VISUAL)},
            }
            # Publish the manifest last. Never replace a previous run.
            (work / META).write_bytes(encode(tag) + b"\n")
            folder.mkdir(mode=0o700)
            for f in (FIELD, VISUAL, META):
                (work / f).rename(folder / f)
        return cls.load(folder, binary)

    def predict(self, items):
        probes = transduce(self.binary, self.folder / FIELD, items)
        request = selection(self.seed, [], probes + [{"cue": []}])
        result = compute(self.binary, "--timed-visual", request, load=self.folder / VISUAL)
        patterns = inspect(request, pack(result))
        return [decode(cells) for cells in patterns[:-1]]
