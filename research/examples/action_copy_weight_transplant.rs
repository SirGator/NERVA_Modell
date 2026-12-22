//! Isolate a sparse learned weight difference on identical frozen checkpoint forks.
#[path = "observe/protocol.rs"]
#[allow(dead_code)]
mod protocol;

use nerva::{core::SynapseId, runtime::ObservationEvent};
use nerva_qemu::{Result, capture::Frame};
use nerva_vm::model::{Model, audit::AuditOptions};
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
    #[serde(default)]
    integration: bool,
    contrast_gain: Option<f64>,
}

fn main() -> Result<()> {
    let request: Experiment = serde_json::from_reader(io::stdin().lock())?;
    let gain = request.contrast_gain.unwrap_or(1.0);
    if !gain.is_finite() || gain < 0.0 {
        return Err("contrast gain must be finite and nonnegative".into());
    }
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
            let aligned = f64::from(aligned);
            let alternative = f64::from(alternative);
            let midpoint = (aligned + alternative) / 2.0;
            let half_difference = gain * (alternative - aligned) / 2.0;
            let weight = if shifted {
                midpoint + half_difference
            } else {
                midpoint - half_difference
            };
            branch.diagnostic_synapse_weight(SynapseId(id), weight as f32)?;
        }
        if request.integration {
            branch.set_dynamics_auditing(true);
            branch.enable_audit(AuditOptions {
                raw_events: true,
                input_spikes: false,
            });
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
            let mut row = json!({"keys":keys,"motor":step.motor_counts,"core":step.core_events,
                 "potential":potential,"end":step.end_us});
            if request.integration {
                let audit = branch.take_audit().ok_or("missing integration audit")?;
                let batches: Vec<_> = audit
                    .raw_events
                    .iter()
                    .filter_map(|event| match event {
                        ObservationEvent::NeuronIntegrated {
                            time,
                            target,
                            potential_before,
                            threshold,
                            refractory_until,
                            summed_input,
                            spiked,
                            ..
                        } if targets.contains(target) => Some((
                            target.0,
                            time.0,
                            *potential_before,
                            *summed_input,
                            *threshold,
                            refractory_until.0,
                            *spiked,
                        )),
                        _ => None,
                    })
                    .collect();
                row["integration"] = json!(batches);
            }
            observations.push(row);
        }
        arms.push(json!({"shifted":shifted,"results":observations}));
    }
    println!(
        "{}",
        json!({"targets":targets.iter().map(|id| id.0).collect::<Vec<_>>(), "contrast_gain":gain, "arms":arms})
    );
    Ok(())
}
