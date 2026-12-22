"""Lossless model input journal. Supports restart without reading the guest."""
from contextlib import contextmanager
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from PIL import Image

BINARY = Path(os.environ.get("NERVA_OBSERVER_BINARY",
                             Path(__file__).resolve().parents[1] / "target/release/examples/observe"))


def fingerprint(file=BINARY):
    checksum = sha256()
    with file.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            checksum.update(chunk)
    return checksum.hexdigest()


def compact(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def store(path, data):
    raw = compact(data).encode()
    temporary = path.with_suffix(".tmp")
    temporary.write_bytes(gzip.compress(raw, compresslevel=1, mtime=0) if path.suffix == ".gz" else raw)
    temporary.replace(path)


def save_frame(folder, ppm):
    with Image.open(ppm) as image:
        if image.mode != "RGB":
            raise ValueError("RGB camera required")
        key = sha256(f"{image.width},{image.height}:".encode()+image.tobytes()).hexdigest()
        file = folder / "frames" / (key + ".png")
        if not file.exists():
            temporary = file.with_suffix(".tmp")
            image.save(temporary, format="PNG", compress_level=1)
            temporary.replace(file)
    return key


def restore_frame(folder, key, destination):
    if not re.fullmatch(r"[a-f0-9]{64}", key):
        raise ValueError("invalid frame key")
    with Image.open(folder / "frames" / (key + ".png")) as image:
        payload = image.tobytes()
        if image.mode != "RGB" or sha256(f"{image.width},{image.height}:".encode() + payload).hexdigest() != key:
            raise ValueError("journal frame changed")
        destination.write_bytes(f"P6\n{image.width} {image.height}\n255\n".encode() + payload)


@contextmanager
def process(config, *, load_model=None, save_model=None, enable_visual_exposure=False,
            motor_homeostasis_input_rate=None, motor_homeostasis_learning=False,
            motor_homeostasis_metaplasticity=False, resume_motor_homeostasis=False,
            motor_homeostasis_current_limit=0.0,
            motor_arrival_audit=False, motor_integration_audit=False):
    command = [BINARY]
    if motor_arrival_audit:
        command.append("--motor-arrival-audit")
    if motor_integration_audit:
        command.append("--motor-integration-audit")
    if load_model is not None:
        command.extend(["--load-model", load_model])
    if save_model is not None:
        command.extend(["--save-model", save_model])
    if enable_visual_exposure:
        command.append("--enable-visual-exposure")
    if motor_homeostasis_input_rate is not None:
        command.extend(["--motor-homeostasis-input-rate", str(motor_homeostasis_input_rate)])
    if motor_homeostasis_current_limit != 0.0:
        command.extend(["--motor-homeostasis-current-limit", str(motor_homeostasis_current_limit)])
    if motor_homeostasis_learning:
        command.append("--motor-homeostasis-learning")
    if motor_homeostasis_metaplasticity:
        command.append("--motor-homeostasis-metaplasticity")
    if resume_motor_homeostasis:
        command.append("--resume-motor-homeostasis")
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as proc:
        def query(data):
            print(compact(data), file=proc.stdin, flush=True)
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError("model process stopped unexpectedly")
            return json.loads(line)

        try:
            yield query(config), query, proc.pid
        except BaseException:
            # EOF commits a native checkpoint. A failed trial must not
            # publish a partial state just because its stdin was closed.
            if proc.poll() is None:
                proc.terminate()
            raise
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError("model exited unsuccessfully")


def entries(folder, *, partial=False):
    with (folder / "journal.jsonl").open() as log:
        for i, line in enumerate(log):
            if partial and not line.endswith("\n"):
                break
            row = json.loads(line)
            if row["i"] != i:
                raise ValueError("gap in journal")
            yield row


def validated(folder, *, allow_pending_snapshot=False):
    data = json.loads((folder / "meta.json").read_text())
    pending = (allow_pending_snapshot and data.get("guest_snapshot_pending") is True
               and data.get("protocol") == "independent-desktop" and data.get("snapshot")
               and data.get("native") and not data.get("stop"))
    if (not (data.get("completed") or pending)
            or data.get("journal_sha256") != fingerprint(folder / "journal.jsonl")):
        raise ValueError("incomplete or changed journal")
    planned = data["steps"] * len(data["apps"])
    observed = data["observations"]
    stop = data.get("stop")
    if stop is not None:
        if (not 0 <= observed < planned or stop["index"] != observed
                or stop["marker"] not in data.get("stop_markers", {})
                or not re.fullmatch(r"[a-f0-9]{64}", stop["frame"])
                or not (folder / "frames" / (stop["frame"] + ".png")).is_file()):
            raise ValueError("invalid visual stop evidence")
    elif planned != observed:
        raise ValueError("incomplete experiment")
    return data


def native_input(folder, meta, *, observer=None):
    """Validate a trusted, local CPU save against its session manifest."""
    model = folder / "model.nvm"
    observed_binary = fingerprint() if observer is None else fingerprint(observer)
    if meta["binary"] != observed_binary or meta["native"]["sha256"] != fingerprint(model):
        raise ValueError("observer or checkpoint changed")
    last = None
    for last in entries(folder):
        pass
    if last is None and meta.get("stop", {}).get("index") == meta["observations"] == 0:
        native = meta["native"]
        with gzip.open(folder / "header.json.gz") as stream:
            header = json.load(stream)
        origin = {}
        if meta.get("parent"):
            parent = Path(meta["parent"])
            if fingerprint(parent / "meta.json") != meta["parent_hash"]:
                raise ValueError("stopped checkpoint source changed")
            origin = validated(parent)["native"]
        if (native["offset"] != header.get("offset", 0)
                or native["offset"] != origin.get("offset", 0)
                or native["last_sent"] != origin.get("last_sent", [])
                or native.get("last_blocked_motion") != origin.get("last_blocked_motion")):
            raise ValueError("stopped checkpoint advanced before its first observation")
        return model
    if (last is None or last["i"]+1 != meta["observations"] or last["sent"] != meta["native"]["last_sent"]
            or last.get("blocked_motion") != meta["native"].get("last_blocked_motion")
            or last["end"] != meta["native"]["offset"] * 50_000):
        raise ValueError("saved time or action copy differs from the recorded trajectory")
    return model


def native_feedback(meta, header):
    native = meta["native"]
    if native["offset"] != header.get("offset") or header.get("structure_at") != native["offset"]:
        raise ValueError("model time disagrees with checkpoint")
    keys = native["last_sent"]
    if not isinstance(keys, list) or not set(keys) <= set(header["keys"]):
        raise ValueError("invalid action copy")
    return keys


def validate_transfer(meta, parent):
    """Check the explicit native transition of a carried model."""
    if "carried_model" not in meta:
        return
    expected = parent["config"].copy()
    if meta.get("enabled_visual_exposure"):
        expected["visual_exposure"] = True
    if (not meta.get("new_environment") or parent["native"]["sha256"] != meta["carried_model"]
            or meta["config"] != expected or meta["mode"] != parent["mode"]):
        raise ValueError("unexpected configuration or model in desktop transfer")


def replay(folder, query, *, limit=None, substitute=False):
    """For controls substitute observations, never use old labels to drive predictions."""
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "input.ppm"
        previous = None
        for row in entries(folder):
            if limit is not None and row["i"] >= limit:
                break
            if previous != row["image"]:
                restore_frame(folder, row["image"], path)
                previous = row["image"]
            observed = query(observation(path, row["executed"], row.get("blocked_feedback")))
            if not substitute and any(observed[key] != row[key] for key in ("keys", "motor", "start", "end")):
                raise RuntimeError(f"replay diverged at {row['i']}")
            yield row, observed


def observation(frame, executed, blocked):
    request = dict(frame=str(frame), feedback=executed)
    if blocked is not None:
        request["blocked_motion"] = blocked
    return request
