//! LR-0074. Protocol carries physical voltages, time and switches. Identity,
//! scores, thresholds for acceptance and performance fitting remain external.
#[path = "neural_scaling/measure.rs"]
mod measure;
#[path = "neural_scaling/source.rs"]
mod source;
#[path = "neural_scaling/temporal_access.rs"]
mod temporal_access;

use nerva::{
    compute::CpuCompute,
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    development::{
        relay::RelayGain,
        retina::{AfferentLayout, Change, RetinalProjection},
    },
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    collections::BTreeSet,
    io::{self, Read},
};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const WINDOW: u64 = 24_000;
const ONSET: u64 = 2_500;
const MOTOR: usize = 32;

#[derive(Clone, Copy, Serialize, Deserialize)]
struct Noise(u64);
impl Noise {
    fn draw(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut x = self.0;
        x = (x ^ (x >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        x = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
        x ^ (x >> 31)
    }
    fn unit(&mut self) -> f32 {
        (self.draw() >> 40) as f32 / 16777216.
    }
}

#[derive(Clone, Copy, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Config {
    n: usize,
    degree: usize,
    port: usize,
    width: usize,
    height: usize,
    seed: u64,
    layout_seed: u64,
    layout: AfferentLayout,
    legacy: bool,
    drive: f32,
    weight: f32,
    inhibition: f32,
    delay: u64,
    local: f32,
    span: f32,
    adaptation: f32,
    gain: bool,
    retina: bool,
    tissue: bool,
    consolidate: bool,
    // Anatomical manipulation at fixed total cell count. The first shifted
    // uninstrumented sites receive new initial positions only.
    shift: usize,
    depth: f32,
}
impl Config {
    fn validate(self) -> Result<()> {
        if !(128..=8192).contains(&self.n)
            || self.port == 0
            || self.port + MOTOR > self.n / 2
            || self.degree > 64
            || self.n * self.degree > 262144
            || self.delay > 3000
            || !(0.0..=1.).contains(&self.local)
            || !(0.0..=1.).contains(&self.inhibition)
            || !(0.0..=1.).contains(&self.adaptation)
            || !(0.0..=32.).contains(&self.drive)
            || !(0.01..=1.).contains(&self.weight)
            || !(0.1..=16.).contains(&self.span)
            || self.shift > self.n / 2
            || !(-1.0..=1.).contains(&self.depth)
            || self.legacy && self.port != 128
        {
            return Err("unsupported configuration".into());
        }
        Ok(())
    }
    fn targets(self) -> Vec<NeuronId> {
        (MOTOR..MOTOR + self.port)
            .map(|i| NeuronId(i as u64))
            .collect()
    }
    fn projection(self) -> Result<RetinalProjection> {
        Ok(RetinalProjection::with_layout(
            self.width,
            self.height,
            self.targets(),
            self.layout_seed,
            self.layout,
        )?)
    }
    fn cell(self, i: usize, p: Position3D, polarity: Polarity, time: u64) -> Result<Neuron> {
        let mut params = NeuronConfig {
            threshold: 1.,
            reset_potential: 0.,
            resting_potential: 0.,
            membrane_tau_us: 4000.,
            refractory_period_us: 6000,
            activity_trace_tau_us: 12000.,
            ..Default::default()
        };
        params.intrinsic.threshold_adaptation_gain = self.adaptation;
        params.intrinsic.threshold_adaptation_tau_us = 12000.;
        Ok(Neuron::new(
            NeuronId(i as u64),
            p,
            polarity,
            None,
            params,
            SimTime(time),
        )?)
    }
    fn network(self) -> Result<Network> {
        let mut net = Network::new();
        let mut coordinates = Vec::new();
        for i in 0..self.n {
            let mut rng = Noise(self.seed ^ (i as u64).wrapping_mul(0xe7037ed1a0b428db));
            let center = if i < MOTOR {
                0.8
            } else if i < MOTOR + self.port {
                -0.8
            } else if (self.n / 2..self.n / 2 + self.shift).contains(&i) {
                self.depth
            } else {
                (i % 5) as f32 * 0.4 - 0.8
            };
            let p = Position3D::new(
                (2. * rng.unit() - 1.) * self.span,
                (2. * rng.unit() - 1.) * self.span,
                (center + 0.36 * (rng.unit() - 0.5)) * self.span,
            );
            coordinates.push(p);
            let polarity = if rng.unit() < self.inhibition {
                Polarity::Inhibitory
            } else {
                Polarity::Excitatory
            };
            net.add_neuron(self.cell(i, p, polarity, 0)?)?;
        }
        for i in 0..self.n {
            let mut seen = BTreeSet::from([i]);
            let mut rng = Noise((self.seed ^ 0xad00071).wrapping_add(i as u64));
            let mut delays = Noise((self.seed ^ 0xdee771).wrapping_add(i as u64));
            let dist = |j: usize| {
                let (p, q) = (coordinates[i], coordinates[j]);
                (p.x - q.x).powi(2) + (p.y - q.y).powi(2) + (p.z - q.z).powi(2)
            };
            for e in 0..self.degree {
                let trials = if rng.unit() < self.local { 8 } else { 1 };
                let mut j = i;
                for _ in 0..trials {
                    let mut k = rng.draw() as usize % self.n;
                    while seen.contains(&k) {
                        k = rng.draw() as usize % self.n
                    }
                    if j == i || dist(k) < dist(j) {
                        j = k
                    }
                }
                seen.insert(j);
                let lag = 1000 + delays.draw() % (self.delay + 1);
                net.add_synapse(Synapse::new(
                    SynapseId((i * self.degree + e) as u64),
                    NeuronId(j as u64),
                    NeuronId(i as u64),
                    Weight::new(self.weight)?,
                    lag,
                    true,
                )?)?;
            }
        }
        Ok(net)
    }
}

#[derive(Deserialize, Serialize, Clone)]
#[serde(deny_unknown_fields)]
struct Packet {
    changes: Vec<Change>,
    #[serde(default)]
    compact: Vec<usize>,
}

#[derive(Serialize, Deserialize)]
struct Engine {
    cfg: Config,
    sim: Simulation<PairStdp>,
    eye: RetinalProjection,
    at: u64,
    stress: Vec<u8>,
    rng: Noise,
    born: Vec<(u64, u64)>,
}

fn currents(
    eye: &mut RetinalProjection,
    c: Config,
    p: &Packet,
    t: u64,
) -> Result<(Vec<f32>, usize)> {
    let mut row = vec![0f64; c.port];
    let count = if c.legacy {
        for &id in &p.compact {
            if !(64..192).contains(&id) {
                return Err("invalid legacy endpoint".into());
            }
            row[id - 64] += 1.6;
        }
        p.compact.len()
    } else {
        let pulses = eye.project(&p.changes, SimTime(t))?;
        for &(id, w) in &pulses {
            row[id.0 as usize - MOTOR] += f64::from(w)
        }
        pulses.len()
    };
    Ok((
        row.into_iter()
            .map(|x| (x * f64::from(c.drive)) as f32)
            .collect(),
        count,
    ))
}
impl Engine {
    fn new(cfg: Config) -> Result<Self> {
        cfg.validate()?;
        let rule = LearningConfig {
            enabled: true,
            a_plus: 0.005,
            a_minus: 0.0056,
            tau_plus_us: 2000.,
            tau_minus_us: 2000.,
            stdp_window_us: 3500,
            max_weight: 1.,
            ..Default::default()
        };
        rule.validate()?;
        let sim = nerva::framework::GraphBuilder::new(
            cfg.network()?,
            PairStdp::new(&rule),
            RuntimeConfig::default(),
            5.,
        )
        .build()?;
        let mut engine = Self {
            cfg,
            sim,
            eye: cfg.projection()?,
            at: 0,
            stress: vec![0; cfg.n],
            rng: Noise(cfg.seed ^ 0xab43),
            born: Vec::new(),
        };
        engine.sim = Self::apply_gain(cfg, engine.sim)?;
        Ok(engine)
    }
    fn apply_gain(c: Config, sim: Simulation<PairStdp>) -> Result<Simulation<PairStdp>> {
        if c.gain {
            let gain = RelayGain::new(
                sim.network(),
                -0.4 * f64::from(c.span),
                0.38 * f64::from(c.span),
                0.65,
                1.6,
            )?;
            Ok(sim.with_compute_backend(gain))
        } else {
            Ok(sim)
        }
    }
    fn fork(&self) -> Result<Self> {
        Ok(Self {
            cfg: self.cfg,
            sim: self.sim.diagnostic_fork()?,
            eye: self.eye.clone(),
            at: self.at,
            stress: self.stress.clone(),
            rng: self.rng,
            born: self.born.clone(),
        })
    }
    // Gain has no mutable state. Recreate it from positions and configuration.
    fn save(&self) -> Result<Vec<u8>> {
        let mut copy = self.fork()?;
        if self.cfg.gain {
            copy.sim = copy.sim.with_compute_backend(CpuCompute)
        }
        Ok(postcard::to_stdvec(&copy)?)
    }
    fn resume(data: &[u8]) -> Result<Self> {
        let mut e: Self = postcard::from_bytes(data)?;
        e.cfg.validate()?;
        e.eye.validate_checkpoint(&e.cfg.targets())?;
        e.sim.validate_checkpoint()?;
        if e.sim.network().neuron_count() != e.cfg.n + e.born.len() || e.stress.len() != e.cfg.n {
            return Err("inconsistent census".into());
        }
        e.sim = Self::apply_gain(e.cfg, e.sim)?;
        Ok(e)
    }

