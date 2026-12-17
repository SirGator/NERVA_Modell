//! Feed-forward local timing integration with a common physical cue.

use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use serde::Deserialize;
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Tissue = Simulation<PairStdp>;
const CORTEX: usize = 96;
const CUES: usize = 8;
const RELAYS: usize = 120;
const READOUT: usize = 32;
const RELAY_FIRST: usize = CORTEX + CUES;
const OUTPUT_FIRST: usize = RELAY_FIRST + RELAYS;
const CELLS: usize = OUTPUT_FIRST + READOUT;
const INPUT_DEGREE: usize = 16;
const CONTEXT_BUDGET: f32 = 0.95;
const CUE_BUDGET: f32 = 0.60;
const FRAME_US: u64 = 48_000;

#[derive(Clone, Copy, Deserialize)]
#[serde(deny_unknown_fields)]
struct Setting {
    tau_us: u32,
    spread: bool,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Frame {
    probe: bool,
    pulses: Vec<(u64, u64)>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    setting: Setting,
    plastic: bool,
    frames: Vec<Frame>,
}

struct Draw(u64);

impl Draw {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let x = (self.0 ^ (self.0 >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        let y = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
        y ^ (y >> 31)
    }

    fn bounded(&mut self, width: usize) -> usize {
        let w = width as u64;
        let ceiling = u64::MAX - u64::MAX % w;
        loop {
            let r = self.next();
            if r < ceiling {
                return (r % w) as usize;
            }
        }
    }

    fn coord(&mut self) -> f32 {
        (self.next() >> 40) as f32 * (0.25 / 16_777_216.)
    }
}

fn relay_delay(slot: usize, setting: Setting) -> u64 {
    if setting.spread {
        300 + 80 * slot as u64
    } else {
        900
    }
}

fn build(seed: u64, setting: Setting) -> Result<Tissue> {
    if !matches!(setting.tau_us, 120 | 360) {
        return Err("unsupported relay membrane setting".into());
    }
    let mut draw = Draw(seed);
    let mut network = Network::new();
    for i in 0..CELLS {
        let (tau, refractory) = if i < RELAY_FIRST {
            (1000., 30)
        } else if i < OUTPUT_FIRST {
            (setting.tau_us as f32, 6000)
        } else {
            (3000., 6000)
        };
        network.add_neuron(Neuron::new(
            NeuronId(i as u64),
            Position3D::new(draw.coord(), draw.coord(), draw.coord()),
            Polarity::Excitatory,
            None,
            NeuronConfig {
                threshold: 1.,
                reset_potential: 0.,
                resting_potential: 0.,
                membrane_tau_us: tau,
                refractory_period_us: refractory,
                ..Default::default()
            },
            SimTime::ZERO,
        )?)?;
    }
    let mut edge_id = 0;
    let mut add = |source: usize, target: usize, weight, delay, plastic| -> Result<()> {
        network.add_synapse(Synapse::new(
            SynapseId(edge_id),
            NeuronId(source as u64),
            NeuronId(target as u64),
            Weight::new(weight)?,
            delay,
            plastic,
        )?)?;
        edge_id += 1;
        Ok(())
    };
    for target in RELAY_FIRST..OUTPUT_FIRST {
        let mut sources = (0..CORTEX).collect::<Vec<_>>();
        for slot in 0..INPUT_DEGREE {
            let choose = slot + draw.bounded(sources.len() - slot);
            sources.swap(slot, choose);
            add(
                sources[slot],
                target,
                0.60,
                relay_delay(slot, setting),
                false,
            )?;
        }
    }
    for target in OUTPUT_FIRST..CELLS {
        for source in RELAY_FIRST..OUTPUT_FIRST {
            add(source, target, CONTEXT_BUDGET / RELAYS as f32, 650, true)?;
        }
        for source in CORTEX..RELAY_FIRST {
            add(source, target, CUE_BUDGET / CUES as f32, 650, false)?;
        }
    }
    let config = LearningConfig {
        enabled: true,
        a_plus: 0.12,
        a_minus: 0.04,
        tau_plus_us: 3000.,
        tau_minus_us: 3000.,
        stdp_window_us: 2200,
        max_weight: CONTEXT_BUDGET,
        ..Default::default()
    };
    let sim = GraphBuilder::new(
        network,
        PairStdp::try_from_config(&config)?,
        RuntimeConfig::default(),
        5.,
    )
    .build()?;
    let competing = (RELAY_FIRST..CELLS)
        .map(|i| NeuronId(i as u64))
        .collect::<Vec<_>>();
    Ok(sim.with_incoming_competition(&competing)?)
}

fn advance(sim: &mut Tissue, origin: u64, frame: Frame) -> Result<Value> {
    for (time, cell) in frame.pulses {
        if !(1..FRAME_US).contains(&time) || cell >= CELLS as u64 {
            return Err("invalid visual input pulse".into());
        }
        sim.schedule_external_input(SimTime(origin + time), NeuronId(cell), 1.6)?;
    }
    sim.run_until(SimTime(origin + FRAME_US))?;
    let mut spikes = Vec::new();
    let mut changes = 0;
    for event in sim.drain_event_log().into_events() {
        match event {
            ObservationEvent::SpikeEmitted(spike) => {
                spikes.push((spike.time.0 - origin, spike.neuron_id.0));
            }
            ObservationEvent::WeightChanged { .. } => changes += 1,
            _ => {}
        }
    }
    Ok(json!({"spikes": spikes, "changes": changes}))
}

fn run(job: Job) -> Result<Value> {
    let mut sim = build(job.seed, job.setting)?;
    sim.set_learning_enabled(job.plastic);
    let cells = sim.network().neurons().count();
    let edges = sim
        .network()
        .synapses()
        .map(|edge| {
            (
                edge.pre().0,
                edge.post().0,
                edge.weight().get(),
                edge.is_plastic(),
            )
        })
        .collect::<Vec<_>>();
    let mut origin = 0;
    let mut rows = Vec::new();
    for frame in job.frames {
        if frame.probe {
            let mut probe = sim.diagnostic_fork()?;
            probe.set_learning_enabled(false);
            rows.push(advance(&mut probe, origin, frame)?);
        } else {
            rows.push(advance(&mut sim, origin, frame)?);
            origin += FRAME_US;
        }
    }
    let max_context_mass = (OUTPUT_FIRST..CELLS)
        .map(|id| {
            sim.network()
                .incoming_synapse_ids(NeuronId(id as u64))
                .iter()
                .map(|id| sim.network().synapse(*id).unwrap())
                .filter(|edge| edge.is_plastic())
                .map(|e| f64::from(e.weight().get()))
                .sum::<f64>()
        })
        .fold(0., f64::max);
    Ok(json!({
        "spikes": rows, "cells": cells, "edges": edges, "frame_us": FRAME_US,
        "max_context_mass": max_context_mass,
    }))
}

fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(job)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_relay_delays_change_and_mean_and_budget_are_exact() -> Result<()> {
        let flat = build(
            100,
            Setting {
                tau_us: 120,
                spread: false,
            },
        )?;
        let spread = build(
            100,
            Setting {
                tau_us: 120,
                spread: true,
            },
        )?;
        assert_eq!(flat.network().neurons().count(), 256);
        assert_eq!(flat.network().synapses().count(), 6016);
        for (f, s) in flat.network().synapses().zip(spread.network().synapses()) {
            assert_eq!(f.id(), s.id());
            assert_eq!(
                (f.pre(), f.post(), f.weight()),
                (s.pre(), s.post(), s.weight())
            );
            assert_eq!(f.is_plastic(), s.is_plastic());
            if f.post().0 >= OUTPUT_FIRST as u64 {
                assert_eq!(f.delay_us(), s.delay_us());
            }
        }
        for relay in RELAY_FIRST..OUTPUT_FIRST {
            let contacts = spread
                .network()
                .incoming_synapse_ids(NeuronId(relay as u64));
            assert_eq!(contacts.len(), INPUT_DEGREE);
            let delay = contacts
                .iter()
                .map(|id| spread.network().synapse(*id).unwrap().delay_us())
                .sum::<u64>();
            assert_eq!(delay, 900 * INPUT_DEGREE as u64);
        }
        Ok(())
    }
}
