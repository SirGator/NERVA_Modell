//! Swap motor afferent weights between frozen copies under common recorded inputs.
#[path = "observe/protocol.rs"]
#[allow(dead_code)]
mod protocol;

use nerva::core::{NeuronRole, SynapseId};
use nerva_qemu::{Result, capture::Frame};
use nerva_vm::model::Model;
use protocol::Input;
use serde::Deserialize;
use serde_json::{Value, json};
use std::io;
use std::path::PathBuf;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Experiment {
    control: PathBuf,
    adaptive: PathBuf,
    observations: Vec<Input>,
}

fn motor_weights(target: &Model, donor: &Model) -> Result<Vec<(SynapseId, f32)>> {
    let is_afferent = |model: &Model, id| {
        model.network().neuron(id).and_then(|cell| cell.role()) == Some(NeuronRole::Motor)
    };
    let mut weights = Vec::new();
    for edge in target
        .network()
        .synapses()
        .filter(|edge| edge.is_enabled() && is_afferent(target, edge.post()))
    {
        let other = donor
            .network()
            .synapse(edge.id())
            .ok_or("missing donor edge")?;
        if !other.is_enabled()
            || edge.pre() != other.pre()
            || edge.post() != other.post()
            || edge.delay_us() != other.delay_us()
            || !is_afferent(donor, other.post())
        {
            return Err("donor afferent does not match recipient topology".into());
        }
        weights.push((edge.id(), other.weight().get()));
    }
    let donor_count = donor
        .network()
        .synapses()
        .filter(|edge| edge.is_enabled() && is_afferent(donor, edge.post()))
        .count();
    if weights.is_empty() || weights.len() != donor_count {
        return Err("motor afferent count differs".into());
    }
    Ok(weights)
}

fn evaluate(model: &mut Model, observations: &[Input], frames: &[Frame]) -> Result<Value> {
    let mut spikes = 0usize;
    let mut active = 0usize;
    for (input, frame) in observations.iter().zip(frames) {
        input.apply_feedback(model, None)?;
        let step = model.step(frame)?;
        let count = step.motor_counts.iter().sum::<usize>();
        spikes += count;
        active += usize::from(count > 0);
    }
    Ok(json!({"windows":observations.len(),"motor_active":active,"motor_spikes":spikes}))
}

fn main() -> Result<()> {
    let plan: Experiment = serde_json::from_reader(io::stdin().lock())?;
    if plan.observations.is_empty() {
        return Err("at least one observation is required".into());
    }
    let mut control = Model::load_checkpoint(&plan.control)?;
    let mut adaptive = Model::load_checkpoint(&plan.adaptive)?;
    if control.next_observation_us() != adaptive.next_observation_us()
        || control.config().keyboard != adaptive.config().keyboard
        || control.sensor_config() != adaptive.sensor_config()
    {
        return Err("expected matched checkpoint clocks and input profiles".into());
    }
    control.freeze()?;
    adaptive.freeze()?;
    let frames = plan
        .observations
        .iter()
        .map(|input| Frame::read_ppm(&input.frame))
        .collect::<Result<Vec<_>>>()?;
    let mut result = json!({});
    for (label, recipient, donor) in [
        ("control", &control, &adaptive),
        ("adaptive", &adaptive, &control),
    ] {
        let own = motor_weights(recipient, recipient)?;
        let other = motor_weights(recipient, donor)?;
        let mut sham = recipient.diagnostic_fork()?;
        let mut swapped = recipient.diagnostic_fork()?;
        for (id, value) in own {
            sham.diagnostic_synapse_weight(id, value)?;
        }
        if !sham.same_replay_state(recipient) {
            return Err("rewriting unchanged motor weights altered replay state".into());
        }
        let count = other.len();
        for (id, value) in other {
            swapped.diagnostic_synapse_weight(id, value)?;
        }
        result[label] = json!({
            "afferents": count,
            "sham": evaluate(&mut sham, &plan.observations, &frames)?,
            "swapped": evaluate(&mut swapped, &plan.observations, &frames)?,
        });
    }
    println!("{result}");
    Ok(())
}
