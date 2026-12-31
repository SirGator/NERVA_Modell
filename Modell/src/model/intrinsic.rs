//! Opt-in post-window experiment on independent copies. The native checkpoint
//! stays readable by historical frozen probes. Resuming learning also requires
//! the companion state. No change to the live model's defaults or layout.
use super::{
    Model, ObservationEvent, Polarity, Result, SimTime, Step, SynapseId, WINDOW_US, Weight,
    checkpoint, weight_upper_bound,
};
use nerva::{
    core::{Concentrations, ReceptorProfile, ShortTermConfig},
    learning::{
        DecayingTrace,
        centered::{CenteredDynamics, Contact, VoltageMean},
    },
};
use nerva_qemu::capture::Frame;
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, HashMap},
    path::Path,
};

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub enum Arm {
    #[serde(rename = "intact")]
    Intact,
    A,
    B,
    C,
    D,
    E,
    F,
    G,
    H,
    Cplain,
    Epos,
    Esym,
    /// Diagnostic controls using the number of arrivals, including zero-amplitude events.
    Ecount,
    EsymCount,
    /// Compute the same chemical trace as F but hold its publication factor fixed.
    Fflat,
    // Append only. Existing branch checkpoints encode the variant index.
    Cfine,
    Efine,
    Erate,
    Elag,
}

const INTERVAL: u64 = 5_000;
const PARTS: u64 = WINDOW_US / INTERVAL;
const _: () = assert!(WINDOW_US.is_multiple_of(INTERVAL) && PARTS == 10);
const INPUT_TAU: f32 = 10_000.;
impl Arm {
    fn fine(self) -> bool {
        matches!(self, Self::Cfine | Self::Efine | Self::Erate | Self::Elag)
    }

    fn trace_count(self, model: &Model) -> usize {
        if self.chemistry() {
            model.network().neuron_count()
        } else if self == Self::Elag {
            model.network().synapse_count()
        } else {
            0
        }
    }

    fn centered(self) -> bool {
        matches!(
            self,
            Self::D
                | Self::E
                | Self::Efine
                | Self::Erate
                | Self::Elag
                | Self::Epos
                | Self::Esym
                | Self::Ecount
                | Self::EsymCount
                | Self::Fflat
                | Self::F
                | Self::G
        )
    }
    fn chemistry(self) -> bool {
        matches!(self, Self::F | Self::Fflat | Self::G)
    }
    fn pairs(self) -> bool {
        matches!(self, Self::Intact | Self::A | Self::B)
    }
    fn development(self) -> bool {
        matches!(self, Self::Intact | Self::G | Self::H)
    }
    fn release(self) -> bool {
        !matches!(self, Self::Intact | Self::Cplain)
    }
}

#[derive(Debug, PartialEq, Serialize, Deserialize)]
pub struct Branch {
    arm: Arm,
    next: u64,
    contacts: BTreeMap<SynapseId, Contact>,
    voltage: Vec<Option<VoltageMean>>,
    // Per-cell release (F, Fflat, G) or per-contact input (Elag only).
    // Elag has fixed topology and iterates in the network's stable ID order.
    traces: Vec<DecayingTrace>,
}

#[derive(Default, Debug, PartialEq)]
pub struct Measurement {
    pub changed: [usize; 2],
    pub movement: f64,
    pub gate_mean: f64,
    pub concentration_mean: f64,
    pub evidence_abs_mean: f64,
    /// Diagnostic decomposition of visual changes in real arithmetic.
    pub visual_signed: f64,
    pub visual_bounds: f64,
}

const MAGIC: [u8; 8] = *b"NERVA-LC";
const VERSION: u32 = 1;

