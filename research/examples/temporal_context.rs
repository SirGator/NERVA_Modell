//! Replay of physical context cues with configurable native time constants.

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
const CELLS: usize = 256;
const IN_DEGREE: usize = 64;
const FRAME_US: u64 = 48_000;

#[derive(Clone, Copy, Deserialize)]
#[serde(rename_all = "snake_case")]
enum LocalTime {
    Native,
    Integration,
    Association,
}

impl LocalTime {
    fn constants(self) -> (f32, u64) {
        match self {
            Self::Native => (4000., 2200),
            Self::Integration => (12000., 2200),
            Self::Association => (4000., 6000),
        }
    }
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
    time: LocalTime,
    plastic: bool,
    frames: Vec<Frame>,
}

// Same random draw and graph construction order as in examples/link_learning.rs.
struct Draw(u64);

impl Draw {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let x = (self.0 ^ (self.0 >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        let y = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
        y ^ (y >> 31)
    }

    fn unit(&mut self) -> f32 {
        (self.next() >> 40) as f32 / 16_777_216.
    }
}

fn build(seed: u64, setting: LocalTime) -> Result<Tissue> {
    let (membrane_tau_us, stdp_window_us) = setting.constants();
    let mut draw = Draw(seed);
    let mut net = Network::new();
    for i in 0..CELLS {
        let p = Position3D::new(draw.unit(), draw.unit(), draw.unit());
        let sign = if draw.unit() < 0.2 {
            Polarity::Inhibitory
        } else {
            Polarity::Excitatory
        };
        net.add_neuron(Neuron::new(
            NeuronId(i as u64),
            p,
            sign,
            None,
            NeuronConfig {
                threshold: 1.,
                reset_potential: 0.,
                resting_potential: 0.,
                membrane_tau_us,
                refractory_period_us: 6000,
                ..Default::default()
            },
            SimTime::ZERO,
        )?)?;
    }
    for post in 0..CELLS {
        let mut candidates = (0..CELLS).filter(|&i| i != post).collect::<Vec<_>>();
        for slot in 0..IN_DEGREE {
            let width = (candidates.len() - slot) as u64;
            let ceiling = u64::MAX - u64::MAX % width;
            let mut r = draw.next();
            while r >= ceiling {
                r = draw.next();
            }
            candidates.swap(slot, slot + (r % width) as usize);
            net.add_synapse(Synapse::new(
                SynapseId((post * IN_DEGREE + slot) as u64),
                NeuronId(candidates[slot] as u64),
                NeuronId(post as u64),
                Weight::new(0.065)?,
                1500,
                true,
            )?)?;
        }
    }
    let params = LearningConfig {
        enabled: true,
        a_plus: 0.037,
        a_minus: 0.041,
        tau_plus_us: 3000.,
        tau_minus_us: 3000.,
        stdp_window_us,
        max_weight: 0.82,
        ..Default::default()
    };
    Ok(GraphBuilder::new(
        net,
        PairStdp::try_from_config(&params)?,
        RuntimeConfig::default(),
        5.,
    )
    .build()?)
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
            ObservationEvent::SpikeEmitted(s) => spikes.push((s.time.0 - origin, s.neuron_id.0)),
            ObservationEvent::WeightChanged { .. } => changes += 1,
            _ => {}
        }
    }
    Ok(json!({"spikes": spikes, "changes": changes}))
}

fn run(job: Job) -> Result<Value> {
    let mut sim = build(job.seed, job.time)?;
    sim.set_learning_enabled(job.plastic);
    let cells = sim.network().neurons().count();
    let src = sim
        .network()
        .synapses()
        .map(|e| e.pre().0)
        .collect::<Vec<_>>();
    let inh = sim
        .network()
        .neurons()
        .filter(|n| n.polarity() == Polarity::Inhibitory)
        .map(|n| n.id().0)
        .collect::<Vec<_>>();
    let (membrane_tau, window) = job.time.constants();
    let mut origin = 0;
    let mut rows = Vec::new();
    for frame in job.frames {
        if frame.probe {
            let mut copy = sim.diagnostic_fork()?;
            copy.set_learning_enabled(false);
            rows.push(advance(&mut copy, origin, frame)?);
        } else {
            rows.push(advance(&mut sim, origin, frame)?);
            origin += FRAME_US;
        }
    }
    let changed = sim
        .network()
        .synapses()
        .filter(|e| e.weight().get() != 0.065)
        .count();
    Ok(json!({
        "spikes": rows, "cells": cells, "src": src, "inh": inh, "changed": changed,
        "membrane_tau_us": membrane_tau, "stdp_window_us": window, "frame_us": FRAME_US,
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
    fn local_times_preserve_every_start_contact_and_cell_polarity() -> Result<()> {
        let reference = build(100, LocalTime::Native)?;
        let graph = |tissue: &Tissue| {
            let neurons = tissue
                .network()
                .neurons()
                .map(|n| (n.id(), n.polarity()))
                .collect::<Vec<_>>();
            let edges = tissue
                .network()
                .synapses()
                .map(|e| (e.id(), e.pre(), e.post(), e.weight(), e.delay_us()))
                .collect::<Vec<_>>();
            (neurons, edges)
        };
        for time in [LocalTime::Integration, LocalTime::Association] {
            let candidate = build(100, time)?;
            assert_eq!(graph(&reference), graph(&candidate));
            assert!(
                candidate
                    .network()
                    .neurons()
                    .all(|n| n.params().membrane_tau_us == time.constants().0)
            );
        }
        assert_eq!(graph(&reference).1.len(), CELLS * IN_DEGREE);
        Ok(())
    }
}
