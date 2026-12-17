//! Two symmetric motor copies on a single graph with the published motion pathway.
//! Neither keyboard names nor retinal signs are supplied as training information.
#[allow(dead_code)]
#[path = "../../native/src/graph.rs"]
mod motion;

use motion::{Feature, Pulse};
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::{ArrivalConfirmationConfig, ArrivalConfirmationSite, PairStdp},
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use serde::{Deserialize, Serialize};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Tissue = Simulation<PairStdp>;
const GROUP: usize = 8;
const WINDOW: u64 = 64_000;
const EARLY: u64 = 8_000;

#[derive(Clone, Deserialize)]
#[serde(deny_unknown_fields)]
struct Pair {
    before: Vec<Pulse>,
    after: Vec<Pulse>,
    motor: Option<usize>,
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
    learning: bool,
    linked: bool,
    training: Vec<Pair>,
    probes: Vec<Pair>,
}

struct Pathway {
    features: Vec<Feature>,
    evidence: usize,
    motor: usize,
    sum: usize,
    predictor: usize,
    observations: Vec<SynapseId>,
    first_candidate: u64,
}

fn node(network: &mut Network, position: Position3D, polarity: Polarity) -> Result<()> {
    let neuron = Neuron::new(
        NeuronId(network.neuron_count() as u64),
        position,
        polarity,
        None,
        NeuronConfig {
            threshold: 1.,
            resting_potential: 0.,
            reset_potential: 0.,
            membrane_tau_us: 500.,
            refractory_period_us: 1000,
            ..Default::default()
        },
        SimTime::ZERO,
    )?;
    network.add_neuron(neuron)?;
    Ok(())
}

fn wire(
    net: &mut Network,
    a: usize,
    b: usize,
    w: f32,
    delay: u64,
    plastic: bool,
) -> Result<SynapseId> {
    let edge = SynapseId(net.synapse_count() as u64);
    net.add_synapse(Synapse::new(
        edge,
        NeuronId(a as u64),
        NeuronId(b as u64),
        Weight::new(w)?,
        delay,
        plastic,
    )?)?;
    Ok(edge)
}

fn build() -> Result<(Pathway, Tissue)> {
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
        node(&mut net, p, Polarity::Inhibitory)?;
    }
    let motor = net.neuron_count();
    let sum = motor + 2 * GROUP;
    let predictor = sum + 2;
    for _ in motor..predictor + 2 {
        node(
            &mut net,
            Position3D::new(0.16, 0.10, 0.14),
            Polarity::Excitatory,
        )?;
    }
    // Same geometry, gain and arrival time for direct and mirrored inhibition.
    for (i, event) in features.iter().enumerate() {
        let side = usize::from(event.dx > 0);
        wire(&mut net, evidence + i, sum + side, 1. / 16., 200, false)?;
        wire(&mut net, evidence + i, relay + i, 1.25, 100, false)?;
        wire(&mut net, relay + i, sum + (1 - side), 1. / 16., 100, false)?;
    }
    let mut observations = Vec::new();
    for sign in 0..2 {
        observations.push(wire(
            &mut net,
            sum + sign,
            predictor + sign,
            1.25,
            100,
            false,
        )?);
    }
    let first_candidate = net.synapse_count() as u64;
    let mut sites = Vec::new();
    for (sign, &observation) in observations.iter().enumerate() {
        let mut candidates = Vec::new();
        for input in motor..sum {
            candidates.push(wire(&mut net, input, predictor + sign, 0.02, 100, true)?);
        }
        sites.push(ArrivalConfirmationSite {
            target: NeuronId((predictor + sign) as u64),
            observation,
            candidates,
        });
    }
    let rule = PairStdp::new(&LearningConfig::default()).with_arrival_confirmation(
        ArrivalConfirmationConfig {
            window_us: 12_000,
            potentiation: 0.030,
            depression: 0.022,
            sites,
        },
    )?;
    let sim = GraphBuilder::new(net, rule, RuntimeConfig::default(), 5.).build()?;
    Ok((
        Pathway {
            features,
            evidence,
            motor,
            sum,
            predictor,
            observations,
            first_candidate,
        },
        sim,
    ))
}

