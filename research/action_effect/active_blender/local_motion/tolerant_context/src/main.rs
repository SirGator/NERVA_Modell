//! Native pooled tonic features and independent motor-direction expectations.
#[allow(dead_code)]
#[path = "../../native/src/graph.rs"]
mod motion;
mod rule;

use motion::{Feature, Pulse};
use nerva::{
    config::{NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use rule::{Confirmation, REST, Response, Site};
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
    motor: Option<usize>,
    #[serde(default)]
    tonic_cut: bool,
    #[serde(default)]
    veto_cut: bool,
}

impl Pair {
    fn check(&self) -> Result<()> {
        if self.motor.is_some_and(|id| id > 1) {
            return Err("unavailable copy group".into());
        }
        for packets in [&self.before, &self.after] {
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
    pooled: bool,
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
    veto: usize,
    tonic: usize,
    pool: usize,
    twins: usize,
    observations: [SynapseId; 2],
    veto_outputs: [SynapseId; 4],
    first_context_contact: u64,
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

fn build(mut seed: u64, pooled: bool) -> Result<(Pathway, Tissue)> {
    let original = motion::Native::build(motion::Mode::Intact)?;
    let mut net = original.tissue.network().clone();
    let relay = net.neuron_count();
    let evidence = original.evidence;
    let features = original.features;
    if evidence + features.len() != relay {
        return Err("original evidence population changed".into());
    }
    for k in 0..features.len() {
        let position = net
            .neuron(NeuronId((evidence + k) as u64))
            .ok_or("missing upstream cell")?
            .position();
        node(&mut net, position, Polarity::Inhibitory, 500., 1000)?;
    }
    let motor = net.neuron_count();
    let sum = motor + 2 * GROUP;
    let predictor = sum + 2;
    let veto = predictor + 2;
    let center = Position3D::new(0.16, 0.10, 0.14);
    for _ in motor..veto {
        node(&mut net, center, Polarity::Excitatory, 500., 1000)?;
    }
    for _ in 0..2 {
        node(&mut net, center, Polarity::Inhibitory, 500., 1000)?;
    }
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
    let mut sites = Vec::new();
    for (side, &observation) in observations.iter().enumerate() {
        let target = predictor + side;
        let mut close = Vec::new();
        for port in 0..2 {
            close.push(wire(
                &mut net,
                motor + port * GROUP,
                target,
                1.25,
                CLOSED - 4_000,
                false,
            )?);
        }
        sites.push(Site {
            neuron: target as u64,
            observation: vec![observation],
            close,
            response: Response::PredictMotion,
        });
        for i in motor..sum {
            wire(&mut net, i, target, REST, 700, true)?;
        }
    }
    let mut veto_outputs = [SynapseId(0); 4];
    for port in 0..2 {
        let target = veto + port;
        sites.push(Site {
            neuron: target as u64,
            observation: [
                wire(&mut net, sum, target, 0.02, 100, false)?,
                wire(&mut net, sum + 1, target, 0.02, 100, false)?,
            ]
            .to_vec(),
            close: vec![wire(
                &mut net,
                motor + port * GROUP,
                target,
                1.25,
                CLOSED - 4_000,
                false,
            )?],
            response: Response::PredictStillness,
        });
        for side in 0..2 {
            veto_outputs[2 * port + side] =
                wire(&mut net, target, predictor + side, 1.25, 350, false)?;
        }
    }

    let tonic = net.neuron_count();
    let latch = tonic + motion::ADDRESSES;
    let pool = latch + motion::ADDRESSES;
    let twins = pool + motion::ADDRESSES;
    for (depth, tau, refractory) in [(0.02, 500., 3300), (0.06, 8000., 4000), (0.08, 500., 1000)] {
        for a in 0..motion::ADDRESSES {
            let site = a / motion::CHANNELS;
            let position = Position3D::new(
                0.01 * (site % motion::WIDTH) as f32,
                0.01 * (site / motion::WIDTH) as f32,
                depth,
            );
            node(&mut net, position, Polarity::Excitatory, tau, refractory)?;
        }
    }
    for a in 0..motion::ADDRESSES {
        wire(&mut net, tonic + a, latch + a, 0.72, 100, false)?;
        wire(&mut net, 0, latch + a, 0.74, 3_499, false)?;
        let x = a / motion::CHANNELS % motion::WIDTH;
        let from = a - usize::from(x > 0) * motion::CHANNELS;
        let to = a + usize::from(x + 1 < motion::WIDTH) * motion::CHANNELS;
        for neighbor in (from..=to).step_by(motion::CHANNELS) {
            let mut synapse = Synapse::new(
                SynapseId(net.synapse_count() as u64),
                NeuronId((latch + neighbor) as u64),
                NeuronId((pool + a) as u64),
                Weight::new(1.25)?,
                200,
                false,
            )?;
            synapse.set_enabled(pooled || neighbor == a);
            net.add_synapse(synapse)?;
        }
    }
    for port in 0..2 {
        for a in 0..motion::ADDRESSES {
            let p = net
                .neuron(NeuronId((pool + a) as u64))
                .ok_or("missing tonic pool")?
                .position();
            let position = Position3D::new(p.x + jitter(&mut seed), p.y + jitter(&mut seed), 0.10);
            for polarity in [Polarity::Excitatory, Polarity::Inhibitory] {
                let gate = net.neuron_count();
                node(&mut net, position, polarity, 500., 1000)?;
                wire(&mut net, pool + a, gate, 0.65, 400, false)?;
                wire(&mut net, motor + port * GROUP, gate, 0.65, 100, false)?;
            }
        }
    }
    let first_context_contact = net.synapse_count() as u64;
    for pair in 0..2 * motion::ADDRESSES {
        let target = veto + pair / motion::ADDRESSES;
        wire(&mut net, twins + 2 * pair, target, REST, 250, true)?;
        wire(&mut net, twins + 2 * pair + 1, target, REST, 250, false)?;
    }
    let tissue =
        GraphBuilder::new(net, Confirmation::new(sites), RuntimeConfig::default(), 5.).build()?;
    Ok((
        Pathway {
            features,
            evidence,
            motor,
            sum,
            predictor,
            veto,
            tonic,
            pool,
            twins,
            observations,
            veto_outputs,
            first_context_contact,
        },
        tissue,
    ))
}

#[derive(Default, Debug, Serialize)]
struct Trace {
    copies: Vec<Pulse>,
    early: Vec<Pulse>,
    veto: Vec<Pulse>,
    pooled_cells: usize,
    gates: usize,
    motion: [usize; 2],
    delivered: Vec<Pulse>,
    prior_changes: usize,
    context_changes: usize,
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
                    } else if (self.predictor..self.veto).contains(&i) && t <= EARLY {
                        out.early.push((t, i - self.predictor));
                    } else if (self.veto..self.tonic).contains(&i) && t <= EARLY {
                        out.veto.push((t, i - self.veto));
                    } else if (self.pool..self.twins).contains(&i) {
                        out.pooled_cells += 1;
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
                    time, synapse_id, ..
                } => {
                    if time.0 - base != CLOSED {
                        return Err("update outside native local closure".into());
                    }
                    if synapse_id.0 < self.first_context_contact {
                        out.prior_changes += 1;
                    } else {
                        out.context_changes += 1;
                    }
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
        for &(t, a) in &pair.before {
            sim.schedule_external_input(
                SimTime(base + t),
                NeuronId((motion::BEFORE + a) as u64),
                1.125,
            )?;
            if !pair.tonic_cut {
                sim.schedule_external_input(
                    SimTime(base + t),
                    NeuronId((self.tonic + a) as u64),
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
        if pair.veto_cut {
            for edge in self.veto_outputs {
                sim.update_synapse(edge, |synapse| {
                    synapse.set_enabled(false);
                    Ok(())
                })?;
            }
        }
        sim.run_until(SimTime(base + EARLY))?;
        let mut out = Trace::default();
        self.audit(sim, base, &mut out)?;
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
    let (path, mut sim) = build(job.seed, job.pooled)?;
    let mut record = Record {
        cells: sim.network().neuron_count(),
        contacts: sim.network().synapse_count(),
        training: Vec::new(),
        probes: Vec::new(),
    };
    sim.set_learning_enabled(job.learning);
    for (n, pair) in job.training.iter().enumerate() {
        if pair.veto_cut || pair.tonic_cut {
            return Err("causal interventions are probe-only".into());
        }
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
