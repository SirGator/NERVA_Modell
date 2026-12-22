//! Compare exact F7 motor arrivals and spikes under one-frame substitutions.
#[path = "observe/protocol.rs"]
#[allow(dead_code)]
mod protocol;
use nerva::runtime::ObservationEvent;
use nerva_qemu::{Result, capture::Frame};
use nerva_vm::model::{Model, audit::AuditOptions};
use protocol::Input;
use serde::Deserialize;
use serde_json::json;
use std::io;
use std::path::PathBuf;

#[derive(Deserialize)]
struct Trial {
    checkpoint: PathBuf,
    observations: Vec<Input>,
    alternate: PathBuf,
}
fn main() -> Result<()> {
    let trial: Trial = serde_json::from_reader(io::stdin().lock())?;
    let model = Model::load_checkpoint(trial.checkpoint)?;
    let config = model.config();
    let index = config
        .keyboard
        .keys()
        .iter()
        .position(|key| key.qcode() == "f7")
        .ok_or("missing f7")?;
    let motor_id =
        model.sensor_config().channels() as u64 + config.processing_neurons as u64 + index as u64;
    let alternate = Frame::read_ppm(&trial.alternate)?;
    let images = trial
        .observations
        .iter()
        .map(|input| Frame::read_ppm(&input.frame))
        .collect::<Result<Vec<_>>>()?;
    let mut arms = Vec::new();
    for replace in [None, Some(images.len() - 1), Some(images.len() - 2)] {
        let mut branch = model.diagnostic_fork()?;
        let mut rows = Vec::new();
        for (i, (input, frame)) in trial.observations.iter().zip(&images).enumerate() {
            if i >= images.len() - 2 {
                branch.enable_audit(AuditOptions {
                    raw_events: true,
                    input_spikes: false,
                });
            }
            input.apply_feedback(&mut branch, None)?;
            let step = branch.step(if replace == Some(i) {
                &alternate
            } else {
                frame
            })?;
            let Some(audit) = branch.take_audit() else {
                continue;
            };
            let mut spikes = Vec::new();
            let mut arrivals = Vec::new();
            for event in audit.raw_events {
                match event {
                    ObservationEvent::SpikeEmitted(spike) if spike.neuron_id.0 == motor_id => {
                        spikes.push(spike.time.0)
                    }
                    ObservationEvent::SynapticArrival {
                        time,
                        source,
                        target,
                        amplitude,
                        ..
                    } if target.0 == motor_id => arrivals.push((time.0, source.0, amplitude)),
                    _ => {}
                }
            }
            let keys = branch
                .desktop_keys()
                .iter()
                .map(|key| key.qcode())
                .collect::<Vec<_>>();
            rows.push(json!({"index":i,"start":step.start_us,"spikes":spikes,"arrivals":arrivals,"keys":keys}));
        }
        arms.push(json!({"replacement":replace,"rows":rows}));
    }
    println!("{}", json!({"motor_id":motor_id,"arms":arms}));
    Ok(())
}
