//! LR-0073. No glyph, view, outcome or phase label reaches a learning rule.
#[path = "generalization/electrodes.rs"]
mod electrodes;
#[allow(dead_code)]
#[path = "generalization/retina.rs"]
mod legacy;

use nerva::{
    NervousSystem, RegionConfig, SystemConfig,
    config::NeuronConfig,
    core::{NeuronId, SimTime, Spike},
    development::{
        relay::RelayGain,
        retina::{AfferentLayout, Change, Retina, RetinalProjection},
    },
    framework::{Registry, Step, TissuePlan},
    math::Position3D,
    runtime::ObservationEvent,
    system::{GrowthSupply, RadialGrowthConfig},
};
use nerva_qemu::{Result, capture::Frame};
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    collections::BTreeSet,
    io::{self, BufRead, Write},
    num::{NonZeroU8, NonZeroU16, NonZeroUsize},
};

const WINDOW: u64 = 64_000;

#[derive(Clone, Copy, Deserialize)]
#[serde(deny_unknown_fields)]
struct Setup {
    seed: u64,
    width: usize,
    height: usize,
    compact: bool,
    regulated: bool,
    afferent_learning: bool,
    wide: bool,
    #[serde(default)]
    stagger: bool,
    #[serde(default)]
    branches: Option<bool>,
    drive: f32,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Stimulus {
    changes: Vec<Change>,
    compact: Vec<usize>,
}

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
enum Request {
    Encode {
        frames: legacy::Frames,
    },
    Start {
        setup: Setup,
    },
    Step {
        #[serde(default)]
        stimulus: Option<Stimulus>,
        #[serde(default)]
        motor: Option<u8>,
        #[serde(default)]
        noise: Vec<usize>,
        plastic: bool,
    },
    Inspect,
    Interrupt {
        descending: bool,
    },
    Extend,
    Rest {
        consolidate: bool,
    },
}

fn encode(paths: legacy::Frames) -> Result<Value> {
    let a = Frame::read_ppm(&paths[0])?;
    let b = Frame::read_ppm(&paths[1])?;
    if (a.width(), a.height()) != (b.width(), b.height()) {
        return Err("screen dimensions changed".into());
    }
    let mut retina = Retina::new(a.width(), a.height(), a.rgb(), SimTime(0))?;
    let mut replay = retina.clone();
    let changes = retina.expose(b.rgb(), SimTime(1))?;
    replay.replay(&changes, SimTime(1))?;
    if replay.rgb() != b.rgb() {
        return Err("failed lossless receptor replay".into());
    }
    let burst = legacy::Change::read(&paths)?.entire(false);
    let compact = electrodes::receptors(&burst);
    Ok(
        json!({"width":a.width(),"height":a.height(),"burst":burst,"stimulus":{"changes":changes,"compact":compact}}),
    )
}

struct Trial {
    system: NervousSystem,
    retina: RetinalProjection,
    config: Setup,
}

impl Trial {
    fn new(config: Setup) -> Result<Self> {
        if config.compact && config.wide
            || !config.drive.is_finite()
            || !(0. ..=10.).contains(&config.drive)
        {
            return Err("invalid aperture or drive".into());
        }
        let targets = (64..if config.wide { 320 } else { 192 })
            .map(NeuronId)
            .collect();
        let retina = RetinalProjection::with_layout(
            config.width,
            config.height,
            targets,
            config.seed ^ 0x7b20ad5b,
            match config.branches {
                None => AfferentLayout::Independent,
                Some(false) => AfferentLayout::Branches,
                Some(true) => AfferentLayout::RepeatedBranches,
            },
        )?;
        let supply = |x| GrowthSupply {
            center: Position3D::new(x, 0., 0.),
            radius: 7.,
            capacity: 6,
            refill_per_window: 3,
        };
        let mut plan = TissuePlan::new(SystemConfig {
            seed: config.seed,
            fan_in: 16,
            distance_decay_length: 20.,
            ..Default::default()
        })
        .with(Step::RadialGrowth(RadialGrowthConfig {
            min_distance: 0.,
            max_distance: 10.,
            replacements_per_cell: 12,
            max_active_bins: 10,
        }))
        .with(Step::TemporalLead)
        .with(Step::CoactivityProtection {
            windows: NonZeroU16::new(1).unwrap(),
            confirmations: NonZeroU8::new(4).unwrap(),
        })
        .with(Step::EvidenceWeight(0.35))
        .with(Step::Supply(vec![supply(-2.), supply(2.)]));
        // Only initial distributions vary with depth. A single source lottery
        // and a single event queue span all sites, including nonadjacent pairs.
        plan.steps.push(Step::Spawn(
            [-3., -1., 1., 3.]
                .map(|z| {
                    let mut s = RegionConfig::new(128);
                    s.geometry.columns = 8;
                    s.geometry.rows_per_layer = NonZeroUsize::new(8);
                    s.geometry.spacing = 1.;
                    s.geometry.center.z = z;
                    s.geometry.spread = Position3D::new(5., 5., 1.4);
                    s.neurons.base = NeuronConfig {
                        threshold: 1.,
                        reset_potential: 0.,
                        resting_potential: 0.,
                        membrane_tau_us: 4_000.,
                        refractory_period_us: 6_000,
                        activity_trace_tau_us: 12_000.,
                        ..Default::default()
                    };
                    s.neurons.base.intrinsic.threshold_adaptation_gain = 0.08;
                    s.neurons.base.intrinsic.threshold_adaptation_tau_us = 12_000.;
                    s.synapses.weight = 0.36;
                    s.regulation.inhibitory_gain = 1.5;
                    let rate = if z == -1. { 0.005 } else { 0.002 };
                    s.plasticity.learning_rate = rate;
                    s.plasticity.depression_rate = rate * 1.12;
                    s.plasticity.window_us = 3_500;
                    s.plasticity.tau_us = 2_000.;
                    s.plasticity.max_weight = 0.85;
                    s.growth.length = 1.3;
                    s.growth.adaptation = 1.;
                    s
                })
                .to_vec(),
        ));
        let mut registry = Registry::default();
        if config.regulated {
            registry.register("relay-gain-v1", |system| Self::regulate(system, true))?;
            plan.steps.push(Step::Registered("relay-gain-v1".into()));
        }
        Ok(Self {
            system: plan.build(&registry)?,
            retina,
            config,
        })
    }