impl Branch {
    /// Apply only the predeclared differences on a fresh research copy.
    pub fn start(model: &mut Model, arm: Arm) -> Result<Self> {
        let rule = model.diagnostic_learning_rule();
        let cfg = model.config();
        if !cfg.learning
            || !cfg.development
            || !cfg.homeostasis
            || cfg.synaptic_competition
            || !rule.is_enabled()
            || rule.three_factor_config().is_some()
            || rule.rate_correction_tau_us().is_some()
            || rule.metaplasticity_config().is_some()
            || cfg.neuromodulation
            || model
                .network()
                .synapses()
                .any(|s| s.short_term_config().is_some() || s.learning_weight_residual() != 0.)
        {
            return Err("expected unmodified local pair learning and unprofiled contacts".into());
        }
        let sensors = model.sensor_config().channels() as u64;
        if arm.release() {
            let profile = ShortTermConfig {
                utilization: 0.9,
                facilitation_increment: 0.,
                recovery_tau_us: 8_000.,
                facilitation_tau_us: 8_000.,
            };
            let profiles: Vec<_> = model
                .network()
                .synapses()
                .filter(|s| s.is_enabled() && s.pre().0 < sensors && s.is_plastic())
                .map(|s| (s.id(), Some(profile)))
                .collect();
            if profiles.is_empty() {
                return Err("no visual inputs".into());
            }
            model.simulation.set_short_term_profiles(&profiles)?;
        }
        if arm == Arm::B {
            model
                .simulation
                .configure_pair_rate_correction(Some(2_000_000.))?;
        }
        model.simulation.set_pair_rule_enabled(arm.pairs());
        model.config.development = arm.development();
        let n = model.network().neuron_count();
        Ok(Self {
            arm,
            next: model.next_start,
            contacts: BTreeMap::new(),
            voltage: vec![None; if arm.centered() { n } else { 0 }],
            traces: vec![DecayingTrace::new(SimTime(model.next_start - 1)); arm.trace_count(model)],
        })
    }

    fn check(&self, m: &Model, arm: Arm) -> Result<()> {
        let n = m.network().neuron_count();
        let rule = m.diagnostic_learning_rule();
        if self.arm != arm
            || self.next != m.next_start
            || !m.config.learning
            || !m.config.homeostasis
            || m.config.development != arm.development()
            || rule.is_enabled() != arm.pairs()
            || rule.rate_correction_tau_us()
                != if arm == Arm::B {
                    Some(2_000_000.)
                } else {
                    None
                }
            || self.voltage.len() != if arm.centered() { n } else { 0 }
            || self.traces.len() != arm.trace_count(m)
        {
            return Err("wrong branch, clock, learning policy or cell inventory".into());
        }
        Ok(())
    }

    pub fn save(&self, m: &Model, path: &Path) -> Result<()> {
        self.check(m, self.arm)?;
        checkpoint::save(path, MAGIC, VERSION, self)
    }

    pub fn load(m: &Model, path: &Path, arm: Arm) -> Result<Self> {
        let state: Self = checkpoint::load(path, MAGIC, VERSION)?;
        state.check(m, arm)?;
        if state
            .contacts
            .keys()
            .any(|&id| m.network().synapse(id).is_none())
        {
            return Err("orphaned correlation trace".into());
        }
        Ok(state)
    }

    /// One observed environment interval. Discard the experimental fork on
    /// error. Diagnostics never feed a desired action or task label back.
    pub fn step(
        &mut self,
        m: &mut Model,
        frame: &Frame,
        mut observe: impl FnMut(&ObservationEvent),
    ) -> Result<(Step, Measurement)> {
        self.check(m, self.arm)?;
        if self.arm.fine() {
            return self.fine_step(m, frame, observe);
        }
        let mut arrivals = HashMap::<SynapseId, f32>::new();
        let mut spikes = vec![0u32; self.traces.len()];
        let step = m.step_observed(frame, WINDOW_US, |event| {
            observe(event);
            match event {
                ObservationEvent::SynapticArrival {
                    synapse_id,
                    amplitude,
                    ..
                } if self.arm.centered() => {
                    let sample = if matches!(self.arm, Arm::Ecount | Arm::EsymCount) {
                        1.
                    } else {
                        amplitude.abs()
                    };
                    *arrivals.entry(*synapse_id).or_default() += sample;
                }
                ObservationEvent::SpikeEmitted(s) if self.arm.chemistry() => {
                    spikes[s.neuron_id.0 as usize] += 1
                }
                _ => {}
            }
        })?;
        self.next = m.next_start;
        if !self.arm.pairs() && step.weight_changes != 0 {
            return Err("native weight update despite disabled pair rule".into());
        }
        for &id in &step.pruned {
            self.contacts.remove(&SynapseId(id));
        }
        let metrics = if self.arm.centered() {
            self.publish(m, SimTime(step.end_us), &arrivals, &spikes)?
        } else {
            Measurement::default()
        };
        Ok((step, metrics))
    }

