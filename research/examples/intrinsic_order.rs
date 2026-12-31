//! Frozen offline forks. Present both possible successors to each first image.
//! Labels and the train/test split are never transmitted to the model.
use nerva::runtime::ObservationEvent;
use nerva_qemu::{Result, capture::Frame, keyboard::Key};
use nerva_vm::model::{Model, WINDOW_US};
use serde::Deserialize;
use serde_json::{Value, json};
use std::hash::{DefaultHasher, Hash, Hasher};
use std::io;
use std::path::PathBuf;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    checkpoint: PathBuf,
    offset: u64,
    feedback: Vec<String>,
    blocked: Option<String>,
    background: Vec<PathBuf>,
    images: Vec<PathBuf>,
}

fn key(code: &str) -> Result<Key> {
    Key::ALL
        .iter()
        .copied()
        .find(|key| key.qcode() == code)
        .ok_or("unknown physical feedback".into())
}

fn exchanged(frame: &Frame) -> Result<Frame> {
    if !frame.width().is_multiple_of(16) {
        return Err("unmatched receptor columns".into());
    }
    let mut pixels = frame.rgb().to_vec();
    for row in pixels.chunks_exact_mut(frame.width() * 3) {
        row.rotate_left(row.len() / 2);
    }
    Frame::new(frame.width(), frame.height(), pixels)
}

fn record(m: &mut Model, image: &Frame, feedback: &[Key], blocked: Option<Key>) -> Result<Value> {
    m.record_executed_keys(feedback)?;
    if let Some(key) = blocked {
        m.record_desktop_direction_limit(key)?;
    }
    let mut visual = vec![0u32; 256];
    let mut inputs = DefaultHasher::new();
    let mut arrivals = 0;
    let mut last_input = None;
    let start = m.next_observation_us();
    let step = m.step_observed(image, WINDOW_US, |event| {
        if let ObservationEvent::ExternalInput {
            time,
            target,
            amplitude,
        } = event
            && target.0 < 256
        {
            // Relative timing, destination and strength, for matched-input checks.
            (time.0 - start, target.0, amplitude.to_bits()).hash(&mut inputs);
            arrivals += 1;
            last_input = Some(time.0 - start);
        }
        if let ObservationEvent::SpikeEmitted(spike) = event
            && spike.neuron_id.0 < 256
        {
            visual[spike.neuron_id.0 as usize] += 1;
        }
    })?;
    if step.homeostasis_changes != 0
        || step.weight_changes != 0
        || !step.formed.is_empty()
        || !step.pruned.is_empty()
        || (feedback.is_empty() && step.action_copy_arrivals != 0)
    {
        return Err("unexpected plasticity or feedback during frozen readout".into());
    }
    let motor: Vec<_> = m
        .config()
        .keyboard
        .keys()
        .iter()
        .map(|k| step.motor_counts[k.channel() as usize])
        .collect();
    Ok(json!({
        "end":step.end_us,"pulses":step.sensory_spikes,"arrivals":arrivals,
        "input_hash":inputs.finish(),"last_input_us":last_input,
        "visual":visual,"core":step.core_counts,"motor":motor,
    }))
}

fn main() -> Result<()> {
    let plan: Plan = serde_json::from_reader(io::stdin().lock())?;
    let mut history = Model::load_checkpoint(&plan.checkpoint)?;
    if plan.images.is_empty()
        || plan.background.len() != plan.images.len() * 2
        || history.next_observation_us() != plan.offset * WINDOW_US + 1
        || history.sensor_config().channels() != 256
        || history.processing_ids().len() != 256
        || !history.visual_exposure_enabled()
        || !history.desktop_direction_regulation_enabled()
    {
        return Err("wrong checkpoint or image history".into());
    }
    let seed = history.config().seed;
    let groups = history
        .initial_hemispheres()
        .ok_or("missing hemisphere membership")?
        .members(history.processing_ids(), seed)?;
    let groups: Vec<Vec<_>> = groups
        .iter()
        .map(|cells| cells.iter().map(|id| id.0 - 256).collect())
        .collect();
    let policy = json!({
        "pair":history.diagnostic_learning_rule().is_enabled(),
        "rate_us":history.diagnostic_learning_rule().rate_correction_tau_us(),
        "development":history.config().development,
        "visual_release":history.network().synapses()
            .filter(|s| s.pre().0 < 256 && s.short_term_config().is_some()).count(),
    });
    history.freeze()?;
    let feedback = plan
        .feedback
        .iter()
        .map(|s| key(s))
        .collect::<Result<Vec<_>>>()?;
    let blocked = plan.blocked.as_deref().map(key).transpose()?;
    let dark = Frame::new(16, 16, vec![0; 16 * 16 * 3])?;
    let mut backgrounds = Vec::new();
    let mut pairs = Vec::new();
    for (i, path) in plan.images.iter().enumerate() {
        for j in 2 * i..2 * i + 2 {
            let frame = Frame::read_ppm(&plan.background[j])?;
            let row = if j == 0 {
                record(&mut history, &frame, &feedback, blocked)?
            } else {
                record(&mut history, &frame, &[], None)?
            };
            backgrounds.push(row["input_hash"].clone());
        }
        let frame = Frame::read_ppm(path)?;
        let swapped = exchanged(&frame)?;
        let mut probes = Vec::new();
        for first in [&frame, &swapped] {
            let mut prefix = history.diagnostic_fork()?;
            let initial = record(&mut prefix, first, &[], None)?;
            let mut successors = Vec::new();
            for second in [&frame, &swapped] {
                let mut m = prefix.diagnostic_fork()?;
                let next = record(&mut m, second, &[], None)?;
                let after = record(&mut m, &dark, &[], None)?;
                let later = record(&mut m, &dark, &[], None)?;
                if later["arrivals"] != 0 || later["pulses"] != 0 {
                    return Err("unexpected late visual input".into());
                }
                successors.push([next, after, later]);
            }
            probes.push(json!({"first":initial,"successors":successors}));
        }
        pairs.push(probes);
    }
    println!(
        "{}",
        json!({
            "framework":option_env!("NERVA_OBSERVER_FRAMEWORK"),
            "seed":seed,"groups":groups,"source_policy":policy,
            "background":backgrounds,"pairs":pairs,
        })
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exchange_preserves_rows_and_is_an_involution() -> Result<()> {
        let x = Frame::new(16, 2, (0..96).collect())?;
        let y = exchanged(&x)?;
        assert_eq!(&x.rgb()[24..48], &y.rgb()[..24]);
        assert_eq!(&x.rgb()[48..72], &y.rgb()[72..96]);
        assert_eq!(x, exchanged(&y)?);
        Ok(())
    }
}
