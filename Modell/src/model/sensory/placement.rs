//! Frozen diagnostic copies of the running visual model. Contact endpoints,
//! delays and in-flight arrivals keep their original identities.

use super::super::{Model, ModelKind, Result, weight_upper_bound};
use nerva::core::{NeuronId, Polarity, SynapseId};
use nerva::primitives::Weight;
use std::collections::BTreeMap;

/// Only incoming contacts to processing cells are eligible. The action
/// copy is a separate population, even though its cells are also sensory.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Projection {
    Visual,
    Recurrent,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Placement {
    Unchanged,
    /// Rotate within each target and presynaptic polarity in synapse ID order.
    /// The offset depends only on the supplied key and the target.
    Rotate(u64),
    /// Assign the group mean rounded once to f32.
    Mean,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, serde::Serialize)]
pub struct PlacementReport {
    pub groups: usize,
    pub contacts: usize,
    /// Contacts in groups of at least two, including repeated weights.
    pub movable: usize,
    pub changed: usize,
}

impl Model {
    /// Examine the placement of nonnegative weights on a frozen fork.
    /// Weights never cross a target, a projection or a polarity boundary.
    /// This preserves the source model, including its plasticity settings.
    /// Use the unchanged condition to match the effect of freezing.
    pub fn diagnostic_placement_fork(
        &self,
        projection: Projection,
        placement: Placement,
    ) -> Result<(Self, PlacementReport)> {
        if self.config.kind != ModelKind::Recurrent {
            return Err("placement tests need a recurrent processing population".into());
        }
        let net = self.network();
        let visual = self.sensor_config().channels() as u64;
        let mut rows = BTreeMap::<(NeuronId, bool), Vec<(SynapseId, Weight)>>::new();
        for edge in net.synapses() {
            if !edge.is_enabled() || !edge.is_plastic() || !self.is_core(edge.post()) {
                continue;
            }
            let selected = match projection {
                Projection::Visual => edge.pre().0 < visual,
                Projection::Recurrent => self.is_core(edge.pre()),
            };
            if !selected {
                continue;
            }
            if edge.learning_weight_residual() != 0.0 || edge.recruitment_support_since().is_some()
            {
                return Err("placement would disturb accumulated learning or recruitment".into());
            }
            let pre = net.neuron(edge.pre()).ok_or("missing presynaptic cell")?;
            rows.entry((edge.post(), pre.polarity() == Polarity::Inhibitory))
                .or_default()
                .push((edge.id(), edge.weight()));
        }
        if rows.is_empty() {
            return Err("no enabled plastic contacts on this projection".into());
        }
        let mut report = PlacementReport {
            groups: rows.len(),
            ..Default::default()
        };
        let mut changes = Vec::new();
        for ((target, _), mut row) in rows {
            let n = row.len();
            report.contacts += n;
            if n < 2 {
                continue;
            }
            report.movable += n;
            match placement {
                Placement::Unchanged => {}
                Placement::Rotate(key) => {
                    row.sort_unstable_by_key(|v| v.0);
                    let width = (n - 1) as u64;
                    let shift = 1 + ((key % width + 3 * (target.0 % width)) % width) as usize;
                    for (i, &(id, w)) in row.iter().enumerate() {
                        let next = row[(i + shift) % n].1;
                        if next != w {
                            changes.push((id, next));
                        }
                    }
                }
                Placement::Mean => {
                    let mean = Weight::new(
                        (row.iter().map(|(_, w)| f64::from(w.get())).sum::<f64>() / n as f64)
                            as f32,
                    )?;
                    changes.extend(
                        row.into_iter()
                            .filter(|(_, w)| *w != mean)
                            .map(|(id, _)| (id, mean)),
                    );
                }
            }
        }
        let upper = weight_upper_bound(&self.config);
        if changes.iter().any(|(_, w)| w.get() > upper) {
            return Err("placement exceeds model weight range".into());
        }
        let mut fork = self.diagnostic_fork()?;
        fork.freeze()?;
        if !changes.is_empty() {
            fork.simulation.set_synapse_weights(&changes)?;
        }
        report.changed = changes.len();
        Ok((fork, report))
    }
}