    fn regulate(
        system: NervousSystem,
        active: bool,
    ) -> std::result::Result<NervousSystem, nerva::system::SystemError> {
        if active {
            let backend = RelayGain::new(system.network(), -0.8, 1.7, 0.65, 1.6)
                .map_err(nerva::system::SystemError::Invalid)?;
            Ok(system.with_compute_backend(backend))
        } else {
            Ok(system)
        }
    }

    fn step(
        &mut self,
        stimulus: Option<Stimulus>,
        motor: Option<u8>,
        noise: Vec<usize>,
        plastic: bool,
    ) -> Result<Value> {
        let start = self.system.completed_until().unwrap_or(SimTime(0)).0;
        if motor.is_some_and(|c| c >= 6)
            || noise
                .iter()
                .any(|&i| i >= self.system.network().neuron_count())
        {
            return Err("electrode out of range".into());
        }
        let mut pulses = Vec::new();
        if let Some(frame) = stimulus {
            if self.config.compact {
                if frame.compact.iter().any(|n| !(64..192).contains(n)) {
                    return Err("invalid electrode".into());
                }
                pulses.extend(frame.compact.into_iter().map(|n| (NeuronId(n as u64), 1.6)));
            } else {
                pulses = self.retina.project(&frame.changes, SimTime(start + 2500))?;
                for (_, v) in &mut pulses {
                    *v *= self.config.drive;
                }
            }
        }
        // Sum only at the physical postsynaptic endpoint, after inhibition and
        // individual contact efficacy. No winner selection in the full arm.
        let mut currents = [0f64; 320];
        for &(id, v) in &pulses {
            currents[id.0 as usize] += f64::from(v);
        }
        let stagger = self.config.stagger;
        let delay = |id: NeuronId| if stagger { (id.0 % 4) * 1000 } else { 0 };
        self.system.set_learning_enabled(plastic);
        for repeat in 0..3 {
            let t = start + 1_100 + 20_000 * repeat;
            if let Some(c) = motor {
                for n in (u64::from(c)..60).step_by(6) {
                    self.system
                        .schedule_external_input(SimTime(t), NeuronId(n), 1.6)?;
                }
            }
            for &id in &noise {
                self.system
                    .schedule_external_input(SimTime(t), NeuronId(id as u64), 1.6)?;
            }
            for (id, &w) in currents.iter().enumerate().filter(|(_, w)| **w > 0.) {
                self.system.schedule_external_input(
                    SimTime(t + 1400 + delay(NeuronId(id as u64))),
                    NeuronId(id as u64),
                    w as f32,
                )?;
            }
        }
        self.system.run_until(SimTime(start + WINDOW))?;
        let spikes: Vec<Spike> = self
            .system
            .drain_event_log()
            .into_events()
            .into_iter()
            .filter_map(|e| match e {
                ObservationEvent::SpikeEmitted(s) => Some(s),
                _ => None,
            })
            .collect();
        self.retina.finish_after(
            &spikes,
            4_000,
            plastic && self.config.afferent_learning,
            delay,
        );
        let observed: Vec<_> = spikes
            .iter()
            .map(|s| (s.time.0 - start, s.neuron_id.0))
            .collect();
        // Instrumentation only. Calibrate a single dose on a separate cohort.
        let mut ranked = currents;
        ranked.select_nth_unstable_by(23, |a, b| b.total_cmp(a));
        Ok(
            json!({"level24":ranked[23],"spikes":observed,"contacts":pulses.len(),"drive":currents.iter().sum::<f64>(),
            "direct":currents.iter().filter(|&&w|w>=1.).count()}),
        )
    }