    /// Keep a single exposure, spike train and action opportunity per frame.
    /// All arrivals through a boundary keep the amplitude sent at emission.
    /// The new weights can affect only subsequent emissions.
    fn fine_step(
        &mut self,
        m: &mut Model,
        frame: &Frame,
        observe: impl FnMut(&ObservationEvent),
    ) -> Result<(Step, Measurement)> {
        let mut metrics = Measurement::default();
        let step = m.step_with_readout(frame, WINDOW_US, observe, |model| {
            let start = model.next_start - 1;
            let mut cursor = 0;
            let mut arrivals = HashMap::new();
            for index in 1..=PARTS {
                let time = SimTime(start + index * INTERVAL);
                model.simulation.run_until(time)?;
                if self.arm == Arm::Cfine {
                    continue;
                }
                // Read the new suffix only. The ordinary decoder and audit
                // still consume the entire event log exactly once.
                arrivals.clear();
                let events = model.simulation.event_log();
                for event in &events[cursor..] {
                    if let ObservationEvent::SynapticArrival {
                        synapse_id,
                        amplitude,
                        ..
                    } = event
                    {
                        *arrivals.entry(*synapse_id).or_default() += amplitude.abs();
                    }
                }
                cursor = events.len();
                let part = self.publish(model, time, &arrivals, &[])?;
                for (sum, n) in metrics.changed.iter_mut().zip(part.changed) {
                    *sum += n;
                }
                metrics.movement += part.movement;
                metrics.visual_signed += part.visual_signed;
                metrics.visual_bounds += part.visual_bounds;
                metrics.gate_mean += part.gate_mean;
                metrics.evidence_abs_mean += part.evidence_abs_mean;
            }
            Ok(())
        })?;
        self.next = m.next_start;
        if step.weight_changes != 0 || !step.formed.is_empty() || !step.pruned.is_empty() {
            return Err("unplanned learning or structure in fine step".into());
        }
        metrics.gate_mean /= PARTS as f64;
        metrics.evidence_abs_mean /= PARTS as f64;
        Ok((step, metrics))
    }

