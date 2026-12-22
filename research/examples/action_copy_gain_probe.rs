//! Compare action-copy pathway strength on otherwise frozen checkpoint forks.
#[path = "observe/protocol.rs"]
#[allow(dead_code)]
mod protocol;

use nerva_qemu::{Result, capture::Frame};
use nerva_vm::model::{Model, weight_upper_bound};
use protocol::Input;
use serde::Deserialize;
use serde_json::json;
use std::io;
use std::path::PathBuf;

#[derive(Deserialize)]
struct Experiment {
    checkpoint: PathBuf,
    observations: Vec<Input>,
}

fn main() -> Result<()> {
    let request: Experiment = serde_json::from_reader(io::stdin().lock())?;
    let mut model = Model::load_checkpoint(request.checkpoint)?;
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
    let mut arms = Vec::new();
    for weight in [0.0, config.action_copy_weight, weight_upper_bound(config)] {
        let mut branch = model.diagnostic_fork()?;
        for &id in &edges {
            branch.diagnostic_synapse_weight(id, weight)?;
        }
        let mut observations = Vec::new();
        for input in &request.observations {
            input.apply_feedback(&mut branch, None)?;
            let step = branch.step(&Frame::read_ppm(&input.frame)?)?;
            assert_eq!(step.weight_changes, 0);
            assert!(step.formed.is_empty() && step.pruned.is_empty());
            let keys = branch
                .desktop_keys()
                .iter()
                .map(|key| key.qcode())
                .collect::<Vec<_>>();
            observations.push(
                json!({"keys":keys,"motor":step.motor_counts,"core":step.core_events,
                "copies":step.action_copy_arrivals,"end":step.end_us}),
            );
        }
        arms.push(json!({"weight":weight,"observations":observations}));
    }
    println!("{}", json!({"contacts":edges.len(),"arms":arms}));
    Ok(())
}
