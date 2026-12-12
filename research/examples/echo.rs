//! Generic single-port recall in NERVA. No mapping between ports and keys here.
//! Input after configuration consists of two RGB frame paths and an optional
//! efference copy. In the original calibration protocol the first unaccompanied
//! pair starts irreversible frozen testing. Timed input uses explicit freezing.
#[path = "echo/effect.rs"]
mod effect;
#[path = "echo/lesson.rs"]
mod lesson;
#[path = "echo/pulses.rs"]
mod pulses;
#[path = "echo/retina.rs"]
mod retina;
#[path = "echo/width.rs"]
mod width;
use nerva::io::{ChannelId, ReceptorSignal};
use nerva::transduction::{PoissonSensoryTransducer, SensoryTransducer};
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, NeuronRole, Polarity, SimTime, Synapse, SynapseId},
    development::{ConfirmedGrowthConfig, ConfirmedGrowthDomain},
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use nerva_qemu::{Result, capture::Frame};
use nerva_vm::model::checkpoint;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::io::{self, BufRead, Read, Write};
use std::path::PathBuf;

#[derive(Clone, Copy, Debug, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Arm {
    Plastic,
    FixedField,
    Frozen,
    NoCopy,
    Late,
    Block,
}
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Settings {
    ports: usize,
    arm: Arm,
    #[serde(default = "original_depression")]
    depression: f32,
    #[serde(default)]
    noise_seed: Option<u64>,
    #[serde(default)]
    noise_steps: u64,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Input {
    before: PathBuf,
    after: PathBuf,
    copy: Option<usize>,
}

#[derive(Serialize, Deserialize)]
struct Circuit {
    noise: Option<PoissonSensoryTransducer>,
    sim: Simulation<PairStdp>,
    cfg: Settings,
    testing: bool,
    start: u64,
}

fn original_depression() -> f32 {
    0.04
}

const WINDOW: u64 = 50000;
const COPY: usize = retina::CELLS;
fn id(i: usize) -> NeuronId {
    NeuronId(i as u64)
}

impl Circuit {
    fn new(cfg: Settings) -> Result<Self> {
        Self::with_width(cfg, 0, 0, 300.)
    }

    fn with_width(cfg: Settings, hidden: usize, seed: u64, motor_tau: f32) -> Result<Self> {
        Self::with_inputs(cfg, hidden, seed, motor_tau, false)
    }

    fn with_inputs(
        cfg: Settings,
        hidden: usize,
        seed: u64,
        motor_tau: f32,
        asymmetric: bool,
    ) -> Result<Self> {
        let projection = if asymmetric {
            width::Projection::DirectedCopies
        } else {
            width::Projection::Copies
        };
        Self::with_projection(cfg, hidden, seed, motor_tau, projection)
    }

    fn with_projection(
        cfg: Settings,
        hidden: usize,
        seed: u64,
        motor_tau: f32,
        projection: width::Projection,
    ) -> Result<Self> {
        if !(2..=256).contains(&cfg.ports) {
            return Err("invalid number of ports".into());
        }
        let field = projection == width::Projection::Sensory;
        if (field && (cfg.ports != 2 || !width::field_size(hidden) || motor_tau != 300.))
            || (!field && hidden > 0 && cfg.ports < 3)
            || (!field && hidden > width::CAP)
            || !matches!(motor_tau, 50. | 300.)
        {
            return Err("invalid population or membrane time".into());
        }
        let motor = COPY + cfg.ports;
        let extra = motor + cfg.ports;
        let mut net = Network::new();
        for i in 0..extra + hidden {
            let output = (motor..extra).contains(&i);
            let role = if i < COPY {
                NeuronRole::Sensory
            } else if output {
                NeuronRole::Motor
            } else {
                NeuronRole::Processing
            };
            // Keep the analog readout threshold fixed across field sizes.
            let p = NeuronConfig {
                resting_potential: 0.,
                reset_potential: 0.,
                threshold: if output {
                    if field || hidden > 0 { 65536. } else { 2048. }
                } else {
                    1.
                },
                membrane_tau_us: if output { motor_tau } else { 300. },
                refractory_period_us: 1000,
                ..Default::default()
            };
            net.add_neuron(Neuron::new(
                id(i),
                Position3D::ORIGIN,
                Polarity::Excitatory,
                Some(role),
                p,
                SimTime::ZERO,
            )?)?;
        }
        let mut anchors = Vec::new();
        for i in 0..cfg.ports {
            let edge = SynapseId(i as u64);
            anchors.push(edge);
            net.add_synapse(Synapse::new(
                edge,
                id(COPY + i),
                id(motor + i),
                Weight::new(0.1)?,
                10,
                false,
            )?)?;
        }
        width::connect(&mut net, cfg.ports, hidden, seed, projection)?;
        let rule = PairStdp::new(&LearningConfig {
            max_weight: 1.,
            a_plus: 0.,
            a_minus: 0.,
            ..Default::default()
        });
        let mut sim = Simulation::new(net, rule, RuntimeConfig::default(), 1024.)?
            .with_confirmed_growth(ConfirmedGrowthConfig {
                delays_us: vec![10],
                window_us: 800,
                candidates_per_delay: COPY + hidden,
                potentiation: 0.16,
                depression: cfg.depression,
                domains: vec![ConfirmedGrowthDomain {
                    sources: (0..motor).chain(extra..extra + hidden).map(id).collect(),
                    observations: anchors,
                }],
            })?;
        if matches!(cfg.arm, Arm::Frozen) {
            sim.freeze_learning();
        }
        let noise = cfg.noise_seed.map(PoissonSensoryTransducer::new);
        if noise.is_some() != (cfg.noise_steps > 0) {
            return Err("motor noise requires a seed and an exposure duration".into());
        }
        Ok(Self {
            noise,
            sim,
            cfg,
            testing: false,
            start: 1,
        })
    }

    fn readout(&self, sample: SimTime) -> Result<(Vec<f32>, Option<usize>)> {
        let motor = COPY + self.cfg.ports;
        let mut drive = Vec::new();
        for i in 0..self.cfg.ports {
            // Lazy neuron clocks must all be sampled at the same time.
            let mut cell = self.sim.network().neuron(id(motor + i)).unwrap().clone();
            cell.advance_to(sample)?;
            drive.push(cell.membrane_potential());
        }
        let peak = drive.iter().copied().fold(0., f32::max);
        let mut winners = drive
            .iter()
            .enumerate()
            .filter(|&(_, &v)| v == peak && peak > 0.)
            .map(|(i, _)| i);
        let choice = winners.next().filter(|_| winners.next().is_none());

        Ok((drive, choice))
    }

    /// Independent, equal-rate background transients on the same physical
    /// motor cells. Only their present potentials choose a port. No balancing
    /// by label, no sampling from an externally supplied action sequence.
    fn explore(&mut self) -> Result<Value> {
        self.explore_above(0.)
    }

    fn explore_above(&mut self, floor: f32) -> Result<Value> {
        let start = self.start;
        let noise = self.noise.as_mut().ok_or("missing background source")?;
        let sample = SimTime(start + 10_000);
        let mut impulses = Vec::new();
        for p in 0..self.cfg.ports {
            for (at, value) in [(SimTime(start), 160.), (sample, 0.)] {
                noise.push(ReceptorSignal {
                    at,
                    channel: ChannelId(p as u64),
                    value,
                })?;
            }
        }
        noise.advance_until(sample, &mut impulses)?;
        let mut arrivals = Vec::new();
        for pulse in impulses {
            self.sim.schedule_external_input(
                pulse.at,
                id(COPY + self.cfg.ports + pulse.channel.0 as usize),
                pulse.amplitude,
            )?;
            arrivals.push((pulse.at.0, pulse.channel.0));
        }
        self.sim.run_until(sample)?;
        let (drive, peak) = self.readout(sample)?;
        let choice = peak.filter(|&p| drive[p] > floor);
        Ok(json!({"drive":drive,"choice":choice,"at":sample.0,"arrivals":arrivals}))
    }

    fn load(path: PathBuf) -> Result<Self> {
        Self::load_format(path, *b"NERVA-E2")
    }

    fn load_format(path: PathBuf, magic: [u8; 8]) -> Result<Self> {
        let c: Self = checkpoint::load(path, magic, 1)?;
        c.sim.validate_checkpoint()?;
        let cap = if magic == lesson::FIELD_MAGIC {
            width::FIELD_CAP
        } else {
            width::CAP
        };
        if !(2..=256).contains(&c.cfg.ports)
            || !(COPY + 2 * c.cfg.ports..=COPY + 2 * c.cfg.ports + cap)
                .contains(&c.sim.network().neuron_count())
            || c.start % WINDOW != 1
            || c.sim.current_time().0 >= c.start
            || c.noise.is_some() != c.cfg.noise_seed.is_some()
        {
            return Err("inconsistent echo state".into());
        }
        Ok(c)
    }

    fn step(&mut self, active: &[usize], copy: Option<usize>) -> Result<Value> {
        if copy.is_some_and(|p| p >= self.cfg.ports || self.testing) {
            return Err("bad port or calibration after testing".into());
        }
        if copy.is_none() && !self.testing && self.start / WINDOW >= self.cfg.noise_steps {
            self.testing = true;
            self.sim.freeze_learning();
            if matches!(self.cfg.arm, Arm::Block) {
                let ids: Vec<_> = self
                    .sim
                    .network()
                    .synapses()
                    .filter(|s| s.is_plastic())
                    .map(|s| s.id())
                    .collect();
                self.sim.disable_synapses_and_cancel_arrivals(&ids)?;
            }
        }
        let start = self.start;
        // The motor noise stops at +10 ms. At +42 ms even unit voltage has
        // decayed below f32 range at tau=300 us. The pre-action potential is
        // never used to read the visual response.
        let visual = start + if self.noise.is_some() { 42_000 } else { 0 };
        let old = self.sim.network().synapse_count();
        for &i in active {
            self.sim
                .schedule_external_input(SimTime(visual), id(i), 1.2)?;
        }
        let sample = SimTime(visual + 10);
        self.sim.run_until(sample)?;
        let (drive, choice) = self.readout(sample)?;
        // The sensory response has already been read. The delayed copy is
        // physical feedback for the earlier action, never a desired response.
        if let Some(p) = copy
            && !matches!(self.cfg.arm, Arm::NoCopy)
        {
            let lag = if matches!(self.cfg.arm, Arm::Late) {
                1200
            } else {
                440
            };
            self.sim
                .schedule_external_input(SimTime(visual + lag), id(COPY + p), 1.2)?;
        }
        self.start += WINDOW;
        self.finish(start, active, old, drive, choice)
    }

    fn finish(
        &mut self,
        start: u64,
        active: &[usize],
        old: usize,
        drive: Vec<f32>,
        choice: Option<usize>,
    ) -> Result<Value> {
        self.sim.run_until(SimTime(self.start - 1))?;
        let (mut increase, mut decrease, mut movement) = (0, 0, 0.);
        let mut spikes = Vec::new();
        for event in self.sim.drain_event_log().into_events() {
            match event {
                ObservationEvent::WeightChanged {
                    old_weight,
                    new_weight,
                    ..
                } => {
                    let d = new_weight.get() - old_weight.get();
                    if d > 0. {
                        increase += 1
                    } else if d < 0. {
                        decrease += 1
                    }
                    movement += f64::from(d.abs());
                }
                ObservationEvent::SpikeEmitted(s) => spikes.push((s.time.0, s.neuron_id.0)),
                _ => {}
            }
        }
        let net = self.sim.network();
        let motor = COPY + self.cfg.ports;
        let mut edges = vec![0; self.cfg.ports];
        for s in net.synapses().filter(|s| s.is_plastic() && s.is_enabled()) {
            edges[s.post().0 as usize - motor] += 1;
        }
        if self.testing && (net.synapse_count() != old || movement != 0.) {
            return Err("frozen test changed the circuit".into());
        }
        Ok(
            json!({"start":start,"end":self.start-1,"active":active,"drive":drive,"choice":choice,
            "neurons":net.neuron_count(),"synapses":net.synapse_count(),"formed":net.synapse_count()-old,
            "removed":0,"increase":increase,"decrease":decrease,"movement":movement,"edges":edges,
            "spikes":spikes}),
        )
    }
}

fn main() -> Result<()> {
    let mut lines = io::stdin().lock().lines();
    let mut args = std::env::args_os().skip(1);
    // Paths are local operator options. They do not enter the sensory stream.
    let mut circuit = match args.next() {
        Some(flag) if flag == "--lesson" => return lesson::run(args, lines),
        Some(flag) if flag == "--effect" => return effect::run(args, lines),
        Some(flag) if flag == "--pulses" || flag == "--context" => {
            return pulses::run(args, lines, flag == "--context");
        }
        Some(flag) if flag == "--wide" || flag == "--asymmetric" => {
            let count = args
                .next()
                .ok_or("missing width")?
                .to_str()
                .ok_or("invalid width")?
                .parse()?;
            let seed = args
                .next()
                .ok_or("missing seed")?
                .to_str()
                .ok_or("invalid seed")?
                .parse()?;
            let tau = args
                .next()
                .ok_or("missing motor time")?
                .to_str()
                .ok_or("invalid motor time")?
                .parse()?;
            Circuit::with_inputs(
                serde_json::from_str(&lines.next().ok_or("missing settings")??)?,
                count,
                seed,
                tau,
                flag == "--asymmetric",
            )?
        }
        // Read-only, separate process. No observations or device channel.
        Some(flag) if flag == "--inspect" => {
            let path: PathBuf = args.next().ok_or("missing checkpoint")?.into();
            let mut magic = [0; 8];
            std::fs::File::open(&path)?.read_exact(&mut magic)?;
            let state = if magic == lesson::FIELD_MAGIC {
                Circuit::load_format(path, lesson::FIELD_MAGIC)?
            } else {
                Circuit::load(path)?
            };
            if args.next().is_some() {
                return Err("extra arguments".into());
            }
            let motor = COPY + state.cfg.ports;
            let edges: Vec<_> = state
                .sim
                .network()
                .synapses()
                .filter(|s| s.is_enabled())
                .map(|s| {
                    (
                        s.pre().0,
                        s.post().0 as usize - motor,
                        s.weight().get(),
                        s.is_plastic(),
                        s.delay_us(),
                    )
                })
                .collect();
            serde_json::to_writer(
                io::stdout().lock(),
                &json!({"next":state.start, "edges":edges}),
            )?;
            return Ok(());
        }
        Some(flag) if flag == "--resume" => {
            Circuit::load(args.next().ok_or("missing checkpoint")?.into())?
        }
        Some(flag) if flag == "--new" => Circuit::new(serde_json::from_str(
            &lines.next().ok_or("missing settings")??,
        )?)?,
        None => Circuit::new(serde_json::from_str(
            &lines.next().ok_or("missing settings")??,
        )?)?,
        _ => return Err("expected --new or --resume PATH".into()),
    };
    let save = match args.next() {
        Some(flag) if flag == "--save-at" => Some((
            args.next()
                .ok_or("missing step")?
                .to_str()
                .ok_or("invalid step")?
                .parse::<u64>()?,
            PathBuf::from(args.next().ok_or("missing path")?),
        )),
        None => None,
        _ => return Err("expected --save-at COUNT PATH".into()),
    };
    if args.next().is_some() {
        return Err("extra arguments".into());
    }
    let mut out = io::stdout().lock();
    loop {
        if circuit.start / WINDOW < circuit.cfg.noise_steps && !circuit.testing {
            serde_json::to_writer(&mut out, &circuit.explore()?)?;
            writeln!(out)?;
            out.flush()?;
        }
        let Some(line) = lines.next() else { break };
        let input: Input = serde_json::from_str(&line?)?;
        let active = retina::encode(
            &Frame::read_ppm(&input.before)?,
            &Frame::read_ppm(&input.after)?,
            !matches!(circuit.cfg.arm, Arm::FixedField),
        )?;
        let response = circuit.step(&active, input.copy)?;
        serde_json::to_writer(&mut out, &response)?;
        writeln!(out)?;
        out.flush()?;
        if let Some((count, path)) = &save
            && circuit.start / WINDOW == *count
        {
            checkpoint::save(path, *b"NERVA-E2", 1, &circuit)?;
            break;
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn shifted_changes_and_an_empty_display() -> Result<()> {
        let blank = Frame::new(72, 40, vec![0; 72 * 40 * 3])?;
        let patch = |x: usize| {
            let mut rgb = blank.rgb().to_vec();
            for y in 9..16 {
                for j in x..x + y - 6 {
                    rgb[(72 * y + j) * 3..(72 * y + j + 1) * 3].fill(200);
                }
            }
            Frame::new(72, 40, rgb)
        };
        let a = retina::encode(&blank, &patch(6)?, true)?;
        assert!(!a.is_empty());
        assert_eq!(a, retina::encode(&blank, &patch(39)?, true)?);
        assert!(retina::encode(&blank, &blank, true)?.is_empty());
        assert!(retina::encode(&blank, &Frame::new(8, 8, vec![0; 192])?, true).is_err());
        Ok(())
    }

    #[test]
    fn only_a_time_aligned_plastic_path_recalls_the_exercised_port() -> Result<()> {
        for arm in [
            Arm::Plastic,
            Arm::Block,
            Arm::Frozen,
            Arm::NoCopy,
            Arm::Late,
        ] {
            for target in [0, 2] {
                let mut net = Circuit::new(Settings {
                    ports: 3,
                    arm,
                    depression: original_depression(),
                    noise_seed: None,
                    noise_steps: 0,
                })?;
                let pattern = [4, 41, 134, 808];
                for _ in 0..6 {
                    net.step(&pattern, Some(target))?;
                }
                let row = net.step(&pattern, None)?;
                assert_eq!(
                    row["choice"],
                    if matches!(arm, Arm::Plastic) {
                        json!(target)
                    } else {
                        Value::Null
                    }
                );
                assert_eq!(row["movement"], 0.);
                assert_eq!(net.step(&[], None)?["choice"], Value::Null);
                assert!(net.step(&pattern, Some(0)).is_err());
            }
        }
        Ok(())
    }

    #[test]
    fn spontaneous_drive_continues_across_a_checkpoint_even_after_idle() -> Result<()> {
        let config = Settings {
            ports: 26,
            arm: Arm::Plastic,
            depression: 0.0004,
            noise_seed: Some(121),
            noise_steps: 20,
        };
        let mut a = Circuit::new(config)?;
        let pattern = [2, 10, 26, 54, 625];
        for i in 0..10 {
            let proposal = a.explore()?;
            let copy = proposal["choice"].as_u64().map(|v| v as usize);
            a.step(&pattern, if i == 0 { None } else { copy })?;
        }
        let path = std::env::temp_dir().join(format!("nerva-echo-{}.nvm", std::process::id()));
        checkpoint::save(&path, *b"NERVA-E2", 1, &a)?;
        let mut b = Circuit::load(path.clone())?;
        std::fs::remove_file(path)?;
        for _ in 10..20 {
            let proposal = a.explore()?;
            assert_eq!(proposal, b.explore()?);
            let copy = proposal["choice"].as_u64().map(|v| v as usize);
            assert_eq!(a.step(&pattern, copy)?, b.step(&pattern, copy)?);
        }
        assert_eq!(a.step(&pattern, None)?, b.step(&pattern, None)?);
        assert!(b.testing);
        Ok(())
    }

    #[test]
    fn reject_an_extra_field_in_the_input_stream() {
        let input = json!({"before":"a","after":"b","copy":null,"label":2});
        assert!(serde_json::from_value::<Input>(input).is_err());
    }
}
