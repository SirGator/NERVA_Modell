mod learning;
mod partitions;
mod telemetry;

use nerva_qemu::{
    Result,
    capture::Frame,
    keyboard::{Key, Keyboard},
    qmp::Qmp,
    vision_encoder::Encoding,
};
use nerva_vm::{
    model::{
        Architecture, KeyboardLayout, LearningRule, Model, ModelConfig, ModelKind, SensorConfig,
        WINDOW_US,
    },
    visual_vm::DemoVm,
};
use serde_json::json;
use std::{
    env, fs,
    io::Write,
    path::PathBuf,
    sync::{
        Arc,
        atomic::{AtomicBool, Ordering},
    },
    thread,
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};

fn main() {
    if let Err(error) = run() {
        eprintln!("nerva-vm: {error}");
        std::process::exit(1);
    }
}

fn record_learning(report: &mut serde_json::Value, model: &Model, selected: LearningRule) {
    let active = if model
        .diagnostic_learning_rule()
        .three_factor_config()
        .is_some()
    {
        "ThreeFactor"
    } else {
        "PairStdp"
    };
    report["requested_learning_rule"] = json!(format!("{selected:?}"));
    report["learning_rule"] = json!(active);
    report["weight_update_mode"] = json!(format!(
        "{:?}",
        model.diagnostic_learning_rule().weight_update_mode()
    ));
    report["neuromodulation"] = json!(model.config().neuromodulation);
}

