//! LR-0084. Optional local magnitude caps on unspecialized incident contacts.
#[allow(dead_code)]
#[path = "density_links.rs"]
mod reference;

use nerva::{
    core::{Network, NeuronId, Polarity, ShortTermConfig},
    framework::budget::{BudgetSide, ContactBudget},
    primitives::Weight,
};
use serde::Deserialize;
use serde_json::json;

#[derive(Clone, Copy, Deserialize)]
#[serde(deny_unknown_fields)]
struct Limit {
    side: BudgetSide,
    factor: f64,
    protected_fraction: f32,
    every: u64,
}

impl Limit {
    fn capture(
        self,
        net: &Network,
    ) -> Result<Vec<(NeuronId, ContactBudget)>, Box<dyn std::error::Error>> {
        if self.every == 0
            || !self.factor.is_finite()
            || self.factor < 1.
            || !(0. ..=1.).contains(&self.protected_fraction)
        {
            return Err("invalid control".into());
        }
        let mut result = Vec::new();
        for cell in net.neuron_ids() {
            let ids = match self.side {
                BudgetSide::Incoming => net.incoming_synapse_ids(cell),
                BudgetSide::Outgoing => net.outgoing_synapse_ids(cell),
            };
            let mut initial = 0.;
            let mut smallest = f32::MAX;
            for &id in ids {
                let w = net.synapse(id).unwrap().weight().get();
                initial += f64::from(w);
                smallest = smallest.min(w);
            }
            result.push((
                cell,
                ContactBudget {
                    maximum: initial * self.factor,
                    reserve: Weight::new(if ids.is_empty() {
                        0.
                    } else {
                        smallest * self.protected_fraction
                    })?,
                },
            ));
        }
        Ok(result)
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Trial {
    job: reference::Job,
    limits: Vec<Limit>,
    depression: bool,
}
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let Trial {
        job,
        limits,
        depression,
    } = serde_json::from_reader(std::io::stdin().lock())?;
    if limits.len() > 2 || (limits.len() == 2 && limits[0].side == limits[1].side) {
        return Err("use at most one limit per direction".into());
    }
    let mut plans = Vec::new();
    let mut log = Vec::new();
    let mut step = 0;
    let native = reference::run_with(job, |sim, at| {
        if step == 0 {
            if depression {
                let profile = ShortTermConfig {
                    utilization: 1.,
                    facilitation_increment: 0.,
                    recovery_tau_us: 64000.,
                    facilitation_tau_us: 64000.,
                };
                let selected: Vec<_> = sim
                    .network()
                    .synapses()
                    .filter(|e| {
                        sim.network().neuron(e.pre()).unwrap().polarity() == Polarity::Excitatory
                    })
                    .map(|e| (e.id(), Some(profile)))
                    .collect();
                sim.set_short_term_profiles(&selected)?;
            }
            for rule in limits.iter().copied() {
                plans.push((rule, rule.capture(sim.network())?));
            }
        } else if sim.learning_enabled() {
            for (index, (rule, amounts)) in plans.iter().enumerate() {
                if step % rule.every != 0 {
                    continue;
                }
                let r = rule.side.apply(sim, amounts)?;
                log.push(json!({"at":at,"index":index,"limited":r.limited,"changed":r.changed,"removed":r.removed,"before":r.max_before,"after":r.max_after}));
            }
        }
        step += 1;
        Ok(())
    })?;
    serde_json::to_writer(
        std::io::stdout().lock(),
        &json!({"native":native,"budget":log}),
    )?;
    Ok(())
}
