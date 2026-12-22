//! Native relay, associative tissue, and physically read motor populations.

#[allow(dead_code)]
#[path = "../baby1_copy/native.rs"]
pub(crate) mod action_copy;

#[allow(dead_code)]
#[path = "../baby1_native/afferent/native.rs"]
pub(crate) mod afferent;

#[allow(dead_code)]
mod sensory {
    include!("../relay_transfer/circuit.rs");
    include!("../activity_regulation/circuit.rs");

    pub fn graph(seed: u64) -> Result<Network> {
        let mut front = Circuit::activity_probe(seed, 0, Policy::Fast)?;
        for i in 2 * BANK..3 * BANK {
            front
                .sim
                .update_neuron(nid(i), |cell| cell.set_threshold(0.73))?;
        }
        Ok(front.sim.into_parts().0)
    }
}

#[allow(dead_code)]
#[path = "../sensor_adaptation/receptors.rs"]
mod receptors;
#[path = "baby1_native/receptor_probe.rs"]
mod receptor_probe;

use nerva::{
    config::{HomeostasisConfig, LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::{LocalHomeostasis, PairStdp},
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use receptors::{Grid, Receptors};
use sensory::{BANK, Draw, Result};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::fs::{File, OpenOptions};
use std::io::{BufRead, Read, Write};
use std::path::{Path, PathBuf};

const FRONT: usize = 3 * BANK + BANK / 4;
const ASSOC: usize = 256;
const MOTOR: usize = FRONT + ASSOC;
const PER_ACTION: usize = 4;
const ACTIONS: [&str; 8] = ["left", "right", "up", "down", "click", "a", "b", "wait"];
const EFFECTORS: usize = ACTIONS.len() - 1;
const COMPETITORS: usize = MOTOR + EFFECTORS * PER_ACTION;
const CELLS: usize = COMPETITORS + EFFECTORS;
const STEP_US: u64 = 24_000;
const MAX_FILE: u64 = 64 * 1024 * 1024;
const MAGIC: &[u8] = b"BABY1\x01";

type Tissue = Simulation<PairStdp>;

#[derive(Clone, Copy, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "lowercase")]
enum Mode {
    Joint,
    Frozen,
    Random,
    #[serde(rename = "joint-tie-break")]
    JointTieBreak,
    #[serde(rename = "joint-motor-adaptation")]
    JointMotorAdaptation,
    #[serde(rename = "joint-motor-adaptation-two-step")]
    JointMotorAdaptationTwoStep,
    #[serde(rename = "joint-motor-slow-threshold")]
    JointMotorSlowThreshold,
    #[serde(rename = "joint-quorum-window")]
    JointQuorumWindow,
    #[serde(rename = "joint-quorum-window-22")]
    JointQuorumWindow22,
    #[serde(rename = "joint-blocked-quorum-recovery")]
    JointBlockedQuorumRecovery,
    #[serde(rename = "joint-blocked-quorum-recovery-two-step")]
    JointBlockedQuorumRecoveryTwoStep,
    #[serde(rename = "joint-motor-regulation")]
    JointMotorRegulation,
    #[serde(rename = "joint-motor-homeostasis")]
    JointMotorHomeostasis,
    #[serde(rename = "joint-sensory-adaptation")]
    JointSensoryAdaptation,
    #[serde(rename = "frozen-motor-regulation")]
    FrozenMotorRegulation,
}

impl Mode {
    fn learns(self) -> bool {
        self != Self::FrozenMotorRegulation && (self == Self::Joint || self.breaks_ties())
    }

    fn breaks_ties(self) -> bool {
        self == Self::JointTieBreak || self.quorum_window_us().is_some() || self.adapts_motor()
    }

    fn quorum_window_us(self) -> Option<u64> {
        match self {
            Self::JointQuorumWindow | Self::JointBlockedQuorumRecovery
            | Self::JointBlockedQuorumRecoveryTwoStep | Self::JointMotorRegulation
            | Self::JointMotorHomeostasis | Self::JointSensoryAdaptation
            | Self::FrozenMotorRegulation => Some(15),
            Self::JointQuorumWindow22 => Some(22),
            _ => None,
        }
    }

    fn blocked_quorum_recovery_steps(self) -> usize {
        match self {
            Self::JointBlockedQuorumRecovery => 1,
            Self::JointBlockedQuorumRecoveryTwoStep => 2,
            _ => 0,
        }
    }

    fn adapts_motor(self) -> bool {
        matches!(self, Self::JointMotorAdaptation
            | Self::JointMotorAdaptationTwoStep | Self::JointMotorSlowThreshold)
    }

    fn regulates_motor(self) -> bool {
        matches!(self, Self::JointMotorRegulation | Self::JointMotorHomeostasis
            | Self::JointSensoryAdaptation | Self::FrozenMotorRegulation)
    }

    fn motor_threshold_adaptation(self) -> (f32, f32) {
        let duration_scale = if self == Self::JointMotorSlowThreshold { 3.0 } else { 1.0 };
        (0.26 / duration_scale, 22_000.0 * duration_scale)
    }
}

#[derive(Clone, Copy, Default, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "kebab-case")]
enum Competition {
    #[default]
    Baseline,
    ShortLoop,
    EarlyTrigger,
    ShortEarly,
}

impl Competition {
    fn trigger(self) -> f32 {
        match self {
            Self::Baseline | Self::ShortLoop => 1.,
            Self::EarlyTrigger | Self::ShortEarly => 0.50,
        }
    }

    fn delays(self) -> (u64, u64) {
        match self {
            Self::Baseline | Self::EarlyTrigger => (210, 180),
            Self::ShortLoop | Self::ShortEarly => (20, 20),
        }
    }
}

fn nid(i: usize) -> NeuronId {
    NeuronId(i as u64)
}

fn position(id: usize, side: usize, z: f32) -> Position3D {
    Position3D::new(
        (id % side) as f32 / side as f32,
        (id / side) as f32 / side as f32,
        z,
    )
}

fn neuron(
    net: &mut Network,
    id: usize,
    pos: Position3D,
    sign: Polarity,
    cfg: NeuronConfig,
) -> Result<()> {
    net.add_neuron(Neuron::new(nid(id), pos, sign, None, cfg, SimTime::ZERO)?)?;
    Ok(())
}

fn connect(
    net: &mut Network,
    pair: (usize, usize),
    w: f32,
    delay: u64,
    plastic: bool,
) -> Result<()> {
    net.add_synapse(Synapse::new(
        SynapseId(net.synapse_count() as u64),
        nid(pair.0),
        nid(pair.1),
        Weight::new(w)?,
        delay,
        plastic,
    )?)?;
    Ok(())
}

fn sample(draw: &mut Draw, candidates: impl Iterator<Item = usize>, take: usize) -> Vec<usize> {
    let mut ids = candidates.collect::<Vec<_>>();
    for i in 0..take {
        let j = i + (draw.unit() * (ids.len() - i) as f32) as usize;
        ids.swap(i, j);
    }
    ids.truncate(take);
    ids
}

fn build(seed: u64, mode: Mode, competition: Competition) -> Result<Tissue> {
    let mut net = sensory::graph(seed)?;
    let mut draw = Draw(seed ^ 0x9056aa38);
    for i in 0..ASSOC {
        let sign = if draw.unit() < 0.2 {
            Polarity::Inhibitory
        } else {
            Polarity::Excitatory
        };
        let mut cfg = NeuronConfig {
            resting_potential: 0.,
            reset_potential: 0.,
            membrane_tau_us: 4_000.,
            threshold: 1.,
            refractory_period_us: 6_000,
            ..Default::default()
        };
        cfg.intrinsic.threshold_adaptation_gain = 0.12;
        cfg.intrinsic.threshold_adaptation_tau_us = 12_000.;
        neuron(&mut net, FRONT + i, position(i, 16, 0.85), sign, cfg)?;
    }
    for i in 0..EFFECTORS * PER_ACTION {
        let group = i / PER_ACTION;
        let mut cfg = NeuronConfig {
            resting_potential: 0.,
            reset_potential: 0.,
            membrane_tau_us: 18_000.,
            threshold: 0.82 + 0.12 * draw.unit(),
            refractory_period_us: 4_000,
            ..Default::default()
        };
        cfg.intrinsic.intrinsic_drive = 34. + 10. * draw.unit();
        let (gain, tau_us) = mode.motor_threshold_adaptation();
        cfg.intrinsic.threshold_adaptation_gain = gain;
        cfg.intrinsic.threshold_adaptation_tau_us = tau_us;
        neuron(
            &mut net,
            MOTOR + i,
            Position3D::new(
                group as f32 / EFFECTORS as f32,
                i as f32 % PER_ACTION as f32 / 4.,
                1.,
            ),
            Polarity::Excitatory,
            cfg,
        )?;
    }
    for i in 0..EFFECTORS {
        neuron(
            &mut net,
            COMPETITORS + i,
            Position3D::new(i as f32 / EFFECTORS as f32, 0.5, 1.),
            Polarity::Inhibitory,
            NeuronConfig {
                resting_potential: 0.,
                reset_potential: 0.,
                threshold: competition.trigger(),
                membrane_tau_us: 2_500.,
                refractory_period_us: 2_000,
                ..Default::default()
            },
        )?;
    }
    for post in FRONT..MOTOR {
        for pre in sample(&mut draw, 2 * BANK..3 * BANK, 24) {
            let delay = 250 + (300. * draw.unit()) as u64;
            connect(&mut net, (pre, post), 0.18, delay, true)?;
        }
        for pre in sample(&mut draw, (FRONT..MOTOR).filter(|&i| i != post), 64) {
            connect(&mut net, (pre, post), 0.065, 1_500, true)?;
        }
    }
    let (to_inhibitor, to_rival) = competition.delays();
    for post in MOTOR..COMPETITORS {
        let group = (post - MOTOR) / PER_ACTION;
        for pre in sample(&mut draw, FRONT..MOTOR, 24) {
            connect(&mut net, (pre, post), 0.155, 440, true)?;
        }
        connect(
            &mut net,
            (post, COMPETITORS + group),
            0.58,
            to_inhibitor,
            false,
        )?;
        for rival in (0..EFFECTORS).filter(|&i| i != group) {
            connect(&mut net, (COMPETITORS + rival, post), 0.29, to_rival, false)?;
        }
    }
    let cfg = LearningConfig {
        enabled: true,
        a_plus: 0.037,
        a_minus: 0.041,
        tau_plus_us: 3_000.,
        tau_minus_us: 3_000.,
        stdp_window_us: 2_200,
        min_weight: 0.005,
        max_weight: 0.82,
        ..Default::default()
    };
    let mut engine = GraphBuilder::new(
        net,
        PairStdp::try_from_config(&cfg)?,
        RuntimeConfig::default(),
        4.,
    )
    .build()?;
    engine.set_learning_enabled(mode.learns());
    if mode == Mode::JointMotorHomeostasis {
        engine = configure_motor_homeostasis(engine)?;
    }
    Ok(engine)
}

fn configure_motor_homeostasis(mut tissue: Tissue) -> Result<Tissue> {
    let config = HomeostasisConfig {
        enabled: true,
        update_interval_us: 120_000,
        target_rate_hz: 25.0,
        intrinsic_adjustment_rate: 0.12,
        min_intrinsic_current: -8.0,
        max_intrinsic_current: 8.0,
        structural_adjustment_rate: 0.0,
        ..HomeostasisConfig::default()
    };
    tissue.set_homeostasis_population(Some((MOTOR..COMPETITORS).map(nid).collect()))?;
    Ok(tissue.with_homeostasis(LocalHomeostasis::new(&config))?)
}

fn hash_value(h: u64, v: u64) -> u64 {
    v.to_le_bytes()
        .iter()
        .fold(h, |h, b| (h ^ u64::from(*b)).wrapping_mul(0x100000001b3))
}

fn digest(data: &[u8]) -> u64 {
    data.iter().fold(0xcbf29ce484222325, |h, &b| {
        (h ^ u64::from(b)).wrapping_mul(0x100000001b3)
    })
}

fn layout(sim: &Tissue) -> (usize, usize, u64) {
    let net = sim.network();
    let mut h = 0xcbf29ce484222325;
    for syn in net.synapses() {
        for x in [syn.id().0, syn.pre().0, syn.post().0, syn.delay_us()] {
            h = hash_value(h, x);
        }
    }
    (net.neuron_count(), net.synapse_count(), h)
}

fn transduce(rgb: &[u8], width: usize, height: usize) -> Result<Vec<(u64, usize)>> {
    let mut receptors = Receptors::new(Grid::new(8, 8)?);
    receptor_pulses(&mut receptors, rgb, width, height, 0.0)
}

fn receptor_pulses(
    receptors: &mut Receptors,
    rgb: &[u8],
    width: usize,
    height: usize,
    residual_gain: f32,
) -> Result<Vec<(u64, usize)>> {
    let x = receptors.pool(rgb, width, height)?;
    let signals = receptors.tick(&x, true).ok_or("receptors disabled")?;
    let mut pulses = Vec::new();
    for (a, (contrast, residual)) in signals
        .contrast
        .into_iter()
        .zip(signals.centred_residual)
        .enumerate()
    {
        let v = contrast + residual_gain * residual;
        if v.abs() >= 0.013 {
            let address = 2 * a + usize::from(v < 0.);
            let t = 250 + ((1. - (v.abs() / 0.20).min(1.)) * 1_150.) as u64;
            pulses.push((t, address));
            if v.abs() >= 0.045 {
                pulses.push((t + 1_200, address));
            }
        }
    }
    pulses.sort_unstable();
    Ok(pulses)
}

const REGULATION_DECAY_US: u16 = 8;
const REGULATION_USE_US: u16 = 48;
const REGULATION_BLOCKED_US: u16 = 96;
const REGULATION_LIMIT_US: u16 = 512;
const SENSORY_RESIDUAL_GAIN: f32 = 4.0;

#[derive(Serialize, Deserialize)]
struct Agent {
    mode: Mode,
    clock: u64,
    random: u64,
    tissue: Tissue,
    #[serde(skip)]
    blocked_groups: [Option<usize>; 2],
    #[serde(skip)]
    motor_regulation_us: [u16; EFFECTORS],
    #[serde(skip)]
    adapting_receptors: Option<Receptors>,
}

impl Agent {
    fn new(seed: u64, mode: Mode, competition: Competition) -> Result<Self> {
        let adapting_receptors = (mode == Mode::JointSensoryAdaptation)
            .then(|| Grid::new(8, 8).map(Receptors::new))
            .transpose()?;
        Ok(Self {
            mode,
            clock: 0,
            random: seed ^ 0xade215,
            tissue: build(seed, mode, competition)?,
            blocked_groups: [None; 2],
            motor_regulation_us: [0; EFFECTORS],
            adapting_receptors,
        })
    }

    fn observe(&mut self, rgb: &[u8], width: usize, height: usize, timing: bool) -> Result<Value> {
        self.observe_with_events(rgb, width, height, timing, |_| false)
    }

    fn observe_with_events(
        &mut self,
        rgb: &[u8],
        width: usize,
        height: usize,
        timing: bool,
        handles: impl FnMut(&ObservationEvent) -> bool,
    ) -> Result<Value> {
        let pulses = match &mut self.adapting_receptors {
            Some(receptors) => receptor_pulses(receptors, rgb, width, height, SENSORY_RESIDUAL_GAIN)?,
            None => transduce(rgb, width, height)?,
        };
        self.run_pulses(&pulses, timing, handles)
    }

    fn run_pulses(
        &mut self,
        pulses: &[(u64, usize)],
        timing: bool,
        mut handles: impl FnMut(&ObservationEvent) -> bool,
    ) -> Result<Value> {
        let origin = self.clock.checked_mul(STEP_US).ok_or("frame clock")?;
        for &(t, a) in pulses {
            self.tissue
                .schedule_external_input(SimTime(origin + t), nid(a), 1.125)?;
        }
        let end = SimTime(origin.checked_add(STEP_US).ok_or("frame clock")?);
        self.tissue.run_until(end)?;
        if self.tissue.current_time() != end {
            self.tissue.apply_geometry(end, Default::default())?;
        }
        let mut count = [0; 6];
        let mut h = [0xcbf29ce484222325; 6];
        let mut changes = 0;
        let mut motor_counts = [0_u8; EFFECTORS];
        let mut homeostasis_changes = [0_u8; EFFECTORS];
        let mut motor_quorum = [None; EFFECTORS];
        let mut first_motor = [None; EFFECTORS];
        let mut first_inhibitor = [None; EFFECTORS];
        let mut seen = [false; EFFECTORS * PER_ACTION];
        for event in self.tissue.drain_event_log().into_events() {
            if handles(&event) {
                continue;
            }
            match event {
                ObservationEvent::SpikeEmitted(spike) => {
                    let id = spike.neuron_id.0 as usize;
                    let t = spike.time.0.checked_sub(origin).ok_or("spike clock")?;
                    let bank = if id < 3 * BANK {
                        id / BANK
                    } else if id < FRONT {
                        3
                    } else if id < MOTOR {
                        4
                    } else {
                        5
                    };
                    count[bank] += 1;
                    h[bank] = hash_value(hash_value(h[bank], id as u64), t);
                    if (MOTOR..COMPETITORS).contains(&id) && !seen[id - MOTOR] {
                        seen[id - MOTOR] = true;
                        let group = (id - MOTOR) / PER_ACTION;
                        first_motor[group].get_or_insert(t);
                        motor_counts[group] += 1;
                        if motor_counts[group] == 2 {
                            motor_quorum[group] = Some(t);
                        }
                    }
                    if id >= COMPETITORS {
                        first_inhibitor[id - COMPETITORS].get_or_insert(t);
                    }
                }
                ObservationEvent::WeightChanged { .. } => changes += 1,
                ObservationEvent::HomeostasisChanged { neuron_id, .. } => {
                    let id = neuron_id.0 as usize;
                    if !(MOTOR..COMPETITORS).contains(&id) {
                        return Err("homeostasis outside the motor population".into());
                    }
                    homeostasis_changes[(id - MOTOR) / PER_ACTION] += 1;
                }
                _ => {}
            }
        }
        let first = motor_quorum.into_iter().flatten().min();
        let mut early = motor_quorum
            .into_iter()
            .enumerate()
            .filter(|&(_, time)| time.is_some() && time == first)
            .map(|(index, _)| index)
            .peekable();
        let leading = early.next();
        let native = leading.filter(|_| early.peek().is_none()).unwrap_or(EFFECTORS);
        let regulation = self.mode.regulates_motor()
            .then(|| self.motor_regulation_us.map(|value| value.saturating_sub(REGULATION_DECAY_US)));
        let selected = match (self.mode, self.mode.quorum_window_us(), regulation) {
            (_, Some(window_us), Some(regulation)) => {
                self.regulated_action(motor_quorum, window_us, regulation)
            }
            (Mode::Random, _, _) => self.draw_action(ACTIONS.len()),
            (_, Some(window_us), None) => self.window_action(motor_quorum, window_us),
            (mode, _, _) if mode.breaks_ties() && native == EFFECTORS && leading.is_some() =>
            {
                let tied: Vec<_> = leading.into_iter().chain(early).collect();
                tied[self.draw_action(tied.len())]
            }
            _ => native,
        };
        self.clock += 1;
        let adaptation = self.adapt_motor(selected)?;
        let (cells, edges, topology) = layout(&self.tissue);
        let mut answer = json!({
            "step": self.clock, "mode": self.mode, "action": ACTIONS[selected],
            "native": ACTIONS[native], "cells": cells, "edges": edges, "topology": topology,
            "spikes": count, "hashes": h, "changes": changes,
            "motor": motor_counts, "quorum_us": motor_quorum, "receptor_pulses": pulses.len()
        });
        if let Some(regulation) = regulation {
            answer["motor_regulation_us"] = json!(regulation);
        }
        if self.mode == Mode::JointMotorHomeostasis {
            answer["motor_homeostasis_changes"] = json!(homeostasis_changes);
        }
        if adaptation {
            answer["motor_adaptation"] = json!(ACTIONS[selected]);
        }
        if timing {
            answer["motor_timing"] =
                json!({"first_motor_us": first_motor, "first_inhibitor_us": first_inhibitor});
        }
        Ok(answer)
    }

    fn window_action(&mut self, mut quorums: [Option<u64>; EFFECTORS], window_us: u64) -> usize {
        for blocked in self.blocked_groups.into_iter().flatten() {
            quorums[blocked] = None;
        }
        let latest = self.blocked_groups[0].take();
        self.blocked_groups[1] = latest.filter(|_| self.mode.blocked_quorum_recovery_steps() == 2);
        let Some(first) = quorums.iter().flatten().copied().min() else {
            return EFFECTORS;
        };
        let eligible: Vec<_> = quorums.into_iter().enumerate()
            .filter(|&(_, time)| time.is_some_and(|time| time - first <= window_us))
            .map(|(index, _)| index)
            .collect();
        match eligible.as_slice() {
            [] => unreachable!("the first quorum is eligible"),
            [only] => *only,
            _ => eligible[self.draw_action(eligible.len())],
        }
    }

    fn regulated_action(
        &mut self,
        quorums: [Option<u64>; EFFECTORS],
        window_us: u64,
        regulation: [u16; EFFECTORS],
    ) -> usize {
        let effective = std::array::from_fn(|index| {
            quorums[index].map(|time| time + u64::from(regulation[index]))
        });
        self.motor_regulation_us = regulation;
        let action = self.window_action(effective, window_us);
        if action < EFFECTORS {
            self.add_motor_regulation(action, REGULATION_USE_US);
        }
        action
    }

    fn add_motor_regulation(&mut self, group: usize, amount: u16) {
        self.motor_regulation_us[group] =
            (self.motor_regulation_us[group] + amount).min(REGULATION_LIMIT_US);
    }

    fn blocked_motion(&mut self, direction: &str) -> Result<()> {
        let recovery = self.mode.blocked_quorum_recovery_steps() > 0;
        if (!recovery && !self.mode.regulates_motor()
            && !matches!(self.mode, Mode::JointTieBreak | Mode::JointQuorumWindow))
            || self.clock == 0
        {
            return Err("blocked-motion feedback requires an active quorum-selection agent".into());
        }
        let group = ACTIONS[..4].iter().position(|&action| action == direction)
            .ok_or("blocked-motion feedback requires a movement direction")?;
        if self.mode.regulates_motor() {
            self.add_motor_regulation(group, REGULATION_BLOCKED_US);
        }
        if recovery {
            self.blocked_groups[0] = Some(group);
            Ok(())
        } else {
            self.inhibit_motor(group, 0)
        }
    }

    fn adapt_motor(&mut self, group: usize) -> Result<bool> {
        if !self.mode.adapts_motor() || group == EFFECTORS {
            return Ok(false);
        }
        self.inhibit_motor(group, 0)?;
        if self.mode == Mode::JointMotorAdaptationTwoStep {
            self.inhibit_motor(group, STEP_US)?;
        }
        Ok(true)
    }

    fn inhibit_motor(&mut self, group: usize, delay: u64) -> Result<()> {
        let onset = self.tissue.current_time().0.checked_add(delay + 250).ok_or("feedback clock")?;
        for cell in 0..PER_ACTION {
            self.tissue.schedule_external_input(
                SimTime(onset), nid(MOTOR + group * PER_ACTION + cell), -0.5,
            )?;
        }
        Ok(())
    }

    fn draw_action(&mut self, choices: usize) -> usize {
        let mut draw = Draw(self.random);
        let choice = (draw.unit() * choices as f32) as usize;
        self.random = draw.0;
        choice.min(choices - 1)
    }

    fn validate(&self) -> Result<()> {
        self.tissue.validate_checkpoint()?;
        if self.clock.checked_mul(STEP_US) != Some(self.tissue.current_time().0)
            || self.tissue.network().neuron_count() != CELLS
            || self.tissue.learning_enabled() != self.mode.learns()
            || self.tissue.homeostasis_enabled() != (self.mode == Mode::JointMotorHomeostasis)
            || self.adapting_receptors.is_some() != (self.mode == Mode::JointSensoryAdaptation)
            || self.motor_regulation_us.iter().any(|&value| {
                value > REGULATION_LIMIT_US
                    || (value > 0 && (!self.mode.regulates_motor() || self.clock == 0))
            })
            || self.blocked_groups.iter().enumerate().any(|(age, group)| {
                group.is_some_and(|group| {
                    age >= self.mode.blocked_quorum_recovery_steps() || self.clock == 0 || group >= 4
                })
            })
        {
            return Err("invalid Baby-1 state".into());
        }
        Ok(())
    }

    fn save(&self, path: &Path) -> Result<()> {
        self.validate()?;
        let mut data = postcard::to_stdvec(self)?;
        // The extra state belongs to this mode; earlier checkpoint layouts stay readable.
        for group in &self.blocked_groups[..self.mode.blocked_quorum_recovery_steps()] {
            data.extend(postcard::to_stdvec(group)?);
        }
        self.append_regulation_state(&mut data)?;
        let mut file = OpenOptions::new().create_new(true).write(true).open(path)?;
        file.write_all(MAGIC)?;
        file.write_all(&digest(&data).to_le_bytes())?;
        file.write_all(&data)?;
        file.sync_all()?;
        Ok(())
    }

    fn resume(path: &Path) -> Result<Self> {
        let bytes = regular(path, MAX_FILE)?;
        let (hash, payload) = bytes
            .strip_prefix(MAGIC)
            .and_then(|b| b.split_at_checked(8))
            .ok_or("invalid Baby-1 checkpoint")?;
        if hash != digest(payload).to_le_bytes() {
            return Err("checkpoint checksum".into());
        }
        let (mut state, mut rest) = postcard::take_from_bytes::<Self>(payload)?;
        for group in &mut state.blocked_groups[..state.mode.blocked_quorum_recovery_steps()] {
            (*group, rest) = postcard::take_from_bytes(rest)?;
        }
        let rest = state.restore_regulation_state(rest)?;
        if !rest.is_empty() {
            return Err("checkpoint trailing bytes".into());
        }
        state.validate()?;
        Ok(state)
    }

    fn append_regulation_state(&self, data: &mut Vec<u8>) -> Result<()> {
        if self.mode.regulates_motor() {
            data.extend(postcard::to_stdvec(&self.motor_regulation_us)?);
        }
        if let Some(receptors) = &self.adapting_receptors {
            data.extend(postcard::to_stdvec(receptors.history())?);
        }
        Ok(())
    }

    fn restore_regulation_state<'a>(&mut self, mut tail: &'a [u8]) -> Result<&'a [u8]> {
        if self.mode.regulates_motor() {
            (self.motor_regulation_us, tail) = postcard::take_from_bytes(tail)?;
        }
        if self.mode == Mode::JointSensoryAdaptation {
            let (history, rest) = postcard::take_from_bytes(tail)?;
            let receptors = Receptors::restore(Grid::new(8, 8)?, history, self.clock > 0)?;
            self.adapting_receptors = Some(receptors);
            tail = rest;
        }
        Ok(tail)
    }
}

