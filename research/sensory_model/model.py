"""An offline pair of native NERVA circuits. Only physical measurements cross the boundary."""

import json
import os
import subprocess
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from sensory_organization.alignment import config
from sensory_organization.competition import gated
from sensory_organization.temporal import choose, inspect, pack, readout
from sensory_organization.trials import encode

from .fragments import challenge
from .questions import PROFILES
from .questions import configure as configure_questions
from .retina import DUAL, LEVELS, RETINAS, configure, layout
from .timing_tissue import PROBES, TimingTissue, check_probe
from .timing_tissue import exposure as flash

FORMAT = 1
REGULATED_FORMAT = 2
CONTINUOUS_FORMAT = 3
SELECTIVE_FORMAT = 4
BUFFERED_FORMAT = 5
BUFFERED_SELECTIVE_FORMAT = 6
FRAGMENTED_FORMAT = 7
FRAGMENTED_SELECTIVE_FORMAT = 8
RETINAL_FORMAT = 9
QUESTION_FORMAT = 10
REGIONAL_FORMAT = 11
FULL_CUE_FORMAT = 12
FULL_CUE_SELECTIVE_FORMAT = 13
TISSUE_FORMAT = 14
FEATURES = {
    FORMAT: (),
    REGULATED_FORMAT: ("regulator",),
    CONTINUOUS_FORMAT: ("regulator", "continuous"),
    SELECTIVE_FORMAT: ("regulator", "continuous", "selective"),
    BUFFERED_FORMAT: ("regulator", "continuous", "buffered"),
    BUFFERED_SELECTIVE_FORMAT: ("regulator", "continuous", "selective", "buffered"),
    FRAGMENTED_FORMAT: ("regulator", "continuous", "buffered", "fragmented"),
    FRAGMENTED_SELECTIVE_FORMAT: ("regulator", "continuous", "selective", "buffered", "fragmented"),
    FULL_CUE_FORMAT: ("regulator", "continuous", "buffered", "fragmented", "full_cue"),
    FULL_CUE_SELECTIVE_FORMAT: (
        "regulator",
        "continuous",
        "selective",
        "buffered",
        "fragmented",
        "full_cue",
    ),
}
FORMATS = {frozenset(flags): tag for tag, flags in FEATURES.items()}
BUFFER = {"threshold": 12.0, "drive": 0.4, "pulse": 0.87, "cancel": 0.87, "integration": 800.0}
FRAGMENT_BUFFER = BUFFER | {
    "threshold": 13.0,
    "trigger_tau": 400.0,
    "integration": 1000.0,
    "hold_refractory": 100,
}
CODE_LIMIT = 0.05
PLASTIC_INPUTS = {"gate": 1.075, "motor": 0.5, "prediction": 1.0}
REGULATOR = {
    "low": 0.26,
    "high": 0.54,
    "threshold": 0.5,
    "veto": 1.2,
    "primer": 2.4,
    "collateral": 4.5,
    "delay": 50,
    "opposite": True,
    "learn": True,
}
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


def field(exposure, tests, *, retina=None, regional=False):
    settings = config(0.1)["settings"]
    if regional:
        settings["regions"] = {"width": 4, "radius": 1, "minimum": 8, "mode": "local"}
    if retina is not None:
        configure(settings, retina)
    return {
        "width": 1280,
        "height": 800,
        "settings": settings,
        "exposure": exposure,
        "tests": tests,
    }


