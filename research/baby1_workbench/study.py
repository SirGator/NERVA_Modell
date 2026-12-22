"""Run Baby-1 on the offline desktop with durable multi-function trials."""

import argparse
import gzip
import hashlib
import json
import re
from collections import Counter, deque
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from baby0.guest import NOTE_INSTRUCTION_PREFIX, NOTE_SYMBOL_SUFFIX
from baby0.state import Journal, atomic, checkpoint, environment, load, locked, organism, verify
from baby0.vm import (
    ACTIONS, FUNCTIONS, guest, motion, rendered_cursor_matches, require,
)
from context_desktop_loop import study as desktop
from ndm_desktop.model import digest, exchange
from neural_scaling import runner
from sensor_adaptation.capture import place

from . import layout
from .workflow import NoteWorkflow

STEP_US = 24_000
MAX_JOURNAL_BYTES = 8 * 1024**3
ORIGINS = ((340, 194), (340, 394), (940, 394))
ARMS = ("joint", "frozen", "random")
FOLLOWUP_ARMS = ("joint", "joint-tie-break", "random")
QUORUM_WINDOW_ARM = "joint-quorum-window"
MOTOR_REGULATION_ARM = "joint-motor-regulation"
FROZEN_MOTOR_REGULATION_ARM = "frozen-motor-regulation"
MOTOR_HOMEOSTASIS_ARM = "joint-motor-homeostasis"
SENSORY_ADAPTATION_ARM = "joint-sensory-adaptation"
MOTOR_REGULATION_ARMS = (MOTOR_REGULATION_ARM, MOTOR_HOMEOSTASIS_ARM, SENSORY_ADAPTATION_ARM,
                         FROZEN_MOTOR_REGULATION_ARM)
MOTOR_REGULATION_DECAY_US, MOTOR_REGULATION_USE_US = 8, 48
MOTOR_REGULATION_BLOCKED_US, MOTOR_REGULATION_LIMIT_US = 96, 512
BLOCKED_QUORUM_RECOVERY_ARM = "joint-blocked-quorum-recovery"
BLOCKED_QUORUM_RECOVERY_STEPS = {
    BLOCKED_QUORUM_RECOVERY_ARM: 1, "joint-blocked-quorum-recovery-two-step": 2,
}
QUORUM_WINDOWS_US = {
    QUORUM_WINDOW_ARM: 15, "joint-quorum-window-22": 22,
    **dict.fromkeys((*BLOCKED_QUORUM_RECOVERY_STEPS, *MOTOR_REGULATION_ARMS), 15),
}
MOTOR_ACTIONS = ("left", "right", "up", "down", "click", "a", "b")
MOTOR_ADAPTATION_ARMS = (
    "joint-motor-adaptation", "joint-motor-adaptation-two-step", "joint-motor-slow-threshold",
)
TIE_BREAK_ARMS = {"joint-tie-break", *QUORUM_WINDOWS_US, *MOTOR_ADAPTATION_ARMS}
LEARNING_ARMS = {"joint", *TIE_BREAK_ARMS} - {FROZEN_MOTOR_REGULATION_ARM}


def earliest_group(result, *, window_us=0, excluded=()):
    quorums = result["quorum_us"]
    require(len(quorums) == len(MOTOR_ACTIONS), "wrong motor quorum count")
    candidates = [(action, value) for action, value in zip(MOTOR_ACTIONS, quorums, strict=True)
                  if value is not None and action not in excluded]
    earliest = min((value for _, value in candidates), default=None)
    return tuple(action for action, value in candidates if value - earliest <= window_us)


def validate_click(event):
    require(event.get("click") in FUNCTIONS and type(event.get("used")) is bool,
            "invalid click receipt")
    sent = event["click"] == "post" and event["used"]
    require(set(event) == ({"click", "used", "post"} if sent else {"click", "used"}),
            "invalid click receipt fields")
    if sent:
        require(isinstance(event["post"], str) and re.fullmatch(r"[ab]{1,48}", event["post"]),
                "invalid posted text")


def reachable_action(result, xy):
    action = result["action"]
    if not motion(xy, action)[2]:
        return action
    candidates = (
        (time_us, index, candidate)
        for index, (candidate, time_us) in enumerate(
            zip(MOTOR_ACTIONS, result["quorum_us"], strict=True)
        )
        if time_us is not None and not motion(xy, candidate)[2]
    )
    return min(candidates, default=(None, None, "wait"))[2]


