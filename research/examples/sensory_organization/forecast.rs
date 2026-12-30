//! Learn effects of movements triggered by the trained circuit, in a simulated two-lamp world.
//! Requests provide stimuli and physical couplings only. The outcome is evaluated after
//! the pre-feedback event log was drained. No host-decoded answer is sent into the net.
mod formation;
mod graph;
mod return_path;
#[cfg(test)]
mod tests;

use crate::{
    Job, Result,
    engine::{Brain, WINDOW, weights},
    layout::{ACTIONS, CELLS, CONTACTS, EYE, OUTPUT, Row},
};
pub(crate) use graph::bundled_relays;
use graph::{COPY, EDGES, PREDICT_START, RELAY, SCENE, SENSE, TOTAL, TRIGGER};
use nerva::{
    core::{NeuronId, SimTime},
    runtime::ObservationEvent,
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeSet;

const BEFORE: u64 = 3300;

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Scene {
    cue: Vec<usize>,
    context: Vec<usize>,
    state: bool,
    /// Reserve a time for the actual lamp stimulus. Null means no return stimulus.
    feedback: Option<u64>,
    #[serde(default)]
    reverse: bool,
}

#[derive(Clone, Copy, Debug, Deserialize)]
#[serde(rename_all = "snake_case")]
enum RelayTiming {
    Split,
    Mixed,
    Middle,
    Early,
    Late,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Plan {
    /// Index of the two motor actuators wired to the lamps. All four are monitored.
    outputs: [usize; 2],
    senses: [[usize; 16]; 2],
    invert: bool,
    #[serde(default)]
    frozen: bool,
    #[serde(default)]
    bundle: bool,
    /// Swap this many movement inputs between relays with opposite bundles.
    #[serde(default)]
    exchange: usize,
    #[serde(default)]
    learn_inputs: bool,
    /// One identical pulse per sense cell during exposure only. Never used by a probe.
    #[serde(default)]
    prime: bool,
    actuation: f32,
    vision: f32,
    movement: f32,
    integration: f32,
    mass: f32,
    rate: f32,
    depression: f32,
    copy_delay: u64,
    context_delay: u64,
    /// Optional timing of contacts downstream of the movement-copy neurons.
    #[serde(default)]
    relay_timing: Option<RelayTiming>,
    exposure: Vec<Scene>,
    probes: Vec<Scene>,
    test_delays: Vec<u64>,
    #[serde(default)]
    reply: Option<return_path::Return>,
    #[serde(default)]
    formation: Option<formation::Formation>,
}

impl Plan {
    fn validate(&self, job: &Job) -> Result<()> {
        let delay = |v| (100..=14000).contains(&v);
        let image = |v: &Vec<usize>| {
            v.iter().all(|i| *i < EYE) && v.iter().collect::<BTreeSet<_>>().len() == v.len()
        };
        if job.development.is_some()
            || job.partition.is_some()
            || job.intervention.is_some()
            || job.calibration.is_some()
            || job.lessons.is_empty()
            || self.exposure.is_empty()
            || self.probes.is_empty()
            || self.test_delays.is_empty()
            || (self.relay_timing.is_some()
                && (!self.bundle
                    || self.exchange != 0
                    || self.learn_inputs
                    || self.formation.is_some()
                    || self.reply.is_some()))
            || self.exchange > 3
            || (self.exchange > 0 && !self.bundle)
            || self.outputs[0] == self.outputs[1]
            || self.outputs.iter().any(|&i| i >= ACTIONS)
            || self
                .senses
                .iter()
                .flatten()
                .copied()
                .collect::<BTreeSet<_>>()
                != (0..32).collect()
            || !delay(self.copy_delay)
            || !delay(self.context_delay)
            || self.test_delays.iter().any(|&d| !delay(d))
            || self.test_delays.windows(2).any(|p| p[0] >= p[1])
            || !(0.1..=1.6).contains(&self.actuation)
            || !(0.1..=16.).contains(&self.mass)
            || !(100.0..=5000.0).contains(&self.integration)
            || [self.vision, self.movement, self.rate, self.depression]
                .into_iter()
                .any(|v| !(0.0..=1.0).contains(&v))
            || self
                .exposure
                .iter()
                .chain(&self.probes)
                .any(|q| !image(&q.cue) || !image(&q.context))
            || self
                .exposure
                .iter()
                .any(|q| !valid_feedback(q.feedback, false))
            || self
                .probes
                .iter()
                .any(|q| !valid_feedback(q.feedback, self.reply.is_some()))
        {
            return Err("invalid forecast plan, overlapping ports, or premature feedback".into());
        }
        if let Some(reply) = &self.reply {
            reply.validate(self)?;
        }
        Ok(())
    }
}

// A late probe can cross the reply trigger's 32 ms refractory period. The last
// possible return (12 ms plus trigger delay) still lies inside the same 64 ms frame.
fn valid_feedback(at: Option<u64>, reply_probe: bool) -> bool {
    at.is_none_or(|t| (BEFORE + 1..=if reply_probe { 40000 } else { 12000 }).contains(&t))
}

#[derive(Default)]
struct Log {
    spikes: Vec<(usize, u64)>,
    changes: [usize; 2],
}

impl Log {
    fn take(sim: &mut Brain, start: u64, from: u64, through: u64) -> Result<Self> {
        let mut record = Self::default();
        for event in sim.drain_event_log().into_events() {
            match event {
                ObservationEvent::SpikeEmitted(s) => {
                    let id = s.neuron_id.0 as usize;
                    let t = s.time.0 - start;
                    if !(from..=through).contains(&t) || id >= sim.network().neuron_count() {
                        return Err("spike outside the current trial".into());
                    }
                    if id >= CELLS - OUTPUT {
                        record.spikes.push((id, t));
                    }
                }
                ObservationEvent::WeightChanged { synapse_id, .. } => {
                    let i = synapse_id.0 as usize;
                    if !(CONTACTS..EDGES).contains(&i) {
                        return Err("frozen policy changed".into());
                    }
                    record.changes[usize::from(i >= PREDICT_START)] += 1;
                }
                _ => (),
            }
        }
        record.spikes.sort_unstable();
        Ok(record)
    }
}

/// A missing or ambiguous movement cannot switch a lamp. A unique movement on an
/// unconnected actuator is logged but does not fire either lamp.
fn command(events: &[(usize, u64)], outputs: [usize; 2]) -> Option<usize> {
    let mut fired = events.iter().filter(|(i, _)| (TRIGGER..SCENE).contains(i));
    let &(id, _) = fired.next()?;
    if fired.next().is_some() {
        return None;
    }
    outputs.iter().position(|&i| TRIGGER + i == id)
}

fn episode(sim: &mut Brain, idx: usize, p: &Plan, q: &Scene, practice: bool) -> Result<Value> {
    let start = idx as u64 * WINDOW;
    if sim.pending_event_count() != 0 || sim.current_time().0 > start {
        return Err("overlapping forecast frames".into());
    }
    if practice && p.prime {
        for id in SENSE..TOTAL {
            sim.schedule_external_input(SimTime(start + 801), NeuronId(id as u64), 1.6)?;
        }
    }
    for (offset, stimulus) in [(0, &q.cue), (SCENE, &q.context)] {
        for &i in stimulus {
            sim.schedule_external_input(SimTime(start + 1), NeuronId((offset + i) as u64), 1.6)?;
        }
    }
    sim.run_until(SimTime(start + BEFORE))?;
    let early = Log::take(sim, start, 1, BEFORE)?;
    let action = command(&early.spikes, p.outputs);
    // The external world depends on the actual trigger, not the intended training action.
    let lamp = action.map(|m| m ^ usize::from(q.state ^ p.invert ^ q.reverse));
    if let (Some(t), Some(l)) = (q.feedback, lamp) {
        for &i in &p.senses[l] {
            sim.schedule_external_input(SimTime(start + t), NeuronId((SENSE + i) as u64), 1.6)?;
        }
    }
    sim.run_until(SimTime(start + WINDOW))?;
    let late = Log::take(sim, start, BEFORE + 1, WINDOW)?;
    if sim.pending_event_count() != 0 {
        return Err("forecast did not settle".into());
    }
    Ok(
        json!({"before":early.spikes,"after":late.spikes,"action":action,"lamp":lamp,
        "changes":[early.changes,late.changes]}),
    )
}

pub(super) fn experiment(job: &Job, rows: &[Row], trained: &Brain, p: &Plan) -> Result<Value> {
    p.validate(job)?;
    let mut sim = graph::expanded(job, rows, trained, p)?;
    let growth = if let Some(cfg) = &p.formation {
        Some(cfg.apply(&mut sim, p, job.seed)?)
    } else {
        None
    };
    let mut train = Vec::new();
    for (i, q) in p.exposure.iter().enumerate() {
        train.push(episode(&mut sim, i, p, q, true)?);
    }
    let (extra, ret) = if let Some(reply) = &p.reply {
        reply.train(&mut sim, p)?
    } else {
        (0, Value::Null)
    };
    if weights(&sim) != weights(trained) {
        return Err("forecast altered the learned sensory policy".into());
    }
    let mut batches = Vec::new();
    for &d in &p.test_delays {
        let mut base = sim.diagnostic_fork()?;
        base.freeze_learning();
        if d != p.copy_delay {
            graph::shift(&mut base, d)?;
        }
        let mut tests = Vec::new();
        for q in &p.probes {
            let mut probe = base.diagnostic_fork()?;
            let result = episode(&mut probe, p.exposure.len() + extra, p, q, false)?;
            if result["changes"] != json!([[0, 0], [0, 0]]) {
                return Err("learning on a test copy".into());
            }
            tests.push(result);
        }
        batches.push(json!({"delay":d,"tests":tests}));
    }
    let mut result = json!({"cells":sim.network().neuron_count(),"contacts":sim.network().synapse_count(),"before":BEFORE,"first_copy":COPY,
        "first_relay":RELAY,"first_sense":SENSE,"exposure":train,"batches":batches});
    if p.relay_timing.is_some() {
        result["copy_contacts"] = graph::copy_contacts(&sim)?;
    }
    if extra > 0 {
        result["reply"] = ret;
    }
    if let Some(data) = growth {
        result["formation"] = data;
    }
    Ok(result)
}
