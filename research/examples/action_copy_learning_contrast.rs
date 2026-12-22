//! Compare aligned and shifted feedback with a shared tail and a frozen readout.
#[path = "observe/protocol.rs"]
#[allow(dead_code)]
mod protocol;

use nerva_qemu::{Result, capture::Frame};
use nerva_vm::model::{Model, PlasticitySettings, weight_upper_bound};
use protocol::Input;
use serde::Deserialize;
use serde_json::{Value, json};
use std::io;
use std::path::PathBuf;

#[derive(Deserialize)]
struct Experiment {
    checkpoint: PathBuf,
    aligned: Vec<Input>,
    shifted: Vec<Input>,
    common: Vec<Input>,
    probe: Vec<Input>,
}

fn present(model: &mut Model, input: &Input) -> Result<Value> {
    input.apply_feedback(model, None)?;
    let step = model.step(&Frame::read_ppm(&input.frame)?)?;
    assert!(step.formed.is_empty() && step.pruned.is_empty());
    let keys = model
        .desktop_keys()
        .iter()
        .map(|key| key.qcode())
        .collect::<Vec<_>>();
    Ok(
        json!({"keys":keys,"motor":step.motor_counts,"core":step.core_events,
        "copies":step.action_copy_arrivals,"end":step.end_us,"weight_changes":step.weight_changes}),
    )
}

fn main() -> Result<()> {
    let request: Experiment = serde_json::from_reader(io::stdin().lock())?;
    let mut model = Model::load_checkpoint(request.checkpoint)?;
    assert!(model.plasticity().learning);
    model.freeze()?;
    let config = model.config();
    let core_start = model.sensor_config().channels() as u64;
    let core_end = core_start + config.processing_neurons as u64;
    let copies = (core_end + config.keyboard.keys().len() as u64)
        ..(core_end + 2 * config.keyboard.keys().len() as u64);
    let edges: Vec<_> = model
        .network()
        .synapses()
        .filter(|edge| {
            copies.contains(&edge.pre().0) && (core_start..core_end).contains(&edge.post().0)
        })
        .map(|edge| edge.id())
        .collect();
    let weight = weight_upper_bound(config);
    assert!(!edges.is_empty() && request.aligned.len() == request.shifted.len());
    for id in edges {
        model.diagnostic_synapse_weight(id, weight)?;
    }
    let mut reports = Vec::new();
    for learning in [false, true] {
        for (label, training) in [("aligned", &request.aligned), ("shifted", &request.shifted)] {
            let mut arm = model.diagnostic_fork()?;
            arm.set_plasticity(PlasticitySettings {
                learning,
                development: false,
                homeostasis: false,
            })?;
            let mut exposure_updates = 0;
            for input in training.iter().chain(&request.common) {
                exposure_updates += present(&mut arm, input)?["weight_changes"]
                    .as_u64()
                    .unwrap();
            }
            arm.freeze()?;
            let mut weights = arm
                .network()
                .synapses()
                .map(|edge| (edge.id().0, edge.weight().get()))
                .collect::<Vec<_>>();
            weights.sort_unstable_by_key(|edge| edge.0);
            let observations = request
                .probe
                .iter()
                .map(|input| present(&mut arm, input))
                .collect::<Result<Vec<_>>>()?;
            assert!(observations.iter().all(|row| row["weight_changes"] == 0));
            reports.push(
                json!({"learning":learning,"label":label,"updates":exposure_updates,
                "weights":weights,"probe":observations}),
            );
        }
    }
    println!("{}", json!({"weight":weight,"reports":reports}));
    Ok(())
}