def cycle_exit_action(result, xy, history):
    action = reachable_action(result, xy)
    if len(history) != 4:
        return action
    a, b, c, d = history
    if a != c or b != d or a == b or motion(xy, action)[0] != a:
        return action
    candidates = (
        (time_us, index, candidate)
        for index, (candidate, time_us) in enumerate(
            zip(MOTOR_ACTIONS, result["quorum_us"], strict=True)
        )
        if time_us is not None and motion(xy, candidate)[0] not in (a, b)
    )
    return min(candidates, default=(None, None, action))[2]


def stationary_action_reentry(history, action):
    """Return whether an action returns to a two-action alternation."""
    return len(history) == 2 and action == history[0] and action != history[1]


def reachable_quorum_delays(result, xy):
    """Return earliest usable action and movement delays from the first quorum."""
    quorums = result["quorum_us"]
    first = min((time for time in quorums if time is not None), default=None)
    if first is None:
        return None, None
    reachable, displacing = [], []
    for candidate, time in zip(MOTOR_ACTIONS, quorums, strict=True):
        if time is not None:
            position, _, blocked = motion(xy, candidate)
            if not blocked:
                reachable.append(time - first)
                if position != xy:
                    displacing.append(time - first)
    return min(reachable, default=None), min(displacing, default=None)


def note_instruction(target, *, symbols=False):
    require(isinstance(target, str) and re.fullmatch(r"[ab]{2,16}", target),
            "note target must contain 2 to 16 letters a or b")
    require(not symbols or len(target) == 2, "note symbols require exactly two letters")
    return NOTE_INSTRUCTION_PREFIX + target + (NOTE_SYMBOL_SUFFIX if symbols else "")


def queue_motor_feedback(model, action):
    require(exchange(model.proc, {"blocked_motion": action}) == {"feedback_queued": True},
            "native motor feedback was not confirmed")


