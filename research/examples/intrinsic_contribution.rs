//! Compare local voltage estimates with physical edge blocks on frozen copies.
#[path = "observe/protocol.rs"]
#[allow(dead_code)]
mod protocol;

use nerva::core::{NeuronId, Polarity, SynapseId};
use nerva::runtime::ObservationEvent;
use nerva_qemu::{Result, capture::Frame};
use nerva_vm::model::{Model, WINDOW_US};
use serde::Deserialize;
use serde_json::json;
use std::collections::{BTreeMap, BTreeSet};
use std::io;
use std::path::PathBuf;

const HORIZON_US: u64 = 5_000;
const PER_GROUP: usize = 12;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    checkpoint: PathBuf,
    seed: u64,
    offset: u64,
    inhibition: Option<f32>,
    inputs: Vec<protocol::Input>,
}

type Firing = (u64, u64);
type SpikeChange = (u64, u64, i8);

#[derive(Default)]
struct Record {
    arrivals: BTreeMap<SynapseId, Vec<(u64, f32)>>,
    batches: BTreeMap<NeuronId, Vec<Batch>>,
    spikes: BTreeSet<Firing>,
    visual: Vec<(u64, u64, u32)>,
}

struct Batch {
    time: u64,
    voltage: f32,
    input: f32,
    threshold: f32,
    refractory: bool,
    spike: bool,
}

impl Record {
    fn run(
        m: &mut Model,
        image: &Frame,
        input: &protocol::Input,
        inhibition: Option<f32>,
    ) -> Result<Self> {
        input.apply_feedback(m, inhibition)?;
        let mut result = Self::default();
        let step = m.step_observed(image, WINDOW_US, |event| match *event {
            ObservationEvent::SynapticArrival {
                synapse_id,
                time,
                amplitude,
                ..
            } => {
                result
                    .arrivals
                    .entry(synapse_id)
                    .or_default()
                    .push((time.0, amplitude));
            }
            ObservationEvent::NeuronIntegrated {
                time,
                target,
                potential_before,
                summed_input,
                threshold,
                refractory_until,
                spiked,
                ..
            } => {
                result.batches.entry(target).or_default().push(Batch {
                    time: time.0,
                    voltage: potential_before,
                    input: summed_input,
                    threshold,
                    refractory: time < refractory_until,
                    spike: spiked,
                });
            }
            ObservationEvent::SpikeEmitted(spike) => {
                result.spikes.insert((spike.time.0, spike.neuron_id.0));
            }
            ObservationEvent::ExternalInput {
                time,
                target,
                amplitude,
            } => {
                result.visual.push((time.0, target.0, amplitude.to_bits()));
            }
            _ => {}
        })?;
        if step.weight_changes != 0
            || step.homeostasis_changes != 0
            || !step.pruned.is_empty()
            || !step.formed.is_empty()
        {
            return Err("diagnostic copied model is not frozen".into());
        }
        Ok(result)
    }

    fn predict(
        &self,
        edge: SynapseId,
        target: NeuronId,
        tau: f32,
        trace: bool,
    ) -> Result<Option<SpikeChange>> {
        let arrivals = self.arrivals[&edge].as_slice();
        let mut arrivals = arrivals.iter().peekable();
        let mut residual = 0_f64;
        let mut previous = 0;
        for batch in &self.batches[&target] {
            let mut input = 0_f64;
            while arrivals.peek().is_some_and(|(t, _)| *t == batch.time) {
                input += f64::from(arrivals.next().unwrap().1);
            }
            if arrivals.peek().is_some_and(|(t, _)| *t < batch.time) {
                return Err("arrival missing its integration batch".into());
            }
            if (batch.voltage + batch.input >= batch.threshold && !batch.refractory) != batch.spike
            {
                return Err("integration record does not reproduce the baseline".into());
            }
            residual = if trace {
                residual * (-((batch.time - previous) as f64) / f64::from(tau)).exp()
            } else {
                0.
            };
            previous = batch.time;
            if batch.refractory {
                continue;
            }
            residual += input;
            let spike = (batch.voltage + (batch.input - residual as f32)) >= batch.threshold;
            if spike != batch.spike {
                return Ok(Some((
                    batch.time,
                    target.0,
                    i8::from(spike) - i8::from(batch.spike),
                )));
            }
            if batch.spike {
                residual = 0.;
            }
        }
        if arrivals.next().is_some() {
            return Err("unconsumed diagnostic input".into());
        }
        Ok(None)
    }
}

