//! LR-0082. LR-0080 stimulus-blind graph and probe lifecycle with opt-in local
//! plasticity. The old experiment and its reference output remain immutable.
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, ShortTermConfig, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::{PairStdp, PlasticityRule},
    math::Position3D,
    primitives::Weight,
    runtime::{GeometryUpdate, ObservationEvent, Simulation},
};
use serde::Deserialize;
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Tissue = Simulation<Rule>;
const START: f32 = 0.065;

/// Optional release-independent subtraction on each plastic excitatory arrival.
/// Only the excess over the initial weight is eligible. No access to groups,
/// maps, trial boundaries or statistics. Unmodified default STDP for zero cost.
#[derive(Clone)]
struct Rule {
    pairs: PairStdp,
    cost: f32,
}
impl PlasticityRule for Rule {
    fn accepts(&self, synapse: &Synapse, polarity: Polarity) -> bool {
        self.pairs.accepts(synapse, polarity)
    }
    fn on_pre_arrival(&mut self, edge: &mut Synapse, post: &Neuron, at: SimTime) {
        let w = edge.weight().get();
        if self.cost > 0. && w > START {
            edge.set_weight(Weight::new((w - self.cost).max(START)).expect("bounded weight"))
                .expect("non-negative finite excess");
        }
        self.pairs.on_pre_arrival(edge, post, at);
    }
    fn on_post_spike(&mut self, post: &Neuron, edges: &mut [Synapse], at: SimTime) {
        self.pairs.on_post_spike(post, edges, at);
    }
}

#[derive(Clone, Copy, Deserialize)]
#[serde(deny_unknown_fields)]
struct Settings {
    plus: f32,
    cost: f32,
    depression: bool,
}
const N: usize = 256;
const DEGREE: usize = 64;
const WINDOW: u64 = 32000;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Frame {
    probe: bool,
    pulses: Vec<(u64, u64)>,
    cut: Vec<u64>,
    amplitude: f32,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    plastic: bool,
    settings: Settings,
    frames: Vec<Frame>,
}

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

fn build(seed: u64, settings: Settings) -> Result<Tissue> {
    if !(0.0..=0.1).contains(&settings.cost) || !(0.0..=0.1).contains(&settings.plus) {
        return Err("invalid learning parameters".into());
    }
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
    for post in 0..N {
        let mut candidates = (0..N).filter(|&i| i != post).collect::<Vec<_>>();
        for slot in 0..DEGREE {
            let width = (candidates.len() - slot) as u64;
            let ceiling = u64::MAX - u64::MAX % width;
            let mut r = draw.next();
            while r >= ceiling {
                r = draw.next();
            }
            candidates.swap(slot, slot + (r % width) as usize);
            let mut edge = Synapse::new(
                SynapseId((post * DEGREE + slot) as u64),
                NeuronId(candidates[slot] as u64),
                NeuronId(post as u64),
                Weight::new(START)?,
                1500,
                true,
            )?;
            if settings.depression
                && net.neuron(edge.pre()).unwrap().polarity() == Polarity::Excitatory
            {
                edge.set_short_term(Some(ShortTermConfig {
                    utilization: 1.,
                    facilitation_increment: 0.,
                    recovery_tau_us: 64000.,
                    facilitation_tau_us: 64000.,
                }))?;
            }
            net.add_synapse(edge)?;
        }
    }
    let params = LearningConfig {
        enabled: true,
        a_plus: settings.plus,
        a_minus: 0.041,
        tau_plus_us: 3000.,
        tau_minus_us: 3000.,
        stdp_window_us: 2200,
        max_weight: 0.82,
        ..Default::default()
    };
    Ok(GraphBuilder::new(
        net,
        Rule {
            pairs: PairStdp::try_from_config(&params)?,
            cost: settings.cost,
        },
        RuntimeConfig::default(),
        5.,
    )
    .build()?)
}

fn advance(sim: &mut Tissue, at: u64, f: &Frame) -> Result<Value> {
    let mut muted = 0;
    let mut muted_exc = 0;
    let mut weight_sum = 0f64;
    if !f.cut.is_empty() {
        if !f.probe || f.cut.iter().any(|&i| i >= N as u64) {
            return Err("invalid source cut".into());
        }
        let mut update = GeometryUpdate::default();
        for edge in sim
            .network()
            .synapses()
            .filter(|e| f.cut.contains(&e.pre().0))
        {
            if sim.has_pending_arrival(edge.id()) {
                return Err("pending pulse across cut".into());
            }
            muted += 1;
            muted_exc += usize::from(
                sim.network().neuron(edge.pre()).unwrap().polarity() == Polarity::Excitatory,
            );
            weight_sum += f64::from(edge.weight().get());
            update.enabled.push((edge.id(), false));
        }
        sim.apply_geometry(SimTime(at), update)?;
    }
    for &(us, cell) in &f.pulses {
        if !(1..WINDOW).contains(&us) || cell >= N as u64 {
            return Err("invalid pulse".into());
        }
        sim.schedule_external_input(SimTime(at + us), NeuronId(cell), f.amplitude)?;
    }
    sim.run_until(SimTime(at + WINDOW))?;
    let mut spikes = vec![];
    let mut arrivals = 0;
    let mut changes = 0;
    for event in sim.drain_event_log().into_events() {
        match event {
            ObservationEvent::SpikeEmitted(s) => spikes.push((s.time.0 - at, s.neuron_id.0)),
            ObservationEvent::SynapticArrival { .. } => arrivals += 1,
            ObservationEvent::WeightChanged { .. } => changes += 1,
            _ => {}
        }
    }
    Ok(
        json!({"at":at,"spikes":spikes,"arrivals":arrivals,"changes":changes,
              "muted":muted,"muted_exc":muted_exc,"weight_sum":weight_sum}),
    )
}