def selection(
    seed,
    lessons,
    tests,
    regulator=False,
    continuous=False,
    selective=False,
    buffered=False,
    fragmented=False,
    retina=None,
    question_memory=None,
    full_cue=False,
    timing_tissue=None,
):
    settings = gated(threshold=1.08, span=0.08, inhibition=0.75)["config"]
    if timing_tissue is not None:
        if full_cue:
            raise ValueError("Nur eine Hemmschaltung der Zeitregion wählen.")
        if not isinstance(timing_tissue, TimingTissue):
            timing_tissue = TimingTissue.read(timing_tissue)
    fragmented = fragmented or full_cue or timing_tissue is not None
    buffered = buffered or fragmented
    continuous = (
        continuous or selective or buffered or retina is not None or question_memory is not None
    )
    if retina is not None:
        settings["low"], settings["high"] = LEVELS[layout(retina)]
    if retina in DUAL:
        settings["dual"] = {"routing": "segregated", "reverse": True}
    if regulator or continuous:
        settings["regulator"] = REGULATOR.copy()
    if continuous:
        settings["regulator"]["practice"] = {"strength": 0.44, "delay": 7400}
        settings["support"] = 0.92
        settings["maintenance"] = {"every": 1, "caps": PLASTIC_INPUTS.copy()}
    if question_memory is not None:
        configure_questions(settings, question_memory)
    if buffered:
        settings["clock"] = (FRAGMENT_BUFFER if fragmented else BUFFER).copy()
        if full_cue or timing_tissue is not None:
            settings["clock"].update(threshold=22.25, trigger_tau=5000.0, hold_delay=330)
        if full_cue:
            settings["clock"]["inhibitory_copy"] = {"strength": 0.84, "delay": 900}
        if timing_tissue is not None:
            settings["clock"]["onset"] = timing_tissue.onset()
    request = {"seed": seed, "timed_visual": settings, "lessons": lessons, "probes": tests}
    if selective:
        settings.update(low=0.042, high=0.09)
        # This intervention only touches a disposable copy. The written
        # checkpoint and any later lessons keep all accumulated weights.
        # The second field halves the number of plastic edges per source.
        request["retrieval"] = {"code": CODE_LIMIT / 2 if retina in DUAL else CODE_LIMIT}
    return request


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


_measurements = ContextVar("frozen_measurements", default=None)


@contextmanager
def reuse_frozen_batches():
    """Reuse identical sensor batches within one local evaluation only."""
    cache = {}
    token = _measurements.set(cache)
    try:
        yield
    finally:
        _measurements.reset(token)
        cache.clear()


def _read_cues(binary, path, measurements):
    cache = _measurements.get()
    if cache is not None:
        # Key the full native request, including the blank control and
        # settings. Time, target and task are absent from this projection.
        key = (fingerprint(binary), fingerprint(path), sha256(encode(measurements)).digest())
        if key in cache:
            return cache[key]
    samples = compute(binary, "--foreground", measurements, load=path)["tests"]
    if (
        len(samples) != len(measurements["tests"])
        or any(samples[-1].values())
        or any(t["changes"] for t in samples)
    ):
        raise ValueError("Unerwartete Aktivität in der eingefrorenen Vorstufe.")
    cues = tuple(tuple(s["cue"]) for s in samples[:-1])
    if cache is not None:
        cache[key] = cues
    return cues


def transduce(binary, path, items, train=False, *, retina=None, regional=False):
    """Deduplicate identical changes and keep all timestamps and demonstrations separate."""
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
    measurements = field([], images + [[]], retina=retina, regional=regional)
    cues = _read_cues(binary, path, measurements)
    trials = []
    for case, timeline in zip(items, streams, strict=True):
        trial = {"cue": [], "frames": []}
        for t, i in timeline:
            cue = list(cues[i])
            if t == 0:
                trial["cue"] = cue
            elif cue:
                trial["frames"].append({"at": t, "cue": cue})
        if train:
            trial["effect"] = case["effect"]
        trials.append(trial)
    return trials


def decode(cells, config=None):
    port = choose(cells)
    electrodes = readout(cells, config or {})
    return {
        "motor": port if port >= 0 else None,
        "state": {-2: "silent", -1: "tie"}.get(port, "active"),
        "votes": [(cells >> (608 + 8 * j) & 255).bit_count() for j in range(4)],
        "electrodes": [i for i in range(electrodes.bit_length()) if electrodes & (1 << i)],
    }


def fingerprint(path):
    return sha256(path.read_bytes()).hexdigest()


def timing(trial, *, tissue=False):
    """Report primary-field spikes in the native episode time base."""
    at = None
    inputs = []
    released = []
    active = []
    inhibited = []
    for t, code in trial["events"]:
        bits = int(code, 16)
        if (bits >> 931) & 63:
            at = t
        if raw := (bits >> 675) & ((1 << 128) - 1):
            inputs.append([t, raw.bit_count()])
        if eye := bits & ((1 << 128) - 1):
            released.append([t, eye.bit_count()])
        if tissue:
            if neurons := (bits >> 937) & ((1 << 384) - 1):
                active.append([t, neurons.bit_count()])
            if relay := (bits >> 1321) & ((1 << 192) - 1):
                inhibited.append([t, relay.bit_count()])
    result = {"trigger_us": at, "input": inputs, "released": released}
    if tissue:
        result.update(tissue=active, inhibitory_relays=inhibited)
    return result