def run(folder, seed, arm, block_steps, target, every, resume, keep_frames,
        reachable_quorum=False, avoid_position_cycle=False, motor_feedback=False, *,
        note_target=None, note_symbols=False, verify_rendered_cursor=False, painted_cursor_only=False,
        relocated_layout=False):
    require(not note_symbols or note_target is not None, "note symbols require a note target")
    instruction = (note_instruction(note_target, symbols=note_symbols)
                   if note_target is not None else None)
    require(not motor_feedback or (arm in ("joint-tie-break", QUORUM_WINDOW_ARM, *MOTOR_REGULATION_ARMS, *BLOCKED_QUORUM_RECOVERY_STEPS)
                                    and not reachable_quorum),
            "motor feedback requires native quorum selection")
    require(arm not in (*BLOCKED_QUORUM_RECOVERY_STEPS, *MOTOR_REGULATION_ARMS) or motor_feedback,
            "selected motor arm requires blocked-motion feedback")
    require(not avoid_position_cycle or reachable_quorum,
            "position cycle control requires reachable quorum")
    require(not reachable_quorum or arm in TIE_BREAK_ARMS,
            "reachable quorum control requires a native tie-breaking arm")
    require(block_steps > 0 and target > 0 and every > 0, "positive step counts required")
    guest_source = layout.guest_source(painted_cursor_only, relocated_layout)
    with locked(folder, resume):
        cfg = dict(seed=seed, sensor=desktop.SENSOR, arm=arm, block_steps=block_steps,
                   step_us=STEP_US, environment=environment(painted_cursor_only=painted_cursor_only,
                                                           guest_source=guest_source),
                   keep_frames=keep_frames)
        if reachable_quorum:
            cfg["reachable_quorum"] = True
        if avoid_position_cycle:
            cfg["avoid_position_cycle"] = True
        if motor_feedback:
            cfg["motor_feedback"] = True
        if instruction is not None:
            cfg["note_target"] = note_target
        if note_symbols:
            cfg["note_symbols"] = True
        if verify_rendered_cursor:
            cfg["verify_rendered_cursor"] = True
        if painted_cursor_only:
            cfg["painted_cursor_only"] = True
        if relocated_layout:
            cfg["relocated_layout"] = True
        if resume:
            directory, saved = verify(folder)
            require(cfg == load(folder / "manifest.json"), "run configuration differs")
            require(target > saved["step"], "target must exceed the checkpoint step")
        else:
            directory, saved = None, {}
            atomic(folder / "manifest.json", cfg, durable=True)
        state = dict(step=saved.get("step", 0), xy=saved.get("xy", desktop.ORIGIN))
        history = [tuple(xy) for xy in saved.get("position_history", ())]
        if directory is not None:
            state["slot"] = saved["slot"]
        frames = folder / "frames"
        if keep_frames:
            frames.mkdir(mode=0o700, exist_ok=True)
        with ((folder / "journal.jsonl").open("r+b" if resume else "x+b") as stream,
              guest(folder, directory / "vm.bin" if directory else None, state["xy"],
                    guest_source=guest_source) as vm,
              organism(folder, cfg, directory / "model.ndm" if directory else None) as model):
            vm.verify_rendered_cursor = verify_rendered_cursor
            log = Journal(folder, stream, saved, max_bytes=MAX_JOURNAL_BYTES)
            screen, _ = vm.settled_frame()
            key = digest(screen)
            require(not resume or key == saved["after"], "guest image differs after restore")
            log.append("start", step=state["step"], rgb=key, resume=resume)
            if keep_frames:
                desktop.keep_rgb(frames, screen)
            if instruction is not None and not resume:
                vm.send_text(instruction)
                screen, _ = vm.settled_frame()
                after = digest(screen)
                require(after != key, "note instruction did not change the guest image")
                log.append("note_instruction", step=0, rgb=key, after=after, text=instruction)
                key = after
                if keep_frames:
                    desktop.keep_rgb(frames, screen)
            while state["step"] < target:
                if state["step"] % block_steps == 0:
                    block = state["step"] // block_steps
                    origin = ORIGINS[block % len(ORIGINS)]
                    if relocated_layout and block >= len(ORIGINS) and block % len(ORIGINS) == 0:
                        layout_index = layout.layout_for_block(block, len(ORIGINS))
                        layout.move_layout(vm, layout_index)
                        screen, _ = vm.settled_frame()
                        after = digest(screen)
                        require(after != key, "relocated workbench frame did not change")
                        log.append("layout", step=state["step"], block=block, layout=layout_index,
                                   rgb=key, after=after)
                        key = after
                        if keep_frames:
                            desktop.keep_rgb(frames, screen)
                    place(vm, origin)
                    history.clear()
                    screen, _ = vm.settled_frame()
                    after = digest(screen)
                    state["xy"] = vm.xy
                    log.append("position", step=state["step"], block=block, rgb=key,
                               after=after, xy=state["xy"])
                    key = after
                    if keep_frames:
                        desktop.keep_rgb(frames, screen)
                result = model.step(screen)
                require(result["step"] == state["step"] + 1 and result["mode"] == arm, "model clock")
                action = result["action"]
                decision = {}
                if reachable_quorum:
                    action = (cycle_exit_action(result, vm.xy, history) if avoid_position_cycle
                              else reachable_action(result, vm.xy))
                    decision["applied"] = action
                impact = vm.act(action, "model")
                screen, reads = vm.settled_frame()
                if motor_feedback and impact["blocked"]:
                    queue_motor_feedback(model, action)
                    decision["feedback"] = action
                after = digest(screen)
                log.append("live", step=result["step"], rgb=key, after=after,
                           reads=reads, result=result, **decision, **impact)
                key = after
                state.update(step=result["step"], xy=vm.xy)
                if avoid_position_cycle:
                    history = [*history[-3:], vm.xy]
                    state["position_history"] = history
                if keep_frames:
                    desktop.keep_rgb(frames, screen)
                if state["step"] % every == 0 or state["step"] == target:
                    screen = checkpoint(folder, log, vm, model, state, screen, cfg,
                                        guest_source=guest_source)
                    key = digest(screen)
                    if keep_frames:
                        desktop.keep_rgb(frames, screen)
                    print(seed, arm, "checkpoint", state["step"], flush=True)


