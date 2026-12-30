//! Delayed local inhibition learned from motor recruitment during isolated practice.
//! A teaching collateral from each motor cell can be removed entirely at test time.

use super::{
    Brain, EDGES, N, Network, NeuronId, POOL, Result, SENSE, SimTime, SynapseId, TOTAL, Weight,
    bank, connect,
};
use nerva::{
    config::NeuronConfig,
    core::{Neuron, Polarity},
    math::Position3D,
};
use serde::Deserialize;
use serde_json::{Value, json};

const COUNT: usize = 2 * POOL;
const FIRST: usize = EDGES + N;
const TEACH: usize = FIRST + N;
const OUT: usize = TEACH + COUNT;
const END: usize = OUT + COUNT;

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Inhibition {
    // All sensory cells reach all inhibitory cells. Only the local projection
    // from an inhibitory cell to a single motor cell is fixed by position.
    delay: u64,
    weight: f32,
    threshold: f32,
    #[serde(default)]
    frozen: bool,
    #[serde(default)]
    keep_collateral: bool,
    #[serde(default)]
    cross: bool,
}

fn ids(range: std::ops::Range<usize>) -> Vec<SynapseId> {
    range.map(|i| SynapseId(i as u64)).collect()
}

fn set(sim: &mut Brain, range: std::ops::Range<usize>, value: f32) -> Result<()> {
    let w = Weight::new(value)?;
    let table: Vec<_> = ids(range).into_iter().map(|id| (id, w)).collect();
    sim.set_synapse_weights(&table)?;
    for (id, desired) in table {
        if sim
            .network()
            .synapse(id)
            .is_none_or(|s| s.weight() != desired)
        {
            return Err("unapplied inhibitory contact change".into());
        }
    }
    Ok(())
}

impl Inhibition {
    pub(super) fn valid(&self) -> bool {
        (1000..=16000).contains(&self.delay)
            && (0.0..=5.).contains(&self.weight)
            && (0.1..=1.6).contains(&self.threshold)
    }

    pub(super) fn wire(&self, net: &mut Network, outputs: [usize; 2], delay: u64) -> Result<()> {
        if net.neuron_count() != TOTAL || net.synapse_count() != FIRST {
            return Err("unexpected graph at inhibitory recruitment".into());
        }
        let motor: Vec<_> = outputs.into_iter().flat_map(bank).collect();
        for j in 0..COUNT {
            net.add_neuron(Neuron::new(
                NeuronId((TOTAL + j) as u64),
                Position3D::new((j % POOL) as f32 * 0.1, (j / POOL) as f32 * 0.1, 1.3),
                Polarity::Inhibitory,
                None,
                NeuronConfig {
                    threshold: self.threshold,
                    reset_potential: 0.,
                    resting_potential: 0.,
                    membrane_tau_us: 4000.,
                    refractory_period_us: 32000,
                    ..Default::default()
                },
                SimTime::ZERO,
            )?)?;
            for src in SENSE..TOTAL {
                connect(net, src, TOTAL + j, 0., delay, false)?;
            }
        }
        for (j, &cell) in motor.iter().enumerate() {
            connect(net, cell, TOTAL + j, 0., 200, false)?;
        }
        for j in 0..COUNT {
            let k = if self.cross { j ^ POOL } else { j };
            connect(net, TOTAL + j, motor[k], 0., self.delay, false)?;
        }
        if net.neuron_count() != TOTAL + COUNT || net.synapse_count() != END {
            return Err("unexpected inhibitory contact budget".into());
        }
        Ok(())
    }

    pub(super) fn begin(&self, sim: &mut Brain) -> Result<()> {
        if sim.pending_event_count() != 0
            || ids(FIRST..END).iter().any(|&id| {
                sim.network()
                    .synapse(id)
                    .is_none_or(|s| s.weight().get() != 0. || s.is_plastic())
            })
        {
            return Err("inhibitory path active during lamp exposure".into());
        }
        set(sim, FIRST..TEACH, 0.001)?;
        set(sim, TEACH..OUT, 1.6)?;
        if !self.frozen {
            sim.set_synapses_plastic(&ids(FIRST..TEACH), true)?;
        }
        Ok(())
    }

    pub(super) fn accepts(&self, idx: usize) -> bool {
        !self.frozen && (FIRST..TEACH).contains(&idx)
    }

    pub(super) fn finish(&self, sim: &mut Brain) -> Result<Value> {
        if sim.pending_event_count() != 0 {
            return Err("inhibitory recruitment still active".into());
        }
        // The sensory projection now has to work from the learned weights alone,
        // unless motor feedback is deliberately left connected as a control.
        if !self.keep_collateral {
            set(sim, TEACH..OUT, 0.)?;
        }
        set(sim, OUT..END, self.weight)?;
        let mut learned = Vec::new();
        for id in ids(FIRST..TEACH) {
            let s = sim.network().synapse(id).ok_or("missing sensory input")?;
            if self.frozen && s.weight().get() != 0.001 {
                return Err("weight changed on frozen inhibition".into());
            }
            learned.push(s.weight().get());
        }
        let mut targets = Vec::new();
        for id in ids(OUT..END) {
            let s = sim
                .network()
                .synapse(id)
                .ok_or("missing inhibitory projection")?;
            targets.push(s.post().0);
        }
        Ok(json!({"weights":learned,"targets":targets}))
    }
}