#[derive(Default, Debug, Serialize)]
struct Trace {
    copies: Vec<Pulse>,
    early: Vec<Pulse>,
    motion: [usize; 2],
    sensed: Vec<Pulse>,
    delivered: Vec<Pulse>,
    late: Vec<Pulse>,
    // Raw f32 bits preserve the exact local update, including clamping.
    changes: Vec<(u64, u64, u32, u32)>,
}

impl Pathway {
    fn observations(&self, sim: &mut Tissue, enabled: bool) -> Result<()> {
        for &id in &self.observations {
            sim.update_synapse(id, |edge| {
                edge.set_enabled(enabled);
                Ok(())
            })?;
        }
        Ok(())
    }

    fn weights(&self, sim: &Tissue) -> Result<Vec<u32>> {
        (0..4 * GROUP)
            .map(|k| {
                let edge = sim
                    .network()
                    .synapse(SynapseId(self.first_candidate + k as u64))
                    .ok_or("missing contact")?;
                Ok(edge.weight().get().to_bits())
            })
            .collect()
    }

    fn audit(&self, sim: &mut Tissue, base: u64, early: bool, out: &mut Trace) -> Result<()> {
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
                    } else if (self.sum..self.predictor).contains(&i) {
                        out.sensed.push((t, i - self.sum));
                    } else if i >= self.predictor {
                        let row = (t, i - self.predictor);
                        if early {
                            out.early.push(row)
                        } else {
                            out.late.push(row)
                        }
                    }
                }
                ObservationEvent::SynapticArrival {
                    time, synapse_id, ..
                } => {
                    if let Some(i) = self.observations.iter().position(|&id| id == synapse_id) {
                        out.delivered.push((time.0 - base, i));
                    }
                }
                ObservationEvent::WeightChanged {
                    time,
                    synapse_id,
                    old_weight,
                    new_weight,
                } => {
                    let id = synapse_id
                        .0
                        .checked_sub(self.first_candidate)
                        .ok_or("nonplastic change")?;
                    out.changes.push((
                        time.0 - base,
                        id,
                        old_weight.get().to_bits(),
                        new_weight.get().to_bits(),
                    ));
                }
                _ => {}
            }
        }
        Ok(())
    }

    fn read(
        &self,
        sim: &mut Tissue,
        base: u64,
        before: &[Pulse],
        motor: Option<usize>,
    ) -> Result<Trace> {
        sim.schedule_external_input(SimTime(base + 1), NeuronId(0), 1.2)?;
        for &(t, a) in before {
            sim.schedule_external_input(
                SimTime(base + t),
                NeuronId((motion::BEFORE + a) as u64),
                1.125,
            )?;
        }
        if let Some(port) = motor {
            for neuron in 0..GROUP {
                let id = self.motor + GROUP * port + neuron;
                sim.schedule_external_input(SimTime(base + 4_000), NeuronId(id as u64), 1.2)?;
            }
        }
        sim.run_until(SimTime(base + EARLY))?;
        let mut out = Trace::default();
        self.audit(sim, base, true, &mut out)?;
        Ok(out)
    }

    fn advance(&self, sim: &mut Tissue, n: usize, pair: &Pair) -> Result<Trace> {
        pair.check()?;
        let base = WINDOW * n as u64;
        let mut out = self.read(sim, base, &pair.before, pair.motor)?;
        // The second frame enters the scheduler only after prediction has been recorded.
        for &(t, a) in &pair.after {
            sim.schedule_external_input(
                SimTime(base + EARLY + t),
                NeuronId((motion::AFTER + a) as u64),
                1.125,
            )?;
        }
        sim.run_until(SimTime(base + WINDOW))?;
        self.audit(sim, base, false, &mut out)?;
        if sim.next_event_time().is_some() || out.delivered != out.late {
            return Err("incomplete or unconfirmed sensory observation".into());
        }
        Ok(out)
    }

    fn probe(&self, sim: &Tissue, n: usize, pair: &Pair) -> Result<Trace> {
        let mut fork = sim.diagnostic_fork()?;
        fork.freeze_learning();
        self.advance(&mut fork, n, pair)
    }
}