    fn step(
        &mut self,
        p: Option<&Packet>,
        motor: Option<usize>,
        learn: bool,
        rest: bool,
    ) -> Result<Value> {
        self.step_timed(p, motor, learn, rest, ONSET, WINDOW)
    }

    fn step_timed(
        &mut self,
        p: Option<&Packet>,
        motor: Option<usize>,
        learn: bool,
        rest: bool,
        onset: u64,
        duration: u64,
    ) -> Result<Value> {
        let t = self.at + onset;
        let c = self.cfg;
        self.sim.set_learning_enabled(learn && c.tissue);
        if let Some(m) = motor {
            if m >= 4 {
                return Err("invalid actuator".into());
            }
            for i in (m..MOTOR).step_by(4) {
                self.sim.schedule_external_input(
                    SimTime(self.at + 1100),
                    NeuronId(i as u64),
                    1.6,
                )?;
            }
        }
        let (row, contacts) = match p {
            Some(p) => currents(&mut self.eye, c, p, t)?,
            None => (vec![0.; c.port], 0),
        };
        for (i, &w) in row.iter().enumerate() {
            if w > 0. {
                self.sim
                    .schedule_external_input(SimTime(t), NeuronId((i + MOTOR) as u64), w)?;
            }
        }
        self.sim.run_until(SimTime(self.at + duration))?;
        let spikes = self
            .sim
            .drain_event_log()
            .into_events()
            .into_iter()
            .filter_map(|e| {
                if let ObservationEvent::SpikeEmitted(s) = e {
                    Some(s)
                } else {
                    None
                }
            })
            .collect::<Vec<_>>();
        self.eye.finish(&spikes, 4000, learn && c.retina);
        if rest && c.retina && c.consolidate {
            self.eye.rest()
        }
        if learn {
            let mut events = vec![0u8; c.n];
            for s in &spikes {
                if let Some(k) = events.get_mut(s.neuron_id.0 as usize) {
                    *k = k.saturating_add(1)
                }
            }
            for (counter, n) in self.stress.iter_mut().zip(events) {
                *counter = if n > 0 { counter.saturating_add(1) } else { 0 };
            }
        }
        let emitted = spikes
            .iter()
            .map(|s| (s.time.0 - self.at, s.neuron_id.0))
            .collect::<Vec<_>>();
        self.at += duration;
        Ok(json!({"spikes":emitted,"currents":row,"contacts":contacts}))
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Action {
    input: Option<usize>,
    motor: Option<usize>,
    #[serde(default)]
    learn: bool,
    #[serde(default)]
    rest: bool,
    #[serde(default)]
    probe: bool,
    lesion: Option<bool>,
    growth: Option<String>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Run {
    config: Config,
    stimuli: Vec<Packet>,
    actions: Vec<Action>,
    checkpoint: Option<usize>,
}

fn apply(e: &mut Engine, a: &Action, stimuli: &[Packet]) -> Result<Value> {
    let p = a
        .input
        .map(|i| stimuli.get(i).ok_or("missing stimulus"))
        .transpose()?;
    if let Some(down) = a.lesion {
        return e.interrupt(down);
    }
    if let Some(strategy) = &a.growth {
        return e.grow(strategy);
    }
    if a.probe {
        e.fork()?.step(p, a.motor, false, false)
    } else {
        e.step(p, a.motor, a.learn, a.rest)
    }
}

fn run(batch: Run) -> Result<Value> {
    let mut e = Engine::new(batch.config)?;
    let start = e.inspect();
    let mut audit = vec![e.audit()?];
    let mut events = Vec::new();
    let mut snapshot = None;
    let mut resumed = None;
    for (i, a) in batch.actions.iter().enumerate() {
        if batch.checkpoint == Some(i) {
            let data = e.save()?;
            resumed = Some(Engine::resume(&data)?);
            snapshot = Some(json!({"bytes":data.len(),"index":i}));
            if let Some(path) = std::env::var_os("NSCRD_SAVE") {
                use std::io::Write;
                std::fs::File::create_new(path)?.write_all(&data)?;
            }
        }
        if a.lesion.is_some() || a.growth.is_some() {
            audit.push(e.audit()?);
        }
        let out = apply(&mut e, a, &batch.stimuli)?;
        if let Some(copy) = &mut resumed
            && apply(copy, a, &batch.stimuli)? != out
        {
            return Err("restored trajectory differs".into());
        }
        events.push(out);
    }
    if let Some(copy) = resumed
        && e.inspect() != copy.inspect()
    {
        return Err("restored state differs".into());
    }
    audit.push(e.audit()?);
    Ok(
        json!({"audit":audit,"initial":start,"end":e.inspect(),"snapshot":snapshot,"events":events,"sim_us":e.at}),
    )
}

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
enum Request {
    Temporal {
        batch: Run,
        lead_us: u64,
    },
    Generate {
        factor: usize,
        scaled: bool,
        seed: u64,
    },
    Meter {
        config: Config,
        stimuli: Vec<Packet>,
    },
    Run {
        batch: Run,
    },
}

fn main() -> Result<()> {
    let mut data = Vec::new();
    io::stdin().read_to_end(&mut data)?;
    let answer = match serde_json::from_slice(&data)? {
        Request::Generate {
            factor,
            scaled,
            seed,
        } => source::generate(factor, scaled, seed)?,
        Request::Meter { config, stimuli } => {
            config.validate()?;
            let mut eye = config.projection()?;
            let rows = stimuli
                .iter()
                .enumerate()
                .map(|(i, p)| currents(&mut eye, config, p, i as u64 + 1).map(|x| x.0))
                .collect::<Result<Vec<_>>>()?;
            json!(rows)
        }
        Request::Run { batch } => run(batch)?,
        Request::Temporal { batch, lead_us } => temporal_access::run(batch, lead_us)?,
    };
    serde_json::to_writer(io::stdout().lock(), &answer)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    pub(super) fn config() -> Config {
        Config {
            n: 256,
            degree: 8,
            port: 64,
            width: 160,
            height: 100,
            seed: 9,
            layout_seed: 1,
            layout: AfferentLayout::RepeatedBranches,
            legacy: false,
            drive: 1.,
            weight: 0.43,
            inhibition: 0.2,
            delay: 0,
            local: 0.5,
            span: 1.,
            adaptation: 0.08,
            gain: false,
            retina: true,
            tissue: true,
            consolidate: true,
            shift: 0,
            depth: 0.,
        }
    }

    #[test]
    fn replay_includes_pending_arrivals_and_afferents() -> Result<()> {
        let mut e = Engine::new(config())?;
        let p: Vec<Packet> = serde_json::from_value(source::generate(1, false, 17)?)?;
        e.step(Some(&p[0]), Some(1), true, false)?;
        e.sim
            .schedule_external_input(SimTime(e.at + 23000), NeuronId(160), 2.)?;
        let mut copy = Engine::resume(&e.save()?)?;
        let a = e.step(Some(&p[1]), None, true, false)?;
        assert_eq!(a, copy.step(Some(&p[1]), None, true, false)?);
        assert!(
            a["spikes"]
                .as_array()
                .unwrap()
                .contains(&json!([23000, 160]))
        );
        assert_eq!(e.save()?, copy.save()?);
        Ok(())
    }

    #[test]
    fn exposure_limits_growth_and_control_resources() -> Result<()> {
        let mut e = Engine::new(config())?;
        assert_eq!(e.inspect()["degree"], json!([8, 8]));
        assert_eq!(e.grow("active")?["candidates"], 0);
        e.stress[19] = 2;
        e.stress[42] = 1;
        for strategy in ["active", "random", "fixed"] {
            let mut fork = e.fork()?;
            let res = fork.grow(strategy)?;
            assert_eq!(res["candidates"], 1);
            if strategy == "active" {
                assert_eq!(res["parents"], json!([19]));
            }
            assert_eq!(fork.inspect()["s"], 257 * 8);
            assert_eq!(fork.inspect()["n"], 257);
            assert!(fork.grow(strategy).is_err());
            let mut restored = Engine::resume(&fork.save()?)?;
            assert_eq!(
                fork.step(None, Some(0), false, false)?,
                restored.step(None, Some(0), false, false)?
            );
        }
        Ok(())
    }

    #[test]
    fn exact_geometry_and_delay_floor() -> Result<()> {
        let mut e = Engine::new(config())?;
        let mut seen = BTreeSet::new();
        for s in e.sim.network().synapses() {
            assert_ne!(s.pre(), s.post());
            assert!(seen.insert((s.pre(), s.post())));
        }
        let floor = e.inspect()["first_path_us"].as_u64().unwrap();
        assert_eq!(floor, 1000);
        let p: Vec<Packet> = serde_json::from_value(source::generate(1, false, 17)?)?;
        let obs = e.step(Some(&p[0]), None, true, false)?;
        assert!(
            obs["spikes"]
                .as_array()
                .unwrap()
                .iter()
                .all(|pair| pair[1].as_u64().unwrap() < 128
                    || pair[0].as_u64().unwrap() >= ONSET + floor)
        );
        Ok(())
    }
}
