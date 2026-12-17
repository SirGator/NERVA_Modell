mod brain;
mod checkpoint;
mod learning;

use brain::{ADDRESSES, EFFECT, EFFECT_CELL, Layout, MOTOR, Tissue};
use learning::{EffectProtection, Scope};
use nerva::{
    core::{NeuronId, SimTime},
    runtime::ObservationEvent,
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::io::{BufRead, Write};
use std::path::PathBuf;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Pulse = (u64, usize);
const GROUP: usize = 8;
const MAX_COHORTS: usize = 4;
const QUORUM: usize = 6;
const MIN_LEAD_US: u64 = 390;
const READ_US: u64 = 64_000;
const FRAME_US: u64 = 94_000;
const COPY_US: u64 = 65_000;
const FEEDBACK_US: u64 = 68_500;
const LATE_US: u64 = 79_000;

#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct NamedGroups {
    a: [usize; GROUP],
    b: [usize; GROUP],
}

#[derive(Clone, Deserialize, Serialize)]
#[serde(untagged)]
enum GroupMap {
    Indexed(Vec<[usize; GROUP]>),
    Named(NamedGroups),
}

impl GroupMap {
    fn len(&self) -> usize {
        match self {
            Self::Named(_) => 2,
            Self::Indexed(groups) => groups.len(),
        }
    }

    fn cohort(&self, index: usize) -> &[usize; GROUP] {
        match self {
            Self::Named(groups) => [&groups.a, &groups.b][index],
            Self::Indexed(groups) => &groups[index],
        }
    }

    fn validate(&self) -> Result<()> {
        if !(2..=MAX_COHORTS).contains(&self.len()) {
            return Err("expected two to four motor cohorts".into());
        }
        let mut used = [false; GROUP * MAX_COHORTS];
        let ports = self.len() * GROUP;
        for index in 0..self.len() {
            let group = self.cohort(index);
            if group.windows(2).any(|p| p[0] >= p[1]) {
                return Err("motor ports must be sorted within each group".into());
            }
            for &port in group {
                if port >= ports || used[port] {
                    return Err("the groups must partition all motor ports".into());
                }
                used[port] = true;
            }
        }
        Ok(())
    }

    fn action(&self, cohort: Option<usize>) -> Action {
        match (self, cohort) {
            (_, None) => Action::Named(NamedAction::Wait),
            (Self::Named(_), Some(index)) => Action::Named([NamedAction::A, NamedAction::B][index]),
            (Self::Indexed(_), Some(index)) => Action::Indexed(index),
        }
    }

    fn port(&self, action: Action) -> Result<Option<usize>> {
        match (self, action) {
            (_, Action::Named(NamedAction::Wait)) => Ok(None),
            (Self::Named(_), Action::Named(NamedAction::A)) => Ok(Some(0)),
            (Self::Named(_), Action::Named(NamedAction::B)) => Ok(Some(1)),
            (Self::Indexed(groups), Action::Indexed(index)) if index < groups.len() => {
                Ok(Some(index))
            }
            _ => Err(
                "feedback motor must be a cohort in the configured action format or wait".into(),
            ),
        }
    }

