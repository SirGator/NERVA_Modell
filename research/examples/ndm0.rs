//! LR-0085. One stationary tissue, one clock and one set of ongoing local traces.
//! Observation on disposable forks never affects development.
#[path = "ndm0/development.rs"]
mod development;
#[path = "ndm0/lab.rs"]
mod lab;
#[path = "ndm0/senses.rs"]
mod senses;
#[path = "ndm0/stream.rs"]
mod stream;

use development::{Development, Report};
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use senses::{Frame, Retina};
use serde::{Deserialize, Serialize};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Tissue = Simulation<PairStdp>;
const N: usize = 256;
const OUTPUTS: usize = 7;
const BODY: usize = N - 2 * OUTPUTS;
const COPY: usize = BODY + OUTPUTS;
const STEP: u64 = 100_000;
const LABELS: [&str; OUTPUTS] = ["left", "right", "up", "down", "click", "a", "b"];

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "lowercase")]
enum Arm {
    Joint,
    Frozen,
    Shuffle,
    Uncapped,
    Static,
    Quiet,
}

#[derive(Clone, Copy, Serialize, Deserialize)]
struct Draw(u64);
impl Draw {
    fn number(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let x = (self.0 ^ (self.0 >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        let y = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
        y ^ (y >> 31)
    }
    fn unit(&mut self) -> f32 {
        (self.number() >> 40) as f32 / 16777216.
    }
    fn sample(&mut self, n: usize, except: Option<usize>, count: usize) -> Vec<usize> {
        let mut v = (0..n).filter(|i| Some(*i) != except).collect::<Vec<_>>();
        for j in 0..count {
            let at = j + (self.number() % (v.len() - j) as u64) as usize;
            v.swap(j, at);
        }
        v.truncate(count);
        v
    }
}
fn nid(id: usize) -> NeuronId {
    NeuronId(id as u64)
}
fn distance(a: usize, b: usize) -> f32 {
    let dx = (a % 16).abs_diff(b % 16) as f32;
    let dy = (a / 16).abs_diff(b / 16) as f32;
    (dx * dx + dy * dy).sqrt()
}

fn build(seed: u64, arm: Arm) -> Result<Tissue> {
    let mut draw = Draw(seed);
    let mut net = Network::new();
    for i in 0..N {
        let x = (i % 16) as f32 / 15.;
        let y = (i / 16) as f32 / 15.;
        let pos = Position3D::new(x, y, draw.unit());
        let sign = if draw.unit() < 0.20 && i < BODY {
            Polarity::Inhibitory
        } else {
            Polarity::Excitatory
        };
        let motor = (BODY..COPY).contains(&i);
        let mut cfg = NeuronConfig {
            threshold: 1.,
            reset_potential: 0.,
            resting_potential: 0.,
            membrane_tau_us: if motor { 100000. } else { 3500. + 4500. * y },
            refractory_period_us: if motor { 9000 } else { 6000 },
            ..Default::default()
        };
        if motor {
            let drive = 16. + 7. * draw.unit();
            cfg.intrinsic.intrinsic_drive = if arm == Arm::Quiet { 0. } else { drive };
            cfg.intrinsic.threshold_adaptation_gain = 0.09;
            cfg.intrinsic.threshold_adaptation_tau_us = 160000.;
        } else if i < BODY {
            cfg.intrinsic.threshold_adaptation_gain = 0.20 + 0.10 * (1. - y);
            cfg.intrinsic.threshold_adaptation_tau_us = 80000.;
        }
        net.add_neuron(Neuron::new(nid(i), pos, sign, None, cfg, SimTime::ZERO)?)?;
    }
    let mut index = 0;
    let mut add = |pre, post, w, delay, plastic| -> Result<()> {
        net.add_synapse(Synapse::new(
            SynapseId(index),
            nid(pre),
            nid(post),
            Weight::new(w)?,
            delay,
            plastic,
        )?)?;
        index += 1;
        Ok(())
    };
    for post in 0..COPY {
        for pre in draw.sample(BODY, Some(post), 64) {
            let d = distance(pre, post);
            let weight = if post >= BODY {
                0.016
            } else {
                0.024 + 0.37 / (1. + (d / 2.5).powi(4))
            };
            add(pre, post, weight, 1000, post < BODY)?;
        }
    }
    // A peripheral copy of the actuated motor pulse. Endpoints are random
    // and independent of the body and of the seven visual effects.
    for i in COPY..N {
        for post in draw.sample(BODY, None, 16) {
            add(i, post, 1.7, 500, false)?;
        }
    }
    let params = LearningConfig {
        enabled: true,
        a_plus: 0.016,
        a_minus: 0.024,
        tau_plus_us: 3000.,
        tau_minus_us: 3000.,
        stdp_window_us: 750,
        max_weight: 0.44,
        ..Default::default()
    };
    let mut sim = GraphBuilder::new(
        net,
        PairStdp::try_from_config(&params)?,
        RuntimeConfig::default(),
        5.,
    )
    .build()?;
    sim.set_learning_enabled(arm != Arm::Frozen);
    Ok(sim)
}

#[derive(Serialize, Deserialize)]
struct Model {
    sim: Tissue,
    retina: Retina,
    development: Development,
    arm: Arm,
    step: u64,
    // Pending actuation from the previous observation. None initially or after a conflict.
    pending: Option<usize>,
}

fn stimulate(s: &mut Tissue, at: u64, pulses: &[(usize, f32)]) -> Result<()> {
    for &(id, value) in pulses {
        s.schedule_external_input(SimTime(at), nid(id), value)?;
    }
    Ok(())
}

#[derive(Default)]
struct Activity {
    spikes: Vec<(u64, usize)>,
    changes: usize,
    report: Report,
    pixels: usize,
    active: usize,
    action: Option<usize>,
}

impl Model {
    fn new(seed: u64, family: u64, arm: Arm) -> Result<Self> {
        let sim = build(seed, arm)?;
        let development = Development::init(&sim)?;
        Ok(Self {
            sim,
            retina: Retina::new(family),
            development,
            arm,
            step: 0,
            pending: None,
        })
    }

    fn observe(&mut self, frame: Frame) -> Result<Activity> {
        let (pulses, pixels) = self.retina.sense(&frame, self.retina.previous.as_ref())?;
        let at = self.step.checked_mul(STEP).ok_or("time")?;
        let end = at.checked_add(STEP).ok_or("end")?;
        if let Some(action) = self.pending {
            stimulate(&mut self.sim, at + 1, &[(COPY + action, 1.6)])?;
        }
        stimulate(&mut self.sim, at + 2001, &pulses)?;
        self.sim.run_until(SimTime(end))?;
        // run_until only processes real events. Seal the idle tail too so a
        // saved or forked clock denotes the exact sampling boundary.
        if self.sim.current_time().0 < end {
            self.sim.apply_geometry(SimTime(end), Default::default())?;
        }
        let mut tick = Activity {
            pixels,
            ..Default::default()
        };
        let mut seen = [false; N];
        // Last impulse wins within a peripheral polling interval. Co-timed
        // competing impulses cancel. There is no action in a silent interval.
        let mut most_recent = 0;
        for event in self.sim.drain_event_log().into_events() {
            match event {
                ObservationEvent::SpikeEmitted(e) => {
                    let id = e.neuron_id.0 as usize;
                    seen[id] = true;
                    tick.spikes.push((e.time.0 - at, id));
                    if (BODY..COPY).contains(&id) {
                        tick.action = if most_recent == e.time.0 {
                            None
                        } else {
                            Some(id - BODY)
                        };
                        most_recent = e.time.0;
                    }
                }
                ObservationEvent::WeightChanged { .. } => tick.changes += 1,
                _ => {}
            }
        }
        tick.active = seen.iter().filter(|&&b| b).count();
        self.step += 1;
        self.retina.previous = Some(frame);
        self.pending = tick.action;
        if self.arm != Arm::Frozen {
            tick.report =
                self.development
                    .advance(&mut self.sim, &tick.spikes, self.step, self.arm)?;
        }
        Ok(tick)
    }
}

fn main() -> Result<()> {
    let args = std::env::args().skip(1).collect::<Vec<_>>();
    if args.is_empty() {
        lab::run()
    } else {
        stream::run(&args)
    }
}
