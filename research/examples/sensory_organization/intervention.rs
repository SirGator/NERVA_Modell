//! Offline causal tests at an empty event queue. Training and retrieval are independent factors.
use crate::{
    Job, Result,
    engine::{Brain, Response, Stimulus, changes, present, weights},
    layout::{INNER, K},
};
use nerva::{core::SynapseId, primitives::Weight};
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Intervention {
    /// Sorted contact indices in the recurrent part of the graph.
    pub contacts: Vec<usize>,
    /// Prevent selected connections from learning during lessons.
    pub practice: bool,
    /// Keep the original weight in the intervention instead of setting it to zero.
    #[serde(default)]
    pub baseline: bool,
    /// Reversibly silence the same set on a copy at these measurements.
    pub at: Vec<usize>,
}

fn change(sim: &mut Brain, ids: &[usize], reference: Option<&[f32]>) -> Result<()> {
    if sim.pending_event_count() != 0 {
        return Err("intervention during transmission".into());
    }
    let updates = ids
        .iter()
        .map(|&i| {
            Ok((
                SynapseId(i as u64),
                Weight::new(reference.map_or(0., |v| v[i]))?,
            ))
        })
        .collect::<Result<Vec<_>>>()?;
    sim.set_synapse_weights(&updates)?;
    Ok(())
}

pub fn prepare(sim: &mut Brain, job: &Job) -> Result<()> {
    let Some(cut) = &job.intervention else {
        return Ok(());
    };
    if cut.contacts.is_empty()
        || cut.contacts.iter().any(|&v| v >= K * INNER)
        || cut.contacts.windows(2).any(|p| p[0] >= p[1])
        || cut.at.windows(2).any(|p| p[0] >= p[1])
        || cut.at.iter().any(|v| !job.at.contains(v))
        || (cut.at.is_empty() && !cut.practice)
    {
        return Err("invalid intervention or checkpoint".into());
    }
    if cut.practice {
        let ids = cut
            .contacts
            .iter()
            .map(|&i| SynapseId(i as u64))
            .collect::<Vec<_>>();
        sim.set_synapses_plastic(&ids, false)?;
        if !cut.baseline {
            change(sim, &cut.contacts, None)?;
        }
    }
    Ok(())
}

pub(super) fn observations(sim: &Brain, step: usize, job: &Job) -> Result<Vec<Response>> {
    let mut tests = Vec::with_capacity(job.probes.len());
    for p in &job.probes {
        let mut copy = sim.diagnostic_fork()?;
        copy.freeze_learning();
        let mut response = present(
            &mut copy,
            step,
            Stimulus {
                cue: &p.cue,
                second: &p.second,
                after: p.after,
                frames: &p.frames,
                stagger: p.stagger,
            },
            None,
            &job.layout,
        )?;
        if !job.trace {
            response.trace.clear();
        }
        tests.push(response);
    }
    Ok(tests)
}

pub fn measure(sim: &Brain, step: usize, job: &Job, initial: &[f32]) -> Result<Value> {
    let mut restored;
    let input = if let Some(cut) = job.intervention.as_ref().filter(|c| c.practice) {
        restored = sim.diagnostic_fork()?;
        restored.freeze_learning();
        let current = weights(&restored);
        if cut
            .contacts
            .iter()
            .any(|&i| current[i] != if cut.baseline { initial[i] } else { 0.0 })
        {
            return Err("a fixed contact changed".into());
        }
        // Contacts deprived of experience regain only their own original weights.
        change(&mut restored, &cut.contacts, Some(initial))?;
        &restored
    } else {
        sim
    };
    let tests = observations(input, step, job)?;
    let mut out = json!({"step":step,"responses":tests,"change":changes(initial,input)});
    if let Some(cut) = job.intervention.as_ref().filter(|c| c.at.contains(&step)) {
        let mut fork = input.diagnostic_fork()?;
        fork.freeze_learning();
        let before = weights(&fork);
        let sum: f64 = cut.contacts.iter().map(|&i| f64::from(before[i])).sum();
        change(&mut fork, &cut.contacts, cut.baseline.then_some(initial))?;
        let current = weights(&fork);
        if current.iter().enumerate().any(|(i, &w)| {
            w != if cut.contacts.binary_search(&i).is_ok() {
                if cut.baseline { initial[i] } else { 0.0 }
            } else {
                before[i]
            }
        }) {
            return Err("contact isolation failed".into());
        }
        let adjusted = observations(&fork, step, job)?;
        change(&mut fork, &cut.contacts, Some(&before))?;
        let release = observations(&fork, step, job)?;
        if release != tests || weights(&fork) != before {
            return Err("reversal did not restore the full response".into());
        }
        let key = if cut.baseline { "initial" } else { "muted" };
        out["intervention"] =
            json!({"n":cut.contacts.len(),"magnitude":sum,(key):adjusted,"release":release});
    }
    Ok(out)
}