    fn inspect(&self) -> Value {
        let net = self.system.network();
        let mut hash = 0xcbf29ce484222325u64;
        let mut add = |v: u64| hash = (hash ^ v).wrapping_mul(0x100000001b3);
        let mut down = 0;
        let mut up = 0;
        for n in net.neurons() {
            add(n.id().0);
            add(u64::from(n.position().z.to_bits()));
            add(u64::from(n.polarity().sign().to_bits()));
        }
        for e in net.synapses() {
            for v in [
                e.id().0,
                e.pre().0,
                e.post().0,
                u64::from(e.weight().get().to_bits()),
                u64::from(e.is_enabled()),
            ] {
                add(v);
            }
            if e.is_enabled() {
                let from = net.neuron(e.pre()).unwrap().position().z;
                let to = net.neuron(e.post()).unwrap().position().z;
                down += usize::from(from > 0. && to < 0.);
                up += usize::from(from < 0. && to > 0.);
            }
        }
        let mut afferents = 0;
        for (i, f, s) in self.retina.learned() {
            add(i);
            add(f.to_bits().into());
            add(s.to_bits().into());
            afferents += 1;
        }
        let spent: u64 = self
            .system
            .development_field()
            .unwrap()
            .supplies()
            .iter()
            .map(|s| s.spent)
            .sum();
        json!({"digest":hash,"cells":net.neuron_count(),"edges":net.synapse_count(),
            "afferents":afferents,"up":up,"down":down,"spent":spent})
    }

