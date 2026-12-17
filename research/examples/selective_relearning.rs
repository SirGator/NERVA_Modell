//! LR-0090-G. The original recurrent graph with a synapse-local LTD intervention.
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::{PairStdp, PlasticityRule},
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use serde::Deserialize;
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const N: usize = 256;
const DEGREE: usize = 64;
const WINDOW: u64 = 32_000;
const INITIAL_WEIGHT: f32 = 0.065;
const MAXIMUM_WEIGHT: f32 = 0.82;
const INTERVENTION_US: u64 = 2_560_000;

#[derive(Clone, Copy, PartialEq, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Arm {
    Baseline,
    Weighted,
    Uniform,
    Frozen,
}

#[derive(Clone)]
struct LocalLtd {
    pair: PairStdp,
    arm: Arm,
    extra_events: usize,
    extra_depression: f64,
}

fn extra_ltd(arm: Arm, before: f32, after: f32) -> f32 {
    if after >= before {
        return after;
    }
    let factor = match arm {
        Arm::Weighted => {
            2. * ((before - INITIAL_WEIGHT) / (MAXIMUM_WEIGHT - INITIAL_WEIGHT)).clamp(0., 1.)
        }
        Arm::Uniform => 1.,
        Arm::Baseline | Arm::Frozen => 0.,
    };
    (after - (before - after) * factor).max(0.)
}

impl PlasticityRule for LocalLtd {
    fn accepts(&self, synapse: &Synapse, polarity: Polarity) -> bool {
        self.pair.accepts(synapse, polarity)
    }

    fn on_pre_arrival(&mut self, synapse: &mut Synapse, post: &Neuron, time: SimTime) {
        let before = synapse.weight().get();
        self.pair.on_pre_arrival(synapse, post, time);
        if time.0 < INTERVENTION_US {
            return;
        }
        let after = synapse.weight().get();
        let next = extra_ltd(self.arm, before, after);
        if next < after {
            synapse
                .set_weight(Weight::new(next).expect("bounded LTD"))
                .expect("nonnegative LTD");
            self.extra_events += 1;
            self.extra_depression += f64::from(after) - f64::from(next);
        }
    }

    fn on_post_spike(&mut self, neuron: &Neuron, incoming: &mut [Synapse], time: SimTime) {
        self.pair.on_post_spike(neuron, incoming, time);
    }

    fn on_learning_disabled(&mut self) {
        self.pair.on_learning_disabled();
    }
}

type Tissue = Simulation<LocalLtd>;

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
    arm: Arm,
    frames: Vec<Frame>,
}

// Preserve the private D graph generator's order and random draws. The
// runner compares the resulting baseline to the original native executable.
struct Draw(u64);

impl Draw {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let x = self.0;
        let y = (x ^ (x >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        let z = (y ^ (y >> 27)).wrapping_mul(0x94d049bb133111eb);
        z ^ (z >> 31)
    }

    fn unit(&mut self) -> f32 {
        (self.next() >> 40) as f32 / 16_777_216.
    }
}

fn build(seed: u64, arm: Arm) -> Result<Tissue> {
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
            net.add_synapse(Synapse::new(
                SynapseId((post * DEGREE + slot) as u64),
                NeuronId(candidates[slot] as u64),
                NeuronId(post as u64),
                Weight::new(INITIAL_WEIGHT)?,
                1500,
                true,
            )?)?;
        }
    }
    let pair = PairStdp::try_from_config(&LearningConfig {
        enabled: true,
        a_plus: 0.037,
        a_minus: 0.041,
        tau_plus_us: 3000.,
        tau_minus_us: 3000.,
        stdp_window_us: 2200,
        max_weight: MAXIMUM_WEIGHT,
        ..Default::default()
    })?;
    let rule = LocalLtd {
        pair,
        arm,
        extra_events: 0,
        extra_depression: 0.,
    };
    Ok(GraphBuilder::new(net, rule, RuntimeConfig::default(), 5.).build()?)
}

fn advance(sim: &mut Tissue, at: u64, frame: &Frame) -> Result<Value> {
    if !frame.cut.is_empty() {
        return Err("selective relearning uses no source cuts".into());
    }
    for &(us, cell) in &frame.pulses {
        if !(1..WINDOW).contains(&us) || cell >= N as u64 {
            return Err("invalid pulse".into());
        }
        sim.schedule_external_input(SimTime(at + us), NeuronId(cell), 1.6)?;
    }
    sim.run_until(SimTime(at + WINDOW))?;
    let mut spikes = Vec::new();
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
    Ok(json!({
        "at": at, "spikes": spikes, "arrivals": arrivals, "changes": changes,
        "muted": 0, "muted_exc": 0, "weight_sum": 0.
    }))
}

fn weights(sim: &Tissue) -> Vec<(u64, f32)> {
    sim.network()
        .synapses()
        .filter(|edge| edge.weight().get() != INITIAL_WEIGHT)
        .map(|edge| (edge.id().0, edge.weight().get()))
        .collect()
}

fn run(job: Job) -> Result<Value> {
    let mut sim = build(job.seed, job.arm)?;
    sim.set_learning_enabled(true);
    let src = sim
        .network()
        .synapses()
        .map(|edge| edge.pre().0)
        .collect::<Vec<_>>();
    let inh = sim
        .network()
        .neurons()
        .filter(|cell| cell.polarity() == Polarity::Inhibitory)
        .map(|cell| cell.id().0)
        .collect::<Vec<_>>();
    let mut at = 0;
    let mut events = Vec::new();
    let mut telemetry = Vec::new();
    let mut before = None;
    for frame in &job.frames {
        if at == INTERVENTION_US && before.is_none() {
            before = Some(weights(&sim));
        }
        if job.arm == Arm::Frozen && at == INTERVENTION_US {
            sim.set_learning_enabled(false);
        }
        if frame.probe {
            let mut copy = sim.diagnostic_fork()?;
            copy.set_learning_enabled(false);
            events.push(advance(&mut copy, at, frame)?);
        } else {
            events.push(advance(&mut sim, at, frame)?);
            at += WINDOW;
        }
        let rule = sim.plasticity_rule();
        telemetry.push((rule.extra_events, rule.extra_depression));
    }
    let changed = weights(&sim);
    let enabled = sim
        .network()
        .synapses()
        .filter(|edge| edge.is_enabled())
        .count();
    let positive = sim
        .network()
        .synapses()
        .filter(|edge| edge.is_enabled() && edge.weight().get() > 0.)
        .count();
    Ok(json!({
        "src": src, "inh": inh, "events": events, "sim_us": at, "changed": changed,
        "enabled": enabled, "positive": positive, "extra_ltd": telemetry,
        "before": before.ok_or("no intervention boundary")?
    }))
}

fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(job)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn extra_ltd_keeps_ltp_and_unmodified_low_weight_updates() {
        assert_eq!(extra_ltd(Arm::Weighted, 0.2, 0.3), 0.3);
        assert_eq!(extra_ltd(Arm::Weighted, 0.02, 0.01), 0.01);
        assert_eq!(extra_ltd(Arm::Baseline, 0.2, 0.1), 0.1);
    }

    #[test]
    fn mature_contacts_receive_more_ltd_without_negative_weights() {
        assert!(extra_ltd(Arm::Weighted, 0.8, 0.7) < extra_ltd(Arm::Uniform, 0.8, 0.7));
        assert_eq!(extra_ltd(Arm::Uniform, 0.5, 0.4), 0.4 - (0.5 - 0.4));
        assert_eq!(extra_ltd(Arm::Weighted, 0.8, 0.1), 0.);
    }
}
