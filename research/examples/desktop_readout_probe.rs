//! Compare early shadow decisions with a verified native desktop replay.
#[path = "observe/protocol.rs"]
#[allow(dead_code)]
mod protocol;

use nerva_qemu::{Result, capture::Frame, keyboard::Key, motor_decoder::MotorDecoder};
use nerva_vm::model::Model;
use protocol::Input;
use serde::Deserialize;
use serde_json::json;
use std::io;
use std::path::PathBuf;

#[derive(Deserialize)]
struct Observation {
    input: Input,
    keys: Vec<String>,
    motor: Vec<usize>,
    end: u64,
}

#[derive(Deserialize)]
struct Trial {
    checkpoint: PathBuf,
    observations: Vec<Observation>,
}

const DURATIONS: [u64; 4] = [5_000, 10_000, 20_000, 50_000];
const POINTER: [&str; 8] = [
    "kp_1",
    "kp_2",
    "kp_4",
    "kp_5",
    "kp_6",
    "kp_7",
    "kp_8",
    "kp_decimal",
];

fn ordinary(keys: &[Key]) -> Option<&'static str> {
    keys.iter()
        .copied()
        .find(|key| !key.is_modifier() && !POINTER.contains(&key.qcode()))
        .map(Key::qcode)
}

fn main() -> Result<()> {
    let trial: Trial = serde_json::from_reader(io::stdin().lock())?;
    if trial.observations.is_empty() {
        return Err("at least one observation is required".into());
    }
    let mut model = Model::load_checkpoint(trial.checkpoint)?;
    let unregulated =
        !model.desktop_direction_regulation_enabled() && !model.desktop_button_regulation_enabled();
    let timing = model.config().motor_timing;
    let minimum = model.config().keyboard.minimum_spikes();
    let mut output = Vec::new();
    for (index, observation) in trial.observations.iter().enumerate() {
        observation.input.apply_feedback(&mut model, None)?;
        let step = model.step(&Frame::read_ppm(&observation.input.frame)?)?;
        let native = model.desktop_keys();
        let names = native.iter().map(|key| key.qcode()).collect::<Vec<_>>();
        if names != observation.keys
            || step.motor_counts != observation.motor
            || step.end_us != observation.end
        {
            return Err(format!("native replay diverged at observation {index}").into());
        }
        let mut decisions = Vec::new();
        let mut devices = Vec::new();
        for duration in DURATIONS {
            let horizon = step.start_us + duration - 1;
            let prefix = step
                .motor_events
                .partition_point(|pulse| pulse.at_us <= horizon);
            let mut decoder = MotorDecoder::new(duration, minimum)?.with_timing_ties(timing);
            decoder.decode_keys(&step.motor_events[..prefix], horizon)?;
            let keys = decoder.desktop_keys();
            decisions.push(ordinary(&keys));
            if unregulated {
                let mut counts = vec![0; Key::COUNT];
                for pulse in &step.motor_events[..prefix] {
                    counts[pulse.channel as usize] += 1;
                }
                let keys = keys.iter().map(|key| key.qcode()).collect::<Vec<_>>();
                devices.push(json!({"keys":keys,"motor":counts}));
            }
        }
        let winner = ordinary(&native);
        if decisions.last().copied().flatten() != winner {
            return Err(format!("shadow decoder diverged at observation {index}").into());
        }
        if unregulated && devices.last().and_then(|row| row.get("keys")) != Some(&json!(names)) {
            return Err(format!("device shadow decoder diverged at observation {index}").into());
        }
        output.push(
            json!({"index":index,"end":step.end_us,"native":winner,"prefixes":decisions,
            "device_prefixes":devices}),
        );
    }
    println!("{}", json!({"durations_us":DURATIONS,"windows":output}));
    Ok(())
}
