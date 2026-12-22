//! Compare a native desktop window with two independent observation calls.
#[path = "observe/protocol.rs"]
#[allow(dead_code)]
mod protocol;

use nerva_qemu::{Result, capture::Frame};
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

fn main() -> Result<()> {
    let trial: Trial = serde_json::from_reader(io::stdin().lock())?;
    let mut model = Model::load_checkpoint(trial.checkpoint)?;
    let mut report = Vec::new();
    for (index, observation) in trial.observations.iter().enumerate() {
        let frame = Frame::read_ppm(&observation.input.frame)?;
        observation.input.apply_feedback(&mut model, None)?;
        let mut split = model.diagnostic_fork()?;
        let reference = model.step(&frame)?;
        let keys = model
            .desktop_keys()
            .iter()
            .map(|key| key.qcode())
            .collect::<Vec<_>>();
        if keys != observation.keys
            || reference.motor_counts != observation.motor
            || reference.end_us != observation.end
        {
            return Err(format!("native replay diverged at {index}").into());
        }
        let first = split.step_for(&frame, 10_000)?;
        split.record_executed_keys(&[])?;
        let second = split.step_for(&frame, 40_000)?;
        if first.start_us != reference.start_us
            || second.end_us != reference.end_us
            || first.end_us + 1 != second.start_us
        {
            return Err(format!("clock differs at {index}").into());
        }
        let split_keys = split
            .desktop_keys()
            .iter()
            .map(|key| key.qcode())
            .collect::<Vec<_>>();
        let mut core = first.core_events;
        core.extend(second.core_events);
        let mut motor = first.motor_events;
        motor.extend(second.motor_events);
        report.push(json!({"index":index,"same_keys":keys==split_keys,
            "same_motor_pulses":motor==reference.motor_events,
            "same_core_spikes":core==reference.core_events,"same_state":model.same_replay_state(&split),
            "keys":keys,"split_keys":split_keys}));
    }
    println!("{}", json!({"windows":report}));
    Ok(())
}
