//! Frozen copies only. Compare full, ordered event sequences before exporting counts.
use nerva::runtime::ObservationEvent;
use nerva_qemu::{Result, capture::Frame, keyboard::Key};
use nerva_vm::model::{Model, WINDOW_US, audit::AuditOptions};
use serde::Deserialize;
use serde_json::{Value, json};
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
        .find(|k| k.qcode() == code)
        .ok_or("unknown key".into())
}

fn exchange(frame: &Frame) -> Result<Frame> {
    if !frame.width().is_multiple_of(16) {
        return Err("unmatched halves".into());
    }
    let mut rgb = frame.rgb().to_vec();
    for row in rgb.chunks_exact_mut(frame.width() * 3) {
        row.rotate_left(row.len() / 2);
    }
    Frame::new(frame.width(), frame.height(), rgb)
}

#[derive(Default, Debug, PartialEq)]
struct Input {
    rates: Vec<(u64, u32)>,
    emitted: Vec<(u64, u64, u32)>,
    arrivals: Vec<(u64, u64, u32)>,
}

impl Input {
    fn differences(&self, other: &Self) -> [bool; 3] {
        [
            self.rates != other.rates,
            self.emitted != other.emitted,
            self.arrivals != other.arrivals,
        ]
    }
}

fn bin(t: u64) -> usize {
    match t {
        0..5000 => 0,
        5000..20000 => 1,
        _ => 2,
    }
}

fn probe(m: &mut Model, image: &Frame) -> Result<(Input, Value)> {
    let mut input = Input::default();
    let mut visual = vec![0u32; 256];
    let mut bins = vec![vec![0u32; 256]; 3];
    let start = m.next_observation_us();
    m.record_executed_keys(&[])?;
    m.enable_audit(AuditOptions {
        raw_events: false,
        input_spikes: true,
    });
    let step = m.step_observed(image, WINDOW_US, |event| match event {
        ObservationEvent::ExternalInput {
            time,
            target,
            amplitude,
        } => {
            input.arrivals.push((time.0, target.0, amplitude.to_bits()));
        }
        ObservationEvent::SpikeEmitted(spike) if spike.neuron_id.0 < 256 => {
            visual[spike.neuron_id.0 as usize] += 1;
        }
        ObservationEvent::SpikeEmitted(spike) if spike.neuron_id.0 < 512 => {
            bins[bin(spike.time.0 - start)][spike.neuron_id.0 as usize - 256] += 1;
        }
        _ => {}
    })?;
    let audit = m.take_audit().ok_or("missing sensory audit")?;
    input.rates = audit
        .input_rates
        .iter()
        .map(|r| (r.channel, r.rate_hz.to_bits()))
        .collect();
    input.emitted = audit
        .input_spikes
        .iter()
        .map(|s| (s.at.0, s.channel.0, s.amplitude.to_bits()))
        .collect();
    if input.rates.len() != 256
        || input.emitted.len() != step.sensory_spikes
        || input.arrivals.iter().any(|e| e.1 >= 256)
        || step.action_copy_arrivals != 0
        || step.weight_changes != 0
        || step.homeostasis_changes != 0
        || !step.formed.is_empty()
        || !step.pruned.is_empty()
        || step
            .core_counts
            .iter()
            .enumerate()
            .any(|(i, count)| *count != bins.iter().map(|v| v[i] as usize).sum::<usize>())
    {
        return Err("incomplete or plastic diagnostic response".into());
    }
    let motor: Vec<_> = m
        .config()
        .keyboard
        .keys()
        .iter()
        .map(|k| step.motor_counts[k.channel() as usize])
        .collect();
    let row = json!({"start":start,"end":step.end_us,"visual":visual,"core":step.core_counts,
        "motor":motor,"bins":bins,"arrivals":input.arrivals.len()});
    Ok((input, row))
}

fn prefix(history: &Model, image: &Frame) -> Result<Model> {
    let mut m = history.diagnostic_fork()?;
    m.record_executed_keys(&[])?;
    m.step(image)?;
    Ok(m)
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
    {
        return Err("wrong image history or checkpoint".into());
    }
    history.freeze()?;
    let feedback = plan
        .feedback
        .iter()
        .map(|s| key(s))
        .collect::<Result<Vec<_>>>()?;
    let dark = Frame::new(16, 16, vec![0; 16 * 16 * 3])?;
    let gray = Frame::new(16, 16, vec![128; 16 * 16 * 3])?;
    let mut pairs = Vec::new();
    for (i, path) in plan.images.iter().enumerate() {
        for j in 2 * i..2 * i + 2 {
            if j == 0 {
                history.record_executed_keys(&feedback)?;
                if let Some(code) = &plan.blocked {
                    history.record_desktop_direction_limit(key(code)?)?;
                }
            } else {
                history.record_executed_keys(&[])?;
            }
            history.step(&Frame::read_ppm(&plan.background[j])?)?;
        }
        let frame = Frame::read_ppm(path)?;
        let swapped = exchange(&frame)?;
        let donor = prefix(&history, &gray)?;
        let initial = [prefix(&history, &frame)?, prefix(&history, &swapped)?];
        let mut pair = json!({});
        for condition in ["original", "gap", "clamped"] {
            let mut forks = [initial[0].diagnostic_fork()?, initial[1].diagnostic_fork()?];
            for (branch, original) in forks.iter_mut().zip(&initial) {
                if condition == "clamped" {
                    branch.diagnostic_copy_camera_from(&donor)?;
                    let mut reversed = branch.diagnostic_fork()?;
                    reversed.diagnostic_copy_camera_from(original)?;
                    if !reversed.same_replay_state(original) {
                        return Err("camera swap changed non-camera state".into());
                    }
                }
                if condition != "original" {
                    // Existing fiber arrivals take 1 µs. Let them arrive without discarding
                    // any neural input. The gray donor is shared before this interval.
                    branch.record_executed_keys(&[])?;
                    branch.step_for(&dark, 1)?;
                }
            }
            let mut endings = Vec::new();
            for image in [&frame, &swapped, &gray] {
                let (a, x) = probe(&mut forks[0].diagnostic_fork()?, image)?;
                let (b, y) = probe(&mut forks[1].diagnostic_fork()?, image)?;
                if condition == "clamped" && a != b {
                    return Err(format!(
                        "unequal external drive at pair {i}: {:?}",
                        a.differences(&b)
                    )
                    .into());
                }
                endings.push(json!({"different":a.differences(&b),"rows":[x,y]}));
            }
            pair[condition] = json!(endings);
        }
        pairs.push(pair);
    }
    println!(
        "{}",
        json!({"framework":option_env!("NERVA_OBSERVER_FRAMEWORK"),"pairs":pairs})
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn equality_includes_order_timestamps_and_float_bits() {
        let mut a = Input::default();
        let mut b = Input::default();
        a.arrivals = vec![(3, 5, 6), (7, 8, 9)];
        b.arrivals = a.arrivals.clone();
        assert_eq!(a, b);
        b.arrivals.reverse();
        b.emitted.push((3, 4, 0));
        a.rates.push((3, 0.0f32.to_bits()));
        b.rates.push((3, (-0.0f32).to_bits()));
        assert_eq!(a.differences(&b), [true, true, true]);
    }

    #[test]
    fn adjacent_bins_cover_one_observation() {
        assert_eq!(
            [0, 4999, 5000, 19999, 20000, 49999].map(bin),
            [0, 0, 1, 1, 2, 2]
        );
    }
}
