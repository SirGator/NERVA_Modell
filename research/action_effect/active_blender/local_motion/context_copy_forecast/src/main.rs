//! Optional, position-generic tonic × confirmed motor-copy conditioning.
mod confirmation;
#[allow(dead_code)]
#[path = "../../native/src/graph.rs"]
mod motion;

use confirmation::{Confirmation, REST};
use motion::{Feature, Pulse};
use nerva::{
    config::{NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use serde::{Deserialize, Serialize};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Tissue = Simulation<Confirmation>;
const GROUP: usize = 8;
const WINDOW: u64 = 64_000;
const EARLY: u64 = 8_000;
const CLOSED: u64 = 17_000;

#[derive(Clone, Deserialize)]
#[serde(deny_unknown_fields)]
struct Pair {
    before: Vec<Pulse>,
    after: Vec<Pulse>,
    tonic: Option<Vec<Pulse>>,
    motor: Option<usize>,
}

impl Pair {
    fn check(&self) -> Result<()> {
        if self.motor.is_some_and(|id| id > 1) {
            return Err("unavailable copy group".into());
        }
        for packets in [
            &self.before,
            &self.after,
            self.tonic.as_ref().unwrap_or(&self.before),
        ] {
            if packets.len() > motion::ADDRESSES * 2
                || packets.windows(2).any(|p| p[0] >= p[1])
                || packets
                    .iter()
                    .any(|&(t, a)| !(1..=3000).contains(&t) || a >= motion::ADDRESSES)
            {
                return Err("expected canonical signed tonic impulses".into());
            }
        }
        Ok(())
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    learning: bool,
    training: Vec<Pair>,
    probes: Vec<Pair>,
}

struct Pathway {
    features: Vec<Feature>,
    evidence: usize,
    motor: usize,
    sum: usize,
    predictor: usize,
    tonic: usize,
    twins: usize,
    observations: [SynapseId; 2],
    first_candidate: u64,
}

fn node(
    network: &mut Network,
    position: Position3D,
    polarity: Polarity,
    tau: f32,
    refractory: u64,
) -> Result<()> {
    let neuron = Neuron::new(
        NeuronId(network.neuron_count() as u64),
        position,
        polarity,
        None,
        NeuronConfig {
            threshold: 1.,
            resting_potential: 0.,
            reset_potential: 0.,
            membrane_tau_us: tau,
            refractory_period_us: refractory,
            ..Default::default()
        },
        SimTime::ZERO,
    )?;
    network.add_neuron(neuron)?;
    Ok(())
}

fn wire(
    net: &mut Network,
    from: usize,
    to: usize,
    weight: f32,
    delay: u64,
    plastic: bool,
) -> Result<SynapseId> {
    let id = SynapseId(net.synapse_count() as u64);
    net.add_synapse(Synapse::new(
        id,
        NeuronId(from as u64),
        NeuronId(to as u64),
        Weight::new(weight)?,
        delay,
        plastic,
    )?)?;
    Ok(id)
}

fn jitter(seed: &mut u64) -> f32 {
    *seed ^= *seed << 13;
    *seed ^= *seed >> 7;
    *seed ^= *seed << 17;
    (((*seed % 1024) as f32 / 1024.) - 0.5) * 0.002
}

fn build(mut seed: u64) -> Result<(Pathway, Tissue)> {
    let original = motion::Native::build(motion::Mode::Intact)?;
    let mut net = original.tissue.network().clone();
    let relay = net.neuron_count();
    let evidence = original.evidence;
    let features = original.features;
    if evidence + features.len() != relay {
        return Err("original evidence population changed".into());
    }
    for k in 0..features.len() {
        let p = net
            .neuron(NeuronId((evidence + k) as u64))
            .ok_or("missing upstream cell")?
            .position();
        node(&mut net, p, Polarity::Inhibitory, 500., 1000)?;
    }
    let motor = net.neuron_count();
    let sum = motor + 2 * GROUP;
    let predictor = sum + 2;
    for _ in motor..predictor + 2 {
        node(
            &mut net,
            Position3D::new(0.16, 0.10, 0.14),
            Polarity::Excitatory,
            500.,
            1000,
        )?;
    }
    // Preserve the published signed motion detector and opposite-polarity veto.
    for (i, event) in features.iter().enumerate() {
        let side = usize::from(event.dx > 0);
        wire(&mut net, evidence + i, sum + side, 1. / 16., 200, false)?;
        wire(&mut net, evidence + i, relay + i, 1.25, 100, false)?;
        wire(&mut net, relay + i, sum + (1 - side), 1. / 16., 100, false)?;
    }
    let observations = [
        wire(&mut net, sum, predictor, 1.25, 100, false)?,
        wire(&mut net, sum + 1, predictor + 1, 1.25, 100, false)?,
    ];
    let mut closures = [[SynapseId(0); 2]; 2];
    for (side, incoming) in closures.iter_mut().enumerate() {
        for (port, id) in incoming.iter_mut().enumerate() {
            *id = wire(
                &mut net,
                motor + port * GROUP,
                predictor + side,
                1.25,
                CLOSED - 4_000,
                false,
            )?;
        }
    }

    let tonic = net.neuron_count();
    let latch = tonic + motion::ADDRESSES;
    let twins = latch + motion::ADDRESSES;
    for depth in [0.02, 0.06] {
        for a in 0..motion::ADDRESSES {
            let site = a / motion::CHANNELS;
            let position = Position3D::new(
                0.01 * (site % motion::WIDTH) as f32,
                0.01 * (site / motion::WIDTH) as f32,
                depth,
            );
            let (tau, refractory) = if depth < 0.04 {
                (500., 3300)
            } else {
                (8000., 4000)
            };
            node(&mut net, position, Polarity::Excitatory, tau, refractory)?;
        }
    }
    for a in 0..motion::ADDRESSES {
        wire(&mut net, tonic + a, latch + a, 0.72, 100, false)?;
        wire(&mut net, 0, latch + a, 0.74, 3_499, false)?;
    }
    for port in 0..2 {
        for a in 0..motion::ADDRESSES {
            let p = net
                .neuron(NeuronId((latch + a) as u64))
                .ok_or("missing tonic latch")?
                .position();
            let position = Position3D::new(p.x + jitter(&mut seed), p.y + jitter(&mut seed), 0.10);
            for polarity in [Polarity::Excitatory, Polarity::Inhibitory] {
                let gate = net.neuron_count();
                node(&mut net, position, polarity, 500., 1000)?;
                wire(&mut net, latch + a, gate, 0.65, 600, false)?;
                wire(&mut net, motor + port * GROUP, gate, 0.65, 100, false)?;
            }
        }
    }
    let first_candidate = net.synapse_count() as u64;
    for pair in 0..2 * motion::ADDRESSES {
        for side in 0..2 {
            wire(
                &mut net,
                twins + 2 * pair,
                predictor + side,
                REST,
                250,
                true,
            )?;
            wire(
                &mut net,
                twins + 2 * pair + 1,
                predictor + side,
                REST,
                250,
                false,
            )?;
        }
    }
    let rule = Confirmation::new(predictor as u64, observations, closures);
    let tissue = GraphBuilder::new(net, rule, RuntimeConfig::default(), 5.).build()?;
    Ok((
        Pathway {
            features,
            evidence,
            motor,
            sum,
            predictor,
            tonic,
            twins,
            observations,
            first_candidate,
        },
        tissue,
    ))
}

#[derive(Default, Debug, Serialize)]
struct Trace {
    copies: Vec<Pulse>,
    early: Vec<Pulse>,
    gates: usize,
    motion: [usize; 2],
    delivered: Vec<Pulse>,
    closure_changes: usize,
    closure_deviations: Vec<(usize, usize, i8)>,
}

impl Pathway {
    fn audit(&self, sim: &mut Tissue, base: u64, out: &mut Trace) -> Result<()> {
        for event in sim.drain_event_log().into_events() {
            match event {
                ObservationEvent::SpikeEmitted(spike) => {
                    let i = spike.neuron_id.0 as usize;
                    let t = spike
                        .time
                        .0
                        .checked_sub(base)
                        .ok_or("unexpected persistent spike")?;
                    if (self.motor..self.sum).contains(&i) {
                        out.copies.push((t, i - self.motor));
                    } else if (self.evidence..self.evidence + self.features.len()).contains(&i) {
                        out.motion[usize::from(self.features[i - self.evidence].dx > 0)] += 1;
                    } else if (self.predictor..self.predictor + 2).contains(&i) && t <= EARLY {
                        out.early.push((t, i - self.predictor));
                    } else if i >= self.twins && (i - self.twins) % 2 == 0 {
                        out.gates += 1;
                    }
                }
                ObservationEvent::SynapticArrival {
                    time, synapse_id, ..
                } => {
                    if let Some(side) = self.observations.iter().position(|&id| id == synapse_id) {
                        out.delivered.push((time.0 - base, side));
                    }
                }
                ObservationEvent::WeightChanged {
                    time,
                    synapse_id,
                    new_weight,
                    ..
                } => {
                    if time.0 - base != CLOSED || synapse_id.0 < self.first_candidate {
                        return Err("update outside timed local closure".into());
                    }
                    let offset = (synapse_id.0 - self.first_candidate) as usize;
                    if offset % 2 != 0 {
                        return Err("fixed inhibitory mirror changed".into());
                    }
                    let deviation = ((new_weight.get() - REST) / confirmation::STEP) as i8;
                    out.closure_deviations
                        .push((offset / 4, offset / 2 % 2, deviation));
                    out.closure_changes += 1;
                }
                _ => {}
            }
        }
        Ok(())
    }

    fn advance(&self, sim: &mut Tissue, n: usize, pair: &Pair) -> Result<Trace> {
        pair.check()?;
        let base = WINDOW * n as u64;
        sim.schedule_external_input(SimTime(base + 1), NeuronId(0), 1.2)?;
        for (origin, packets) in [
            (motion::BEFORE, &pair.before),
            (self.tonic, pair.tonic.as_ref().unwrap_or(&pair.before)),
        ] {
            for &(t, a) in packets {
                sim.schedule_external_input(
                    SimTime(base + t),
                    NeuronId((origin + a) as u64),
                    1.125,
                )?;
            }
        }
        if let Some(port) = pair.motor {
            for member in 0..GROUP {
                let id = self.motor + GROUP * port + member;
                sim.schedule_external_input(SimTime(base + 4_000), NeuronId(id as u64), 1.2)?;
            }
        }
        sim.run_until(SimTime(base + EARLY))?;
        let mut out = Trace::default();
        self.audit(sim, base, &mut out)?;
        // No subsequent retinal frame is scheduled until the forecast finishes.
        for &(t, a) in &pair.after {
            sim.schedule_external_input(
                SimTime(base + EARLY + t),
                NeuronId((motion::AFTER + a) as u64),
                1.125,
            )?;
        }
        sim.run_until(SimTime(base + WINDOW))?;
        self.audit(sim, base, &mut out)?;
        if sim.next_event_time().is_some() {
            return Err("incomplete native window".into());
        }
        out.closure_deviations.sort_unstable();
        Ok(out)
    }
}

#[derive(Serialize)]
struct Record {
    cells: usize,
    contacts: usize,
    training: Vec<Trace>,
    probes: Vec<Trace>,
}

fn run(job: Job) -> Result<Record> {
    if job.seed == 0 || job.training.len() > 64 || job.probes.is_empty() || job.probes.len() > 64 {
        return Err("expected nonzero seed, at most 64 training and 1–64 probe windows".into());
    }
    let (path, mut sim) = build(job.seed)?;
    let mut record = Record {
        cells: sim.network().neuron_count(),
        contacts: sim.network().synapse_count(),
        training: Vec::new(),
        probes: Vec::new(),
    };
    sim.set_learning_enabled(job.learning);
    for (n, pair) in job.training.iter().enumerate() {
        record.training.push(path.advance(&mut sim, n, pair)?);
    }
    sim.freeze_learning();
    for pair in &job.probes {
        let mut fork = sim.diagnostic_fork()?;
        record
            .probes
            .push(path.advance(&mut fork, job.training.len(), pair)?);
    }
    Ok(record)
}

fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(job)?)?;
    Ok(())
}
