//! Learn a second response using the two remaining motor pools. Each receives inputs
//! from all 32 effect cells, including the opponent. No winner is fed into this path.
mod inhibition;

use super::{
    Brain, Plan, Result,
    graph::{EDGES, SENSE, TOTAL},
};
use crate::{
    engine::{WINDOW, connect},
    layout::{CELLS, OUTPUT, POOL},
};
use nerva::{
    core::{Network, NeuronId, SimTime, SynapseId},
    primitives::Weight,
    runtime::ObservationEvent,
};
use serde::Deserialize;
use serde_json::{Value, json};

const MOTOR: usize = CELLS - OUTPUT;
pub(super) const N: usize = 2 * POOL * 32;

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Return {
    /// Indices of the two motor pools that do not operate the lamps.
    outputs: [usize; 2],
    /// Isolated, supervised associations (observed lamp, motor pool).
    practice: Vec<(usize, usize)>,
    delay: u64,
    /// Only the two reply triggers. Neither lamp control nor any motor cell is retimed.
    #[serde(default)]
    refractory_us: Option<u64>,
    #[serde(default)]
    frozen: bool,
    #[serde(default)]
    cut: bool,
    #[serde(default)]
    inhibition: Option<inhibition::Inhibition>,
}

fn bank(i: usize) -> std::ops::Range<usize> {
    let first = MOTOR + i * POOL;
    first..first + POOL
}

fn read(sim: &Brain) -> Vec<f32> {
    (EDGES..EDGES + N)
        .map(|i| {
            sim.network()
                .synapse(SynapseId(i as u64))
                .unwrap()
                .weight()
                .get()
        })
        .collect()
}

impl Return {
    pub(super) fn trigger_period(&self, port: usize) -> u64 {
        if self.outputs.contains(&port) {
            self.refractory_us.unwrap_or(32000)
        } else {
            32000
        }
    }

    pub(super) fn validate(&self, p: &Plan) -> Result<()> {
        let mut roles = [self.outputs[0], self.outputs[1], p.outputs[0], p.outputs[1]];
        roles.sort_unstable();
        if roles != [0, 1, 2, 3]
            || self
                .inhibition
                .as_ref()
                .is_some_and(|x| !x.valid() || self.delay > 4000)
            || self.practice.is_empty()
            || !(1300..=12000).contains(&self.delay)
            || self
                .refractory_us
                .is_some_and(|t| !(1000..=32000).contains(&t))
            || p.context_delay < 1700
            || p.copy_delay < 400
            || p.test_delays[0] < 400
            || self
                .practice
                .iter()
                .any(|&(lamp, target)| lamp > 1 || !self.outputs.contains(&target))
        {
            return Err("invalid return path, teaching pulse or movement timing".into());
        }
        Ok(())
    }

    pub(super) fn wire(&self, net: &mut Network) -> Result<()> {
        for target in self.outputs.into_iter().flat_map(bank) {
            for src in SENSE..TOTAL {
                // Inactive during acquisition of the lamp consequences.
                connect(net, src, target, 0., self.delay, false)?;
            }
        }
        if net.synapse_count() != EDGES + N {
            return Err("unexpected motor return budget".into());
        }
        if let Some(extra) = &self.inhibition {
            extra.wire(net, self.outputs, self.delay)?;
        }
        Ok(())
    }

    pub(super) fn train(&self, sim: &mut Brain, p: &Plan) -> Result<(usize, Value)> {
        if sim.pending_event_count() != 0 || read(sim).iter().any(|&v| v != 0.) {
            return Err("return path active before its first lesson".into());
        }
        let ids: Vec<_> = (EDGES..EDGES + N).map(|i| SynapseId(i as u64)).collect();
        let initial = ids
            .iter()
            .map(|&id| Ok((id, Weight::new(0.001)?)))
            .collect::<Result<Vec<_>>>()?;
        sim.set_synapse_weights(&initial)?;
        if !self.frozen {
            sim.set_synapses_plastic(&ids, true)?;
        }
        if let Some(extra) = &self.inhibition {
            extra.begin(sim)?;
        }
        sim.set_learning_enabled(true);
        sim.drain_event_log();
        let mut trials = Vec::new();
        for (i, &(lamp, target)) in self.practice.iter().enumerate() {
            let start = (p.exposure.len() + i) as u64 * WINDOW;
            let teach = 1 + self.delay + 600;
            for &address in &p.senses[lamp] {
                sim.schedule_external_input(
                    SimTime(start + 1),
                    NeuronId((SENSE + address) as u64),
                    1.6,
                )?;
            }
            for id in bank(target) {
                sim.schedule_external_input(SimTime(start + teach), NeuronId(id as u64), 1.6)?;
            }
            sim.run_until(SimTime(start + WINDOW))?;
            if sim.pending_event_count() != 0 {
                return Err("unsettled response lesson".into());
            }
            let mut spikes = Vec::new();
            let mut changes = 0;
            let mut inhibitory_changes = 0;
            for e in sim.drain_event_log().into_events() {
                match e {
                    ObservationEvent::SpikeEmitted(s) => {
                        spikes.push((s.neuron_id.0, s.time.0 - start))
                    }
                    ObservationEvent::WeightChanged { synapse_id, .. } => {
                        if self
                            .inhibition
                            .as_ref()
                            .is_some_and(|x| x.accepts(synapse_id.0 as usize))
                        {
                            inhibitory_changes += 1;
                            continue;
                        }
                        if self.frozen || !(EDGES..EDGES + N).contains(&(synapse_id.0 as usize)) {
                            return Err("response training changed the upstream graph".into());
                        }
                        changes += 1;
                    }
                    _ => (),
                }
            }
            spikes.sort_unstable();
            let mut item = json!({"changes":changes,"spikes":spikes});
            if self.inhibition.is_some() {
                item["inhibitory_changes"] = json!(inhibitory_changes);
            }
            trials.push(item);
        }
        let learned = read(sim);
        if self.cut {
            let zeros = ids
                .into_iter()
                .map(|id| Ok((id, Weight::new(0.)?)))
                .collect::<Result<Vec<_>>>()?;
            sim.set_synapse_weights(&zeros)?;
            if read(sim).iter().any(|&w| w != 0.) {
                return Err("return pathway still active".into());
            }
        }
        let mut result = json!({"trials":trials,"weights":learned});
        if let Some(extra) = &self.inhibition {
            result["inhibition"] = extra.finish(sim)?;
        }
        Ok((self.practice.len(), result))
    }
}
