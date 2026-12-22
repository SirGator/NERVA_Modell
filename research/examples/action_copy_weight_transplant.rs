//! Isolate a sparse learned weight difference on identical frozen checkpoint forks.
#[path = "observe/protocol.rs"]
#[allow(dead_code)]
mod protocol;

use nerva::core::SynapseId;
use nerva_qemu::{Result, capture::Frame};
use nerva_vm::model::Model;
use protocol::Input;
use serde::Deserialize;
use serde_json::json;
use std::io;
use std::path::PathBuf;

#[derive(Deserialize)]
struct Experiment {
    checkpoint: PathBuf,
    observations: Vec<Input>,
    changes: Vec<(u64, f32, f32)>,
}

fn main() -> Result<()> {
    let request: Experiment = serde_json::from_reader(io::stdin().lock())?;
    let mut model = Model::load_checkpoint(request.checkpoint)?;
    model.freeze()?;
    let targets = request
        .changes
        .iter()
        .map(|&(id, _, _)| {
            model
                .network()
                .synapse(SynapseId(id))
                .map(|edge| edge.post())
                .ok_or("missing contact")
        })
        .collect::<std::result::Result<Vec<_>, _>>()?;
    let mut arms = Vec::new();
    for shifted in [false, true] {
        let mut branch = model.diagnostic_fork()?;
        for &(id, aligned, alternative) in &request.changes {
            branch.diagnostic_synapse_weight(
                SynapseId(id),
                if shifted { alternative } else { aligned },
            )?;
        }
        let mut observations = Vec::new();
        for input in &request.observations {
            input.apply_feedback(&mut branch, None)?;
            let step = branch.step(&Frame::read_ppm(&input.frame)?)?;
            assert_eq!(step.weight_changes, 0);
            let keys = branch
                .desktop_keys()
                .iter()
                .map(|key| key.qcode())
                .collect::<Vec<_>>();
            let potential = targets
                .iter()
                .map(|&id| branch.network().neuron(id).unwrap().membrane_potential())
                .collect::<Vec<_>>();
            observations.push(
                json!({"keys":keys,"motor":step.motor_counts,"core":step.core_events,
                 "potential":potential,"end":step.end_us}),
            );
        }
        arms.push(json!({"shifted":shifted,"results":observations}));
    }
    println!(
        "{}",
        json!({"targets":targets.iter().map(|id| id.0).collect::<Vec<_>>(), "arms":arms})
    );
    Ok(())
}