fn run() -> Result<()> {
    let mut args = env::args().skip(1);
    let command = args.next().unwrap_or_else(|| "help".into());
    if matches!(command.as_str(), "help" | "--help" | "-h") {
        println!(
            r#"Usage
  nerva-vm inspect [OPTIONS]
  nerva-vm probe P6_IMAGE [OPTIONS]
  nerva-vm demo [OPTIONS]
  nerva-vm smoke [OPTIONS]
  nerva-vm attach QMP_SOCKET [OPTIONS]
  nerva-vm layout

Offline
  inspect   Print the initial network, active learning rule and actual contacts.
  probe     Process one binary RGB PPM (P6) and report spikes and proposed keys.
  Neither command connects to a guest, executes keys or writes a session.

Model
  --seed N (42), --model recurrent|direct, --processing N (256)
  --architecture cortical|hippocampal (default cortical)
  --encoding brightness|change, --visual-exposure (with brightness)
  --sensor-resolution 8|16|64, --motor-decoder timing|count (default timing)
  --keyboard navigation|full|wasd|ad (attach defaults to navigation, others to full)
  --area-transition-width F (0.16, use 0 for sharp boundaries)
  --distributed-io (recurrent A/D), --no-feedback
  --core-graph (initial graph in inspect/probe, initial and final files in sessions)

Optional recurrent partitions
  --hemispheres N or --hemisphere-sizes N,N,... (sum must equal --processing)
  --bridges N (per cell, default 1 between parts and 0 for a single part)
  --layers N or --clusters N (equal subdivisions within every part)

Learning and development
  --learning-rule automatic|pair|three|three-accumulated (default automatic)
  --neuromodulation / --no-neuromodulation (on by default for hippocampal)
  --learning-audit (per-window learning.jsonl in sessions, inline JSON for probe)
  --learning-summary (count windows by observed changes, signals, rounding and carry)
  --frozen, --fixed-topology, --no-homeostasis
  --homeostasis-scope all|core|core_sensor|sensor|motor (default all)
  --initial-drive F (2.5), --pruning-min-us N (300000)

Guest sessions
  --steps N (40), --output NEW_DIRECTORY, --dashboard (write live observations)
  --record-frames (save numbered PPMs), --pulse-keys (release each decision)
  Navigation uses arrows, Enter, Esc and Backspace with automatic key pulses.
  It requires a unique maximum of at least three spikes.
  Demo and smoke boot a disposable VGA guest. Attach leaves the VM running.
  Smoke verifies A/D key effects and all 105 physical keyboard codes.
  Research protocols live in research/run.sh."#
        );
        return Ok(());
    }
    if command == "layout" {
        if args.next().is_some() {
            return Err("layout takes no arguments".into());
        }
        println!(
            "German ISO-105 keyboard; configure the guest with a German keymap.\nchannel\tkey\tqcode"
        );
        for key in Key::ALL {
            println!("{}\t{}\t{}", key.channel(), key.label(), key.qcode());
        }
        return Ok(());
    }
    let mut image = None;
    let socket = match command.as_str() {
        "demo" | "smoke" | "inspect" => None,
        "probe" => {
            image = Some(PathBuf::from(
                args.next().ok_or("probe requires one binary P6 image")?,
            ));
            None
        }
        "attach" => Some(PathBuf::from(
            args.next().ok_or("attach requires a QMP socket")?,
        )),
        _ => {
            return Err("unknown model command; use --help (research: research/run.sh)".into());
        }
    };
    let mut steps = if image.is_some() { 1usize } else { 40 };
    let mut model_config = ModelConfig::default();
    if socket.is_some() {
        model_config.keyboard = KeyboardLayout::Navigation;
    }
    let mut output = None;
    let mut dashboard_enabled = false;
    let mut sensor_resolution = SensorConfig::default().resolution;
    let mut visual_exposure = false;
    let mut record_frames = false;
    let mut core_graph = false;
    let mut pulse_keys = false;
    let mut neuromodulation_override = None;
    let mut learning_rule = None;
    let mut learning_audit = false;
    let mut learning_summary = false;
    let mut regions = partitions::Options::default();
    while let Some(option) = args.next() {
        match option.as_str() {
            "--hemispheres" | "--hemisphere-sizes" | "--bridges" | "--layers" | "--clusters" => {
                regions.set(&option, &args.next().ok_or("missing partition value")?)?;
            }
            "--steps" => steps = args.next().ok_or("missing step count")?.parse()?,
            "--seed" => model_config.seed = args.next().ok_or("missing seed")?.parse()?,
            "--sensor-resolution" => {
                sensor_resolution = args.next().ok_or("missing sensor resolution")?.parse()?;
            }
            "--encoding" => {
                model_config.encoding = match args.next().as_deref() {
                    Some("brightness") => Encoding::Brightness,
                    Some("change") => Encoding::Change,
                    _ => return Err("encoding must be brightness or change".into()),
                }
            }
            "--visual-exposure" => visual_exposure = true,
            "--frozen" => model_config.learning = false,
            "--dashboard" => dashboard_enabled = true,
            "--record-frames" => record_frames = true,
            "--core-graph" => core_graph = true,
            "--pulse-keys" => pulse_keys = true,
            "--motor-decoder" => {
                model_config.motor_timing = match args.next().as_deref() {
                    Some("timing") => true,
                    Some("count") => false,
                    _ => return Err("motor decoder must be timing or count".into()),
                }
            }
            "--processing" => {
                model_config.processing_neurons =
                    args.next().ok_or("missing processing count")?.parse()?
            }
            "--model" => {
                model_config.kind = match args.next().as_deref() {
                    Some("recurrent") => ModelKind::Recurrent,
                    Some("direct") => ModelKind::Direct,
                    _ => return Err("model must be recurrent or direct".into()),
                }
            }
            "--architecture" => {
                model_config.architecture = match args.next().as_deref() {
                    Some("cortical") => Architecture::Cortical,
                    Some("hippocampal") => Architecture::Hippocampal,
                    _ => return Err("architecture must be cortical or hippocampal".into()),
                }
            }
            "--learning-audit" => learning_audit = true,
            "--learning-summary" => learning_summary = true,
            "--learning-rule" if learning_rule.is_none() => {
                learning_rule = Some(match args.next().as_deref() {
                    Some("automatic") => LearningRule::Automatic,
                    Some("pair") => LearningRule::PairStdp,
                    Some("three") => LearningRule::ThreeFactor,
                    Some("three-accumulated") => LearningRule::ThreeFactorAccumulated,
                    _ => {
                        return Err(
                            "learning rule must be automatic, pair, three or three-accumulated"
                                .into(),
                        );
                    }
                });
            }
            "--neuromodulation" => neuromodulation_override = Some(true),
            "--no-neuromodulation" => neuromodulation_override = Some(false),
            "--area-transition-width" => {
                model_config.area_transition_width =
                    args.next().ok_or("missing area width")?.parse()?;
            }
            "--fixed-topology" => model_config.development = false,
            "--distributed-io" => model_config.distributed_io = true,
            "--no-feedback" => model_config.feedback = false,
            "--no-homeostasis" => model_config.homeostasis = false,
            "--homeostasis-scope" => {
                model_config.homeostasis_scope =
                    args.next().ok_or("missing homeostasis scope")?.parse()?;
            }
            "--initial-drive" => {
                model_config.initial_structural_drive =
                    args.next().ok_or("missing initial drive")?.parse()?
            }
            "--pruning-min-us" => {
                model_config.pruning_min_below_us =
                    args.next().ok_or("missing pruning duration")?.parse()?
            }
            "--keyboard" => {
                model_config.keyboard = match args.next().as_deref() {
                    Some("full") => KeyboardLayout::Full,
                    Some("navigation") => KeyboardLayout::Navigation,
                    Some("wasd") => KeyboardLayout::Wasd,
                    Some("ad") => KeyboardLayout::Ad,
                    _ => return Err("keyboard must be navigation, full, wasd or ad".into()),
                }
            }
            "--output" if output.is_none() => {
                output = Some(PathBuf::from(
                    args.next().ok_or("missing output directory")?,
                ))
            }
            _ => return Err(format!("unexpected option: {option}").into()),
        }
    }
    if !(1..=10_000).contains(&steps) {
        return Err("steps must be in 1..=10000".into());
    }
    if visual_exposure && model_config.encoding != Encoding::Brightness {
        return Err("visual exposure requires brightness encoding".into());
    }
    model_config.neuromodulation =
        neuromodulation_override.unwrap_or(model_config.architecture == Architecture::Hippocampal);
    if !model_config.learning {
        model_config = model_config.frozen();
    }
    model_config.validate()?;
    let seed = model_config.seed;
    let mode = model_config.encoding;
    let learning = model_config.learning;
    let layout = model_config.keyboard;
    let plan = regions.build(model_config.processing_neurons)?;
    let selected = learning_rule.unwrap_or(LearningRule::Automatic);
    let observe = learning_audit || learning_summary;
    let sensor = SensorConfig::pixels(sensor_resolution, mode);
    let mut model = if let Some(partition) = &plan {
        Model::with_hemispheres(model_config, sensor, selected, partition)?
    } else {
        Model::with_sensor_and_learning(model_config, sensor, selected)?
    };
    if visual_exposure {
        model.enable_visual_exposure()?;
    }
    if command == "inspect" || image.is_some() {
        if dashboard_enabled || record_frames || output.is_some() || pulse_keys {
            return Err("inspect and probe do not create a session or execute keys".into());
        }
        if image.is_none() && observe {
            return Err("a learning audit needs at least one frame".into());
        }
        let mut details = partitions::describe(&model, plan.as_ref())?;
        if core_graph {
            details["core_graph"] = partitions::snapshot(&model, plan.as_ref())?;
        }
        record_learning(&mut details, &model, selected);
        details["visual_exposure"] = json!(model.visual_exposure_enabled());
        if let Some(path) = image {
            if steps != 1 {
                return Err("probe accepts exactly one frame".into());
            }
            let frame = Frame::read_ppm(&path)?;
            if observe {
                learning::Audit::enable(&mut model)?;
            }
            let step = model.step(&frame)?;
            details["frame"] = json!({
                "width":frame.width(),"height":frame.height(),
                "start_us":step.start_us,"end_us":step.end_us,"input":step.sensory_spikes,
                "core":step.core_events,
                "motor":step.motor_events.iter().map(|e|(e.channel,e.at_us)).collect::<Vec<_>>(),
                "keys":step.keys.iter().map(|k|k.qcode()).collect::<Vec<_>>(),
                "changes":step.weight_changes,"formed":step.formed.len(),"pruned":step.pruned.len(),
            });
            if observe {
                let window = learning::Window::read(&mut model, &step)?;
                if learning_summary {
                    let mut summary = learning::Summary::default();
                    summary.record(&window, &model);
                    details["learning_summary"] = serde_json::to_value(summary)?;
                }
                if learning_audit {
                    details["learning"] = serde_json::to_value(window)?;
                }
            }
            println!("{}", serde_json::to_string(&details)?);
            return Ok(());
        }
        println!("{}", serde_json::to_string_pretty(&details)?);
        return Ok(());
    }
    let initial_connections = plan
        .as_ref()
        .map(|p| partitions::counts(&model, p))
        .transpose()?;
    pulse_keys |= layout == KeyboardLayout::Navigation;
    let cancelled = Arc::new(AtomicBool::new(false));
    let interrupt = Arc::clone(&cancelled);
    ctrlc::set_handler(move || interrupt.store(true, Ordering::Relaxed))?;
    let output = output.unwrap_or_else(|| {
        let stamp = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap_or_default()
            .as_nanos();
        PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("../../Messungen/Modell")
            .join(format!("{stamp}-{}", std::process::id()))
    });
    let output = if output.is_absolute() {
        output
    } else {
        env::current_dir()?.join(output)
    };
    if let Some(parent) = output.parent() {
        fs::create_dir_all(parent)?;
    }
    fs::create_dir(&output)?;
    if core_graph {
        partitions::save(&model, plan.as_ref(), &output.join(partitions::BEFORE))?;
    }
    let mut ledger = observe
        .then(|| {
            learning::Audit::start(
                &mut model,
                learning_audit.then_some(output.as_path()),
                learning_summary,
            )
        })
        .transpose()?;
    let frames_dir = output.join("frames");
    if record_frames {
        fs::create_dir(&frames_dir)?;
    }
    let mut dashboard = if dashboard_enabled {
        Some(telemetry::Telemetry::new(&output)?)
    } else {
        None
    };
    let (_vm, qmp) = match socket {
        Some(socket) => (None, Qmp::connect(&socket)?),
        None => {
            let (vm, qmp) = DemoVm::launch(&cancelled)?;
            (Some(vm), qmp)
        }
    };
    let mut keyboard = Keyboard::new(qmp);
    let capture_path = output.join("current.ppm");
    if _vm.is_some() {
        let deadline = Instant::now() + Duration::from_secs(10);
        loop {
            if cancelled.load(Ordering::Relaxed) {
                return Err("interrupted while waiting for the VGA screen".into());
            }
            let frame = keyboard.capture(&capture_path)?;
            // Standard VGA may double mode 13h scanlines and pixel clocks.
            if matches!((frame.width(), frame.height()), (320, 200) | (640, 400)) {
                thread::sleep(Duration::from_millis(50));
                break;
            }
            if Instant::now() >= deadline {
                return Err("VGA guest did not boot within 10 seconds".into());
            }
            thread::sleep(Duration::from_millis(50));
        }
    }
    if command == "smoke" {
        let before = keyboard.capture(&capture_path)?;
        pulse(&mut keyboard, Key::D)?;
        let right = keyboard.capture(&capture_path)?;
        pulse(&mut keyboard, Key::A)?;
        let restored = keyboard.capture(&capture_path)?;
        if before == right || before != restored {
            return Err("A/D screenshot round trip failed".into());
        }
        println!("QMP_KEYBOARD_PASS: D changed the pixels; A restored the image.");
        for &key in Key::ALL {
            keyboard.set_keys([key])?;
            keyboard.set_keys([])?;
        }
        pulse(&mut keyboard, Key::Space)?;
        println!("QMP_FULL_KEYBOARD_PASS: all 105 key-down/up codes accepted.");
    }
    let effective_config = model.config().clone();
    let mut core_activity = fs::File::create_new(output.join("core-activity.csv"))?;
    writeln!(core_activity, "step,neuron,spikes")?;
    let mut structure = fs::File::create_new(output.join("structure.csv"))?;
    writeln!(structure, "step,event,synapse,source,target")?;
    let mut core_spikes = 0usize;
    let mut formed = 0usize;
    let mut pruned = 0usize;
    let mut raw_feedback = 0usize;
    let mut action_feedback = 0usize;
    let mut homeostasis_changes = 0usize;
    let mut key_layout = fs::File::create_new(output.join("keyboard-layout.csv"))?;
    writeln!(key_layout, "channel,label,qcode")?;
    for key in layout.keys() {
        writeln!(
            key_layout,
            "{},\"{}\",{}",
            key.channel(),
            key.label(),
            key.qcode()
        )?;
    }
    let mut motor_activity = fs::File::create_new(output.join("motor-activity.csv"))?;
    writeln!(motor_activity, "step,channel,qcode,spikes")?;
    let mut trace = fs::File::create_new(output.join("trace.csv"))?;
    writeln!(
        trace,
        "step,simulation_end_us,sensory_spikes,motor_spikes,weight_changes,key,frame_changed"
    )?;
    let mut previous: Option<Frame> = None;
    let mut sensory_spikes = 0usize;
    let mut motor_spikes = 0usize;
    let mut weight_changes = 0usize;
    let mut key_frames = 0usize;
    let mut frame_changes = 0usize;
    let mut completed_steps = 0usize;
    for step in 0..steps {
        if let Some(telemetry) = dashboard.as_mut() {
            loop {
                let control = telemetry.control()?;
                if control.stop {
                    cancelled.store(true, Ordering::Relaxed);
                }
                if cancelled.load(Ordering::Relaxed) {
                    break;
                }
                if control.freeze && model.plasticity().learning {
                    model.freeze()?;
                    telemetry.settings(&model);
                }
                if !control.paused {
                    break;
                }
                keyboard.set_keys([])?;
                telemetry.status("paused")?;
                thread::sleep(Duration::from_millis(100));
            }
        }
        if cancelled.load(Ordering::Relaxed) {
            break;
        }
        let frame = keyboard.capture(&capture_path)?;
        if record_frames {
            fs::copy(&capture_path, frames_dir.join(format!("{step:06}.ppm")))?;
        }
        if step == 0 {
            fs::copy(&capture_path, output.join("first.ppm"))?;
        }
        let changed = previous.as_ref().is_some_and(|previous| *previous != frame);
        frame_changes += usize::from(changed);
        let result = model.step(&frame)?;
        if let Some(ledger) = ledger.as_mut() {
            ledger.write(&mut model, &result)?;
        }
        keyboard.set_keys(result.keys.iter().copied())?;
        model.record_executed_keys(&result.keys)?;
        core_spikes += result.core_events.len();
        formed += result.formed.len();
        pruned += result.pruned.len();
        raw_feedback += result.feedback_arrivals;
        action_feedback += result.action_copy_arrivals;
        homeostasis_changes += result.homeostasis_changes;
        for (index, id) in model.processing_ids().iter().enumerate() {
            writeln!(
                core_activity,
                "{step},{},{}",
                id.0, result.core_counts[index]
            )?;
        }
        for &(synapse, source, target) in &result.formed {
            writeln!(structure, "{step},formed,{synapse},{source},{target}")?;
        }
        for &synapse in &result.pruned {
            writeln!(structure, "{step},pruned,{synapse},,")?;
        }
        sensory_spikes += result.sensory_spikes;
        motor_spikes += result.motor_spikes;
        weight_changes += result.weight_changes;
        key_frames += usize::from(!result.keys.is_empty());
        for key in layout.keys() {
            writeln!(
                motor_activity,
                "{},{},{},{}",
                step,
                key.channel(),
                key.qcode(),
                result.motor_counts[*key as usize]
            )?;
        }
        let keys = if result.keys.is_empty() {
            "none".into()
        } else {
            result
                .keys
                .iter()
                .map(|key| key.qcode())
                .collect::<Vec<_>>()
                .join("+")
        };
        writeln!(
            trace,
            "{},{},{},{},{},{},{}",
            step,
            (step as u64 + 1) * WINDOW_US,
            result.sensory_spikes,
            result.motor_spikes,
            result.weight_changes,
            keys,
            changed
        )?;
        if let Some(telemetry) = dashboard.as_mut() {
            telemetry.publish(&model, step, steps, &result, &frame)?;
        }
        previous = Some(frame);
        completed_steps = step + 1;
        // Wall time lets the VM consume keyboard events; simulation time is
        // explicitly advanced and is not locked to QEMU's guest clock.
        thread::sleep(Duration::from_micros(WINDOW_US));
        if pulse_keys {
            keyboard.set_keys([])?;
        }
    }
    keyboard.release_all()?;
    let last = keyboard.capture(&capture_path)?;
    if previous.as_ref().is_some_and(|previous| *previous != last) {
        frame_changes += 1;
    }
    fs::copy(&capture_path, output.join("last.ppm"))?;
    if record_frames {
        fs::copy(
            &capture_path,
            frames_dir.join(format!("{completed_steps:06}.ppm")),
        )?;
    }
    let interrupted = cancelled.load(Ordering::Relaxed);
    let mut report = json!({"steps": completed_steps, "requested_steps": steps, "recorded_frames": record_frames, "pulse_keys": pulse_keys,
        "interrupted": interrupted, "seed": seed, "encoding": format!("{mode:?}"),
        "learning_enabled": learning, "sensory_spikes": sensory_spikes,
        "sensor_resolution": sensor_resolution, "sensor_channels": model.sensor_config().channels(),
        "keyboard_layout": layout.name(), "motor_channels": layout.keys().len(),
        "minimum_motor_spikes": layout.minimum_spikes(),
        "hippocampus": model.hippocampal_summary(),
        "model_kind": format!("{:?}",effective_config.kind),"processing_neurons": model.processing_ids().len(),
        "development_enabled": effective_config.development,"homeostasis_enabled": effective_config.homeostasis,
        "homeostasis_scope": effective_config.homeostasis_scope.name(),
        "distributed_io":effective_config.distributed_io,
        "distance_decay_length":effective_config.distance_decay_length(),
        "feedback_enabled": effective_config.feedback,"core_spikes": core_spikes,
        "formed": formed,"pruned": pruned,"final_core_synapses": model.core_synapse_count(),
        "raw_motor_feedback_arrivals": raw_feedback,"executed_action_copy_arrivals": action_feedback,
        "homeostasis_changes": homeostasis_changes,
        "initial_structural_drive": effective_config.initial_structural_drive,
        "pruning_min_below_us": effective_config.pruning_min_below_us,
        "motor_decoder": if effective_config.motor_timing {"count_then_first_spike"}else{"count"},
        "keyboard_feedback_verified": command == "smoke", "full_layout_verified": command == "smoke",
        "motor_spikes": motor_spikes, "weight_changes": weight_changes,
        "key_frames": key_frames, "frame_changes": frame_changes,
        "output": output});
    record_learning(&mut report, &model, selected);
    if core_graph {
        partitions::save(&model, plan.as_ref(), &output.join(partitions::AFTER))?;
        report["core_graph"] = json!({"initial":partitions::BEFORE,"final":partitions::AFTER});
    }
    if learning_audit {
        report["learning_audit"] = json!("learning.jsonl");
    }
    if let Some(summary) = ledger.and_then(|audit| audit.summary) {
        report["learning_summary"] = serde_json::to_value(summary)?;
    }
    if visual_exposure {
        report["visual_exposure"] = json!(true);
    }
    if let Some(partition) = &plan {
        report["hemispheres"] = json!({
            "recipe":partition,
            "initial":initial_connections,
            "final":partitions::counts(&model,partition)?,
        });
    }
    fs::write(
        output.join("report.json"),
        serde_json::to_vec_pretty(&report)?,
    )?;
    if let Some(telemetry) = dashboard.as_mut() {
        telemetry.status(if interrupted { "stopped" } else { "completed" })?;
    }
    if command == "smoke"
        && !interrupted
        && (sensory_spikes == 0
            || motor_spikes == 0
            || key_frames == 0
            || (effective_config.kind == ModelKind::Direct
                && layout == KeyboardLayout::Wasd
                && frame_changes == 0))
    {
        return Err(
            "neural activity or keyboard output missing; inspect report.json (direct WASD also requires visual changes)"
                .into(),
        );
    }
    println!("{report}");
    if interrupted {
        println!("VISUAL_CONTROL_STOPPED: keys released; partial report saved.");
    } else if command == "smoke" {
        println!("VISUAL_CONTROL_PASS: pixel-only perception and motor keyboard output verified.");
    } else {
        println!(
            "VISUAL_CONTROL_COMPLETED: experiment finished; inspect report.json for activity."
        );
    }
    Ok(())
}

