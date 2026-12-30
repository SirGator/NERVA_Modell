"""Run one neural process across several applications in the controlled offline VM."""
import argparse
from contextlib import ExitStack, nullcontext
from hashlib import sha256
import math
import os
from pathlib import Path
import subprocess
import tempfile
import time

from PIL import Image

from . import classroom, glyph_session, instruction, journal, partitions
from .monitor import Resources
from .rig import DESKTOP_QMP_TIMEOUT, Device, Recorder, now, request, session, snapshot


def versions():
    root = Path(__file__).resolve().parents[3]
    return {name: subprocess.check_output(["git", "-C", root / name, "rev-parse", "HEAD"],
                                           text=True).strip()
            for name in ("NERVA", "NERVA_Modell", "NERVA_Math") if (root / name / ".git").exists()}


def model_settings(args, motor_plasticity):
    return dict(seed=args.seed, cells=args.cells, resolution=args.resolution, coding=args.coding,
                rgb=args.rgb, keyboard=args.keyboard, plastic=not args.frozen, feedback=not args.no_feedback,
                fanout=args.fanout, architecture=args.architecture, verify=args.verify,
                **partitions.construction(args, args.cells, args.fanout),
                pair_stdp=args.pair_stdp, distributed=args.distributed, motor_scale=args.motor_scale,
                **({"rate_correction": True} if args.rate_correction else {}),
                **({"motor_plasticity": motor_plasticity} if motor_plasticity is not None else {}),
                **({"motor_metaplasticity": True} if args.motor_metaplasticity else {}),
                **({"split_desktop_motor": True} if args.split_desktop_motor else {}),
                **({"desktop_direction_regulation": True} if args.desktop_direction_regulation else {}),
                **({"desktop_button_regulation": True} if args.desktop_button_regulation else {}),
                **({"visual_exposure": True} if args.visual_exposure else {}),
                **({"blocked_motion_inhibition": args.blocked_motion_inhibition}
                   if args.blocked_motion_inhibition is not None else {}))


MODIFIERS = frozenset("shift shift_r ctrl ctrl_r alt alt_r meta_l meta_r".split())
DESKTOP_MOVES = dict(kp_4=(-1, 0), kp_6=(1, 0), kp_8=(0, -1), kp_2=(0, 1))
DESKTOP_BUTTONS = dict(kp_5="left", kp_decimal="right", kp_7="wheel-up", kp_1="wheel-down")
DESKTOP_POINTER = DESKTOP_MOVES.keys() | DESKTOP_BUTTONS.keys()


def physical_channels(mode, layout, result):
    """Keep the original ordinary winner. Optionally require a unique modifier lead."""
    codes = result["keys"]
    if mode != "desktop-peak":
        return codes
    counts = dict(zip(layout, result["motor"], strict=True))
    if len(counts) != 105 or not MODIFIERS <= counts.keys():
        raise ValueError("expected the ISO keyboard")
    peak = max(counts.values())
    leaders = [k for k, v in counts.items() if v == peak and v > 0]
    return [k for k in codes if k not in MODIFIERS or leaders == [k]]


def transmitted(mode, layout, result, index, period):
    """External tap clock. Index zero is the first observation of this session."""
    if type(period) is not int or period < 1 or index < 0:
        raise ValueError("invalid keyboard period or index")
    if period > 1 and mode != "tap":
        raise ValueError("periodic release requires momentary keys")
    if (index + 1) % period:
        return []
    return physical_channels(mode, layout, result)


def rest_phases(args, independent, task):
    """External motor isolation. Never skip sensing, neuronal time or learning."""
    phases = getattr(args, "rest_phase", [])
    if not phases:
        return set()
    if (independent or task or args.social or args.glyph_session
            or args.mode not in ("desktop", "desktop-peak") or not args.checkpoint
            or len(set(phases)) != len(phases)
            or any(i < 0 or i >= len(args.apps) or args.apps[i] != "continue" for i in phases)):
        raise ValueError("rest needs distinct continue phases in a checkpointed desktop schedule")
    return set(phases)


def guest_marker(args, old, state, iso, display_awake):
    """Only the open schedule may replace a guest while learning continues."""
    from . import visual_events

    if (len(args.return_guest_marker) != 1 or not old or not old.get("native")
            or not args.checkpoint or not args.rest_phase or not args.apps
            or args.mode != "desktop-peak" or args.independent_desktop or args.task is not None
            or args.social or args.glyph_session or args.frozen or not old["config"]["plastic"]
            or any(old.get(k) for k in ("protocol", "document", "task", "social", "library"))
            or not display_awake or display_awake != old.get("display_awake") or iso != old["iso"]
            or any((state / f).exists() for f in ("explore.sha256", "classroom.sha256",
                                                  "library.sha256", "partner.sock"))):
        raise ValueError("guest return requires a matching ordinary Debian checkpoint and open plastic schedule")
    directory, index, *box = args.return_guest_marker[0]
    path = Path(directory).resolve()
    sample = visual_events.marker("login", path, int(index), tuple(map(int, box)))
    return sample, dict(sample.reference, directory=str(path))


