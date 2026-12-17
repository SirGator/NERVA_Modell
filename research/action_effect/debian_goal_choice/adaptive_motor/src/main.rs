mod brain;
mod checkpoint;
mod learning;

use brain::{
    ADDRESSES, COPY, EFFECT, EFFECT_CELL, MOTOR, MOTOR_BRAKE, MOTORS, OBSERVE, TONIC, Tissue,
};
use nerva::{
    core::{NeuronId, SimTime},
    runtime::ObservationEvent,
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    io::{BufRead, Write},
    path::PathBuf,
};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Pulse = (u64, usize);
const GROUP: usize = 8;
const QUORUM: usize = 6;
const MIN_LEAD_US: u64 = 390;
const READ_US: u64 = 64_000;
const FRAME_US: u64 = 94_000;
const COPY_US: u64 = 65_000;
const FEEDBACK_US: u64 = 68_500;
const LATE_US: u64 = 79_000;

#[derive(Clone, Deserialize, Serialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct GroupMap {
    a: [usize; GROUP],
    b: [usize; GROUP],
}

impl GroupMap {
    fn validate(&self) -> Result<()> {
        let mut used = [false; MOTORS];
        for group in [&self.a, &self.b] {
            if group.windows(2).any(|p| p[0] >= p[1]) {
                return Err("motor ports must be sorted within each group".into());
            }
            for &port in group {
                if port >= MOTORS || used[port] {
                    return Err("the groups must partition all motor ports".into());
                }
                used[port] = true;
            }
        }
        Ok(())
    }
}

#[derive(Clone, Copy, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
enum Mode {
    Local,
    Frozen,
    CopyOff,
    Legacy,
    Late,
}

#[derive(Clone, Copy, Deserialize, Serialize, Debug, PartialEq, Eq)]
#[serde(rename_all = "lowercase")]
enum Action {
    A,
    B,
    Wait,
}

impl Action {
    fn port(self) -> Option<usize> {
        match self {
            Self::A => Some(0),
            Self::B => Some(1),
            Self::Wait => None,
        }
    }
}

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
enum Request {
    Init {
        seed: u64,
        mode: Mode,
        motor_groups: GroupMap,
    },
    Propose {
        tonic: Vec<Pulse>,
        expected_opportunity: Option<u64>,
    },
    Feedback {
        motor: Action,
        pulses: Vec<Pulse>,
        expected_opportunity: Option<u64>,
    },
    Probe {
        tonic: Vec<Pulse>,
    },
    Save {
        path: PathBuf,
        expected_completed: u64,
    },
    Resume {
        path: PathBuf,
        seed: u64,
        mode: Mode,
        motor_groups: GroupMap,
        expected_completed: u64,
        checkpoint_hash: String,
    },
}

struct Session {
    brain: Tissue,
    seed: u64,
    groups: GroupMap,
    mode: Mode,
    opportunity: u64,
    pending: bool,
    failed: bool,
}

impl Session {
    fn next_opportunity(&self) -> Result<u64> {
        let next = self
            .opportunity
            .checked_add(1)
            .ok_or("opportunity exhausted")?;
        next.checked_mul(FRAME_US)
            .ok_or("simulation time exhausted")?;
        Ok(next)
    }
}

fn expect_opportunity(expected: Option<u64>, actual: u64) -> Result<()> {
    if expected.is_some_and(|number| number != actual) {
        return Err(format!("expected opportunity {actual}").into());
    }
    Ok(())
}

fn validate(pulses: &[Pulse]) -> Result<()> {
    if pulses.len() > 2 * ADDRESSES
        || pulses.windows(2).any(|pair| pair[0] >= pair[1])
        || pulses
            .iter()
            .any(|&(t, id)| !(1..=3_000).contains(&t) || id >= ADDRESSES)
    {
        return Err("expected sorted unique receptor pulses in (0, 3000] µs".into());
    }
    Ok(())
}

fn input(brain: &mut Tissue, base: u64, prefix: usize, pulses: &[Pulse]) -> Result<()> {
    for &(relative, address) in pulses {
        brain.schedule_external_input(
            SimTime(base + relative),
            NeuronId((prefix + address) as u64),
            1.125,
        )?;
    }
    Ok(())
}

