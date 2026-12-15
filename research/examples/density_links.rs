//! LR-0081. Preserve LR-0080 event mechanics, including the diagnostic forks.
//! Only physical pulses, graph parameters, gate times and source cuts
//! cross the process boundary. The graph generator has no access to cue identities.
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::{GeometryUpdate, ObservationEvent, Simulation},
};
use serde::Deserialize;
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Tissue = Simulation<PairStdp>;
const BASE: usize = 64;
const WINDOW: u64 = 32000;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Frame {
    probe: bool,
    pulses: Vec<(u64, u64)>,
    cut: Vec<u64>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct Job {
    seed: u64,
    plastic: bool,
    n: usize,
    contacts: usize,
    normalized: bool,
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
    fn select(&mut self, n: usize) -> usize {
        let width = n as u64;
        let ceiling = u64::MAX - u64::MAX % width;
        loop {
            let r = self.next();
            if r < ceiling {
                return (r % width) as usize;
            }
        }
    }
    fn unit(&mut self) -> f32 {
        (self.next() >> 40) as f32 / 16_777_216.
    }
}

// All contacts have the same initial magnitude in the natural arm.
// The matched arm fixes the unsigned initial total separately at each target.
fn weight(k: usize, normalized: bool) -> f32 {
    if normalized {
        (0.065_f32 * 32.) / k as f32
    } else {
        0.065
    }
}

fn degrees(n: usize, contacts: usize, seed: u64) -> Result<Vec<usize>> {
    if !(128..=512).contains(&n) || contacts < 4 * n || contacts > n * (n - 1) {
        return Err("unrealizable or unsupported degree".into());
    }
    let mut order = (0..n).collect::<Vec<_>>();
    let mut degree = vec![contacts / n; n];
    let mut draw = Draw(seed ^ 0x646567726565);
    for j in 0..contacts % n {
        let take = draw.select(n - j);
        order.swap(j, j + take);
        degree[order[j]] += 1;
    }
    Ok(degree)
}

fn build(seed: u64, degree: &[usize], normalized: bool) -> Result<Tissue> {
    let n = degree.len();
    let mut draw = Draw(seed);
    let mut net = Network::new();
    for i in 0..n {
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
    let mut index = 0;
    for (post, &k) in degree.iter().enumerate() {
        let mut candidates = (0..n).filter(|&i| i != post).collect::<Vec<_>>();
        let mut tail =
            Draw((seed ^ 0x7461696c).wrapping_add((post as u64).wrapping_mul(0x9e3779b97f4a7c15)));
        // Always consume 64 draws on the LR-0080 stream, even for sparse targets.
        for slot in 0..BASE.max(k) {
            let rng = if slot < BASE { &mut draw } else { &mut tail };
            let take = rng.select(candidates.len() - slot);
            candidates.swap(slot, slot + take);
            if slot < k {
                net.add_synapse(Synapse::new(
                    SynapseId(index),
                    NeuronId(candidates[slot] as u64),
                    NeuronId(post as u64),
                    Weight::new(weight(k, normalized))?,
                    1500,
                    true,
                )?)?;
                index += 1;
            }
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

fn advance(sim: &mut Tissue, at: u64, f: &Frame) -> Result<Value> {
    let n = sim.network().neuron_count() as u64;
    let mut muted = 0;
    let mut muted_exc = 0;
    let mut weight_sum = 0f64;
    if !f.cut.is_empty() {
        if !f.probe || f.cut.iter().any(|&i| i >= n) {
            return Err("invalid source cut".into());
        }
        let mut update = GeometryUpdate::default();
        for edge in sim
            .network()
            .synapses()
            .filter(|e| f.cut.contains(&e.pre().0))
        {
            if sim.has_pending_arrival(edge.id()) {
                // Skip the whole diagnostic fork. A queued delivery would confound this cut.
                return Ok(json!({"at": at, "pending": true}));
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
        if !(1..WINDOW).contains(&us) || cell >= n {
            return Err("invalid pulse".into());
        }
        sim.schedule_external_input(SimTime(at + us), NeuronId(cell), 1.6)?;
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

pub(crate) fn run_with(
    job: Job,
    mut before_window: impl FnMut(&mut Tissue, u64) -> Result<()>,
) -> Result<Value> {
    let degree = degrees(job.n, job.contacts, job.seed)?;
    let mut sim = build(job.seed, &degree, job.normalized)?;
    let initial = degree
        .iter()
        .map(|&k| weight(k, job.normalized))
        .collect::<Vec<_>>();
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
    let mut previous = None;
    for f in &job.frames {
        if previous != Some(at) {
            before_window(&mut sim, at)?;
            previous = Some(at);
        }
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
        .filter(|e| e.weight().get() != initial[e.post().0 as usize])
        .map(|e| (e.id().0, e.weight().get()))
        .collect::<Vec<_>>();
    Ok(
        json!({"degree":degree, "initial":initial,"src":src,"inh":inh,"events":rows,"sim_us":at,"changed":changed}),
    )
}

fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run_with(job, |_, _| Ok(()))?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::BTreeSet;

    #[test]
    fn exact_budgets_and_simple_graph() -> Result<()> {
        assert!(degrees(128, 128 * 128, 81000).is_err());
        for (n, m) in [(128, 128 * 127), (320, 8192), (192, 192 * 191 / 4)] {
            let d = degrees(n, m, 81000)?;
            let tissue = build(81000, &d, true)?;
            assert_eq!(tissue.network().synapse_count(), m);
            let mut seen = BTreeSet::new();
            for e in tissue.network().synapses() {
                assert_ne!(e.pre(), e.post());
                assert!(seen.insert((e.pre(), e.post())));
                assert!((e.weight().get() * d[e.post().0 as usize] as f32 - 2.08).abs() < 1e-5);
            }
        }
        Ok(())
    }

    #[test]
    fn every_smaller_graph_is_a_prefix_per_target() -> Result<()> {
        let lists = |k| -> Result<Vec<_>> {
            let sim = build(81000, &vec![k; 256], false)?;
            Ok(sim
                .network()
                .synapses()
                .map(|s| s.pre())
                .collect::<Vec<_>>())
        };
        let largest = lists(128)?;
        for k in [4, 8, 16, 32, 64] {
            let sources = lists(k)?;
            for (a, b) in sources.chunks(k).zip(largest.chunks(128)) {
                assert_eq!(a, &b[..k]);
            }
        }
        Ok(())
    }
}