    // Only the intervention uses the equatorial plane. Match sign and post,
    // then choose the closest remaining weight for each descending contact.
    fn interrupt(&mut self, descending: bool) -> Result<Value> {
        let net = self.system.network();
        let z = |id| net.neuron(id).unwrap().position().z;
        let mut used = BTreeSet::new();
        let mut ids = Vec::new();
        let mut mass = 0.;
        for e in net
            .synapses()
            .filter(|e| e.is_enabled() && z(e.pre()) > 0. && z(e.post()) < 0.)
        {
            let Some(other) = net
                .incoming_synapses(e.post())
                .unwrap()
                .filter(|c| {
                    c.is_enabled()
                        && z(c.pre()) < 0.
                        && !used.contains(&c.id())
                        && net.neuron(c.pre()).unwrap().polarity()
                            == net.neuron(e.pre()).unwrap().polarity()
                })
                .min_by_key(|c| {
                    (
                        (c.weight().get() - e.weight().get()).abs().to_bits(),
                        c.id(),
                    )
                })
            else {
                continue;
            };
            used.insert(other.id());
            let cut = if descending { e } else { other };
            ids.push(cut.id());
            mass += f64::from(cut.weight().get());
        }
        self.system.disable_synapses_and_cancel_arrivals(&ids)?;
        Ok(json!({"cut":ids.len(),"mass":mass}))
    }
}

fn main() -> Result<()> {
    let mut current = None;
    for line in io::stdin().lock().lines() {
        let answer = match serde_json::from_str(&line?)? {
            Request::Encode { frames } => encode(frames)?,
            Request::Start { setup } => {
                let t = Trial::new(setup)?;
                let state = t.inspect();
                current = Some(t);
                state
            }
            request => {
                let t = current.as_mut().ok_or("start a trial first")?;
                match request {
                    Request::Step {
                        stimulus,
                        motor,
                        noise,
                        plastic,
                    } => t.step(stimulus, motor, noise, plastic)?,
                    Request::Inspect => t.inspect(),
                    Request::Interrupt { descending } => t.interrupt(descending)?,
                    Request::Rest { consolidate } => {
                        let report = t.step(None, None, Vec::new(), false)?;
                        if consolidate && t.config.afferent_learning {
                            t.retina.rest();
                        }
                        report
                    }
                    Request::Extend => {
                        if t.system.network().neuron_count() != 512 {
                            return Err("one extension only".into());
                        }
                        let mut site = t.system.regions()[3].config;
                        site.population.size = 64;
                        site.geometry.center.z = 4.5;
                        t.system.spawn_region(site)?;
                        let mut owned = current.take().unwrap();
                        owned.system = Trial::regulate(owned.system, owned.config.regulated)?;
                        let state = owned.inspect();
                        current = Some(owned);
                        state
                    }
                    Request::Start { .. } | Request::Encode { .. } => unreachable!(),
                }
            }
        };
        println!("{answer}");
        io::stdout().flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn setup() -> Setup {
        Setup {
            seed: 777,
            width: 3,
            height: 2,
            compact: false,
            regulated: true,
            afferent_learning: true,
            wide: false,
            stagger: false,
            branches: None,
            drive: 2.,
        }
    }

    fn image() -> Stimulus {
        Stimulus {
            changes: vec![(2, [255, 255, 255])],
            compact: vec![64, 66],
        }
    }

    #[test]
    fn exact_path_and_frozen_control_keep_separate_state() {
        let mut a = Trial::new(setup()).unwrap();
        let mut b = Trial::new(Setup {
            compact: true,
            ..setup()
        })
        .unwrap();
        assert_eq!(a.inspect(), b.inspect());
        let initial = a.inspect();
        let w = a.step(Some(image()), None, vec![], false).unwrap();
        assert_eq!(w["contacts"], 6);
        assert_eq!(a.inspect(), initial);
        assert_eq!(
            b.step(Some(image()), None, vec![], false).unwrap()["contacts"],
            2
        );
        a.step(Some(image()), Some(1), vec![], true).unwrap();
        assert_eq!(a.inspect()["afferents"], 6);
        assert_eq!(b.inspect(), initial);
        assert!(a.step(None, Some(6), vec![], true).is_err());
    }

    #[test]
    fn match_interventions_on_sign_and_target() {
        let mut a = Trial::new(setup()).unwrap();
        let mut b = Trial::new(setup()).unwrap();
        assert_eq!(
            a.interrupt(true).unwrap()["cut"],
            b.interrupt(false).unwrap()["cut"]
        );
        let distribution = |trial: &Trial, descending: bool| {
            let net = trial.system.network();
            let mut lost = vec![];
            for e in net.synapses().filter(|e| !e.is_enabled()) {
                let from = net.neuron(e.pre()).unwrap();
                assert_eq!(from.position().z > 0., descending);
                assert!(net.neuron(e.post()).unwrap().position().z < 0.);
                lost.push((e.post(), from.polarity().sign().to_bits()));
            }
            lost.sort();
            assert!(!lost.is_empty());
            lost
        };
        assert_eq!(distribution(&a, true), distribution(&b, false));
    }
}