def guarded_frame(stream, camera, sample, device, folder, meta, index, action):
    """The rejected frame is external evidence only. Keep the pending feedback intact."""
    from . import visual_events

    def marked():
        request(stream, "screendump", filename=str(camera))
        with Image.open(camera) as frame:
            if frame.mode != "RGB":
                raise ValueError("RGB camera required")
            return visual_events.first_visible(frame, [sample]) is not None

    if not marked():
        return
    image = journal.save_frame(folder, camera)
    snapshot(stream, name="desktop")
    t = now()
    action(dict(t=t, origin="extern", type="guest-return", values=[index]))
    meta["guest_returns"].append(dict(index=index, t=t, image=image))
    journal.store(folder / "meta.json", meta)
    device.move(*device.pointer, "extern", absolute=True)
    if marked():
        raise ValueError("login marker still visible after guest return")


def apply(device, codes, origin, mode, delay):
    blocked = None
    if mode in ("desktop", "desktop-peak"):
        # A numeric keypad used as mouse keys. No targets or app shortcuts.
        keyboard = [k for k in codes if k not in DESKTOP_POINTER]
        device.set_keys(keyboard, origin)
        try:
            for code in codes:
                if code in DESKTOP_MOVES:
                    if device.direction(*DESKTOP_MOVES[code], origin):
                        blocked = code
                elif code in DESKTOP_BUTTONS:
                    device.click(DESKTOP_BUTTONS[code], origin)
            if keyboard:
                time.sleep(min(0.06, delay / 2))
        finally:
            if keyboard:
                device.set_keys([], origin)
    elif mode == "held":
        device.set_keys(codes, origin)
    elif mode == "pointer":
        moves = dict(left=(-1, 0), right=(1, 0), up=(0, -1), down=(0, 1))
        buttons = {"ret": "left", "esc": "right", "backspace": "wheel-down"}
        if not codes:
            device.set_keys([], origin)
        for code in codes:
            if code in moves:
                device.direction(*moves[code], origin)
            else:
                device.click(buttons[code], origin)
    elif codes:
        device.tap(codes, origin, min(0.06, delay / 2))
    else:
        device.set_keys([], origin)
    return blocked


def restore_model(parent, query, header, config):
    """Resume the original model exactly, before taking a fresh observation."""
    data = journal.validated(parent)
    if data["binary"] != journal.fingerprint():
        raise ValueError("use the same model binary for exact restart")
    if data["config"] != config:
        raise ValueError("model configuration changed in checkpoint chain")
    if data["parent"]:
        ancestor = Path(data["parent"])
        if "parent_hash" in data and journal.fingerprint(ancestor / "meta.json") != data["parent_hash"]:
            raise ValueError("checkpoint chain changed")
        restore_model(ancestor, query, header, config)
    last = []
    seen = 0
    for row, observed in journal.replay(parent, query):
        seen += 1
        header["offset"] = header.get("offset", 0) + 1
        if observed["structure"] is not None:
            header["initial"] = observed["structure"]
            header["structure_at"] = header["offset"]
        last = transmitted(data.get("mode"), header.get("keys"), observed,
                           row.get("i", seen - 1), data.get("act_every", 1))
        if last != row.get("sent", last):
            raise ValueError("restored key differs from recorded device")
    if seen != data["observations"]:
        raise ValueError("incomplete checkpoint history")
    return last


def schedule(args, old):
    independent = getattr(args, "independent_desktop", False) or bool(
        old and old.get("protocol") == "independent-desktop"
    )
    if independent and (
        args.apps not in (None, ["continue"]) or getattr(args, "social", None)
        or getattr(args, "glyph_session", False) or getattr(args, "preopened", False)
    ):
        raise ValueError("independent desktop excludes external app launches and facilitated sessions")
    if old and old.get("document"):
        if args.task is not None or args.apps not in (None, ["continue"]):
            raise ValueError("the saved guest already contains the assignment")
        return None, ["continue"]
    task = old.get("task") if old else args.task
    if old and args.task is not None:
        raise ValueError("a restart inherits the original task")
    if task is not None:
        instruction.validate(task)
        if args.apps is not None and args.apps != ["continue"]:
            raise ValueError("a desktop task excludes external app launches")
        return task, ["continue"]
    if independent:
        return None, ["continue"]
    return None, args.apps if args.apps is not None else ["thunar", "mousepad", "thunar"]