fn regular(path: &Path, max: u64) -> Result<Vec<u8>> {
    if !path.is_file() {
        return Err("regular input file required".into());
    }
    let mut bytes = Vec::new();
    File::open(path)?.take(max + 1).read_to_end(&mut bytes)?;
    if bytes.len() as u64 > max {
        return Err("oversized input".into());
    }
    Ok(bytes)
}

#[derive(Deserialize)]
#[serde(untagged, deny_unknown_fields)]
enum Request {
    Frame {
        width: usize,
        height: usize,
        path: PathBuf,
        #[serde(default)]
        motor_timing: bool,
    },
    Save {
        save: PathBuf,
    },
    BlockedMotion {
        blocked_motion: String,
    },
}

fn main() -> Result<()> {
    let args = std::env::args().skip(1).collect::<Vec<_>>();
    if args.as_slice() == ["--probe-receptors"] {
        return receptor_probe::run(std::io::stdin().lock(), std::io::stdout().lock());
    }
    if args.as_slice() == ["--prepare-receptor-transfer"] {
        return receptor_probe::prepare_transfer(std::io::stdin().lock());
    }
    let mut agent = match args.as_slice() {
        [kind, seed, _, mode, options @ ..] if kind == "--stream" => {
            let competition = match options {
                [] => Competition::default(),
                [flag, value] if flag == "--competition" => serde_json::from_value(json!(value))?,
                _ => return Err("expected --competition SETTING".into()),
            };
            Agent::new(
                seed.parse()?,
                serde_json::from_value(json!(mode))?,
                competition,
            )?
        }
        [kind, path] if kind == "--resume" => Agent::resume(Path::new(path))?,
        _ => {
            return Err(
                "use --stream SEED FAMILY MODE [--competition SETTING], --resume FILE, --probe-receptors or --prepare-receptor-transfer"
                    .into(),
            );
        }
    };
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        let answer = match serde_json::from_str::<Request>(&line?)? {
            Request::Frame {
                width,
                height,
                path,
                motor_timing,
            } => {
                let expected = Grid::rgb_bytes(width, height)?;
                agent.observe(
                    &regular(&path, expected as u64)?,
                    width,
                    height,
                    motor_timing,
                )?
            }
            Request::Save { save } => {
                agent.save(&save)?;
                json!({"saved": true})
            }
            Request::BlockedMotion { blocked_motion } => {
                agent.blocked_motion(&blocked_motion)?;
                json!({"feedback_queued": true})
            }
        };
        writeln!(out, "{answer}")?;
        out.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn paired_graph_and_native_clock() -> Result<()> {
        let mut live = Agent::new(90601, Mode::Joint, Competition::Baseline)?;
        let mut frozen = Agent::new(90601, Mode::Frozen, Competition::Baseline)?;
        assert_eq!(layout(&live.tissue), layout(&frozen.tissue));
        let rgb = (0..192).map(|i| (123 + i * 87) as u8).collect::<Vec<_>>();
        let a = live.observe(&rgb, 8, 8, false)?;
        let b = frozen.observe(&rgb, 8, 8, false)?;
        assert_eq!(a["hashes"][0], b["hashes"][0]);
        assert_eq!(b["changes"], 0);
        live.validate()?;
        frozen.validate()
    }

    #[test]
    fn local_regulation_breaks_two_blocked_directions_and_survives_restore() -> Result<()> {
        let mut agent = Agent::new(90601, Mode::JointMotorRegulation, Competition::Baseline)?;
        agent.observe(&[0; 192], 8, 8, false)?;
        agent.motor_regulation_us = [0; EFFECTORS];
        let quorums = [None, Some(2), None, Some(3), Some(156), None, None];
        let click = ACTIONS.iter().position(|&action| action == "click").unwrap();
        let mut reached_click = false;
        for _ in 0..12 {
            let regulation = agent.motor_regulation_us.map(|value| value.saturating_sub(REGULATION_DECAY_US));
            let action = agent.regulated_action(quorums, 15, regulation);
            if action == click {
                reached_click = true;
                break;
            }
            assert!(matches!(ACTIONS[action], "right" | "down"));
            let before = agent.motor_regulation_us;
            agent.blocked_motion(ACTIONS[action])?;
            assert_eq!(agent.motor_regulation_us[action],
                       (before[action] + REGULATION_BLOCKED_US).min(REGULATION_LIMIT_US));
            assert!((0..EFFECTORS).filter(|&channel| channel != action)
                .all(|channel| agent.motor_regulation_us[channel] == before[channel]));
        }
        assert!(reached_click);
        let path = std::env::temp_dir().join(format!("baby1-regulation-{}.ndm", std::process::id()));
        agent.save(&path)?;
        let result = Agent::resume(&path);
        std::fs::remove_file(path)?;
        let mut restored = result?;
        assert_eq!(restored.motor_regulation_us, agent.motor_regulation_us);
        let regulation = agent.motor_regulation_us.map(|value| value.saturating_sub(REGULATION_DECAY_US));
        assert_eq!(restored.regulated_action(quorums, 15, regulation),
                   agent.regulated_action(quorums, 15, regulation));
        Ok(())
    }

    #[test]
    fn latency_regulation_cannot_recruit_a_missing_quorum() -> Result<()> {
        let mut agent = Agent::new(90601, Mode::JointMotorRegulation, Competition::Baseline)?;
        let b = ACTIONS.iter().position(|&action| action == "b").unwrap();
        let mut quorums = [None; EFFECTORS];
        quorums[b] = Some(3_562);
        assert_eq!(agent.regulated_action(quorums, 15, [0; EFFECTORS]), b);
        let mut penalty = [0; EFFECTORS];
        penalty[b] = REGULATION_LIMIT_US;
        assert_eq!(agent.regulated_action(quorums, 15, penalty), b);
        Ok(())
    }

    #[test]
    fn motor_homeostasis_uses_the_local_rule_and_resumes_with_its_clocks() -> Result<()> {
        let mut agent = Agent::new(90602, Mode::JointMotorHomeostasis, Competition::Baseline)?;
        let mut control = Agent::new(90602, Mode::JointMotorRegulation, Competition::Baseline)?;
        assert_eq!(layout(&agent.tissue), layout(&control.tissue));
        assert!(agent.tissue.homeostasis_enabled());
        assert!(!control.tissue.homeostasis_enabled());
        let frame = std::array::from_fn::<_, 192, _>(|index| (123 + index * 87) as u8);
        let mut changed = 0;
        for _ in 0..12 {
            let reply = agent.observe(&frame, 8, 8, false)?;
            changed += reply["motor_homeostasis_changes"].as_array().unwrap().iter()
                .map(|count| count.as_u64().unwrap()).sum::<u64>();
        }
        assert!(changed > 0);
        let reply = control.observe(&frame, 8, 8, false)?;
        assert!(reply.get("motor_homeostasis_changes").is_none());
        for neuron in agent.tissue.network().neurons() {
            let current = neuron.homeostatic_state().intrinsic_current;
            if (MOTOR..COMPETITORS).contains(&(neuron.id().0 as usize)) {
                assert!((-8.0..=8.0).contains(&current));
            } else {
                assert_eq!(current, 0.0);
            }
        }
        let path = std::env::temp_dir().join(format!("baby1-homeostasis-{}.ndm", std::process::id()));
        agent.save(&path)?;
        let result = Agent::resume(&path);
        std::fs::remove_file(path)?;
        let mut restored = result?;
        for _ in 0..8 {
            assert_eq!(restored.observe(&frame, 8, 8, false)?, agent.observe(&frame, 8, 8, false)?);
        }
        Ok(())
    }

    #[test]
    fn sensory_adaptation_preserves_the_graph_and_resumes_its_local_traces() -> Result<()> {
        let mut agent = Agent::new(90602, Mode::JointSensoryAdaptation, Competition::Baseline)?;
        let mut control = Agent::new(90602, Mode::JointMotorRegulation, Competition::Baseline)?;
        assert_eq!(layout(&agent.tissue), layout(&control.tissue));
        let mut frame = [32; 192];
        let first = agent.observe(&frame, 8, 8, false)?;
        let baseline = control.observe(&frame, 8, 8, false)?;
        assert_eq!(first["hashes"], baseline["hashes"]);
        assert_eq!(first["action"], baseline["action"]);

        frame[47] = 45;
        let changed = agent.observe(&frame, 8, 8, false)?;
        let baseline = control.observe(&frame, 8, 8, false)?;
        assert!(changed["receptor_pulses"].as_u64() > baseline["receptor_pulses"].as_u64());
        assert_ne!(changed["hashes"][0], baseline["hashes"][0]);

        let path = std::env::temp_dir().join(format!("baby1-sensory-trace-{}.ndm", std::process::id()));
        agent.save(&path)?;
        let result = Agent::resume(&path);
        std::fs::remove_file(path)?;
        let mut restored = result?;
        for value in [45, 37, 32, 63] {
            frame[47] = value;
            assert_eq!(agent.observe(&frame, 8, 8, false)?, restored.observe(&frame, 8, 8, false)?);
        }

        // The extra transient disappears under a sustained, unchanged input.
        let receptors = agent.adapting_receptors.as_mut().unwrap();
        let stationary = transduce(&frame, 8, 8)?;
        let initial = receptor_pulses(receptors, &frame, 8, 8, SENSORY_RESIDUAL_GAIN)?;
        assert_ne!(initial, stationary);
        let mut settled = initial;
        for _ in 0..256 {
            settled = receptor_pulses(receptors, &frame, 8, 8, SENSORY_RESIDUAL_GAIN)?;
        }
        assert_eq!(settled, stationary);
        Ok(())
    }

    #[test]
    fn blocked_quorum_recovery_excludes_only_the_next_observation_after_restore() -> Result<()> {
        let mut agent = Agent::new(90601, Mode::JointBlockedQuorumRecovery, Competition::Baseline)?;
        agent.observe(&[0; 192], 8, 8, false)?;
        agent.blocked_motion("right")?;
        let path = std::env::temp_dir().join(format!("baby1-recovery-{}.ndm", std::process::id()));
        agent.save(&path)?;
        let result = Agent::resume(&path);
        std::fs::remove_file(path)?;
        let mut restored = result?;
        assert_eq!(restored.blocked_groups, [Some(1), None]);
        let quorums = [None, Some(2), Some(60), None, None, None, None];
        assert_eq!(restored.window_action(quorums, 15), 2);
        assert_eq!(restored.window_action(quorums, 15), 1);
        Ok(())
    }

    #[test]
    fn two_step_recovery_can_leave_a_pair_of_blocked_directions() -> Result<()> {
        let mut agent = Agent::new(90601, Mode::JointBlockedQuorumRecoveryTwoStep, Competition::Baseline)?;
        agent.observe(&[0; 192], 8, 8, false)?;
        let quorums = [None, Some(2), Some(60), Some(3), None, None, None];
        agent.blocked_motion("right")?;
        assert_eq!(agent.window_action(quorums, 15), 3);
        agent.blocked_motion("down")?;
        let path = std::env::temp_dir().join(format!("baby1-recovery-two-{}.ndm", std::process::id()));
        agent.save(&path)?;
        let result = Agent::resume(&path);
        std::fs::remove_file(path)?;
        let mut restored = result?;
        assert_eq!(restored.blocked_groups, [Some(3), Some(1)]);
        assert_eq!(restored.window_action(quorums, 15), 2);
        assert_eq!(restored.window_action(quorums, 15), 1);
        assert_eq!(restored.blocked_groups, [None; 2]);
        Ok(())
    }

    #[test]
    fn blocked_motion_targets_one_motor_group_and_survives_serialization() -> Result<()> {
        for mode in [Mode::JointTieBreak, Mode::JointQuorumWindow, Mode::FrozenMotorRegulation] {
            check_blocked_motion(mode)?;
        }
        Ok(())
    }

    #[test]
    fn frozen_motor_control_only_disables_synaptic_learning() -> Result<()> {
        let plastic = Agent::new(90601, Mode::JointMotorRegulation, Competition::Baseline)?;
        let mut frozen = Agent::new(90601, Mode::FrozenMotorRegulation, Competition::Baseline)?;
        assert!(plastic.tissue.learning_enabled());
        assert!(!frozen.tissue.learning_enabled());
        assert_eq!(plastic.mode.quorum_window_us(), frozen.mode.quorum_window_us());
        assert_eq!(layout(&plastic.tissue), layout(&frozen.tissue));
        for (a, b) in plastic.tissue.network().synapses().zip(frozen.tissue.network().synapses()) {
            assert_eq!(a.weight(), b.weight());
            assert_eq!(a.is_plastic(), b.is_plastic());
        }
        let frame = [0; 192];
        frozen.observe(&frame, 8, 8, false)?;
        let previous = frozen.motor_regulation_us[1];
        frozen.blocked_motion("right")?;
        let next = frozen.observe(&frame, 8, 8, false)?;
        assert_eq!(next["changes"], 0);
        assert_eq!(next["motor_regulation_us"][1], previous + REGULATION_BLOCKED_US - REGULATION_DECAY_US);
        Ok(())
    }

    fn check_blocked_motion(mode: Mode) -> Result<()> {
        let mut agent = Agent::new(90601, mode, Competition::Baseline)?;
        let frame = [0; 192];
        assert!(agent.blocked_motion("right").is_err());
        agent.observe(&frame, 8, 8, false)?;
        assert!(agent.blocked_motion("click").is_err());
        agent.blocked_motion("right")?;
        let path = std::env::temp_dir().join(format!("baby1-blocked-{}.ndm", std::process::id()));
        agent.save(&path)?;
        let result = Agent::resume(&path);
        std::fs::remove_file(path)?;
        let mut restored = result?;
        let mut arrivals = Vec::new();
        let reply = restored.observe_with_events(&frame, 8, 8, false, |event| {
            if let ObservationEvent::ExternalInput { time, target, amplitude } = event
                && *amplitude == -0.5
            {
                arrivals.push((*time, *target));
            }
            false
        })?;
        assert_eq!(reply, agent.observe(&frame, 8, 8, false)?);
        assert_eq!(arrivals, (0..PER_ACTION)
            .map(|cell| (SimTime(STEP_US + 250), nid(MOTOR + PER_ACTION + cell)))
            .collect::<Vec<_>>());
        Ok(())
    }

    #[test]
    fn motor_adaptation_targets_only_the_selected_group_in_the_next_step() -> Result<()> {
        let mut baseline = Agent::new(90601, Mode::JointTieBreak, Competition::Baseline)?;
        let mut agent = Agent::new(90601, Mode::JointMotorAdaptation, Competition::Baseline)?;
        assert_eq!(layout(&baseline.tissue), layout(&agent.tissue));
        assert!(!baseline.adapt_motor(4)?);
        assert!(!agent.adapt_motor(EFFECTORS)?);
        assert!(agent.adapt_motor(4)?);
        let mut restored: Agent = postcard::from_bytes(&postcard::to_stdvec(&agent)?)?;
        restored.validate()?;
        let mut arrivals = Vec::new();
        let reply = restored.observe_with_events(&[0; 192], 8, 8, false, |event| {
            if let ObservationEvent::ExternalInput { time, target, amplitude } = event
                && *amplitude == -0.5
            {
                arrivals.push((*time, *target));
            }
            false
        })?;
        assert_eq!(reply, agent.observe(&[0; 192], 8, 8, false)?);
        assert_eq!(
            arrivals,
            (0..PER_ACTION).map(|cell| (SimTime(250), nid(MOTOR + 4 * PER_ACTION + cell)))
                .collect::<Vec<_>>(),
        );
        Ok(())
    }

    #[test]
    fn two_step_motor_adaptation_keeps_its_delayed_pulse_after_restore() -> Result<()> {
        let mut agent = Agent::new(90601, Mode::JointMotorAdaptationTwoStep, Competition::Baseline)?;
        assert!(agent.adapt_motor(4)?);
        let mut restored: Agent = postcard::from_bytes(&postcard::to_stdvec(&agent)?)?;
        restored.validate()?;
        for offset in [0, STEP_US] {
            let mut arrivals = Vec::new();
            let reply = restored.observe_with_events(&[0; 192], 8, 8, false, |event| {
                if let ObservationEvent::ExternalInput { time, target, amplitude } = event
                    && *amplitude == -0.5
                {
                    arrivals.push((*time, *target));
                }
                false
            })?;
            assert_eq!(reply, agent.observe(&[0; 192], 8, 8, false)?);
            for cell in 0..PER_ACTION {
                assert!(arrivals.contains(&(SimTime(offset + 250), nid(MOTOR + 4 * PER_ACTION + cell))));
            }
        }
        Ok(())
    }

    #[test]
    fn slow_threshold_keeps_the_motor_graph_and_single_pulse() -> Result<()> {
        let standard = Mode::JointMotorAdaptation;
        let slow = Mode::JointMotorSlowThreshold;
        let (gain, tau) = standard.motor_threshold_adaptation();
        let (slow_gain, slow_tau) = slow.motor_threshold_adaptation();
        assert_eq!(slow_tau, 3.0 * tau);
        assert!((gain * tau - slow_gain * slow_tau).abs() < 0.001);
        let baseline = Agent::new(90601, standard, Competition::Baseline)?;
        let mut agent = Agent::new(90601, slow, Competition::Baseline)?;
        assert_eq!(layout(&baseline.tissue), layout(&agent.tissue));
        assert!(agent.adapt_motor(4)?);
        let mut arrivals = Vec::new();
        let mut next_is_same_group = false;
        for step in 0..2 {
            let reply = agent.observe_with_events(&[0; 192], 8, 8, false, |event| {
                if let ObservationEvent::ExternalInput { time, target, amplitude } = event
                    && *amplitude == -0.5
                {
                    arrivals.push((*time, *target));
                }
                false
            })?;
            if step == 0 {
                next_is_same_group = reply["motor_adaptation"] == ACTIONS[4];
            }
        }
        assert_eq!(arrivals.iter().filter(|(time, _)| *time == SimTime(250)).count(), PER_ACTION);
        assert_eq!(arrivals.iter().filter(|(time, target)| *time == SimTime(STEP_US + 250)
            && (MOTOR + 4 * PER_ACTION..MOTOR + 5 * PER_ACTION).any(|cell| *target == nid(cell))).count(),
            usize::from(next_is_same_group) * PER_ACTION);
        Ok(())
    }

    #[test]
    fn competition_interventions_preserve_contact_budget() -> Result<()> {
        let base = build(90601, Mode::Joint, Competition::Baseline)?;
        for competition in [
            Competition::ShortLoop,
            Competition::EarlyTrigger,
            Competition::ShortEarly,
        ] {
            let arm = build(90601, Mode::Joint, competition)?;
            assert_eq!(
                base.network().synapse_count(),
                arm.network().synapse_count()
            );
            for (original, test) in base.network().synapses().zip(arm.network().synapses()) {
                assert_eq!(
                    (
                        original.id(),
                        original.pre(),
                        original.post(),
                        original.weight(),
                        original.is_plastic()
                    ),
                    (
                        test.id(),
                        test.pre(),
                        test.post(),
                        test.weight(),
                        test.is_plastic()
                    )
                );
                let expected_delay = if test.pre().0 >= COMPETITORS as u64 {
                    competition.delays().1
                } else if test.post().0 >= COMPETITORS as u64 {
                    competition.delays().0
                } else {
                    original.delay_us()
                };
                assert_eq!(test.delay_us(), expected_delay);
            }
            for (original, test) in base.network().neurons().zip(arm.network().neurons()) {
                let expected_threshold = if test.id().0 >= COMPETITORS as u64 {
                    competition.trigger()
                } else {
                    original.threshold()
                };
                assert_eq!(test.threshold(), expected_threshold);
            }
        }
        Ok(())
    }
}