def replay(folder, cfg, rows):
    painted = cfg.get("painted_cursor_only", False)
    source = layout.guest_source(painted, cfg.get("relocated_layout", False))
    require(cfg["keep_frames"] and environment(painted_cursor_only=painted, guest_source=source)
            == cfg["environment"], "different replay inputs")
    with TemporaryDirectory() as work:
        root = Path(work)
        with organism(root, cfg, None) as model:
            for row in rows:
                if row["kind"] == "live":
                    frame = desktop.read_rgb(folder / "frames", row["rgb"])
                    require(model.step(frame) == row["result"], "native response diverged")
                    desktop.read_rgb(folder / "frames", row["after"])
                    if "feedback" in row:
                        queue_motor_feedback(model, row["feedback"])
                elif row["kind"] == "checkpoint":
                    require(model.save(root / f'checkpoint-{row["step"]}.ndm') == row["model"],
                            "native checkpoint diverged")


def audit(folder, archive=None, replay_native=False, *, at_step=None, from_step=None):
    require(at_step is None or (at_step > 0 and archive is None and not replay_native),
            "checkpoint selection requires a positive summary step")
    require(from_step is None or (at_step is not None and 0 <= from_step < at_step),
            "interval requires an earlier checkpoint or the initial observation")
    slot, snapshot = verify(folder)
    require(0 < snapshot["offset"] <= MAX_JOURNAL_BYTES, "journal bounds")
    cfg = load(folder / "manifest.json")
    frame = gzip.decompress((slot / "screen.rgb.gz").read_bytes())
    require(digest(frame) == snapshot["after"], "checkpoint frame differs")
    if cfg.get("verify_rendered_cursor"):
        require(rendered_cursor_matches(frame, snapshot["xy"]),
                "checkpoint rendered cursor differs")
    rows = []
    step, xy, key = 0, desktop.ORIGIN, None
    discovered = set()
    reused = set()
    first_uses = {}
    successful = changes = blocked_moves = interventions = feedback_count = 0
    actions = Counter()
    note_target = cfg.get("note_target")
    note_symbols = cfg.get("note_symbols", False)
    require(not note_symbols or note_target is not None, "note symbols require a note target")
    instruction = (note_instruction(note_target, symbols=note_symbols)
                   if note_target is not None else None)
    instructed = False
    workflow = NoteWorkflow(target=note_target)
    position_tail = []
    cycle_exits = 0
    alternating_steps = longest_alternation = 0
    check_points = []
    positioned_blocks = 0
    restarts = []
    last_us = 0
    inventory = None
    summary = None
    requested_step = snapshot["step"] if at_step is None else at_step
    interval_start = None
    interval_target_start = {}
    interval_uses = Counter()
    interval_blocked_actions = Counter()
    interval_blocked_with_alternative = 0
    interval_blocked_movement_delays = []
    interval_cycle_reentries = interval_cycle_exit_options = 0
    interval_position_changes = 0
    interval_quorums = Counter(dict.fromkeys(MOTOR_ACTIONS, 0))
    interval_homeostasis_changes = Counter(dict.fromkeys(MOTOR_ACTIONS, 0))
    interval_click_delays = Counter()
    interval_eligible_click_quorums = 0
    interval_recovery_decisions = interval_recovery_changed_candidates = 0
    interval_regulation_changes = interval_regulation_enabled_clicks = 0
    click_index = MOTOR_ACTIONS.index("click")
    quorum_window = QUORUM_WINDOWS_US.get(cfg["arm"], 0)
    recovery_steps = BLOCKED_QUORUM_RECOVERY_STEPS.get(cfg["arm"], 0)
    require(not recovery_steps or cfg.get("motor_feedback"),
            "blocked quorum recovery requires motor feedback")
    previous_blocked = deque(maxlen=recovery_steps)
    regulates_motor = cfg["arm"] in MOTOR_REGULATION_ARMS
    maintains_motor = cfg["arm"] == MOTOR_HOMEOSTASIS_ARM
    motor_regulation = [0] * len(MOTOR_ACTIONS)
    require(not regulates_motor or cfg.get("motor_feedback"), "motor regulation requires blocked-motion feedback")
    stationary_actions = deque(maxlen=2)
    stationary_steps = longest_stationary_alternation = 0
    stationary_reentries = 0
    layout_index = 0
    layout_changes = []

    with (folder / "journal.jsonl").open("rb") as stream:
        checkpoint_hash = hashlib.sha256()
        while stream.tell() < snapshot["offset"]:
            line = stream.readline()
            require(bool(line) and line.endswith(b"\n"), "truncated journal")
            checkpoint_hash.update(line)
            row = json.loads(line)
            kind = row["kind"]
            require(row["us"] >= last_us, "measurement clock differs")
            last_us = row["us"]
            require(row["step"] == step + (kind == "live"), "journal step differs")
            if kind == "start":
                require(row["resume"] == (key is not None), "restart marker differs")
                require(key is None or row["rgb"] == key, "resume image differs")
                if row["resume"]:
                    restarts.append(step)
                elif from_step == 0:
                    interval_start = (successful, blocked_moves, actions.copy(), row["us"])
                    interval_target_start = workflow.target_counts()
                key = row["rgb"]
            elif kind == "note_instruction":
                require(instruction is not None and not instructed and step == 0
                        and positioned_blocks == 0 and key is not None
                        and row["text"] == instruction and row["rgb"] == key and row["after"] != key,
                        "note instruction differs")
                instructed = True
                key = row["after"]
            elif kind == "layout":
                block, remainder = divmod(step, cfg["block_steps"])
                next_layout = layout.layout_for_block(block, len(ORIGINS))
                require(cfg.get("relocated_layout") and remainder == 0
                        and block == row["block"] == positioned_blocks
                        and block >= len(ORIGINS) and block % len(ORIGINS) == 0
                        and row["layout"] == next_layout != layout_index
                        and row["rgb"] == key and row["after"] != key, "unexpected layout transition")
                layout_index = next_layout
                layout_changes.append(step)
                key = row["after"]
            elif kind in ("position", "settled"):
                require(row["rgb"] == key, "unlinked environment transition")
                if kind == "position":
                    block, remainder = divmod(step, cfg["block_steps"])
                    require(remainder == 0 and row["block"] == block == positioned_blocks,
                            "position outside block boundary")
                    if cfg.get("relocated_layout"):
                        require(layout_index == layout.layout_for_block(block, len(ORIGINS)),
                                "missing layout transition")
                    positioned_blocks += 1
                    position_tail.clear()
                    alternating_steps = 0
                    stationary_actions.clear()
                    stationary_steps = 0
                    xy = tuple(row["xy"])
                    require(xy == ORIGINS[block % len(ORIGINS)], "position differs from curriculum")
                key = row["after"]
            elif kind == "live":
                require(instructed == (instruction is not None), "missing note instruction")
                require(positioned_blocks == step // cfg["block_steps"] + 1,
                        "unexpected block position")
                result = row["result"]
                action = result["action"]
                require(action in ACTIONS and result["step"] == row["step"]
                        and result["mode"] == cfg["arm"], "invalid native action or clock")
                eligible = earliest_group(result)
                strict = eligible[0] if len(eligible) == 1 else "wait"
                require(result["native"] == strict, "native quorum readout differs")
                candidates = eligible
                excluded = tuple(direction for direction in previous_blocked if direction is not None)
                if regulates_motor:
                    motor_regulation = [max(0, value - MOTOR_REGULATION_DECAY_US) for value in motor_regulation]
                    require(result.get("motor_regulation_us") == motor_regulation, "motor regulation differs")
                    choice_result = {"quorum_us": [
                        None if time is None else time + penalty
                        for time, penalty in zip(result["quorum_us"], motor_regulation, strict=True)
                    ]}
                else:
                    require("motor_regulation_us" not in result, "unexpected motor regulation")
                    choice_result = result
                if maintains_motor:
                    maintained = result.get("motor_homeostasis_changes")
                    require(isinstance(maintained, list) and len(maintained) == len(MOTOR_ACTIONS)
                            and all(type(value) is int and 0 <= value <= 4 for value in maintained),
                            "invalid motor homeostasis telemetry")
                else:
                    require("motor_homeostasis_changes" not in result, "unexpected motor homeostasis")
                if quorum_window:
                    candidates = earliest_group(choice_result, window_us=quorum_window, excluded=excluded)
                    require(action in (candidates or ("wait",)), "action escaped the quorum window")
                elif cfg["arm"] in TIE_BREAK_ARMS and len(eligible) > 1:
                    require(action in eligible, "tie resolution escaped the earliest group")
                elif cfg["arm"] != "random":
                    require(action == strict, "external action")
                if cfg["arm"] in MOTOR_ADAPTATION_ARMS and action != "wait":
                    require(result.get("motor_adaptation") == action, "native adaptation differs")
                else:
                    require("motor_adaptation" not in result, "unexpected native adaptation")
                observed_inventory = tuple(result[field] for field in ("cells", "edges", "topology"))
                if inventory is None:
                    inventory = observed_inventory
                require(observed_inventory == inventory, "native inventory changed")
                require(cfg["arm"] in LEARNING_ARMS or result["changes"] == 0, "frozen weights changed")
                if cfg.get("reachable_quorum"):
                    action = reachable_action(result, xy)
                    if cfg.get("avoid_position_cycle"):
                        selected = cycle_exit_action(result, xy, position_tail)
                        cycle_exits += selected != action
                        action = selected
                    require(row.get("applied") == action, "reachable action differs")
                    interventions += action != result["action"]
                else:
                    require("applied" not in row, "unexpected host action")
                previous_xy = xy
                xy, clipped, blocked = motion(xy, action)
                require((list(xy), clipped, blocked) ==
                        (row["xy"], row["clipped"], row["blocked"]), "motion differs")
                require(row["rgb"] == key and row["reads"] >= 2, "physical image chain differs")
                if len(position_tail) >= 2 and xy == position_tail[-2] and xy != position_tail[-1]:
                    alternating_steps = max(3, alternating_steps + 1)
                    longest_alternation = max(longest_alternation, alternating_steps)
                    if from_step is not None and from_step <= step < requested_step:
                        interval_cycle_reentries += 1
                        alternative = cycle_exit_action(result, previous_xy, position_tail)
                        interval_cycle_exit_options += motion(previous_xy, alternative)[0] not in (
                            position_tail[-2], position_tail[-1]
                        )
                else:
                    alternating_steps = 0
                position_tail = [*position_tail[-3:], xy]
                if from_step is not None and from_step <= step < requested_step:
                    interval_eligible_click_quorums += "click" in candidates
                    if regulates_motor:
                        raw_candidates = earliest_group(result, window_us=quorum_window)
                        interval_regulation_changes += candidates != raw_candidates
                        interval_regulation_enabled_clicks += "click" in candidates and "click" not in raw_candidates
                    if excluded:
                        interval_recovery_decisions += 1
                        interval_recovery_changed_candidates += (
                            candidates != earliest_group(result, window_us=quorum_window)
                        )
                    quorums = result["quorum_us"]
                    interval_quorums.update(channel for channel, time in zip(MOTOR_ACTIONS, quorums, strict=True)
                                            if time is not None)
                    if maintains_motor:
                        interval_homeostasis_changes.update(dict(zip(MOTOR_ACTIONS, maintained, strict=True)))
                    click_quorum = quorums[click_index]
                    if click_quorum is not None:
                        first_quorum = min(value for value in quorums if value is not None)
                        interval_click_delays[click_quorum - first_quorum] += 1
                    if blocked:
                        interval_blocked_actions[action] += 1
                        reachable, movement = reachable_quorum_delays(result, previous_xy)
                        interval_blocked_with_alternative += reachable is not None
                        if movement is not None:
                            interval_blocked_movement_delays.append(movement)
                    if xy != previous_xy:
                        interval_position_changes += 1
                        stationary_actions.clear()
                        stationary_steps = 0
                    else:
                        if stationary_action_reentry(stationary_actions, action):
                            stationary_reentries += 1
                            stationary_steps = max(3, stationary_steps + 1)
                            longest_stationary_alternation = max(
                                longest_stationary_alternation, stationary_steps,
                            )
                        else:
                            stationary_steps = 0
                        stationary_actions.append(action)
                if cfg.get("motor_feedback") and blocked:
                    require(row.get("feedback") == action, "blocked motion feedback differs")
                    feedback_count += 1
                    previous_blocked.append(action)
                else:
                    previous_blocked.append(None)
                    require("feedback" not in row, "unexpected motor feedback")
                if regulates_motor and action in MOTOR_ACTIONS:
                    channel = MOTOR_ACTIONS.index(action)
                    movement_penalty = MOTOR_REGULATION_BLOCKED_US if blocked else 0
                    motor_regulation[channel] = min(
                        MOTOR_REGULATION_LIMIT_US, motor_regulation[channel] + MOTOR_REGULATION_USE_US + movement_penalty,
                    )
                actions[action] += 1
                blocked_moves += blocked
                event = row["event"]
                if action == "click":
                    validate_click(event)
                    if cfg.get("relocated_layout"):
                        require(event["click"] == layout.function_at(xy, layout_index),
                                "click receipt differs from relocated panel")
                    if event["used"] and row["after"] != key:
                        function = event["click"]
                        successful += 1
                        first_uses.setdefault(function, row["step"])
                        if from_step is not None and from_step < row["step"] <= requested_step:
                            interval_uses[function] += 1
                        if step < len(ORIGINS) * cfg["block_steps"]:
                            discovered.add(function)
                        elif function in discovered:
                            reused.add(function)
                elif action in ("a", "b"):
                    require(event == {"key": action}, "invalid key receipt")
                else:
                    require(not event, "unexpected guest event")
                workflow.observe(event)
                changes += result["changes"]
                key = row["after"]
                step += 1
            elif kind == "checkpoint":
                require(row["after"] == key, "checkpoint differs from physical image")
                check_points.append(row)
                if step == from_step:
                    interval_start = (successful, blocked_moves, actions.copy(), row["us"])
                    interval_target_start = workflow.target_counts()
                if step == requested_step:
                    summary = dict(
                        seed=cfg["seed"], arm=cfg["arm"], steps=step,
                        model_us=step * cfg["step_us"], host_us=row["us"],
                        visible_uses=successful, discovered=sorted(discovered),
                        reused=sorted(reused), first_uses=first_uses.copy(),
                        action_counts=dict(sorted(actions.items())), blocked_moves=blocked_moves,
                        note_restorations=workflow.restorations, restored_posts=workflow.restored_posts,
                        interventions=interventions, longest_position_alternation=longest_alternation,
                        weight_changes=changes, checkpoints=[r["step"] for r in check_points],
                        restarts=restarts.copy(), journal_sha256=checkpoint_hash.hexdigest(),
                    )
                    if from_step is not None:
                        require(interval_start is not None, "interval starts without a committed checkpoint")
                        start_uses, start_blocked, start_actions, start_us = interval_start
                        require(sum(interval_uses.values()) == successful - start_uses,
                                "interval function counts differ")
                        summary["interval"] = dict(
                            from_step=from_step, to_step=step,
                            model_us=(step - from_step) * cfg["step_us"], host_us=row["us"] - start_us,
                            visible_uses=successful - start_uses,
                            function_uses=dict(sorted(interval_uses.items())),
                            previously_used_functions=sorted(
                                function for function in interval_uses if first_uses[function] <= from_step
                            ),
                            new_functions=sorted(
                                function for function in interval_uses if first_uses[function] > from_step
                            ),
                            action_counts=dict(sorted((actions - start_actions).items())),
                            blocked_moves=blocked_moves - start_blocked,
                            blocked_actions=dict(sorted(interval_blocked_actions.items())),
                            blocked_moves_with_reachable_quorum=interval_blocked_with_alternative,
                            blocked_moves_with_displacing_quorum=len(interval_blocked_movement_delays),
                            blocked_movement_delays_us=dict(
                                ties=interval_blocked_movement_delays.count(0),
                                minimum=min(interval_blocked_movement_delays, default=None),
                                median=median(interval_blocked_movement_delays)
                                if interval_blocked_movement_delays else None,
                                maximum=max(interval_blocked_movement_delays, default=None),
                            ),
                            position_changes=interval_position_changes,
                            motor_quorums=dict(interval_quorums),
                            click_quorums=sum(interval_click_delays.values()),
                            eligible_click_quorums=interval_eligible_click_quorums,
                            click_quorum_delays_us=dict(sorted(interval_click_delays.items())),
                            position_cycle_reentries=interval_cycle_reentries,
                            position_cycle_exit_options=interval_cycle_exit_options,
                            stationary_action_reentries=stationary_reentries,
                            longest_stationary_action_alternation=longest_stationary_alternation,
                        )
                        if regulates_motor:
                            summary["interval"].update(
                                regulation_changed_candidates=interval_regulation_changes,
                                regulation_enabled_click_quorums=interval_regulation_enabled_clicks,
                            )
                        if maintains_motor:
                            summary["interval"]["motor_homeostasis_changes"] = dict(interval_homeostasis_changes)
                        if recovery_steps:
                            summary["interval"].update(
                                recovery_decisions=interval_recovery_decisions,
                                recovery_changed_candidates=interval_recovery_changed_candidates,
                            )
                    if instruction is not None:
                        target_counts = workflow.target_counts()
                        summary.update(note_target=note_target, **target_counts)
                        if from_step is not None:
                            summary["interval"].update({
                                key: count - interval_target_start[key]
                                for key, count in target_counts.items()
                            })
                    if note_symbols:
                        summary["note_symbols"] = True
                    if cfg.get("reachable_quorum"):
                        summary["reachable_quorum"] = True
                    if cfg.get("avoid_position_cycle"):
                        summary["cycle_exits"] = cycle_exits
                    if cfg.get("relocated_layout"):
                        summary["layout_changes"] = layout_changes.copy()
                    if cfg.get("motor_feedback"):
                        summary["motor_feedback"] = feedback_count
            else:
                raise ValueError(f"unknown journal event {kind}")
            if archive is not None or replay_native:
                rows.append(row)
        require(stream.tell() == snapshot["offset"] and checkpoint_hash.hexdigest() == snapshot["journal"],
                "journal checksum differs")
    require(step == snapshot["step"] and key == snapshot["after"]
            and xy == tuple(snapshot["xy"]), "committed state differs")
    if cfg.get("avoid_position_cycle"):
        require(snapshot["position_history"] == [list(point) for point in position_tail],
                "committed position history differs")
    final = check_points[-1]
    require((final["model"], final["guest"]) == (snapshot["files"]["model.ndm"],
                                                snapshot["files"]["vm.bin"]), "checkpoint pair differs")
    require(summary is not None, "requested step has no committed checkpoint")
    if replay_native:
        replay(folder, cfg, rows)
    if archive is not None:
        runner.save(archive, {"config": cfg, "summary": summary, "journal": rows})
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--seed", type=int, default=90601)
    parser.add_argument("--arm", choices=tuple(dict.fromkeys((
        *ARMS, *FOLLOWUP_ARMS, *MOTOR_ADAPTATION_ARMS, *QUORUM_WINDOWS_US,
    ))), default="joint")
    parser.add_argument("--block-steps", type=int, default=12)
    parser.add_argument("--steps", type=int, default=72)
    parser.add_argument("--every", type=int, default=36)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--keep-frames", action="store_true")
    parser.add_argument("--reachable-quorum", action="store_true")
    parser.add_argument("--avoid-position-cycle", action="store_true")
    parser.add_argument("--motor-feedback", action="store_true")
    parser.add_argument("--verify-rendered-cursor", action="store_true")
    parser.add_argument("--painted-cursor-only", action="store_true",
                        help="hide the system pointer and retain the guest's painted cursor")
    parser.add_argument("--relocated-layout", action="store_true",
                        help="move the panels after each phase while preserving their state")
    parser.add_argument("--note-target", help="show a save, restore and send task in the guest")
    parser.add_argument("--note-symbols", action="store_true",
                        help="also display two large colored symbols for a two-letter target")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--audit", type=Path, help="audit and export the committed journal")
    mode.add_argument("--summary", action="store_true", help="audit the latest committed checkpoint")
    parser.add_argument("--at-step", type=int, help="select an earlier checkpoint for --summary")
    parser.add_argument("--replay-native", action="store_true")
    args = parser.parse_args()
    if args.at_step is not None and not args.summary:
        parser.error("--at-step requires --summary")
    if args.audit or args.summary or args.replay_native:
        print(json.dumps(audit(args.folder.resolve(), args.audit, args.replay_native,
                               at_step=args.at_step)))
    else:
        run(args.folder.resolve(), args.seed, args.arm, args.block_steps, args.steps,
            args.every, args.resume, args.keep_frames, args.reachable_quorum,
            args.avoid_position_cycle, args.motor_feedback, note_target=args.note_target,
            note_symbols=args.note_symbols, verify_rendered_cursor=args.verify_rendered_cursor,
            painted_cursor_only=args.painted_cursor_only, relocated_layout=args.relocated_layout)


if __name__ == "__main__":
    main()