fn first_change(reference: &BTreeSet<Firing>, blocked: &BTreeSet<Firing>) -> Vec<SpikeChange> {
    let removed = reference.difference(blocked).map(|&(t, id)| (t, id, -1));
    let added = blocked.difference(reference).map(|&(t, id)| (t, id, 1));
    let mut changes: Vec<_> = removed.chain(added).collect();
    changes.sort_unstable();
    if let Some(first) = changes.first() {
        let time = first.0;
        changes.retain(|c| c.0 == time);
    }
    changes
}

fn main() -> Result<()> {
    let plan: Plan = serde_json::from_reader(io::stdin().lock())?;
    let mut history = Model::load_checkpoint(&plan.checkpoint)?;
    if history.next_observation_us() != plan.offset * WINDOW_US + 1
        || history.config().seed != plan.seed
        || history.config().neuromodulation
        || history.processing_ids().len() != 256
        || plan.inputs.len() != 32
    {
        return Err("unexpected checkpoint or panel".into());
    }
    history.freeze()?;
    history.set_dynamics_auditing(true);
    let mut rows = Vec::new();
    for (index, input) in plan.inputs.iter().enumerate() {
        let image = Frame::read_ppm(&input.frame)?;
        if ![0, 1, 16, 31].contains(&index) {
            input.apply_feedback(&mut history, plan.inhibition)?;
            history.step(&image)?;
            continue;
        }
        let start = history.next_observation_us();
        let limit = start + HORIZON_US - 1;
        let saved = history.diagnostic_fork()?;
        let baseline = Record::run(&mut history, &image, input, plan.inhibition)?;
        for polarity in [Polarity::Excitatory, Polarity::Inhibitory] {
            let mut eligible = Vec::new();
            for synapse in saved.network().synapses() {
                let (pre, post) = (synapse.pre(), synapse.post());
                if !synapse.is_enabled()
                    || !(256..512).contains(&pre.0)
                    || !(256..512).contains(&post.0)
                    || saved
                        .network()
                        .neuron(pre)
                        .ok_or("missing source")?
                        .polarity()
                        != polarity
                {
                    continue;
                }
                let Some(arrivals) = baseline.arrivals.get(&synapse.id()) else {
                    continue;
                };
                let mass = arrivals
                    .iter()
                    .take_while(|(time, _)| *time <= limit)
                    .map(|(_, amplitude)| f64::from(amplitude.abs()))
                    .sum::<f64>();
                if mass > 0. {
                    eligible.push((mass, synapse.id(), post));
                }
            }
            eligible.sort_unstable_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(&b.1)));
            if eligible.len() < 2 * PER_GROUP {
                return Err("insufficient active contacts for disjoint samples".into());
            }
            let high = eligible.len() - PER_GROUP;
            let middle = (high - PER_GROUP) / 2;
            for (group, selected) in [
                ("middle", &eligible[middle..middle + PER_GROUP]),
                ("high", &eligible[high..]),
            ] {
                for &(mass, id, target) in selected {
                    let cell = saved.network().neuron(target).ok_or("missing target")?;
                    let params = cell.params();
                    let instant = baseline.predict(id, target, params.membrane_tau_us, false)?;
                    let passive = baseline.predict(id, target, params.membrane_tau_us, true)?;
                    let mut copy = saved.diagnostic_fork()?;
                    let cancelled = copy.diagnostic_block_synapses(&[id])?;
                    let blocked = Record::run(&mut copy, &image, input, plan.inhibition)?;
                    if baseline.visual != blocked.visual || blocked.arrivals.contains_key(&id) {
                        return Err("perturbation changed visual input or leaked an arrival".into());
                    }
                    let first_frame = first_change(&baseline.spikes, &blocked.spikes);
                    let first: Vec<_> = first_frame
                        .iter()
                        .copied()
                        .filter(|x| x.0 <= limit)
                        .collect();
                    rows.push(json!({"window":index,"start":start,"group":group,
                        "inhibitory":polarity==Polarity::Inhibitory,"id":id.0,"target":target.0,
                        "mass":mass,"cancelled":cancelled,"tau":params.membrane_tau_us,
                        "rebound":params.intrinsic.rebound_gain,"arrivals":baseline.arrivals[&id].len(),
                        "instant":instant.filter(|x| x.0 <= limit),
                        "passive":passive.filter(|x| x.0 <= limit),
                        "first":first, "frame":{"instant":instant,"passive":passive,"first":first_frame}}));
                }
            }
        }
    }
    serde_json::to_writer(
        io::stdout().lock(),
        &json!({
            "rows":rows, "framework":option_env!("NERVA_OBSERVER_FRAMEWORK"),"horizon_us":HORIZON_US,
        }),
    )?;
    Ok(())
}
