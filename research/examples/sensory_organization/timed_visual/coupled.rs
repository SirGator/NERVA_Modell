//! Learn lamp consequences from the actual output of the temporal visual policy.
//! All four interventions use the same event queue. A probe carries no answer.
mod lamp;

use super::*;
use crate::engine::Frame;
use lamp::{COPY, SCENE, SENSE, TOTAL, TRIGGER};

const DEADLINE: u64 = 10600;
const SPLIT: u8 = 1;
const OPPONENT: u8 = 2;
const VETO: u8 = 4;
const SLOW: u8 = 8;
const FULL: u8 = SPLIT | OPPONENT | VETO | SLOW;
const DISCONNECT: u8 = 16;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct Experiment {
    seed: u64,
    timed_visual: Settings,
    lessons: Vec<Lesson>,
    outputs: [usize; 2],
    senses: [[usize; 16]; 2],
    exposure: Vec<Scene>,
    probes: Vec<Scene>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Scene {
    cue: Vec<usize>,
    frames: Vec<Frame>,
    context: Vec<usize>,
    // Physical world state is needed only to produce feedback after the deadline.
    state: Option<bool>,
}

impl Experiment {
    fn validate(&self) -> Result<()> {
        let cfg = &self.timed_visual;
        cfg.validate()?;
        let mut ids = self.senses.as_flattened().to_vec();
        ids.sort_unstable();
        if ids != (0..32).collect::<Vec<_>>()
            || self.outputs[0] == self.outputs[1]
            || self.outputs.iter().any(|&i| i >= ACTIONS)
            || cfg.budget() != (regulator::SIZE, regulator::CONTACTS)
            || cfg.maintenance.is_some()
            || cfg.slow.is_some()
            || cfg
                .competition
                .as_ref()
                .is_none_or(|c| !c.opposite || c.inhibition <= 0.)
            || cfg.integration != 340.
            || self.lessons.is_empty()
            || self.probes.is_empty()
            || self.exposure.is_empty()
            || self.exposure.iter().any(|q| q.state.is_none())
            || self.probes.iter().any(|q| q.state.is_some())
        {
            return Err("invalid coupled study, wiring or training state".into());
        }
        Ok(())
    }
}

#[derive(Default, Serialize)]
struct Reading {
    // All spikes for gates, decision, veto, copy and lamp groups, including
    // the training primer and actual feedback if they occur.
    spikes: Vec<(usize, u64)>,
    relays: usize,
    changes: usize,
}

impl Reading {
    fn drain(&mut self, sim: &mut Brain, start: u64, training: bool) -> Result<()> {
        for event in sim.drain_event_log().into_events() {
            match event {
                ObservationEvent::SpikeEmitted(spike) => {
                    let i = spike.neuron_id.0 as usize;
                    let t = spike.time.0 - start;
                    if (BELL..BURST).contains(&i) || ((TRIGGER..SCENE).contains(&i) && t > DEADLINE)
                    {
                        return Err("external demonstration or late motor action".into());
                    }
                    if (GATE..RELAY).contains(&i)
                        || (MOTOR..SCENE).contains(&i)
                        || (COPY..lamp::RELAY).contains(&i)
                        || (SENSE..TOTAL).contains(&i)
                    {
                        self.spikes.push((i, t));
                    }
                    if (lamp::RELAY..SENSE).contains(&i) && t <= DEADLINE {
                        self.relays += 1;
                    }
                }
                ObservationEvent::WeightChanged { synapse_id, .. } => {
                    if !training || (synapse_id.0 as usize) < lamp::PREDICT_START {
                        return Err("unexpected change outside lamp training".into());
                    }
                    self.changes += 1;
                }
                _ => (),
            }
        }
        Ok(())
    }

    fn movement(&self, outputs: [usize; 2]) -> Option<usize> {
        let mut ids = self
            .spikes
            .iter()
            .filter(|(i, _)| (TRIGGER..SCENE).contains(i));
        let &(id, _) = ids.next()?;
        if ids.next().is_some() {
            return None;
        }
        outputs.iter().position(|&i| TRIGGER + i == id)
    }
}

fn present(
    sim: &mut Brain,
    step: usize,
    q: &Scene,
    study: &Experiment,
    invert: bool,
) -> Result<Reading> {
    let start = step as u64 * WINDOW;
    if sim.pending_event_count() != 0 || sim.current_time().0 > start {
        return Err("overlapping coupled episodes".into());
    }
    let input = Stimulus {
        cue: &q.cue,
        frames: &q.frames,
        second: &[],
        after: 0,
        stagger: 0,
    };
    let context = Stimulus {
        cue: &q.context,
        frames: &[],
        second: &[],
        after: 0,
        stagger: 0,
    };
    for (t, id) in input.events()? {
        if t >= 6200 {
            return Err("frame outside visual presentation window".into());
        }
        sim.schedule_external_input(SimTime(start + t + 1), NeuronId(id as u64), 1.6)?;
    }
    for (_, id) in context.events()? {
        sim.schedule_external_input(SimTime(start + 7301), NeuronId((SCENE + id) as u64), 1.6)?;
    }
    let training = q.state.is_some();
    if training {
        for id in SENSE..TOTAL {
            sim.schedule_external_input(SimTime(start + 8101), NeuronId(id as u64), 1.6)?;
        }
    }
    sim.run_until(SimTime(start + DEADLINE))?;
    let mut reading = Reading::default();
    reading.drain(sim, start, training)?;
    if let Some(state) = q.state
        && let Some(m) = reading.movement(study.outputs)
    {
        let t = start + 10750 + 200 * (step % 4) as u64;
        for &idx in &study.senses[m ^ usize::from(state ^ invert)] {
            sim.schedule_external_input(SimTime(t), NeuronId((SENSE + idx) as u64), 1.6)?;
        }
    }
    sim.run_until(SimTime(start + WINDOW))?;
    reading.drain(sim, start, training)?;
    if sim.pending_event_count() != 0 {
        return Err("coupled circuit did not settle".into());
    }
    reading.spikes.sort_unstable();
    Ok(reading)
}

fn branch(trained: &Brain, arm: u8) -> Result<Brain> {
    let mut sim = trained.diagnostic_fork()?;
    sim.freeze_learning();
    let mut disabled = Vec::new();
    for s in sim.network().synapses() {
        let src = s.pre().0 as usize;
        let dst = s.post().0 as usize;
        let opponent = (GATE..RELAY).contains(&src)
            && (src - GATE) % 16 >= POOL
            && (RELAY..CODE).contains(&dst);
        let veto = (CELLS + 32..CELLS + 34).contains(&src) && (GATE..RELAY).contains(&dst);
        let copy = (TRIGGER..SCENE).contains(&src) && (COPY..lamp::RELAY).contains(&dst);
        if (arm & OPPONENT == 0 && opponent)
            || (arm & VETO == 0 && veto)
            || (arm & DISCONNECT != 0 && copy)
        {
            disabled.push(s.id());
        }
    }
    let expected = 2048 * usize::from(arm & OPPONENT == 0)
        + 32 * usize::from(arm & VETO == 0)
        + 16 * usize::from(arm & DISCONNECT != 0);
    if disabled.len() != expected || sim.disable_synapses_and_cancel_arrivals(&disabled)? != 0 {
        return Err("wrong number of blocked contacts or pending arrivals".into());
    }
    if arm & SLOW != 0 {
        let now = sim.current_time();
        for i in GATE..RELAY {
            sim.update_neuron(NeuronId(i as u64), |n| n.set_membrane_tau_us(now, 850.))?;
        }
    }
    Ok(sim)
}

fn world(study: &Experiment, trained: &Brain, split: bool, invert: bool) -> Result<Value> {
    let mut sim = lamp::build(
        study.seed,
        &study.timed_visual,
        trained,
        study.outputs,
        split,
    )?;
    let mut exposure = Vec::new();
    for (step, scene) in study.exposure.iter().enumerate() {
        exposure.push(present(&mut sim, step, scene, study, invert)?);
    }
    if sim
        .network()
        .synapses()
        .take(regulator::CONTACTS)
        .map(|s| s.weight())
        .ne(trained.network().synapses().map(|s| s.weight()))
    {
        return Err("lamp learning changed visual policy".into());
    }
    let mut groups = Vec::new();
    let arms = (0..=FULL)
        .filter(|a| (a & SPLIT != 0) == split)
        .chain(split.then_some(FULL | DISCONNECT));
    for arm in arms {
        let base = branch(&sim, arm)?;
        let mut tests = Vec::new();
        for q in &study.probes {
            let mut probe = base.diagnostic_fork()?;
            tests.push(present(&mut probe, exposure.len(), q, study, invert)?);
        }
        groups.push(json!({"arm":arm,"tests":tests}));
    }
    Ok(json!({"split":split,"invert":invert,"exposure":exposure,"groups":groups}))
}

pub(crate) fn evaluate(study: Experiment) -> Result<Value> {
    study.validate()?;
    let mut trained = graph::build(study.seed, &study.timed_visual)?;
    let mut training = Vec::new();
    for (step, q) in study.lessons.iter().enumerate() {
        let (trace, _) = practice(&mut trained, step, q, q.effect, None)?;
        training.push(trace.changes);
    }
    let mut worlds = Vec::new();
    for split in [false, true] {
        for invert in [false, true] {
            worlds.push(world(&study, &trained, split, invert)?);
        }
    }
    Ok(
        json!({"seed":study.seed,"training":training,"worlds":worlds,
        "cells":TOTAL,"contacts":lamp::EDGES,"deadline":DEADLINE}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    fn request() -> Value {
        let q = json!({"cue":[0,1], "frames":[{"at":2400, "cue":[2,3]}], "context":[1]});
        let mut scene = q.clone();
        scene["state"] = json!(true);
        json!({"seed":9, "timed_visual":{
            "competition":{"span":0.08,"inhibition":0.75,"opposite":true},
            "regulator":{"low":0.26,"high":0.54,"threshold":0.5,
                "veto":1.2,"primer":2.4,"collateral":4.5,"delay":50,
                "opposite":true,"learn":true}
        }, "outputs":[1,2], "senses":[(0..16).collect::<Vec<_>>(),(16..32).collect::<Vec<_>>()],
        "lessons":[{"cue":[0,1],"effect":1}], "exposure":[scene], "probes":[q]})
    }

    #[test]
    fn prohibit_labels_in_probes_and_bad_lamp_wiring() -> Result<()> {
        let study: Experiment = serde_json::from_value(request())?;
        study.validate()?;
        for key in ["target", "feedback", "effect"] {
            let mut input = request();
            input["probes"][0][key] = json!(1);
            assert!(serde_json::from_value::<Experiment>(input).is_err());
        }
        let mut invalid = request();
        invalid["probes"][0]["state"] = json!(false);
        assert!(
            serde_json::from_value::<Experiment>(invalid)?
                .validate()
                .is_err()
        );
        let mut invalid = request();
        invalid["senses"][1][0] = json!(0);
        assert!(
            serde_json::from_value::<Experiment>(invalid)?
                .validate()
                .is_err()
        );
        Ok(())
    }

    #[test]
    fn only_a_single_wired_action_produces_feedback() {
        let mut r = Reading::default();
        for (physical, expected) in [
            (vec![], None),
            (vec![0], None),
            (vec![2], Some(0)),
            (vec![3], Some(1)),
            (vec![1, 3], None),
            (vec![2, 3], None),
        ] {
            r.spikes = physical.into_iter().map(|i| (TRIGGER + i, 8301)).collect();
            assert_eq!(r.movement([2, 3]), expected);
        }
    }

    #[test]
    fn branches_preserve_trained_state_and_keep_probe_lamps_unprimed() -> Result<()> {
        let study: Experiment = serde_json::from_value(request())?;
        let source = graph::build(study.seed, &study.timed_visual)?;
        let mut sim = lamp::build(
            study.seed,
            &study.timed_visual,
            &source,
            study.outputs,
            true,
        )?;
        let exposure = present(&mut sim, 0, &study.exposure[0], &study, false)?;
        assert_eq!(
            exposure
                .spikes
                .iter()
                .filter(|&&(i, t)| i >= SENSE && t == 8101)
                .count(),
            32
        );
        // The runtime stops at the last processed event inside the window.
        let settled = sim.current_time();
        for (arm, n) in [(0, 2080), (FULL, 0), (FULL | DISCONNECT, 16)] {
            let mut test = branch(&sim, arm)?;
            assert_eq!(
                test.network()
                    .synapses()
                    .filter(|s| !s.is_enabled())
                    .count(),
                n
            );
            let r = present(&mut test, 1, &study.probes[0], &study, true)?;
            assert_eq!(r.changes, 0);
            assert!(r.spikes.iter().all(|&(i, _)| i < SENSE));
        }
        assert!(sim.network().synapses().all(|s| s.is_enabled()));
        assert_eq!(sim.current_time(), settled);
        Ok(())
    }
}
