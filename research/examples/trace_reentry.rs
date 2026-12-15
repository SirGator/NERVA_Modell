//! Optional, cell-local afterdrive in a prescheduled quiet phase.
#[allow(dead_code)]
#[path = "density_links.rs"]
mod reference;

use nerva::{
    core::{NeuronId, SimTime},
    framework::budget::{BudgetSide, ContactBudget},
    primitives::Weight,
};
use serde::Deserialize;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Trial {
    job: reference::Job,
    retention: f64,
    seed: u64,
    start: u64,
    windows: u64,
}

fn update(h: f64, retention: f64, active: bool) -> f64 {
    retention * h + (1. - retention) * f64::from(u8::from(active))
}

fn uniform(mut n: u64) -> f64 {
    n = n.wrapping_add(0x9e3779b97f4a7c15);
    n = (n ^ (n >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    n = (n ^ (n >> 27)).wrapping_mul(0x94d049bb133111eb);
    ((n ^ (n >> 31)) >> 11) as f64 / ((1u64 << 53) as f64)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let Trial {
        job,
        retention,
        seed,
        start,
        windows,
    } = serde_json::from_reader(std::io::stdin().lock())?;
    if !(0. ..=1.).contains(&retention) || start == 0 {
        return Err("invalid trace configuration".into());
    }
    let mut limits = Vec::new();
    let mut trace = Vec::new();
    let mut drive = Vec::new();
    let response = reference::run_with(job, |sim, at| {
        let step = at / 32000;
        if step == 0 {
            for id in sim.network().neuron_ids() {
                let total: f64 = sim
                    .network()
                    .outgoing_synapse_ids(id)
                    .iter()
                    .map(|&e| f64::from(sim.network().synapse(e).unwrap().weight().get()))
                    .sum();
                limits.push((
                    id,
                    ContactBudget {
                        maximum: 3. * total,
                        reserve: Weight::new(0.)?,
                    },
                ));
                trace.push(0.);
            }
            return Ok(());
        }
        if step % 6 == 0 {
            BudgetSide::Outgoing.apply(sim, &limits)?;
        }
        let quiet = step >= start && step - start < windows;
        let mut sources = Vec::new();
        for (index, h) in trace.iter_mut().enumerate() {
            let id = limits[index].0;
            let active = sim
                .network()
                .neuron(id)
                .unwrap()
                .last_spike()
                .is_some_and(|t| t.0 > at - 32000);
            *h = update(*h, retention, active);
            if quiet && uniform(seed ^ (step << 32) ^ id.0) < *h {
                sim.schedule_external_input(SimTime(at + 1000), NeuronId(id.0), 1.6)?;
                sources.push(id.0);
            }
        }
        if quiet {
            drive.push(sources);
        }
        Ok(())
    })?;
    serde_json::to_writer(std::io::stdout().lock(), &(response, drive))?;
    Ok(())
}

#[test]
fn silent_trace_halves_and_repeated_input_stays_bounded() {
    assert_eq!(update(0.5, 0.5, false), 0.25);
    for a in [0.5, 127. / 128.] {
        let mut h = 0.;
        for _ in 0..1024 {
            h = update(h, a, true);
            assert!((0. ..=1.).contains(&h));
        }
    }
}
