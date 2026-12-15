//! LR-0083. Run physical pulse trains on the unmodified LR-0080 source lists.
//! No stimulus identity, scoring window or success flag enters this process.
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::{
        GraphBuilder,
        aesm::{Aesm, AesmConfig, Conduction},
    },
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::{GeometryUpdate, ObservationEvent, Simulation},
};
use serde::Deserialize;
use serde_json::{Value, json};
type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const WINDOW: u64 = 32000;
const N: usize = 256;
const DEGREE: usize = 64;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Frame {
    probe: bool,
    pulses: Vec<(u64, u64)>,
    cut: Vec<u64>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    plastic: bool,
    frames: Vec<Frame>,
}
#[derive(Clone, Copy, PartialEq, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Policy {
    Fixed,
    Ledger,
    Adaptive,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Experiment {
    job: Job,
    src: Vec<u64>,
    spread: u64,
    policy: Policy,
}

// Same position/polarity stream as examples/link_learning.rs. The independent
// clock stream never resamples an endpoint, cell sign or initial weight.
struct Draw(u64);
impl Draw {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let x = (self.0 ^ (self.0 >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        let y = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
        y ^ (y >> 31)
    }
    fn unit(&mut self) -> f32 {
        (self.next() >> 40) as f32 / 16_777_216.
    }
}

fn build(seed: u64, sources: &[u64], spread: u64) -> Result<Simulation<PairStdp>> {
    let mut draw = Draw(seed);
    let mut net = Network::new();
    for i in 0..N {
        let p = Position3D::new(draw.unit(), draw.unit(), draw.unit());
        let sign = if draw.unit() < 0.2 {
            Polarity::Inhibitory
        } else {
            Polarity::Excitatory
        };
        let cfg = NeuronConfig {
            threshold: 1.,
            reset_potential: 0.,
            resting_potential: 0.,
            membrane_tau_us: 4000.,
            refractory_period_us: 6000,
            ..Default::default()
        };
        net.add_neuron(Neuron::new(
            NeuronId(i as u64),
            p,
            sign,
            None,
            cfg,
            SimTime::ZERO,
        )?)?;
    }
    if sources.len() != N * DEGREE || spread > 500 {
        return Err("unsupported projection or conduction range".into());
    }
    let mut clock = Draw(seed ^ 0x83000000);
    for (post, row) in sources.as_chunks::<DEGREE>().0.iter().enumerate() {
        let mut used = [false; N];
        used[post] = true;
        for (k, &pre) in row.iter().enumerate() {
            if pre >= N as u64 || used[pre as usize] {
                return Err("invalid LR-0080 contact".into());
            }
            used[pre as usize] = true;
            let delay = 1500 - spread + clock.next() % (spread * 2 + 1);
            net.add_synapse(Synapse::new(
                SynapseId((post * DEGREE + k) as u64),
                NeuronId(pre),
                NeuronId(post as u64),
                Weight::new(0.065)?,
                delay,
                true,
            )?)?;
        }
    }
    let params = LearningConfig {
        enabled: true,
        a_plus: 0.037,
        a_minus: 0.041,
        tau_plus_us: 3000.,
        tau_minus_us: 3000.,
        stdp_window_us: 2200,
        max_weight: 0.82,
        ..Default::default()
    };
    Ok(GraphBuilder::new(
        net,
        PairStdp::try_from_config(&params)?,
        RuntimeConfig::default(),
        5.,
    )
    .build()?)
}

enum Engine {
    Direct(Box<Simulation<PairStdp>>),
    Local(Box<Aesm>),
}
impl Engine {
    fn graph(&self) -> &Network {
        match self {
            Self::Direct(x) => x.network(),
            Self::Local(x) => x.network(),
        }
    }
    fn observe(&mut self, frame: &Frame, at: u64) -> Result<(Value, u64)> {
        let mut muted = vec![];
        let mut exc = 0;
        let mut weight = 0f64;
        if !frame.cut.is_empty() {
            if !frame.probe || frame.cut.iter().any(|&i| i >= N as u64) {
                return Err("invalid source cut".into());
            }
            let net = self.graph();
            for e in net.synapses().filter(|e| frame.cut.contains(&e.pre().0)) {
                muted.push(e.id());
                exc += usize::from(net.neuron(e.pre()).unwrap().polarity() == Polarity::Excitatory);
                weight += f64::from(e.weight().get());
            }
        }
        let mut input = vec![];
        for &(us, cell) in &frame.pulses {
            if !(1..WINDOW).contains(&us) || cell >= N as u64 {
                return Err("invalid stimulus".into());
            }
            input.push((SimTime(at + us), NeuronId(cell), 1.6));
        }
        let until = SimTime(at + WINDOW);
        let mut adjustments = 0;
        let events = match self {
            Self::Direct(sim) => {
                let mut copy;
                let branch = if frame.probe {
                    copy = sim.diagnostic_fork()?;
                    copy.set_learning_enabled(false);
                    &mut copy
                } else {
                    sim.as_mut()
                };
                if !muted.is_empty() {
                    let mut change = GeometryUpdate::default();
                    for &id in &muted {
                        if branch.has_pending_arrival(id) {
                            return Err("pending pulse across cut".into());
                        }
                        change.enabled.push((id, false));
                    }
                    branch.apply_geometry(SimTime(at), change)?;
                }
                for (time, id, v) in input {
                    branch.schedule_external_input(time, id, v)?;
                }
                branch.run_until(until)?;
                branch.drain_event_log().into_events()
            }
            Self::Local(sys) => {
                let report = if frame.probe {
                    sys.probe(until, input, &muted)?
                } else {
                    for (time, id, v) in input {
                        sys.schedule_external_input(time, id, v)?;
                    }
                    sys.run_window(until, true)?
                };
                adjustments = report.stats.delay_changes;
                report.events
            }
        };
        let mut spikes = vec![];
        let mut arrivals = 0;
        let mut changes = 0;
        for event in events {
            match event {
                ObservationEvent::SpikeEmitted(s) => spikes.push((s.time.0 - at, s.neuron_id.0)),
                ObservationEvent::SynapticArrival { .. } => arrivals += 1,
                ObservationEvent::WeightChanged { .. } => changes += 1,
                _ => {}
            }
        }
        if frame.probe && (changes != 0 || adjustments != 0) {
            return Err("probe learned".into());
        }
        Ok((
            json!({"at":at,"spikes":spikes,"arrivals":arrivals,"changes":changes,
             "muted":muted.len(),"muted_exc":exc,"weight_sum":weight}),
            adjustments,
        ))
    }
}
fn run(e: Experiment) -> Result<Value> {
    let j = e.job;
    let mut sim = build(j.seed, &e.src, e.spread)?;
    let inh = sim
        .network()
        .neurons()
        .filter(|n| n.polarity() == Polarity::Inhibitory)
        .map(|n| n.id().0)
        .collect::<Vec<_>>();
    let mut engine = if e.policy == Policy::Fixed {
        sim.set_learning_enabled(j.plastic);
        Engine::Direct(Box::new(sim))
    } else {
        let conduction = (e.policy == Policy::Adaptive).then_some(Conduction {
            min_us: 1200,
            max_us: 1800,
            step_us: 25,
            window_us: 800,
            confirmations: 1,
        });
        Engine::Local(Box::new(Aesm::new(
            sim,
            AesmConfig {
                conduction,
                weight_plasticity: j.plastic,
                ..Default::default()
            },
        )?))
    };
    let initial = engine
        .graph()
        .synapses()
        .map(|x| x.delay_us())
        .collect::<Vec<_>>();
    let mut at = 0;
    let mut rows = vec![];
    let mut changes = vec![];
    for frame in j.frames {
        let (value, adjustments) = engine.observe(&frame, at)?;
        rows.push(value);
        if !frame.probe {
            at += WINDOW;
            changes.push(adjustments);
        }
    }
    let net = engine.graph();
    let changed = net
        .synapses()
        .filter(|x| x.weight().get() != 0.065)
        .map(|x| (x.id().0, x.weight().get()))
        .collect::<Vec<_>>();
    let timing = net
        .synapses()
        .filter(|x| x.delay_us() != initial[x.id().0 as usize])
        .map(|x| (x.id().0, x.delay_us()))
        .collect::<Vec<_>>();
    let baseline = json!({"src":e.src,"inh":inh,"events":rows,"sim_us":at,"changed":changed});
    Ok(json!({"reference":baseline,"delays":initial,"timing":timing,"adjustments":changes}))
}
fn main() -> Result<()> {
    let request = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(request)?)?;
    Ok(())
}