    fn values(&self, values: &[impl Serialize]) -> Value {
        match self {
            Self::Named(_) => json!({"a": values[0], "b": values[1]}),
            Self::Indexed(_) => json!(values),
        }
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
    Field,
    FieldGlobal,
    FieldRaw,
}

impl Mode {
    fn scope(self) -> Scope {
        match self {
            Self::Field => Scope::TileObserved,
            Self::FieldGlobal => Scope::GlobalObserved,
            Self::FieldRaw => Scope::TileUnqualified,
            _ => Scope::Base,
        }
    }
}

#[derive(Clone, Copy, Deserialize, Serialize, Debug, PartialEq, Eq)]
#[serde(rename_all = "lowercase")]
enum NamedAction {
    A,
    B,
    Wait,
}

#[derive(Clone, Copy, Deserialize, Serialize, Debug, PartialEq, Eq)]
#[serde(untagged)]
enum Action {
    Named(NamedAction),
    Indexed(usize),
}

#[derive(Clone, Copy, Default, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
enum MotorFeatureInput {
    #[default]
    All,
    Direct,
}

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
enum Request {
    Init {
        seed: u64,
        mode: Mode,
        motor_groups: GroupMap,
        #[serde(default)]
        effect_protection: EffectProtection,
        #[serde(default)]
        motor_feature_input: MotorFeatureInput,
    },
    Propose {
        tonic: Vec<Pulse>,
    },
    Feedback {
        motor: Action,
        pulses: Vec<Pulse>,
    },
    Probe {
        tonic: Vec<Pulse>,
        #[serde(default)]
        cut_brakes: bool,
        cut_features: Option<brain::FeaturePath>,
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
        #[serde(default)]
        effect_protection: EffectProtection,
        #[serde(default)]
        motor_feature_input: MotorFeatureInput,
        expected_completed: u64,
        checkpoint_hash: String,
    },
}

struct Session {
    brain: Tissue,
    seed: u64,
    groups: GroupMap,
    layout: Layout,
    mode: Mode,
    effect_protection: EffectProtection,
    motor_feature_input: MotorFeatureInput,
    opportunity: u64,
    pending: bool,
    failed: bool,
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
    let mut seen = [false; GROUP * MAX_COHORTS];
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

fn choose(quorums: &[Option<u64>]) -> Option<usize> {
    let reached = || {
        quorums
            .iter()
            .enumerate()
            .filter_map(|(index, &time)| time.map(|time| (index, time)))
    };
    let (winner, first) = reached().min_by_key(|&(_, time)| time)?;
    reached()
        .all(|(index, time)| index == winner || time - first >= MIN_LEAD_US)
        .then_some(winner)
}

fn read(
    brain: &mut Tissue,
    groups: &GroupMap,
    layout: Layout,
    n: u64,
    tonic: &[Pulse],
    op: &str,
) -> Result<Value> {
    let start = brain.current_time().0;
    input(brain, start, layout.tonic, tonic)?;
    advance(brain, start + READ_US)?;
    let mut spikes = Vec::new();
    let mut features = Vec::new();
    let mut brakes = [0; MAX_COHORTS];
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
                    id if (MOTOR..layout.tonic).contains(&id) => spikes.push((time, id - MOTOR)),
                    id if (layout.tonic..layout.copy).contains(&id) => {
                        features.push(id - layout.tonic)
                    }
                    id if (layout.motor_brake..layout.observe_tile).contains(&id) => {
                        brakes[id - layout.motor_brake] += 1;
                    }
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
    let mut quorums = [None; MAX_COHORTS];
    for (index, time) in quorums[..layout.cohorts].iter_mut().enumerate() {
        *time = quorum(&spikes, groups.cohort(index));
    }
    let quorums = &quorums[..layout.cohorts];
    Ok(json!({
        "op":op, "opportunity":n, "action":groups.action(choose(quorums)),
        "quorum_us":groups.values(quorums),
        "feature_count":features.len(), "features":features,
        "brakes":groups.values(&brakes[..layout.cohorts]),
        "changes":changes,"spikes":spikes,
    }))
}

fn feedback(
    session: &mut Session,
    motor: Action,
    port: Option<usize>,
    pulses: &[Pulse],
) -> Result<Value> {
    let Session {
        brain,
        mode,
        opportunity: n,
        layout,
        ..
    } = session;
    let mode = *mode;
    let start = brain.current_time().0 - READ_US;
    if let Some(action) = port.filter(|_| mode != Mode::CopyOff) {
        brain.schedule_external_input(
            SimTime(start + COPY_US),
            NeuronId((layout.copy + action) as u64),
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
    let mut tile_observations = Vec::new();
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
                id if id == layout.observe => observations.push(time),
                id if (layout.observe_tile..layout.tile_end()).contains(&id) => {
                    tile_observations.push((time, id - layout.observe_tile))
                }
                id if (layout.copy..layout.observe).contains(&id) => {
                    motor_copy.push((time, id - layout.copy))
                }
                _ => {}
            }
        }
    }
    let mut response = json!({
        "op":"feedback", "opportunity":n, "motor":motor, "effect_packets":native_effects.len(),
        "native_effects":native_effects, "observations":observations, "motor_copy":motor_copy,
    });
    if mode.scope().adds_observers() {
        response["tile_observations"] = json!(tile_observations);
    }
    Ok(response)
}

fn build_tissue(
    seed: u64,
    groups: &GroupMap,
    mode: Mode,
    effect_protection: EffectProtection,
    motor_feature_input: MotorFeatureInput,
    layout: Layout,
) -> Result<Tissue> {
    let mut tissue = brain::build(
        seed,
        groups,
        mode != Mode::Frozen,
        mode.scope(),
        effect_protection,
        layout,
    )?;
    if motor_feature_input == MotorFeatureInput::Direct {
        brain::cut_feature_path(&mut tissue, layout, brain::FeaturePath::Coincidence)?;
    }
    Ok(tissue)
}

fn request(current: &mut Option<Session>, request: Request) -> Result<Value> {
    if let Request::Init {
        seed,
        mode,
        motor_groups,
        effect_protection,
        motor_feature_input,
    } = request
    {
        if current.is_some() {
            return Err("session already initialized".into());
        }
        motor_groups.validate()?;
        let layout = Layout::new(motor_groups.len());
        let brain = build_tissue(
            seed,
            &motor_groups,
            mode,
            effect_protection,
            motor_feature_input,
            layout,
        )?;
        let cells = brain.network().neuron_count();
        let contacts = brain.network().synapse_count();
        *current = Some(Session {
            brain,
            seed,
            mode,
            layout,
            groups: motor_groups,
            effect_protection,
            motor_feature_input,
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
        effect_protection,
        motor_feature_input,
        expected_completed,
        checkpoint_hash,
    } = request
    {
        if current.is_some() {
            return Err("session already initialized".into());
        }
        motor_groups.validate()?;
        let identity = checkpoint::Identity::new(
            seed,
            mode,
            &motor_groups,
            effect_protection,
            motor_feature_input,
            expected_completed,
        );
        let (session, receipt) = checkpoint::resume(&path, identity, &checkpoint_hash)?;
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
        Request::Probe {
            tonic,
            cut_brakes,
            cut_features,
        } => {
            validate(&tonic)?;
            if session.pending {
                return Err("finish the pending experience before probing".into());
            }
            let mut probe = session.brain.diagnostic_fork()?;
            if cut_brakes {
                brain::cut_motor_brakes(&mut probe, session.layout)?;
            }
            if let Some(path) = cut_features {
                brain::cut_feature_path(&mut probe, session.layout, path)?;
            }
            read(
                &mut probe,
                &session.groups,
                session.layout,
                session.opportunity + 1,
                &tonic,
                "probe",
            )
        }
        Request::Propose { tonic } => {
            validate(&tonic)?;
            if session.pending {
                return Err("finish the pending experience before advancing".into());
            }
            session.opportunity += 1;
            let result = read(
                &mut session.brain,
                &session.groups,
                session.layout,
                session.opportunity,
                &tonic,
                "propose",
            );
            session.pending = result.is_ok();
            session.failed = result.is_err();
            result
        }
        Request::Feedback { motor, pulses } => {
            validate(&pulses)?;
            if !session.pending {
                return Err("an opportunity must precede its feedback".into());
            }
            let port = session.groups.port(motor)?;
            let result = feedback(session, motor, port, &pulses);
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
        assert_eq!(choose(&[Some(800), Some(1_100)]), None);
        assert_eq!(choose(&[Some(800), Some(1_190)]), Some(0));
        assert_eq!(
            choose(&[None, Some(1_190), Some(800), Some(1_750)]),
            Some(2)
        );
        assert_eq!(choose(&[Some(1_100), None, Some(800), Some(1_750)]), None);
    }

    #[test]
    fn strict_order_rejects_duplicate_packets() {
        assert!(validate(&[(1, 0), (1, 0)]).is_err());
        assert!(validate(&[(1, 0), (1, 1)]).is_ok());
    }
}
