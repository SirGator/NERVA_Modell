//! Explicit boundaries for the existing incoming contact budget.
//! All 128 plastic inputs of a selected cell compete locally. Fixed
//! transmission and the initial floor never participate in a reduction.
use super::{Brain, CELLS, EYE, GATE, MOTOR, NeuronId, Result};
use nerva::{
    framework::budget::{BudgetSide, ContactBudget},
    primitives::Weight,
};
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, Default, Deserialize, Serialize)]
#[serde(deny_unknown_fields, default)]
pub(super) struct Caps {
    #[serde(skip_serializing_if = "Option::is_none")]
    gate: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    motor: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    prediction: Option<f64>,
}

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Maintenance {
    pub every: usize,
    pub caps: Caps,
}

#[derive(Debug, Serialize)]
pub(super) struct Boundary {
    step: usize,
    cells: usize,
    limited: usize,
    changed: usize,
    removed: f64,
}

pub(super) struct Pools(Vec<(NeuronId, ContactBudget)>);

impl Caps {
    pub(super) fn prepare(self, sim: &Brain) -> Result<Pools> {
        let mut pools = vec![];
        let net = sim.network();
        for (start, cap) in [
            (GATE, self.gate),
            (MOTOR, self.motor),
            (CELLS, self.prediction),
        ] {
            let Some(cap) = cap else { continue };
            if !(0.02..=128.).contains(&cap) || start + 32 > net.neuron_count() {
                return Err("invalid or absent visual budget group".into());
            }
            for i in start..start + 32 {
                let owner = NeuronId(i as u64);
                let mut fixed = 0.;
                let mut plastic = 0;
                for &id in net.incoming_synapse_ids(owner) {
                    let edge = net.synapse(id).ok_or("missing visual input")?;
                    if edge.is_plastic() && edge.is_enabled() {
                        plastic += 1;
                    } else {
                        fixed += f64::from(edge.weight().get());
                    }
                }
                if plastic != EYE {
                    return Err("budget requires all plastic visual inputs".into());
                }
                pools.push((
                    owner,
                    ContactBudget {
                        maximum: fixed + cap,
                        reserve: Weight::new(0.0001)?,
                    },
                ));
            }
        }
        if pools.is_empty() {
            return Err("empty visual budget".into());
        }
        Ok(Pools(pools))
    }
}

impl Pools {
    pub(super) fn apply(&self, sim: &mut Brain, step: usize) -> Result<Boundary> {
        if sim.pending_event_count() != 0 || !sim.learning_enabled() {
            return Err("visual budget outside a settled learning boundary".into());
        }
        let r = BudgetSide::Incoming.apply(sim, &self.0)?;
        Ok(Boundary {
            step,
            cells: r.pools,
            limited: r.limited,
            changed: r.changed,
            removed: r.removed,
        })
    }
}