def record_observation_boundary(folder, meta, save_model, offset, index, executed, blocked):
    if save_model:
        meta["native"] = dict(sha256=journal.fingerprint(save_model),
                              offset=offset + index, last_sent=executed)
        if blocked is not None:
            meta["native"]["last_blocked_motion"] = blocked
    meta.update(observations=index, journal_sha256=journal.fingerprint(folder / "journal.jsonl"))


def save_independent_snapshot(stream, observer, folder, meta, save_model, offset, index, executed, blocked):
    # Persist the native boundary before QEMU starts writing its snapshot.
    observer.close()
    record_observation_boundary(folder, meta, save_model, offset, index, executed, blocked)
    meta["snapshot_started"] = time.time()
    meta["guest_snapshot_pending"] = True
    journal.store(folder / "meta.json", meta)
    snapshot(stream, True, meta["snapshot"])


def run(args):
    os.umask(0o077)
    folder, state = args.output.resolve(), args.state.resolve()
    if not args.social and args.teaching != "dialogue":
        raise ValueError("teaching is unavailable outside the dedicated classroom")
    if args.min_reply_ms and (args.social not in ("interactive", "mixed")
                              or not 0 < args.min_reply_ms <= 2000):
        raise ValueError("a reply delay of 1 to 2000 ms requires a live partner")
    if args.delay <= 0 or args.steps <= 0:
        raise ValueError("expected a positive interval and number of observations")
    if not 1 <= args.act_every <= args.steps:
        raise ValueError("a session must include at least one release opportunity")
    scales = [args.motor_ltp_scale, args.motor_ltd_scale]
    motor_plasticity = None
    if any(scale is not None for scale in scales):
        motor_plasticity = [1.0 if scale is None else scale for scale in scales]
        if not all(0.0 <= scale <= 1.0 for scale in motor_plasticity):
            raise ValueError("motor LTP and LTD scales must lie in 0..=1")
        if args.motor_metaplasticity:
            raise ValueError("select fixed or adaptive motor plasticity")
    if args.act_every > 1 and (args.mode != "tap" or not args.preopened):
        raise ValueError("periodic actuation is a preopened tap-only development condition")
    if not (state / "machine.qcow2").is_file() or not (state / "iso.sha256").is_file():
        raise ValueError("expected an isolated guest created with guest.sh")
    parent = args.resume.resolve() if args.resume else None
    carry = args.carry_model.resolve() if args.carry_model else None
    if args.carry_observer is not None and not carry:
        raise ValueError("the original observer may only be specified for a model transfer")
    source = parent or carry
    load_model = None
    enable_exposure = False
    motor_homeostasis_input_rate = args.motor_homeostasis_input_rate
    motor_homeostasis_current_limit = args.motor_homeostasis_current_limit
    motor_homeostasis_learning = args.motor_homeostasis_learning
    motor_homeostasis_metaplasticity = args.motor_homeostasis_metaplasticity
    resume_motor_homeostasis = False
    if motor_homeostasis_current_limit is not None and (
            motor_homeostasis_input_rate is None or not math.isfinite(motor_homeostasis_current_limit)
            or motor_homeostasis_current_limit < 0):
        raise ValueError("a finite nonnegative current limit requires a new motor homeostasis trial")
    if motor_homeostasis_learning and motor_homeostasis_input_rate is None:
        raise ValueError("a new motor homeostasis learning trial needs an input rate")
    if motor_homeostasis_metaplasticity and not motor_homeostasis_learning:
        raise ValueError("motor homeostasis metaplasticity requires ongoing learning")
    if parent and motor_homeostasis_input_rate is not None:
        raise ValueError("resume inherits the motor homeostasis trial from its checkpoint")
    if source:
        old = journal.validated(source)
        if old.get("stop") is not None and not carry:
            raise ValueError("a stopped session requires a fresh guest environment")
        previous_rate = old.get("motor_homeostasis_input_rate")
        if previous_rate is not None:
            if not parent:
                raise ValueError("continue a motor homeostasis trial with its paired guest checkpoint")
            motor_homeostasis_input_rate = previous_rate
            motor_homeostasis_current_limit = old.get("motor_homeostasis_current_limit")
            motor_homeostasis_learning = old.get("motor_homeostasis_learning", False)
            motor_homeostasis_metaplasticity = old.get("motor_homeostasis_metaplasticity", False)
            resume_motor_homeostasis = True
        if old.get("native"):
            load_model = journal.native_input(source, old, observer=args.carry_observer)
        if args.mode != old["mode"]:
            raise ValueError("continue using the same motor mode")
        partitions.check_continuation(args, old["config"])
        if args.rate_correction and not old["config"].get("rate_correction"):
            raise ValueError("cannot add rate correction to an existing checkpoint")
        if motor_plasticity is not None and motor_plasticity != old["config"].get("motor_plasticity"):
            raise ValueError("cannot change motor plasticity on an existing checkpoint")
        if args.motor_metaplasticity and not old["config"].get("motor_metaplasticity"):
            raise ValueError("cannot add motor metaplasticity to an existing checkpoint")
        if args.split_desktop_motor and not old["config"].get("split_desktop_motor"):
            raise ValueError("cannot change the motor groups of an existing checkpoint")
        if args.desktop_direction_regulation and not old["config"].get("desktop_direction_regulation"):
            raise ValueError("cannot add direction regulation to an existing checkpoint")
        if args.desktop_button_regulation and not old["config"].get("desktop_button_regulation"):
            raise ValueError("cannot add button regulation to an existing checkpoint")
        if args.visual_exposure and not old["config"].get("visual_exposure"):
            if not carry:
                raise ValueError("cannot add visual exposure to an existing guest checkpoint")
            enable_exposure = True
        if (args.blocked_motion_inhibition is not None
                and args.blocked_motion_inhibition != old["config"].get("blocked_motion_inhibition")):
            raise ValueError("cannot change blocked motion feedback on an existing checkpoint")
    if motor_homeostasis_input_rate is not None and (
            not load_model or (not resume_motor_homeostasis and (not carry or not args.independent_desktop))
            or args.social or args.task or enable_exposure
            or not math.isfinite(motor_homeostasis_input_rate) or motor_homeostasis_input_rate < 0):
        raise ValueError("motor homeostasis requires a carried native checkpoint, an independent desktop, "
                         "unchanged visual exposure and a finite nonnegative input rate")
    if motor_homeostasis_learning and not old["config"]["plastic"]:
        raise ValueError("the source checkpoint must already have active synaptic learning")
    if parent:
        config = old["config"]
        if not old.get("snapshot") or "completed" not in old:
            raise ValueError("resume requires a completed guest checkpoint")
    elif carry:
        if not load_model or (args.task is None and not args.social and not args.independent_desktop
                              and not args.return_guest_marker):
            raise ValueError("a new environment needs a saved model and a task, classroom or independent desktop")
        config = dict(old["config"], visual_exposure=True) if enable_exposure else old["config"]
    else:
        config = model_settings(args, motor_plasticity)
    education = classroom.configuration(args, state, config) if args.social else None
    if args.glyph_session:
        if parent or args.apps or args.task or args.mode != "tap" or config["keyboard"] != "ad":
            raise ValueError("the glyph study needs a fresh two-key tap session without other tasks")
        args.task = "Explore the letter keys."
        args.checkpoint = True
    if args.return_guest_marker and not args.apps:
        raise ValueError("guest return requires explicit --apps")
    task, args.apps = schedule(args, old if parent else None)
    independent = args.independent_desktop or bool(parent and old.get("protocol") == "independent-desktop")
    rest = rest_phases(args, independent, task)
    if args.start_snapshot and (parent or args.start_current or not independent
                                or not args.start_snapshot.isidentifier()):
        raise ValueError("select a named start snapshot for a new independent desktop session")
    stop_references = old.get("stop_markers", {}) if parent else {}
    if args.stop_marker and (parent or not independent or education or args.glyph_session):
        raise ValueError("set visual stop markers when starting an independent desktop session")
    if args.stop_marker or stop_references:
        from . import visual_events

        for label, reference, index, *box in args.stop_marker:
            if label in stop_references:
                raise ValueError("visual stop marker labels must be distinct")
            path = Path(reference).resolve()
            sample = visual_events.marker(label, path, int(index), tuple(map(int, box)))
            stop_references[label] = dict(sample.reference, directory=str(path))
        stop_samples = visual_events.load_markers(stop_references)
    else:
        stop_samples = []
    if args.start_current and (parent or not independent):
        raise ValueError("the current guest can only start a new independent desktop session")
    if independent and (state / "explore.sha256").exists():
        raise ValueError("use the ordinary Debian guest for independent desktop")
    if args.preopened and (not task or parent or args.glyph_session):
        raise ValueError("preopening is for a fresh file-based development run only")
    if args.steady_type is not None and not (args.preopened and args.fixed_clock):
        raise ValueError("controlled typography requires an open task and fixed clock")
    if args.fixed_clock and (not task or parent):
        raise ValueError("clock control requires a fresh file assignment")
    if args.match_start and (not (task or independent) or parent or args.glyph_session):
        raise ValueError("starting desktop matching requires a new file or independent desktop")
    if args.match_panel and not args.fixed_clock:
        raise ValueError("panel check requires clock setup")
    if args.mode == "pointer" and config["keyboard"] != "navigation":
        raise ValueError("the pointer adapter requires seven navigation channels")
    if args.mode in ("desktop", "desktop-peak") and config["keyboard"] != "full":
        raise ValueError("desktop mouse keys require the full keyboard")
    if config.get("split_desktop_motor") and args.mode not in ("desktop", "desktop-peak"):
        raise ValueError("split desktop motor output requires desktop mouse keys")
    if config.get("visual_exposure") and config["coding"] == "on_off":
        raise ValueError("visual exposure requires a brightness-based encoder")
    if ((config.get("motor_plasticity") is not None or config.get("motor_metaplasticity"))
            and config["architecture"] == "hippocampal"
            and not config["pair_stdp"]):
        raise ValueError("motor plasticity policies require pair STDP")
    inhibition = config.get("blocked_motion_inhibition")
    motion_feedback = inhibition is not None or config.get("desktop_direction_regulation", False)
    if motion_feedback and not config.get("split_desktop_motor"):
        raise ValueError("motion feedback requires separate desktop motor groups")
    if config.get("desktop_button_regulation") and not config.get("desktop_direction_regulation"):
        raise ValueError("desktop button regulation requires separate direction regulation")
    if inhibition is not None and (
        not math.isfinite(inhibition) or inhibition <= 0
    ):
        raise ValueError("blocked motion requires positive finite inhibition")
    iso = (state / "iso.sha256").read_text().split()[0]
    if parent and iso != old["iso"]:
        raise ValueError("checkpoint belongs to another guest image")
    library_file = state / "library.sha256"
    library = library_file.read_text().strip() if library_file.is_file() else None
    if parent and library != old.get("library"):
        raise ValueError("checkpoint belongs to another library image")
    display_profile = state / "display-awake.sha256"
    display_awake = display_profile.read_text().split()[0] if display_profile.is_file() else None
    if parent and display_awake != old.get("display_awake"):
        raise ValueError("checkpoint belongs to another guest display profile")
    return_sample = None
    if args.return_guest_marker:
        return_sample, reference = guest_marker(args, old if source else None, state, iso, display_awake)
    folder.mkdir(parents=True)
    (folder / "frames").mkdir()
    (folder / "windows").mkdir()
    meta = dict(schema=1, config=config, mode=args.mode, apps=args.apps, steps=args.steps,
                act_every=args.act_every,
                delay=args.delay, revisions=versions(), binary=journal.fingerprint(),
                iso=iso, parent=str(parent) if parent else None,
                parent_hash=journal.fingerprint(parent / "meta.json") if parent else None,
                created=time.time(), name=args.name, snapshot="run" + sha256(str(folder).encode()).hexdigest()[:16])
    if rest:
        meta["rest_phases"] = sorted(rest)
    if return_sample:
        meta.update(return_marker=reference, guest_returns=[])
    if parent and old.get("document"):
        meta["document"] = old["document"]
    elif task and not parent:
        meta["document"] = dict(
            sha256=sha256(task.encode()).hexdigest(),
            name="Aufgabe.txt", preopened=args.preopened, fixed_clock=args.fixed_clock,
            setup_sha256=journal.fingerprint(Path(instruction.__file__)))
        if args.steady_type is not None:
            meta["document"]["steady_type"] = args.steady_type
    elif task:
        meta["task"] = task  # Legacy panel checkpoint
    if args.glyph_session:
        meta["protocol"] = "glyphs"
        meta["facilitator_sha256"] = journal.fingerprint(Path(glyph_session.__file__))
    if independent:
        meta["protocol"] = "independent-desktop"
    if args.start_current:
        meta["start_current"] = True
    if args.start_snapshot:
        meta["start_snapshot"] = args.start_snapshot
    if stop_references:
        meta["stop_markers"] = stop_references
    if library is not None:
        meta["library"] = library
    if display_awake is not None:
        meta["display_awake"] = display_awake
    if args.decision_frames_only:
        meta["recording"] = "observation-frames"
    if education:
        meta["social"] = education
    if carry and "social" in old and not education:
        meta["isolated_test"] = True
    if carry:
        # A new environment must never be treated as a fresh neural start
        # by a replay or a counterfactual analysis.
        meta.update(parent=str(carry), parent_hash=journal.fingerprint(carry / "meta.json"),
                    new_environment=True, carried_model=old["native"]["sha256"])
        if enable_exposure:
            meta["enabled_visual_exposure"] = True
    if motor_homeostasis_input_rate is not None:
        meta["motor_homeostasis_input_rate"] = motor_homeostasis_input_rate
    if motor_homeostasis_current_limit:
        meta["motor_homeostasis_current_limit"] = motor_homeostasis_current_limit
    if motor_homeostasis_learning:
        meta["motor_homeostasis_learning"] = True
    if motor_homeostasis_metaplasticity:
        meta["motor_homeostasis_metaplasticity"] = True
    if args.match_start:
        meta["start_reference"] = journal.fingerprint(args.match_start)
    if args.match_panel:
        meta["panel_reference"] = journal.fingerprint(args.match_panel)
    journal.store(folder / "meta.json", meta)
    save_model = folder / "model.nvm" if args.save_model or args.checkpoint or carry else None
    with ExitStack() as observer, tempfile.TemporaryDirectory() as temp:
        header, query, pid = observer.enter_context(journal.process(
            config, load_model=load_model, save_model=save_model,
            enable_visual_exposure=enable_exposure,
            motor_homeostasis_input_rate=motor_homeostasis_input_rate,
            motor_homeostasis_current_limit=motor_homeostasis_current_limit or 0.0,
            motor_homeostasis_learning=motor_homeostasis_learning,
            motor_homeostasis_metaplasticity=motor_homeostasis_metaplasticity,
            resume_motor_homeostasis=resume_motor_homeostasis,
        ))
        partitions.check_header(config, header)
        if "framework_revision" in header:
            # The pinned build can differ from the neighboring working tree.
            meta["framework_revision"] = header["framework_revision"]
        if load_model:
            executed = journal.native_feedback(old, header)
        else:
            executed = restore_model(parent, query, header, config) if parent else []
        blocked = old["native"].get("last_blocked_motion") if load_model else None
        samples = Resources(pid)
        camera = Path(temp) / "camera.ppm"
        journal.store(folder / "header.json.gz", header)
        with session(state / "qmp.sock", timeout=DESKTOP_QMP_TIMEOUT) as stream:
            if education or meta.get("isolated_test") or independent or return_sample:
                meta["guest_devices"] = classroom.check_device(stream, state, training=bool(education))
            if library is not None:
                blocks = [device["inserted"] for device in request(stream, "query-block")
                          if device.get("inserted", {}).get("node-name") == "nerva-library"]
                if len(blocks) != 1 or not blocks[0].get("ro"):
                    raise ValueError("the local library disk must be attached read-only")
            if not args.start_current:
                snapshot(stream, name=old["snapshot"] if parent else args.start_snapshot or "desktop")
            with (folder / "actions.jsonl").open("x") as actions, (folder / "journal.jsonl").open("x") as log:
                def action(item):
                    print(journal.compact(item), file=actions, flush=True)

                device = Device(stream, action)
                if args.mode in ("pointer", "desktop", "desktop-peak"):
                    device.configure_pointer(old.get("pointer") if parent else None)
                if (motion_feedback or return_sample) and device.pointer is None:
                    raise ValueError("motion feedback or guest return requires an absolute pointer")
                recorder = None if args.decision_frames_only else Recorder(state, folder)
                capture = nullcontext() if recorder is None else recorder.capture()
                index = 0
                with capture, classroom.session(state, folder, device, args, education) as room:
                    meta["clock"] = now() if recorder is None else recorder.start
                    journal.store(folder / "meta.json", meta)
                    try:
                        if task and not parent:
                            instruction.present(device, task, camera, handover=not args.glyph_session,
                                                preopened=args.preopened, evidence=folder,
                                                fixed_clock=args.fixed_clock, match_start=args.match_start,
                                                match_panel=args.match_panel, steady_type=args.steady_type)
                            if args.glyph_session:
                                glyph_session.prepare(device)
                        elif task or independent:
                            if args.start_current or args.match_start:
                                request(stream, "screendump", filename=str(camera))
                                if args.match_start:
                                    instruction.check_start(camera, args.match_start)
                                with Image.open(camera) as screen:
                                    screen.save(folder / "start.png")
                            action(dict(t=now(), origin="extern", type="handover", values=[]))
                        for phase, app in enumerate(args.apps):
                            if app != "continue":
                                if return_sample:
                                    guarded_frame(stream, camera, return_sample, device, folder, meta, index, action)
                                action(dict(t=now(), origin="extern", type="open", values=[app]))
                                device.launch(app)
                            for _ in range(args.steps):
                                if room and index and index == education["midpoint"]:
                                    room.half()
                                if recorder is not None:
                                    recorder.check()
                                if return_sample:
                                    guarded_frame(stream, camera, return_sample, device, folder, meta, index, action)
                                else:
                                    request(stream, "screendump", filename=str(camera))
                                t = now()
                                if stop_samples:
                                    with Image.open(camera) as frame:
                                        boundary = visual_events.first_visible(frame, stop_samples)
                                    if boundary is not None:
                                        image = journal.save_frame(folder, camera)
                                        meta["stop"] = dict(marker=boundary, frame=image, index=index, t=t)
                                        break
                                result = query(journal.observation(camera, executed, blocked))
                                decided = now()
                                keys = transmitted(args.mode, header["keys"], result, index, args.act_every)
                                if phase in rest:
                                    # The reported candidates remain visible in result["keys"].
                                    # The next step only receives what was actually sent.
                                    keys = []
                                    blocked_motion = None
                                else:
                                    blocked_motion = apply(device, keys, "neuronal", args.mode, args.delay)
                                image = journal.save_frame(folder, camera)
                                row = dict(i=index, t=t, decided=decided, phase=phase, app=app,
                                           image=image, executed=executed, sent=keys, system=samples.read())
                                for key in ("keys", "motor", "start", "end", "model_us", "spikes",
                                            "active", "synapses", "increase", "decrease", "movement",
                                            "inhibitory", "regions", "homeostasis", "copies", "feedback"):
                                    row[key] = result.pop(key)
                                row.update(formed=len(result["growth"]), removed=len(result["pruned"]),
                                           structure=result["structure"] is not None,
                                           identical=result.pop("identical", None))
                                if motion_feedback:
                                    row.update(blocked_feedback=blocked, blocked_motion=blocked_motion)
                                    blocked = blocked_motion
                                journal.store(folder / "windows" / f"{index}.json.gz", result)
                                print(journal.compact(row), file=log, flush=True)
                                executed = keys
                                if index % 20 == 0 and args.teaching != "human":
                                    print(index, app, row["spikes"], keys, flush=True)
                                index += 1
                                time.sleep(max(0, args.delay - (now() - t) / 1e6))
                            device.release()
                            if "stop" in meta:
                                break
                        time.sleep(3 if room else 1)
                        if args.glyph_session:
                            glyph_session.event(device, "checkpoint")
                            snapshot(stream, True, meta["snapshot"])
                            glyph_session.collect(device, folder)
                    finally:
                        device.release()
                meta["pointer"] = device.pointer
            if args.checkpoint and not args.glyph_session and "stop" not in meta:
                if independent or rest:
                    save_independent_snapshot(
                        stream, observer, folder, meta, save_model, header.get("offset", 0),
                        index, executed, blocked,
                    )
                else:
                    snapshot(stream, True, meta["snapshot"])
            elif not args.checkpoint:
                meta["snapshot"] = None
    if education and education["model"]:
        meta["dialogue_sha256"] = journal.fingerprint(folder / "dialogue.jsonl")
    if not meta.pop("guest_snapshot_pending", False):
        record_observation_boundary(
            folder, meta, save_model, header.get("offset", 0), index, executed, blocked,
        )
    meta["completed"] = time.time()
    journal.store(folder / "meta.json", meta)