fn advance(brain: &mut Tissue, end: u64) -> Result<()> {
    let end = SimTime(end);
    brain.run_until(end)?;
    if brain.current_time() != end {
        brain.apply_geometry(end, Default::default())?;
    }
    Ok(())
}

fn quorum(spikes: &[Pulse], group: &[usize; GROUP]) -> Option<u64> {
    let mut seen = [false; MOTORS];
    let mut count = 0;
    for &(t, port) in spikes {
        if group.contains(&port) && !seen[port] {
            seen[port] = true;
            count += 1;
            if count == QUORUM {
                return Some(t);
            }
        }
    }
    None
}

fn choose(a: Option<u64>, b: Option<u64>) -> Action {
    match (a, b) {
        (None, None) => Action::Wait,
        (Some(a), Some(b)) if a.abs_diff(b) < MIN_LEAD_US => Action::Wait,
        (Some(a), Some(b)) if b < a => Action::B,
        (Some(_), _) => Action::A,
        (None, Some(_)) => Action::B,
    }
}

fn read(brain: &mut Tissue, groups: &GroupMap, n: u64, tonic: &[Pulse], op: &str) -> Result<Value> {
    let start = brain.current_time().0;
    input(brain, start, TONIC, tonic)?;
    advance(brain, start + READ_US)?;
    let mut spikes = Vec::new();
    let mut features = Vec::new();
    let mut brakes = [0; 2];
    let mut changes = 0;
    for event in brain.drain_event_log().into_events() {
        match event {
            ObservationEvent::SpikeEmitted(spike) => {
                let id = spike.neuron_id.0 as usize;
                let time = spike
                    .time
                    .0
                    .checked_sub(start)
                    .ok_or("old queued readout")?;
                match id {
                    MOTOR..TONIC => spikes.push((time, id - MOTOR)),
                    TONIC..COPY => features.push(id - TONIC),
                    MOTOR_BRAKE => brakes[0] += 1,
                    id if id == MOTOR_BRAKE + 1 => brakes[1] += 1,
                    _ => {}
                }
            }
            ObservationEvent::WeightChanged { .. } => changes += 1,
            _ => {}
        }
    }
    spikes.sort_unstable();
    features.sort_unstable();
    features.dedup();
    let a = quorum(&spikes, &groups.a);
    let b = quorum(&spikes, &groups.b);
    Ok(json!({
        "op":op, "opportunity":n, "action":choose(a,b), "quorum_us":{"a":a,"b":b},
        "feature_count":features.len(), "features":features, "brakes":{"a":brakes[0],"b":brakes[1]},
        "changes":changes,"spikes":spikes,
    }))
}

fn feedback(
    brain: &mut Tissue,
    mode: Mode,
    n: u64,
    motor: Action,
    pulses: &[Pulse],
) -> Result<Value> {
    let start = brain.current_time().0 - READ_US;
    if let Some(action) = motor.port().filter(|_| mode != Mode::CopyOff) {
        brain.schedule_external_input(
            SimTime(start + COPY_US),
            NeuronId((COPY + action) as u64),
            1.125,
        )?;
    }
    let onset = if mode == Mode::Late {
        LATE_US
    } else {
        FEEDBACK_US
    };
    if mode != Mode::Legacy {
        input(brain, start + onset, EFFECT, pulses)?;
    }
    advance(brain, start + FRAME_US)?;
    let mut native_effects = Vec::new();
    let mut observations = Vec::new();
    let mut motor_copy = Vec::new();
    for event in brain.drain_event_log().into_events() {
        if let ObservationEvent::SpikeEmitted(spike) = event {
            let id = spike.neuron_id.0 as usize;
            let time = spike
                .time
                .0
                .checked_sub(start)
                .ok_or("old feedback event")?;
            match id {
                EFFECT_CELL..MOTOR => native_effects.push((time, id - EFFECT_CELL)),
                OBSERVE => observations.push(time),
                COPY..OBSERVE => motor_copy.push((time, id - COPY)),
                _ => {}
            }
        }
    }
    Ok(json!({
        "op":"feedback", "opportunity":n, "motor":motor, "effect_packets":native_effects.len(),
        "native_effects":native_effects, "observations":observations, "motor_copy":motor_copy,
    }))
}

