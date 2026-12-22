//! Compare motor homeostasis on paired checkpoint forks.
#[path = "observe/protocol.rs"]
#[allow(dead_code)]
mod protocol;

use nerva::core::NeuronRole;
use nerva_qemu::{Result, capture::Frame};
use nerva_vm::model::{HomeostasisScope, Model};
use protocol::Input;
use serde::Deserialize;
use serde_json::{Value, json};
use std::io;
use std::path::PathBuf;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Experiment {
    checkpoint: PathBuf,
    observations: Vec<Input>,
    #[serde(default)]
    frozen_input_rate: Option<f32>,
    #[serde(default)]
    include_core_events: bool,
}

fn main() -> Result<()> {
    let plan: Experiment = serde_json::from_reader(io::stdin().lock())?;
    if plan.observations.is_empty() {
        return Err("at least one observation is required".into());
    }
    let mut active = Model::load_checkpoint(&plan.checkpoint)?;
    let mut paused = if let Some(rate) = plan.frozen_input_rate {
        active.freeze()?;
        let reference = active.diagnostic_fork()?;
        active.diagnostic_motor_homeostasis(rate)?;
        reference
    } else {
        let mut flags = active.plasticity();
        if !flags.homeostasis
            || !flags.learning
            || flags.development
            || active.config().homeostasis_scope != HomeostasisScope::Motor
            || active
                .diagnostic_learning_rule()
                .metaplasticity_config()
                .is_none()
        {
            return Err(
                "expected fixed topology with motor homeostasis and metaplastic learning".into(),
            );
        }
        let mut reference = active.diagnostic_fork()?;
        flags.homeostasis = false;
        reference.set_plasticity(flags)?;
        reference
    };
    if active.diagnostic_learning_rule() != paused.diagnostic_learning_rule() {
        return Err("the homeostasis comparison changed the learning rule".into());
    }

    let mut on = Vec::new();
    let mut off = Vec::new();
    for input in plan.observations {
        let frame = Frame::read_ppm(&input.frame)?;
        for (model, rows) in [(&mut active, &mut on), (&mut paused, &mut off)] {
            input.apply_feedback(model, None)?;
            let step = model.step(&frame)?;
            let current: Vec<_> = model
                .network()
                .neurons()
                .filter(|cell| cell.role() == Some(NeuronRole::Motor))
                .map(|cell| cell.intrinsic_current())
                .collect();
            let keys: Vec<_> = model.desktop_keys().iter().map(|key| key.qcode()).collect();
            if plan.frozen_input_rate.is_some() && step.weight_changes != 0 {
                return Err("weights changed during frozen replay".into());
            }
            if !step.formed.is_empty() || !step.pruned.is_empty() {
                return Err("topology changed during replay".into());
            }
            let mut row = json!({
                "motor":step.motor_counts,"keys":keys,"current":current,
                "start":step.start_us,"end":step.end_us,"weight_changes":step.weight_changes,
                "action_copy_arrivals":step.action_copy_arrivals,
                "core_counts":step.core_counts,
            });
            if plan.include_core_events {
                row["core_events"] = json!(step.core_events);
            }
            rows.push(row);
        }
    }
    let result: Value = json!({"active":on,"disabled":off});
    println!("{result}");
    Ok(())
}