fn pulse(keyboard: &mut Keyboard, key: Key) -> Result<()> {
    keyboard.set_keys([key])?;
    thread::sleep(Duration::from_millis(80));
    keyboard.set_keys([])?;
    thread::sleep(Duration::from_millis(40));
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn black_pixels_produce_no_teacher_or_motor_drive() {
        let mut model = Model::new(42, Encoding::Brightness, true).unwrap();
        let black = Frame::new(64, 64, vec![0; 64 * 64 * 3]).unwrap();
        for _ in 0..3 {
            let step = model.step(&black).unwrap();
            assert_eq!(step.sensory_spikes, 0);
            assert_eq!(step.motor_spikes, 0);
            assert_eq!(step.weight_changes, 0);
            assert_eq!(step.action, None);
            assert!(step.keys.is_empty());
            assert_eq!(step.motor_counts.len(), 105);
        }
    }

    #[test]
    fn pixel_driven_network_replays_and_frozen_control_has_no_weight_changes() {
        let frame = Frame::new(64, 64, vec![255; 64 * 64 * 3]).unwrap();
        let mut first = Model::new(7, Encoding::Brightness, true).unwrap();
        let mut replay = Model::new(7, Encoding::Brightness, true).unwrap();
        let mut frozen = Model::new(7, Encoding::Brightness, false).unwrap();
        let mut changes = 0;
        for _ in 0..3 {
            let a = first.step(&frame).unwrap();
            let b = replay.step(&frame).unwrap();
            assert_eq!(
                (a.action, a.sensory_spikes, a.motor_spikes, a.weight_changes),
                (b.action, b.sensory_spikes, b.motor_spikes, b.weight_changes)
            );
            assert!(a.sensory_spikes > 0);
            assert!(a.motor_spikes > 0);
            assert_eq!(a.core_counts.len(), 256);
            assert!(!a.core_events.is_empty());
            assert_eq!(a.keys, b.keys);
            assert_eq!(a.motor_counts, b.motor_counts);
            changes += a.weight_changes;
            assert_eq!(frozen.step(&frame).unwrap().weight_changes, 0);
        }
        assert!(changes > 0);
    }
}