fn request(current: &mut Option<Session>, request: Request) -> Result<Value> {
    if let Request::Init {
        seed,
        mode,
        motor_groups,
    } = request
    {
        if current.is_some() {
            return Err("session already initialized".into());
        }
        motor_groups.validate()?;
        let brain = brain::build(seed, &motor_groups, mode != Mode::Frozen)?;
        let cells = brain.network().neuron_count();
        let contacts = brain.network().synapse_count();
        *current = Some(Session {
            brain,
            seed,
            mode,
            groups: motor_groups,
            opportunity: 0,
            pending: false,
            failed: false,
        });
        return Ok(
            json!({"op":"init", "cells":cells, "contacts":contacts, "frame_us":FRAME_US, "quorum":QUORUM}),
        );
    }
    if let Request::Resume {
        path,
        seed,
        mode,
        motor_groups,
        expected_completed,
        checkpoint_hash,
    } = request
    {
        if current.is_some() {
            return Err("session already initialized".into());
        }
        motor_groups.validate()?;
        let (session, receipt) = checkpoint::resume(
            &path,
            seed,
            mode,
            &motor_groups,
            expected_completed,
            &checkpoint_hash,
        )?;
        *current = Some(session);
        return Ok(receipt);
    }
    let session = current.as_mut().ok_or("initialize a session first")?;
    if session.failed {
        return Err("session stopped after a failed simulation transition".into());
    }
    match request {
        Request::Init { .. } | Request::Resume { .. } => unreachable!("handled above"),
        Request::Save {
            path,
            expected_completed,
        } => checkpoint::save(session, &path, expected_completed),
        Request::Probe { tonic } => {
            validate(&tonic)?;
            if session.pending {
                return Err("finish the pending experience before probing".into());
            }
            read(
                &mut session.brain.diagnostic_fork()?,
                &session.groups,
                session.next_opportunity()?,
                &tonic,
                "probe",
            )
        }
        Request::Propose {
            tonic,
            expected_opportunity,
        } => {
            validate(&tonic)?;
            if session.pending {
                return Err("finish the pending experience before advancing".into());
            }
            let next = session.next_opportunity()?;
            expect_opportunity(expected_opportunity, next)?;
            session.opportunity = next;
            let result = read(
                &mut session.brain,
                &session.groups,
                session.opportunity,
                &tonic,
                "propose",
            );
            session.pending = result.is_ok();
            session.failed = result.is_err();
            result
        }
        Request::Feedback {
            motor,
            pulses,
            expected_opportunity,
        } => {
            validate(&pulses)?;
            if !session.pending {
                return Err("an opportunity must precede its feedback".into());
            }
            expect_opportunity(expected_opportunity, session.opportunity)?;
            let result = feedback(
                &mut session.brain,
                session.mode,
                session.opportunity,
                motor,
                &pulses,
            );
            session.pending = false;
            session.failed = result.is_err();
            result
        }
    }
}

fn main() -> Result<()> {
    let mut current = None;
    let mut output = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        let result = serde_json::from_str(&line?)
            .map_err(Into::into)
            .and_then(|op| request(&mut current, op));
        let reply =
            result.unwrap_or_else(|error| json!({"op":"error", "message":error.to_string()}));
        serde_json::to_writer(&mut output, &reply)?;
        writeln!(output)?;
        output.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn quorum_ignores_extra_spikes_from_one_port() {
        let group = [0, 1, 2, 3, 4, 5, 6, 7];
        assert_eq!(
            quorum(&[(1, 0), (2, 0), (3, 0), (4, 0), (5, 0), (6, 0)], &group),
            None
        );
        assert_eq!(
            quorum(&[(1, 0), (2, 1), (3, 2), (4, 3), (5, 4), (6, 5)], &group),
            Some(6)
        );
        assert_eq!(choose(Some(800), Some(1_100)), Action::Wait);
        assert_eq!(choose(Some(800), Some(1_190)), Action::A);
    }

    #[test]
    fn strict_order_rejects_duplicate_packets() {
        assert!(validate(&[(1, 0), (1, 0)]).is_err());
        assert!(validate(&[(1, 0), (1, 1)]).is_ok());
    }
}
