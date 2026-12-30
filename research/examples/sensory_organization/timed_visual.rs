//! Supervised selection with one stream of visual stimuli and no external time-slot labels.
//! At test the complete input consists of electrode addresses and timestamps.
mod budget;
mod clock;
pub(super) mod coupled;
mod dual;
mod exchange;
mod graph;
mod onset;
mod regulator;
#[cfg(test)]
mod tests;
mod thresholds;
mod timing_probe;

use crate::{
    Lesson, Probe, Result,
    engine::{Brain, Stimulus, WINDOW},
    layout::{ACTIONS, CELLS, EYE, OUTPUT, POOL},
    state::Files,
};
use nerva::{
    core::{NeuronId, NeuronRole, SimTime, SynapseId},
    runtime::ObservationEvent,
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};

const BELL: usize = EYE;
const BURST: usize = BELL + OUTPUT;
const GATE: usize = BURST + 32;
const RELAY: usize = GATE + 32;
const CODE: usize = RELAY + 2 * EYE;
const MOTOR: usize = CODE + EYE;
const _: () = assert!(MOTOR + OUTPUT == CELLS);

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
enum Timing {
    Paired,
    Mixed,
    Cross,
    Short,
    Long,
}

/// When present, each group of 16 has two banks on the same threshold
/// gradient. Eight excite their own relay, eight inhibit one relay bank.
#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Competition {
    span: f32,
    inhibition: f32,
    opposite: bool,
}

/// One fixed gain for selected positions in each eight-cell threshold
/// gradient. Repeat both masks for either timing and both polarities.
#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Slow {
    gate: u8,
    prediction: u8,
    scale: f32,
}

impl Slow {
    fn role(mask: u8, position: usize) -> Option<NeuronRole> {
        (mask & (1 << (position % POOL)) != 0).then_some(NeuronRole::Processing)
    }
}

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(default, deny_unknown_fields)]
struct Settings {
    timing: Timing,
    /// Relative delays built into the two physical pathways, in microseconds.
    paths: [u64; 2],
    threshold: f32,
    presence: f32,
    support: f32,
    integration: f32,
    image: f32,
    drive: f32,
    low: f32,
    high: f32,
    rate: f32,
    depression: f32,
    learn_gate: bool,
    learn_response: bool,
    #[serde(skip_serializing_if = "Option::is_none")]
    competition: Option<Competition>,
    #[serde(skip_serializing_if = "Option::is_none")]
    regulator: Option<regulator::Settings>,
    #[serde(skip_serializing_if = "Option::is_none")]
    maintenance: Option<budget::Maintenance>,
    #[serde(skip_serializing_if = "Option::is_none")]
    clock: Option<clock::Settings>,
    #[serde(skip_serializing_if = "Option::is_none")]
    dual: Option<dual::Settings>,
    #[serde(skip_serializing_if = "Option::is_none")]
    slow: Option<Slow>,
}

impl Default for Settings {
    fn default() -> Self {
        Self {
            timing: Timing::Paired,
            paths: [2400, 3600],
            threshold: 1.28,
            presence: 0.87,
            support: 0.89,
            integration: 340.,
            image: 0.75,
            drive: 0.75,
            low: 0.105,
            high: 0.41,
            rate: 0.002,
            depression: 0.,
            learn_gate: true,
            learn_response: true,
            competition: None,
            regulator: None,
            maintenance: None,
            clock: None,
            dual: None,
            slow: None,
        }
    }
}

impl Settings {
    fn budget(&self) -> (usize, usize) {
        let (cells, contacts) = if let Some(ref r) = self.regulator {
            if let Some(c) = &self.clock {
                (c.size(), r.contacts() + c.contacts())
            } else {
                (regulator::SIZE, r.contacts())
            }
        } else {
            (CELLS, graph::CONTACTS)
        };
        if self.dual.is_some() {
            (cells + dual::cells(cells), contacts + dual::contacts(cells))
        } else {
            (cells, contacts)
        }
    }