fn run(job: Job) -> Result<Value> {
    let mut sim = build(job.seed, job.settings)?;
    sim.set_learning_enabled(job.plastic);
    let src = sim
        .network()
        .synapses()
        .map(|e| e.pre().0)
        .collect::<Vec<_>>();
    let inh = sim
        .network()
        .neurons()
        .filter(|n| n.polarity() == Polarity::Inhibitory)
        .map(|n| n.id().0)
        .collect::<Vec<_>>();
    let mut at = 0;
    let mut rows = vec![];
    for f in &job.frames {
        if f.probe {
            let mut copy = sim.diagnostic_fork()?;
            copy.set_learning_enabled(false);
            rows.push(advance(&mut copy, at, f)?);
        } else {
            rows.push(advance(&mut sim, at, f)?);
            at += WINDOW;
        }
    }
    let changed = sim
        .network()
        .synapses()
        .filter(|e| e.weight().get() != 0.065)
        .map(|e| (e.id().0, e.weight().get()))
        .collect::<Vec<_>>();
    Ok(json!({"src":src,"inh":inh,"events":rows,"sim_us":at,"changed":changed}))
}

fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(job)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::BTreeSet;
    const BASE: Settings = Settings {
        plus: 0.037,
        cost: 0.,
        depression: false,
    };
    #[test]
    fn only_enabled_excitatory_surplus_is_charged() -> Result<()> {
        let cfg = LearningConfig::default();
        let mut rule = Rule {
            pairs: PairStdp::try_from_config(&LearningConfig {
                enabled: true,
                ..cfg
            })?,
            cost: 0.012,
        };
        let sim = build(82000, BASE)?;
        let mut edge = sim.network().synapses().next().unwrap().clone();
        let cell = sim.network().neuron(edge.post()).unwrap();
        assert!(!rule.accepts(&edge, Polarity::Inhibitory));
        assert!(rule.accepts(&edge, Polarity::Excitatory));
        for w in [0.02, START, 0.07, 0.4] {
            edge.set_weight(Weight::new(w)?)?;
            rule.on_pre_arrival(&mut edge, cell, SimTime(1000));
            assert_eq!(edge.weight().get(), w.min((w - 0.012).max(START)));
        }
        Ok(())
    }

    #[test]
    fn recurrent_graph_has_same_indegree_without_loops() -> Result<()> {
        let sim = build(82000, BASE)?;
        let mut pairs = BTreeSet::new();
        let mut counts = [0; N];
        for e in sim.network().synapses() {
            assert_ne!(e.pre(), e.post());
            assert!(pairs.insert((e.pre(), e.post())));
            assert_eq!(e.weight().get(), 0.065);
            counts[e.post().0 as usize] += 1;
        }
        assert_eq!(counts, [DEGREE; N]);
        Ok(())
    }

    #[test]
    fn a_cut_probe_does_not_change_the_next_learning_frame() -> Result<()> {
        let pair = || Frame {
            probe: false,
            amplitude: 1.6,
            pulses: (0..32)
                .map(|i| (if i < 16 { 1000 } else { 3000 }, i))
                .collect(),
            cut: vec![],
        };
        let run_with = |frames| {
            run(Job {
                seed: 82000,
                settings: Settings {
                    cost: 0.012,
                    depression: true,
                    ..BASE
                },
                plastic: true,
                frames,
            })
        };
        let uninterrupted = run_with(vec![pair(), pair()])?;
        let probe = Frame {
            probe: true,
            amplitude: 1.6,
            pulses: vec![(1000, 0)],
            cut: vec![0, 10, 20],
        };
        let branched = run_with(vec![pair(), probe, pair()])?;
        assert_eq!(uninterrupted["events"][1], branched["events"][2]);
        assert_eq!(uninterrupted["changed"], branched["changed"]);
        assert_eq!(uninterrupted["sim_us"], branched["sim_us"]);
        assert!(branched["events"][1]["muted"].as_u64().unwrap() > 0);
        Ok(())
    }
}