def publish(work, folder, tag):
    tag["files"] = {f: fingerprint(work / f) for f in (FIELD, VISUAL)}
    # Publish the manifest last. Never replace a previous run.
    (work / META).write_bytes(encode(tag) + b"\n")
    folder.mkdir(mode=0o700)
    for f in (FIELD, VISUAL, META):
        (work / f).rename(folder / f)


@dataclass(frozen=True)
class Model:
    folder: Path
    seed: int
    binary: Path
    regulator: bool = False
    continuous: bool = False
    selective: bool = False
    buffered: bool = False
    fragmented: bool = False
    retina: str | None = None
    question_memory: str | None = None
    regional: bool = False
    full_cue: bool = False
    timing_tissue: TimingTissue | None = None

    def circuit(self):
        return {
            "regulator": self.regulator,
            "continuous": self.continuous,
            "selective": self.selective,
            "buffered": self.buffered,
            "fragmented": self.fragmented,
            **({"full_cue": True} if self.full_cue else {}),
            **(self.timing_tissue.manifest() if self.timing_tissue else {}),
            **({"regional": True} if self.regional else {}),
            **({"retina": self.retina} if self.retina is not None else {}),
            **(
                {"question_memory": self.question_memory}
                if self.question_memory is not None
                else {}
            ),
        }

    @classmethod
    def load(cls, folder, binary):
        meta = json.loads((folder / META).read_bytes())
        if (
            not isinstance(meta, dict)
            or type(meta.get("format")) is not int
            or meta["format"]
            not in (*FEATURES, RETINAL_FORMAT, QUESTION_FORMAT, REGIONAL_FORMAT, TISSUE_FORMAT)
            or type(meta.get("seed")) is not int
            or not 0 <= meta["seed"] < 2**64
        ):
            raise ValueError("Unbekannter Modellstand.")
        version = meta["format"]
        keys = {"format", "seed", "files"}
        tissue = None
        if version == TISSUE_FORMAT:
            tissue = TimingTissue.read(meta.get("timing_tissue"))
            keys.add("timing_tissue")
        regional = version == REGIONAL_FORMAT or (tissue is not None and "regional" in meta)
        if regional:
            if meta.get("regional") is not True:
                raise ValueError("Unbekannte örtliche Bewegungsvorhersage.")
            keys.add("regional")
        questions = version == QUESTION_FORMAT or (
            (regional or tissue is not None) and "question_memory" in meta
        )
        if questions:
            profile = meta.get("question_memory")
            if not isinstance(profile, str) or profile not in PROFILES:
                raise ValueError("Unbekannte Einstellungen der Frageverbindungen.")
            keys.add("question_memory")
        if version in (RETINAL_FORMAT, QUESTION_FORMAT, REGIONAL_FORMAT, TISSUE_FORMAT):
            image = version == RETINAL_FORMAT or "retina" in meta
            version = meta.get("circuit")
            if (
                type(version) is not int
                or version not in FEATURES
                or (
                    tissue is not None
                    and version not in (FRAGMENTED_FORMAT, FRAGMENTED_SELECTIVE_FORMAT)
                )
                or ((image or questions) and "continuous" not in FEATURES[version])
                or (image and meta.get("retina") not in RETINAS)
            ):
                raise ValueError("Unbekannte Bildmessung oder Schaltung.")
            keys.add("circuit")
            if image:
                keys.add("retina")
        flags = set(FEATURES[version])
        if set(meta) != keys | flags or any(meta[k] is not True for k in flags):
            raise ValueError("Unbekannte Schaltung.")
        if meta["files"] != {f: fingerprint(folder / f) for f in (FIELD, VISUAL)}:
            raise ValueError("Dateien gehören nicht zum gespeicherten Stand.")
        return cls(
            folder,
            meta["seed"],
            binary,
            retina=meta.get("retina"),
            question_memory=meta.get("question_memory"),
            regional=regional,
            timing_tissue=tissue,
            **{k: True for k in flags},
        )

    @classmethod
    def fit(
        cls,
        binary,
        folder,
        seed,
        items,
        exposure,
        *,
        parent=None,
        regulator=None,
        continuous=None,
        selective=None,
        buffered=None,
        fragmented=None,
        retina=None,
        question_memory=None,
        regional=None,
        full_cue=None,
        timing_tissue=None,
    ):
        """Fit both parts or resume only selection, carrying over the learned sensor."""
        validate(items, True)
        if type(seed) is not int or not 0 <= seed < 2**64:
            raise ValueError("Der Netzstart muss eine vorzeichenlose 64-Bit-Ganzzahl sein.")
        if selective is None:
            selective = parent.selective if parent else False
        if full_cue is None:
            full_cue = parent.full_cue if parent else False
        if timing_tissue is None and parent:
            timing_tissue = parent.timing_tissue
        if fragmented is None:
            fragmented = parent.fragmented if parent else full_cue or timing_tissue is not None
        if buffered is None:
            buffered = parent.buffered if parent else fragmented
        if retina is None and parent:
            retina = parent.retina
        if question_memory is None and parent:
            question_memory = parent.question_memory
        if regional is None:
            regional = parent.regional if parent else False
        if continuous is None:
            continuous = (
                parent.continuous
                if parent
                else selective or buffered or retina is not None or question_memory is not None
            )
        if regulator is None:
            regulator = parent.regulator if parent else continuous
        options = {
            "regulator": regulator,
            "continuous": continuous,
            "selective": selective,
            "buffered": buffered,
            "fragmented": fragmented,
            "full_cue": full_cue,
        }
        flags = frozenset(k for k, enabled in options.items() if enabled)
        if (
            any(type(value) is not bool for value in options.values())
            or type(regional) is not bool
            or (
                timing_tissue is not None
                and (not isinstance(timing_tissue, TimingTissue) or not fragmented or full_cue)
            )
            or flags not in FORMATS
            or (retina is not None and (retina not in RETINAS or not continuous))
            or (
                question_memory is not None
                and (
                    not isinstance(question_memory, str)
                    or question_memory not in PROFILES
                    or not continuous
                )
            )
            or (
                parent
                and (
                    retina != parent.retina
                    or regional != parent.regional
                    or timing_tissue != parent.timing_tissue
                    or question_memory != parent.question_memory
                    or any(getattr(parent, k) != v for k, v in options.items())
                )
            )
        ):
            raise ValueError("Beim Weiterlernen muss die Schaltung erhalten bleiben.")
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
                compute(
                    binary,
                    "--foreground",
                    field(exposure, [], retina=retina, regional=regional),
                    save=work / FIELD,
                )
            lessons = transduce(binary, work / FIELD, items, True, retina=retina, regional=regional)
            request = selection(
                seed,
                lessons,
                [{"cue": []}],
                retina=retina,
                question_memory=question_memory,
                timing_tissue=timing_tissue,
                **options,
            )
            result = compute(
                binary,
                "--timed-visual",
                request,
                load=parent.folder / VISUAL if parent else None,
                save=work / VISUAL,
            )
            inspect(request, pack(result))
            tag = {
                "format": FORMATS[flags],
                **{k: True for k in flags},
                "seed": seed,
            }
            if retina is not None:
                tag.update(format=RETINAL_FORMAT, circuit=FORMATS[flags], retina=retina)
            if question_memory is not None:
                tag.update(
                    format=QUESTION_FORMAT, circuit=FORMATS[flags], question_memory=question_memory
                )
            if regional:
                tag.update(format=REGIONAL_FORMAT, circuit=FORMATS[flags], regional=True)
            if timing_tissue is not None:
                tag.update(format=TISSUE_FORMAT, circuit=FORMATS[flags], **timing_tissue.manifest())
            publish(work, folder, tag)
        return cls.load(folder, binary)

    def _selection(self, lessons, probes):
        settings = self.circuit()
        settings.pop("regional", None)
        return selection(self.seed, lessons, probes + [{"cue": []}], **settings)

    def flashes(self, folder, mode="split"):
        """Create a new checkpoint after 96 unlabelled trains on the first input field."""
        if self.timing_tissue is None:
            raise ValueError("Für Lichtreize ist ein Modell mit --timing-parts erforderlich.")
        if folder.exists():
            raise ValueError(
                f"{folder} existiert bereits. Der ursprüngliche Stand bleibt erhalten."
            )
        if Model.load(self.folder, self.binary) != self:
            raise ValueError("Der geladene Stand hat sich geändert.")
        lessons = [flash(self.seed, i, mode) for i in range(96)]
        folder.parent.mkdir(parents=True, exist_ok=True)

        def run(items, source, save=None):
            job = self._selection(items, [])
            result = pack(compute(self.binary, "--timed-visual", job, load=source, save=save))
            inspect(job, result)
            return result

        with TemporaryDirectory(dir=folder.parent) as tmp:
            work = Path(tmp)
            source = self.folder / VISUAL
            before = run([], source)
            after = run(lessons, source, work / VISUAL)
            if (
                before["weights"][:3] != after["weights"][:3]
                or any(any(t["changes"][:3]) for t in after["training"])
                or any(b["changed"] or b["removed"] for b in after["boundaries"])
                or any(
                    (int(code, 16) >> 931) & 63 or (int(code, 16) & ((1 << 674) - 1))
                    for t in after["training"]
                    for _, code in t["events"]
                )
            ):
                raise ValueError("Ein Lichtreiz hat die nachgeschaltete Schaltung erreicht.")
            if run([], work / VISUAL)["weights"] != after["weights"]:
                raise ValueError("Nach dem Laden weichen die Gewichte ab.")
            counts = {}
            for i, name in enumerate(("input", "inner"), 3):
                counts[name] = {
                    "updates": sum(t["changes"][i] for t in after["training"]),
                    "contacts": sum(
                        a != b
                        for a, b in zip(before["weights"][i], after["weights"][i], strict=True)
                    ),
                }
            (work / FIELD).write_bytes((self.folder / FIELD).read_bytes())
            publish(work, folder, json.loads((self.folder / META).read_bytes()))
        return Model.load(folder, self.binary), counts

    def predict(self, items, *, timing_test=None, show_timing=False, shift=None, timing_probe=None):
        if show_timing and not self.buffered:
            raise ValueError("Für die Zeitmessung ist ein Modell mit Zeitregion erforderlich.")
        if timing_probe is not None and (
            self.timing_tissue is None
            or timing_probe not in PROBES
            or self.selective
            or shift is not None
        ):
            raise ValueError(
                "Die Gewichtsprobe braucht --timing-parts ohne weitere Abrufeingriffe."
            )
        probes = transduce(
            self.binary, self.folder / FIELD, items, retina=self.retina, regional=self.regional
        )
        if timing_test is not None:
            probes = challenge(probes, self.seed, timing_test)
        request = self._selection([], probes)
        if shift is not None:
            shift.apply(request)
        result = compute(self.binary, "--timed-visual", request, load=self.folder / VISUAL)
        record = pack(result)
        check_probe(record, None)
        patterns = inspect(request, record)
        outputs = [decode(cells, request["timed_visual"]) for cells in patterns[:-1]]
        if show_timing:
            for output, trial in zip(outputs, record["tests"][:-1], strict=True):
                output["timing"] = timing(trial, tissue=self.timing_tissue is not None)
        if timing_probe is not None:
            job = request | {"timing_probe": timing_probe}
            other = pack(compute(self.binary, "--timed-visual", job, load=self.folder / VISUAL))
            check_probe(other, timing_probe)
            if other["weights"] != record["weights"] or (
                timing_probe == "unchanged" and other["tests"] != record["tests"]
            ):
                raise ValueError("Abweichender Ausgangsstand der Zeitregion.")
            patterns = inspect(job, other)
            details = other["timing_probe"]
            for output, pattern, trial in zip(
                outputs, patterns[:-1], other["tests"][:-1], strict=True
            ):
                answer = decode(pattern, job["timed_visual"])
                if show_timing:
                    answer["timing"] = timing(trial, tissue=True)
                output["probe"] = {
                    "step": details["step"],
                    "plan": details["plan"],
                    "changed": dict(zip(("input", "inner"), details["changed"], strict=True)),
                    "answer": answer,
                }
        if shift is not None:
            probe = shift.check(record)
            changed = inspect(request, record | {"tests": probe["tests"]})
            for output, pattern, trial in zip(
                outputs, changed[:-1], probe["tests"][:-1], strict=True
            ):
                answer = decode(pattern, request["timed_visual"])
                if show_timing:
                    answer["timing"] = timing(trial, tissue=self.timing_tissue is not None)
                output["probe"] = {
                    "step": probe["step"],
                    "shift": probe["shift"],
                    "unchanged_contacts": probe["unchanged_contacts"],
                    "answer": answer,
                }
        return outputs