#[derive(Serialize)]
struct Record {
    cells: usize,
    contacts: usize,
    before: Vec<Trace>,
    training: Vec<Trace>,
    probes: Vec<Trace>,
    weights: Vec<u32>,
}

fn run(job: Job) -> Result<Record> {
    if job.training.len() != 16 || job.probes.is_empty() || job.probes.len() > 256 {
        return Err("expected 16 training windows and at most 256 probes".into());
    }
    let (path, mut sim) = build()?;
    let mut record = Record {
        cells: sim.network().neuron_count(),
        contacts: sim.network().synapse_count(),
        before: Vec::new(),
        training: Vec::new(),
        probes: Vec::new(),
        weights: Vec::new(),
    };
    for pair in &job.training[..2] {
        record.before.push(path.probe(&sim, 0, pair)?);
    }
    if !job.linked {
        path.observations(&mut sim, false)?;
    }
    sim.set_learning_enabled(job.learning);
    for (n, pair) in job.training.iter().enumerate() {
        record.training.push(path.advance(&mut sim, n, pair)?);
    }
    sim.freeze_learning();
    if !job.linked {
        path.observations(&mut sim, true)?;
    }
    record.weights = path.weights(&sim)?;
    for pair in &job.probes {
        record
            .probes
            .push(path.probe(&sim, job.training.len(), pair)?);
    }
    Ok(record)
}

fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(job)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn shift(port: usize) -> Pair {
        let line = |x| (0..20).map(|row| (900, row * 32 * 6 + x * 6)).collect();
        Pair {
            before: line(4 + port),
            after: line(5 - port),
            motor: Some(port),
        }
    }

    fn session(learning: bool, linked: bool) -> Result<Record> {
        run(Job {
            learning,
            linked,
            training: (0..16).map(|i| shift(i % 2)).collect(),
            probes: vec![
                shift(0),
                Pair {
                    after: Vec::new(),
                    ..shift(0)
                },
                shift(1),
                Pair {
                    motor: None,
                    ..shift(1)
                },
            ],
        })
    }

    #[test]
    fn response_depends_on_copy_before_later_frame() -> Result<()> {
        let record = session(true, true)?;
        assert!(record.before.iter().all(|t| t.early.is_empty()));
        assert_eq!(record.probes[0].early, vec![(4100, 1)]);
        assert_eq!(record.probes[1].early, record.probes[0].early);
        assert!(record.probes[1].late.is_empty());
        assert_eq!(record.probes[2].early, vec![(4100, 0)]);
        assert!(record.probes[3].early.is_empty());
        assert!(record.probes.iter().all(|t| t.changes.is_empty()));
        assert_eq!(record.training[0].sensed, vec![(12700, 1)]);
        assert!(record.training[0].changes.is_empty());
        assert_eq!(record.training[2].changes.len(), 16);
        Ok(())
    }

    #[test]
    fn acquisition_needs_plasticity_and_sensory_confirmation() -> Result<()> {
        for (learning, linked) in [(false, true), (true, false)] {
            let r = session(learning, linked)?;
            assert!(r.probes.iter().all(|t| t.early.is_empty()));
            assert!(r.training.iter().all(|t| t.late.is_empty() != linked));
            if !learning {
                assert!(r.training.iter().all(|t| t.changes.is_empty()));
            }
        }
        Ok(())
    }

    #[test]
    fn host_refuses_external_labels() {
        let bad = r#"{"before":[],"after":[],"motor":0,"direction":1}"#;
        assert!(serde_json::from_str::<Pair>(bad).is_err());
        assert!(shift(2).check().is_err());
    }
}