    fn validate(&self) -> Result<()> {
        if self.maintenance.is_some_and(|p| p.every == 0)
            || self.slow.is_some_and(|s| {
                !(0. < s.scale && s.scale <= 1.)
                    || (s.gate | s.prediction) == 0
                    || (s.gate != 0 && !self.learn_gate)
                    || (s.prediction != 0 && self.regulator.as_ref().is_none_or(|r| !r.learn))
            })
            || (self.dual.is_some() && self.regulator.is_none())
            || self
                .clock
                .as_ref()
                .is_some_and(|c| self.regulator.is_none() || !c.valid(self.paths))
            || self.paths.iter().any(|d| !(600..=5400).contains(d))
            || !(100.0..=5000.0).contains(&self.integration)
            || !(0.1..=3.0).contains(&self.threshold)
            || !(0.01..=1.0).contains(&self.low)
            || !(self.low..=1.0).contains(&self.high)
            || self
                .regulator
                .as_ref()
                .is_some_and(|r| self.competition.is_none() || !r.valid())
            || self.competition.as_ref().is_some_and(|c| {
                !(0.0..=1.6).contains(&c.inhibition)
                    || !(0.0..=1.5).contains(&c.span)
                    || self.threshold - c.span / 2.0 < 0.1
                    || self.threshold + c.span / 2.0 > 3.0
            })
            || [self.image, self.drive, self.presence, self.support]
                .iter()
                .any(|x| !(0.0..=1.6).contains(x))
            || [self.rate, self.depression]
                .iter()
                .any(|x| !(0.0..=0.1).contains(x))
        {
            return Err("invalid visual timing or strength".into());
        }
        Ok(())
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Study {
    seed: u64,
    timed_visual: Settings,
    lessons: Vec<Lesson>,
    probes: Vec<Probe>,
    // Applied only to a disposable copy after the final lesson.
    retrieval: Option<budget::Caps>,
    // Independent diagnostic copies. Only base firing thresholds can differ.
    threshold_probes: Option<Vec<thresholds::Shift>>,
    // Redistribute learned timing weights on a separate probe copy.
    timing_probe: Option<timing_probe::Plan>,
    // Diagnostic only. Donor and recipient share every visual stimulus.
    exchange: Option<exchange::Plan>,
    // Absolute completed lesson counts before the terminal measurement.
    #[serde(default)]
    observe: Vec<usize>,
}

#[derive(Serialize, Debug)]
struct Trace {
    // One entry per emitted spike, sorted by cell then time. The common
    // motor primer during practice is checked separately and omitted.
    spikes: Vec<(u16, u16)>,
    changes: Vec<u32>,
}

#[derive(Clone, Copy)]
struct Demonstration {
    effect: Option<usize>,
    frozen: bool,
}

fn episode(
    sim: &mut Brain,
    step: usize,
    input: Stimulus<'_>,
    lesson: Option<Demonstration>,
) -> Result<Trace> {
    let cells = sim.network().neuron_count();
    let first = dual::base(cells);
    let paired = first != cells;
    let events = input.events_with_width(if paired { 2 * EYE } else { EYE })?;
    let origin = step as u64 * WINDOW;
    let onset = origin + if lesson.is_some() { 2400 } else { 0 };
    // All lesson signals, including the motor primer, move together
    // by the physical latency of the optional sensory circuit.
    let (source, latency) = if first >= clock::SIZE {
        (clock::RAW, clock::OFFSET)
    } else {
        (0, 0)
    };
    if sim.pending_event_count() != 0 || sim.current_time().0 > origin {
        return Err("unsettled previous stimulus".into());
    }
    let secondary = first + if latency > 0 { dual::EXTRA } else { 0 };
    let mut previous = [None; 2 * EYE];
    for &(t, i) in &events {
        if (lesson.is_some() && t >= 6200)
            || t > 10000
            || previous[i].is_some_and(|last| t - last < 300)
        {
            return Err("visual signal overlaps recovery or teaching time".into());
        }
        previous[i] = Some(t);
    }
    if let Some(item) = lesson {
        sim.set_learning_enabled(!item.frozen);
        for i in MOTOR..CELLS {
            sim.schedule_external_input(SimTime(origin + latency + 1), NeuronId(i as u64), 3.)?;
        }
        if let Some(k) = item.effect {
            if k >= ACTIONS {
                return Err("invalid motor demonstration".into());
            }
            for i in BELL + k * POOL..BELL + (k + 1) * POOL {
                sim.schedule_external_input(
                    SimTime(onset + latency + 6201),
                    NeuronId(i as u64),
                    1.6,
                )?;
            }
        }
    }
    for &(t, i) in &events {
        let cell = if i < EYE {
            source + i
        } else {
            secondary + i - EYE
        };
        sim.schedule_external_input(SimTime(onset + 1 + t), NeuronId(cell as u64), 1.6)?;
    }
    sim.run_until(SimTime(origin + WINDOW))?;
    if sim.pending_event_count() != 0 {
        return Err("late visual transmission".into());
    }
    let mut spikes = Vec::new();
    let mut prime = [false; OUTPUT];
    let mut observed = Vec::new();
    let mut changes = vec![0; 2 + usize::from(sim.network().neuron_count() >= regulator::SIZE)];
    let tissue = onset::banks(sim);
    if tissue.is_some() {
        changes.extend([0, 0]);
    }
    for e in sim.drain_event_log().into_events() {
        match e {
            ObservationEvent::SpikeEmitted(s) => {
                let i = s.neuron_id.0 as usize;
                if s.time.0 <= onset {
                    if lesson.is_none()
                        || s.time.0 != origin + latency + 1
                        || !(MOTOR..CELLS).contains(&i)
                        || std::mem::replace(&mut prime[i - MOTOR], true)
                    {
                        return Err("unexpected activity before image".into());
                    }
                    continue;
                }
                let t = s.time.0 - onset;
                if (source..source + EYE).contains(&i) {
                    observed.push((t - 1, i - source));
                } else if paired && (secondary..secondary + EYE).contains(&i) {
                    observed.push((t - 1, i - secondary + EYE));
                }
                if (BELL..BURST).contains(&i)
                    && (t != latency + 6201
                        || lesson.and_then(|m| m.effect) != Some((i - BELL) / POOL))
                {
                    return Err("unrequested motor demonstration".into());
                }
                spikes.push((i.try_into()?, t.try_into()?));
            }
            ObservationEvent::WeightChanged { synapse_id, .. } => {
                let i = synapse_id.0 as usize;
                if lesson.is_none_or(|m| m.frozen) {
                    return Err("unexpected test update".into());
                }
                if graph::QUESTION.contains(&i) {
                    changes[0] += 1;
                } else if graph::RESPONSE.contains(&i) {
                    changes[1] += 1;
                } else if regulator::WEIGHTS.contains(&i) && changes.len() >= 3 {
                    changes[2] += 1;
                } else if let Some(j) = tissue
                    .as_ref()
                    .and_then(|banks| banks.iter().position(|g| g.contains(&i)))
                {
                    changes[3 + j] += 1;
                } else {
                    return Err("fixed timing contact changed".into());
                }
            }
            _ => (),
        }
    }
    observed.sort_unstable();
    if observed != events || prime.iter().any(|&v| v != lesson.is_some()) {
        return Err("input spikes do not match presentation".into());
    }
    spikes.sort_unstable();
    Ok(Trace { spikes, changes })
}

fn learned(sim: &Brain) -> Result<Vec<Vec<f32>>> {
    let mut data = Vec::new();
    let groups = [graph::QUESTION, graph::RESPONSE, regulator::WEIGHTS];
    for range in groups
        .into_iter()
        .chain(onset::banks(sim).into_iter().flatten())
    {
        if range.start == sim.network().synapse_count() {
            break;
        }
        let mut group = Vec::with_capacity(range.len());
        for i in range {
            group.push(
                sim.network()
                    .synapse(SynapseId(i as u64))
                    .ok_or("missing visual contact")?
                    .weight()
                    .get(),
            );
        }
        data.push(group);
    }
    Ok(data)
}

const TAG: [u8; 8] = *b"NERVA-TQ";

#[derive(Serialize, Deserialize)]
struct Snapshot {
    seed: u64,
    settings: Vec<u8>,
    step: usize,
    sim: Brain,
}

impl Snapshot {
    fn start(study: &Study, files: &Files) -> Result<Self> {
        let settings = serde_json::to_vec(&study.timed_visual)?;
        if let Some(state) = files.read::<Self>(TAG)? {
            state.sim.validate_checkpoint()?;
            if state.seed != study.seed
                || state.settings != settings
                || (state.sim.network().neuron_count(),state.sim.network().synapse_count()) != study.timed_visual.budget()
                || state.sim.pending_event_count() != 0
                // Every lesson emits its primer. The scheduler records the
                // last event in that window, leaving its idle tail unsealed.
                || state.sim.current_time().0.div_ceil(WINDOW) != state.step as u64
            {
                return Err("incompatible visual graph, settings or clock".into());
            }
            return Ok(state);
        }
        Ok(Self {
            seed: study.seed,
            settings,
            step: 0,
            sim: graph::build(study.seed, &study.timed_visual)?,
        })
    }
}

#[cfg(test)]
fn run(study: Study) -> Result<Value> {
    evaluate(study, &Files::default())
}

fn test_panel(sim: &Brain, step: usize, probes: &[Probe]) -> Result<Vec<Trace>> {
    let mut tests = Vec::with_capacity(probes.len());
    for q in probes {
        let mut probe = sim.diagnostic_fork()?;
        probe.freeze_learning();
        let input = Stimulus {
            cue: &q.cue,
            second: &q.second,
            frames: &q.frames,
            after: q.after,
            stagger: q.stagger,
        };
        tests.push(episode(&mut probe, step, input, None)?);
    }
    Ok(tests)
}

#[derive(Serialize)]
struct Reading {
    step: usize,
    weights: Vec<Vec<f32>>,
    tests: Vec<Trace>,
}

fn practice(
    sim: &mut Brain,
    step: usize,
    q: &Lesson,
    effect: Option<usize>,
    maintenance: Option<(usize, &budget::Pools)>,
) -> Result<(Trace, Option<budget::Boundary>)> {
    let input = Stimulus {
        cue: &q.cue,
        second: &q.second,
        frames: &q.frames,
        after: q.after,
        stagger: 0,
    };
    let demo = Demonstration {
        effect,
        frozen: q.frozen,
    };
    let trace = episode(sim, step, input, Some(demo))?;
    let boundary = if let Some((every, pools)) = maintenance
        && !q.frozen
        && (step + 1).is_multiple_of(every)
    {
        Some(pools.apply(sim, step + 1)?)
    } else {
        None
    };
    Ok((trace, boundary))
}

pub(super) fn evaluate(study: Study, files: &Files) -> Result<Value> {
    if let Some(shifts) = &study.threshold_probes {
        thresholds::validate(shifts, &study)?;
    }
    if study.probes.is_empty() && files.save.is_none() {
        return Err("empty visual test".into());
    }
    let mut donor = study
        .exchange
        .as_ref()
        .map(|p| p.prepare(&study, files))
        .transpose()?;
    let mut state = Snapshot::start(&study, files)?;
    if (state.step as u64)
        .checked_add(study.lessons.len() as u64)
        .is_none_or(|n| n >= u64::MAX / WINDOW)
    {
        return Err("visual schedule exceeds the clock".into());
    }
    let end = state
        .step
        .checked_add(study.lessons.len())
        .ok_or("too many visual lessons")?;
    if study.observe.windows(2).any(|p| p[0] >= p[1])
        || study.observe.iter().any(|k| !(state.step..end).contains(k))
    {
        return Err(
            "intermediate measurements require increasing lesson counts before the last test"
                .into(),
        );
    }
    let mut readings = Vec::with_capacity(study.observe.len());
    let mut training = Vec::new();
    let maintenance = study.timed_visual.maintenance;
    let split = study
        .timed_visual
        .dual
        .is_some_and(|d| d.questions.is_some());
    let limits = maintenance
        .map(|p| p.caps.prepare(&state.sim, split))
        .transpose()?;
    let mut boundaries = Vec::new();
    let policy = maintenance.map(|p| p.every).zip(limits.as_ref());
    let mut extra = serde_json::Map::new();
    for q in &study.lessons {
        if study.observe.get(readings.len()) == Some(&state.step) {
            readings.push(Reading {
                step: state.step,
                weights: learned(&state.sim)?,
                tests: test_panel(&state.sim, state.step, &study.probes)?,
            });
        }
        let (trace, boundary) = practice(&mut state.sim, state.step, q, q.effect, policy)?;
        training.push(trace);
        boundaries.extend(boundary);
        if let (Some(plan), Some(other)) = (&study.exchange, &mut donor)
            && let Some(&effect) = plan.effects.get(state.step)
        {
            practice(other, state.step, q, effect, policy)?;
            if state.step + 1 == plan.effects.len() {
                extra.insert("exchange".into(), plan.apply(&mut state.sim, other)?);
            }
        }
        state.step += 1;
    }
    let weights = learned(&state.sim)?;
    if !readings.is_empty() {
        extra.insert("trajectory".to_string(), serde_json::to_value(readings)?);
    }
    if maintenance.is_some() {
        extra.insert("boundaries".to_string(), serde_json::to_value(boundaries)?);
    }
    let mut copy;
    let test_state = if let Some(plan) = study.timing_probe {
        let report;
        (copy, report) = plan.test_copy(&study, &state.sim, state.step)?;
        extra.insert("timing_probe".to_string(), report);
        &copy
    } else if let Some(caps) = study.retrieval {
        copy = state.sim.diagnostic_fork()?;
        // The budget is a transaction at rest. No input or teaching
        // event can occur before learning is frozen for the tests.
        copy.set_learning_enabled(true);
        let report = caps.prepare(&copy, split)?.apply(&mut copy, state.step)?;
        extra.insert(
            "retrieval".to_string(),
            json!({"caps":caps,"boundary":report,"weights":learned(&copy)?}),
        );
        &copy
    } else {
        &state.sim
    };
    let tests = test_panel(test_state, state.step, &study.probes)?;
    if let Some(shifts) = &study.threshold_probes {
        let readings = shifts
            .iter()
            .map(|s| s.measure(&state.sim, state.step, &study.probes))
            .collect::<Result<Vec<_>>>()?;
        extra.insert(
            "threshold_probes".to_string(),
            serde_json::to_value(readings)?,
        );
    }
    files.write(TAG, &state)?;
    let mut out = json!({"seed":study.seed,"timed_visual":study.timed_visual,"cells":state.sim.network().neuron_count(),
          "contacts":state.sim.network().synapse_count(),"training":training,"tests":tests,"weights":weights});
    out.as_object_mut().unwrap().extend(extra);
    Ok(out)
}