def argument_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--name", default="Desktop")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--cells", type=int, default=256)
    parser.add_argument("--fanout", type=int, choices=range(4, 17), default=4)
    partitions.add_arguments(parser)
    parser.add_argument("--resolution", type=int, choices=[8, 16, 64], default=16)
    parser.add_argument("--rgb", action="store_true")
    parser.add_argument("--frozen", action="store_true")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--no-feedback", action="store_true")
    parser.add_argument("--architecture", choices=["cortical", "hippocampal"], default="cortical")
    parser.add_argument("--pair-stdp", action="store_true", help="hold pair STDP fixed across architectures")
    parser.add_argument("--rate-correction", action="store_true",
                        help="use the existing local pair rate estimator with a two-second time constant")
    parser.add_argument("--motor-ltp-scale", type=float,
                        help="scale potentiation of motor afferents between zero and one")
    parser.add_argument("--motor-ltd-scale", type=float,
                        help="scale depression of motor afferents between zero and one")
    parser.add_argument("--motor-metaplasticity", action="store_true",
                        help="adapt motor-afferent LTP and LTD locally while running pair STDP")
    parser.add_argument("--motor-homeostasis-input-rate", type=float,
                        help="run motor-only homeostasis on a carried native checkpoint with frozen weights")
    parser.add_argument("--motor-homeostasis-current-limit", type=float,
                        help="upper bound for motor intrinsic current during a new trial, default 0")
    parser.add_argument("--motor-homeostasis-learning", action="store_true",
                        help="retain local synaptic learning during the motor homeostasis trial")
    parser.add_argument("--motor-homeostasis-metaplasticity", action="store_true",
                        help="enable adaptive gains on the active pair learning rule in this trial")
    parser.add_argument("--distributed", action="store_true", help="cover all core cells and balance motor pool sizes")
    parser.add_argument("--motor-scale", type=float, help="multiplier on initial motor projection weights")
    parser.add_argument("--coding", choices=["poisson", "on_off", "deterministic"], default="poisson")
    parser.add_argument("--visual-exposure", action="store_true",
                        help="use bounded brightness adaptation in the visual receptor fields")
    parser.add_argument("--keyboard", choices=["navigation", "full", "ad", "wasd"], default="navigation")
    parser.add_argument("--mode", choices=["tap", "held", "pointer", "desktop", "desktop-peak"], default="tap")
    parser.add_argument("--steps", type=int, default=100, help="steps per application")
    parser.add_argument("--decision-frames-only", action="store_true",
                        help="store each observed frame and the decision journal without continuous video")
    parser.add_argument("--act-every", type=int, default=1,
                        help="external tap clock for preopened trials, release every Nth decision")
    parser.add_argument("--delay", type=float, default=0.20, help="minimum seconds between camera requests")
    parser.add_argument("--apps", nargs="+")
    parser.add_argument("--rest-phase", action="append", type=int, default=[],
                        help="zero-based continue phase with motor delivery disconnected and learning on")
    parser.add_argument("--independent-desktop", action="store_true",
                        help="leave application choice to the model throughout the session")
    parser.add_argument("--split-desktop-motor", action="store_true",
                        help="read one mouse channel and one ordinary key independently")
    parser.add_argument("--blocked-motion-inhibition", type=float,
                        help="local inhibitory pulse after a desktop direction hits the travel limit")
    parser.add_argument("--desktop-direction-regulation", action="store_true",
                        help="read directions separately with local use and travel-limit penalties")
    parser.add_argument("--desktop-button-regulation", action="store_true",
                        help="reduce repeated clicks and wheel commands in their own competition")
    parser.add_argument("--social", choices=tuple(classroom.KEYS),
                        help="external classroom condition for task-free exploration")
    parser.add_argument("--partner-port", type=int, default=11434)
    parser.add_argument("--min-reply-ms", type=int, default=0,
                        help="external partner minimum processing time, 0 to 2000 ms")
    parser.add_argument("--partner-model", default=classroom.partner.MODEL)
    parser.add_argument("--teaching", choices=classroom.partner.TEACHING, default="dialogue",
                        help="external partner role in the classroom, conflict starts with false labels")
    parser.add_argument("--task", help="facilitator writes this assignment in Aufgabe.txt before handover")
    parser.add_argument("--preopened", action="store_true", help="development only, leave Aufgabe.txt open")
    parser.add_argument("--steady-type", type=int, choices=(10, 28),
                        help="external setup in Xfce and Mousepad, steady caret and font size in points")
    parser.add_argument("--fixed-clock", action="store_true", help="external setup replaces the panel clock with a dash")
    parser.add_argument("--match-start", type=Path, help="lab-only full desktop reference before handover")
    parser.add_argument("--match-panel", type=Path, help="verify the fixed Xfce clock before typing a new task")
    parser.add_argument("--glyph-session", action="store_true",
                        help="external terminal setup and post-checkpoint calibration, two keys only")
    parser.add_argument("--checkpoint", action="store_true")
    parser.add_argument("--save-model", action="store_true", help="save a model even without a VM snapshot")
    start = parser.add_mutually_exclusive_group()
    start.add_argument("--resume", type=Path, help="restore the guest and its corresponding model")
    start.add_argument("--carry-model", type=Path, help="reuse a saved network in a new guest environment")
    parser.add_argument("--carry-observer", type=Path, help="original observer program for an explicit native transfer")
    parser.add_argument("--start-current", action="store_true",
                        help="start a new independent session from the prepared running guest")
    parser.add_argument("--start-snapshot", help="named guest snapshot for a new independent desktop session")
    parser.add_argument("--stop-marker", nargs=7, action="append", default=[],
                        metavar=("LABEL", "REFERENCE", "INDEX", "LEFT", "TOP", "RIGHT", "BOTTOM"),
                        help="archive the first matching camera frame and stop before sending an action")
    parser.add_argument("--return-guest-marker", nargs=6, action="append", default=[],
                        metavar=("DIRECTORY", "INDEX", "LEFT", "TOP", "RIGHT", "BOTTOM"),
                        help="restore only the guest on an exact login marker during an open schedule")
    return parser


def main():
    run(argument_parser().parse_args())


if __name__ == "__main__":
    main()
