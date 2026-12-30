//! Incoming and outgoing contact limits at settled boundaries. First
//! project each selected destination, then the code cells' motor outputs.
//! Both operations only decrease weights, so the first limits still hold.
use super::{Brain, CELLS, CODE, EYE, GATE, MOTOR, NeuronId, OUTPUT, Result};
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
    /// Total available to the 32 motor contacts of each code cell.
    #[serde(skip_serializing_if = "Option::is_none")]
    code: Option<f64>,
    /// One limit per physical visual cell across gate and prediction.
    /// With split inputs each cell has 16 + 16 instead of 32 + 32.
    #[serde(skip_serializing_if = "Option::is_none")]
    question: Option<f64>,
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

#[derive(Default)]
pub(super) struct Pools {
    incoming: Vec<(NeuronId, ContactBudget)>,
    outgoing: Vec<(NeuronId, ContactBudget)>,
}

impl Caps {
    pub(super) fn prepare(self, sim: &Brain, split: bool) -> Result<Pools> {
        let mut pools = Pools::default();
        let net = sim.network();
        let first = super::dual::base(net.neuron_count());
        let second_code = first + 3 * EYE;
        let paired = first != net.neuron_count();
        for (start, count, cap) in [
            (GATE, OUTPUT, self.gate),
            (MOTOR, OUTPUT, self.motor),
            (CELLS, OUTPUT, self.prediction),
            (CODE, EYE, self.code),
            (second_code, EYE, self.code.filter(|_| paired)),
            (0, EYE, self.question),
            (first, EYE, self.question.filter(|_| split)),
        ] {
            let Some(cap) = cap else { continue };
            let input = start == 0 || (split && start == first);
            let outgoing = input || start == CODE || start == second_code;
            let (limits, degree, minimum) = if outgoing {
                let degree = if input {
                    if split { OUTPUT } else { 2 * OUTPUT }
                } else if paired {
                    OUTPUT / 2
                } else {
                    OUTPUT
                };
                (&mut pools.outgoing, degree, 0.0001 * degree as f64)
            } else {
                (&mut pools.incoming, EYE, 0.02)
            };
            if !(minimum..=degree as f64).contains(&cap) || start + count > net.neuron_count() {
                return Err("invalid or absent visual budget group".into());
            }
            for i in start..start + count {
                let owner = NeuronId(i as u64);
                let mut fixed = 0.;
                let mut plastic = 0;
                let edges = if outgoing {
                    net.outgoing_synapse_ids(owner)
                } else {
                    net.incoming_synapse_ids(owner)
                };
                for &id in edges {
                    let edge = net.synapse(id).ok_or("missing visual contact")?;
                    if edge.is_plastic() && edge.is_enabled() {
                        plastic += 1;
                    } else {
                        fixed += f64::from(edge.weight().get());
                    }
                }
                if plastic != degree {
                    return Err("budget requires all plastic visual contacts".into());
                }
                limits.push((
                    owner,
                    ContactBudget {
                        maximum: fixed + cap,
                        reserve: Weight::new(0.0001)?,
                    },
                ));
            }
        }
        if pools.incoming.is_empty() && pools.outgoing.is_empty() {
            return Err("empty visual budget".into());
        }
        Ok(pools)
    }
}

impl Pools {
    pub(super) fn apply(&self, sim: &mut Brain, step: usize) -> Result<Boundary> {
        if sim.pending_event_count() != 0 || !sim.learning_enabled() {
            return Err("visual budget outside a settled learning boundary".into());
        }
        let r = BudgetSide::Incoming.apply(sim, &self.incoming)?;
        let s = BudgetSide::Outgoing.apply(sim, &self.outgoing)?;
        Ok(Boundary {
            step,
            cells: r.pools + s.pools,
            limited: r.limited + s.limited,
            // Count edits. The same contact may shrink in both passes.
            changed: r.changed + s.changed,
            removed: r.removed + s.removed,
        })
    }
}