    fn publish(
        &mut self,
        m: &mut Model,
        time: SimTime,
        arrivals: &HashMap<SynapseId, f32>,
        spikes: &[u32],
    ) -> Result<Measurement> {
        let mut metrics = Measurement::default();
        let ceiling = weight_upper_bound(m.config());
        let (interval, eta) = if self.arm.fine() {
            (INTERVAL, 0.001_f32)
        } else {
            (WINDOW_US, 0.01_f32)
        };
        let sensors = m.sensor_config().channels() as u64;
        let rule = CenteredDynamics::new(
            interval as f32,
            2_000_000.,
            (self.arm != Arm::D).then_some(200_000.),
            eta,
            Weight::new(ceiling)?,
        )?;
        let mut post = vec![(0f32, 1f32); self.voltage.len()];
        let receptor = ReceptorProfile {
            dopamine_d2_like: 1.,
            ..Default::default()
        };
        let mut n = 0;
        for &id in m.processing.iter().chain(&m.motor_neurons) {
            let j = id.0 as usize;
            // Do not advance the live cell's lazy dynamics while reading it.
            let mut cell = m.network().neuron(id).ok_or("missing cell")?.clone();
            cell.advance_to(time)?;
            let voltage = (0.5 + 0.5 * cell.membrane_potential() / cell.threshold()).clamp(0., 1.);
            let baseline = self.voltage[j].get_or_insert(VoltageMean::new(voltage)?);
            let residual = baseline.observe(&rule, voltage)?;
            let gate = if self.arm.chemistry() {
                // Deliberately local, no spatial field. One native trace per cell.
                let amount = self.traces[j]
                    .add_impulse(time, 400_000., spikes[j] as f32 / 32.)
                    .map_err(|_| "invalid chemical time")?;
                metrics.concentration_mean += f64::from(amount);
                let response = receptor.response(Concentrations {
                    dopamine: amount,
                    ..Default::default()
                })?;
                if self.arm == Arm::Fflat {
                    0.65
                } else {
                    1. + response.learning_signal
                }
            } else {
                1.
            };
            post[j] = (residual, gate);
            metrics.gate_mean += f64::from(gate);
            n += 1;
        }
        metrics.gate_mean /= n as f64;
        metrics.concentration_mean /= n as f64;
        let mut updates = Vec::new();
        for (index, edge) in m
            .network()
            .synapses()
            .enumerate()
            .filter(|(_, s)| s.is_enabled() && s.is_plastic())
        {
            let polarity = m
                .network()
                .neuron(edge.pre())
                .ok_or("missing source")?
                .polarity();
            let inhibitory = polarity == Polarity::Inhibitory;
            if self.arm == Arm::Epos && inhibitory {
                continue;
            }
            let mut amount = arrivals.get(&edge.id()).copied().unwrap_or_default();
            if self.arm == Arm::Erate {
                amount *= PARTS as f32;
            }
            let mut input = amount / (1. + amount);
            if self.arm == Arm::Elag {
                let gain = -(-(INTERVAL as f32) / INPUT_TAU).exp_m1();
                input = self.traces[index]
                    .add_impulse(time, INPUT_TAU, gain * input)
                    .map_err(|_| "invalid input trace time")?
                    .clamp(0., 1.);
            }
            let (residual, gate) = post[edge.post().0 as usize];
            let state = self
                .contacts
                .entry(edge.id())
                .or_insert(Contact::new(input)?);
            let symmetric = matches!(self.arm, Arm::Esym | Arm::EsymCount);
            // Keep the identical native filters but withhold their default
            // publication for the exploratory equal-room counterfactual.
            let mut w = rule.advance(
                state,
                input,
                residual,
                polarity,
                if symmetric { 0. } else { gate },
                edge.weight(),
            )?;
            let old = edge.weight().get();
            let room = old.min(ceiling - old);
            if symmetric {
                let fraction = eta * gate * polarity.sign() * state.evidence();
                w = Weight::new((old + fraction * room).clamp(0., ceiling))?;
            }
            metrics.evidence_abs_mean += f64::from(state.evidence().abs());
            if edge.pre().0 < sensors {
                // Both terms use the OLD weight and the NEW evidence. They
                // observe even proposals that round to an unchanged f32.
                let middle = f64::from(ceiling) / 2.;
                let signed = f64::from(eta) * f64::from(gate) * f64::from(state.evidence());
                if symmetric {
                    metrics.visual_signed += f64::from(room) * f64::from(polarity.sign()) * signed;
                } else {
                    metrics.visual_signed += middle * f64::from(polarity.sign()) * signed;
                    metrics.visual_bounds += signed.abs() * (middle - f64::from(old));
                }
            }
            if w != edge.weight() {
                metrics.changed[usize::from(inhibitory)] += 1;
                metrics.movement += f64::from((w.get() - edge.weight().get()).abs());
                updates.push((edge.id(), w));
            }
        }
        metrics.evidence_abs_mean /= self.contacts.len().max(1) as f64;
        if !updates.is_empty() {
            m.simulation.set_synapse_weights(&updates)?;
        }
        Ok(metrics)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::model::{ModelConfig, SensorConfig};
    fn build() -> Result<Model> {
        Model::with_sensor(
            ModelConfig {
                processing_neurons: 64,
                ..Default::default()
            },
            SensorConfig {
                resolution: 8,
                ..Default::default()
            },
        )
    }
    fn image(value: u8) -> Result<Frame> {
        Frame::new(16, 16, vec![value; 16 * 16 * 3])
    }

    #[test]
    fn control_keeps_native_utility_and_release_with_constant_weights() -> Result<()> {
        let mut m = build()?;
        let mut branch = Branch::start(&mut m, Arm::C)?;
        let weights = |m: &Model| {
            m.network()
                .synapses()
                .map(|s| s.weight())
                .collect::<Vec<_>>()
        };
        let before = weights(&m);
        for b in [180, 90, 255, 140] {
            let (step, d) = branch.step(&mut m, &image(b)?, |_| {})?;
            assert_eq!(step.weight_changes, 0);
            assert_eq!(d.changed, [0, 0]);
        }
        assert_eq!(before, weights(&m));
        assert!(m.network().synapses().any(|s| {
            s.short_term().is_some_and(|(_, r)| r.updated_at.is_some()) && s.utility() > 0.
        }));
        assert!(m.plasticity().homeostasis && !m.plasticity().development);
        m.freeze()?;
        let state = m.diagnostic_fork()?;
        assert!(branch.step(&mut m, &image(40)?, |_| {}).is_err());
        assert!(m.same_replay_state(&state));
        Ok(())
    }

    #[test]
    fn fixed_gate_still_tracks_chemistry_and_reproduces_the_initial_response() -> Result<()> {
        let mut a = build()?;
        let mut b = a.diagnostic_fork()?;
        let mut local = Branch::start(&mut a, Arm::F)?;
        let mut flat = Branch::start(&mut b, Arm::Fflat)?;
        let initial = image(190)?;
        let (first, l) = local.step(&mut a, &initial, |_| {})?;
        let (other, r) = flat.step(&mut b, &initial, |_| {})?;
        assert_eq!(first, other);
        assert!(l.concentration_mean > 0.);
        assert_eq!(local.traces, flat.traces);
        assert_eq!(r.gate_mean, f64::from(0.65_f32));
        assert!(a.same_replay_state(&b));
        let (_, v) = flat.step(&mut b, &image(20)?, |_| {})?;
        assert_eq!(v.gate_mean, r.gate_mean);
        assert!(v.movement > 0.);
        Ok(())
    }

    #[test]
    fn counting_arrivals_removes_only_the_amplitude_barrier() -> Result<()> {
        let mut original = build()?;
        let n = original.sensor_config().channels() as u64;
        let zeros: Vec<_> = original
            .network()
            .synapses()
            .filter(|s| s.pre().0 < n && s.is_enabled() && s.is_plastic())
            .step_by(2)
            .map(|s| (s.id(), Weight::new(0.).unwrap()))
            .collect();
        assert!(!zeros.is_empty());
        original.simulation.set_synapse_weights(&zeros)?;
        for arm in [Arm::E, Arm::Esym, Arm::Ecount, Arm::EsymCount] {
            let mut m = original.diagnostic_fork()?;
            let mut branch = Branch::start(&mut m, arm)?;
            let mut arrivals = 0;
            let mut transmitted = 0;
            for b in [110, 220, 15, 200, 30, 90, 250, 10, 120, 255] {
                branch.step(&mut m, &image(b)?, |event| {
                    if let ObservationEvent::SynapticArrival {
                        synapse_id,
                        amplitude,
                        ..
                    } = event
                        && zeros.iter().any(|(id, _)| id == synapse_id)
                    {
                        arrivals += 1;
                        transmitted += usize::from(*amplitude != 0.);
                    }
                })?;
            }
            assert!(arrivals > 0);
            let restored = zeros
                .iter()
                .any(|(id, _)| m.network().synapse(*id).unwrap().weight().get() > 0.);
            assert_eq!(restored, arm == Arm::Ecount, "{arm:?}");
            assert_eq!(transmitted > 0, arm == Arm::Ecount, "{arm:?}");
        }
        Ok(())
    }

    #[test]
    fn ten_deadlines_preserve_all_events_and_the_native_frame_state() -> Result<()> {
        let mut coarse = build()?;
        let mut fine = coarse.diagnostic_fork()?;
        let mut fixed = Branch::start(&mut coarse, Arm::C)?;
        let mut sampled = Branch::start(&mut fine, Arm::Cfine)?;
        for b in [240, 0, 40, 190, 60, 200] {
            let frame = image(b)?;
            let (mut a, mut b) = (Vec::new(), Vec::new());
            let left = fixed.step(&mut coarse, &frame, |e| a.push(e.clone()))?;
            let right = sampled.step(&mut fine, &frame, |e| b.push(e.clone()))?;
            assert_eq!(a, b);
            assert_eq!(left, right);
            assert!(coarse.same_replay_state(&fine));
        }
        Ok(())
    }

    #[test]
    fn fine_learning_keeps_both_clocks_and_carries_input_history() -> Result<()> {
        let original = build()?;
        for arm in [Arm::Efine, Arm::Erate, Arm::Elag] {
            let mut m = original.diagnostic_fork()?;
            let mut branch = Branch::start(&mut m, arm)?;
            let frame = image(220)?;
            let (step, metrics) = branch.step(&mut m, &frame, |_| {})?;
            assert_eq!(step.end_us, WINDOW_US);
            assert_eq!(metrics.gate_mean, 1.);
            assert_eq!(step.weight_changes, 0);
            assert!(metrics.movement > 0.);
            let mut copy = m.diagnostic_fork()?;
            let saved = postcard::to_stdvec(&branch)?;
            let mut resumed: Branch = postcard::from_bytes(&saved)?;
            assert_eq!(branch, resumed);
            for b in [0, 180, 95] {
                let frame = image(b)?;
                assert_eq!(
                    branch.step(&mut m, &frame, |_| {})?,
                    resumed.step(&mut copy, &frame, |_| {})?
                );
                assert!(m.same_replay_state(&copy));
                assert_eq!(branch, resumed);
            }
            if arm == Arm::Elag {
                assert!(branch.traces.iter().any(|trace| trace.value() > 0.));
                for (trace, synapse) in branch.traces.iter().zip(m.network().synapses()) {
                    if synapse.is_enabled() && synapse.is_plastic() {
                        assert_eq!(trace.updated_at(), SimTime(4 * WINDOW_US));
                    }
                }
            }
        }
        Ok(())
    }

    #[test]
    fn continuation_restores_traces_chemistry_and_pending_input() -> Result<()> {
        let mut m = build()?;
        let mut branch = Branch::start(&mut m, Arm::G)?;
        let (_, first) = branch.step(&mut m, &image(230)?, |_| {})?;
        assert_eq!(first.changed, [0, 0]);
        let (_, second) = branch.step(&mut m, &image(100)?, |_| {})?;
        assert!(second.changed[0] > 0 && second.gate_mean > 0. && second.gate_mean < 1.);
        let tmp = std::env::temp_dir().join(format!("nerva-branch-test-{}", std::process::id()));
        std::fs::create_dir(&tmp)?;
        let model_path = tmp.join("model.nvm");
        let trace_path = tmp.join("branch.bin");
        m.save_checkpoint(&model_path)?;
        branch.save(&m, &trace_path)?;
        let mut restored = Model::load_checkpoint(&model_path)?;
        assert!(Branch::load(&restored, &trace_path, Arm::E).is_err());
        let mut copy = Branch::load(&restored, &trace_path, Arm::G)?;
        for b in [0, 130, 255] {
            let input = image(b)?;
            assert_eq!(
                branch.step(&mut m, &input, |_| {})?,
                copy.step(&mut restored, &input, |_| {})?
            );
            assert_eq!(branch, copy);
            assert!(m.same_replay_state(&restored));
        }
        assert!(Branch::load(&restored, &trace_path, Arm::G).is_err());
        std::fs::remove_file(trace_path)?;
        std::fs::remove_file(model_path)?;
        std::fs::remove_dir(tmp)?;
        Ok(())
    }
}
