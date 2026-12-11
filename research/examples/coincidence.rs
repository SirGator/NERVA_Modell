//! One isolated STDP presentation. The caller retains only synaptic weights
//! between observations. There are no task labels or proof results here.
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::Simulation,
};
use serde::Deserialize;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Presentation {
    predicted: Vec<u16>,
    observed: u16,
    weights: Vec<f32>,
    frozen: bool,
}

fn circuit(weights: &[f32], threshold: f32, frozen: bool) -> Result<Simulation<PairStdp>> {
    let mut net = Network::new();
    for (i, weight) in weights.iter().copied().enumerate() {
        let pre = 2 * i as u64;
        for id in [pre, pre + 1] {
            net.add_neuron(Neuron::new(
                NeuronId(id),
                Position3D::ORIGIN,
                Polarity::Excitatory,
                None,
                NeuronConfig {
                    resting_potential: 0.0,
                    reset_potential: 0.0,
                    threshold: if id == pre { 1.0 } else { threshold },
                    membrane_tau_us: 300.0,
                    refractory_period_us: 1000,
                    ..Default::default()
                },
                SimTime::ZERO,
            )?)?;
        }
        // A single synapse cannot cause a postsynaptic spike by itself.
        net.add_synapse(Synapse::new(
            SynapseId(i as u64),
            NeuronId(pre),
            NeuronId(pre + 1),
            Weight::new(weight)?,
            1,
            true,
        )?)?;
    }
    let rule = PairStdp::new(&LearningConfig {
        enabled: !frozen,
        a_plus: 0.01,
        a_minus: 0.0,
        stdp_window_us: 30,
        ..Default::default()
    });
    Ok(Simulation::new(
        net,
        rule,
        RuntimeConfig::default(),
        1024.0,
    )?)
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Recall {
    weights: Vec<f32>,
    // The full-history reference is the final weight. The reference
    // from the previous observation must stay subthreshold.
    previous: f32,
}

fn recall(mut cue: Recall) -> Result<Vec<usize>> {
    let n = cue.weights.len();
    if !(2..=16384).contains(&n) || cue.weights.iter().any(|w| !(0.0..0.87).contains(w)) {
        return Err("invalid memory".into());
    }
    let full = cue.weights[n - 1];
    if !(0.0..full).contains(&cue.previous) {
        return Err("no gain in reference synapse".into());
    }
    let threshold = (cue.previous + full) / 2.0;
    cue.weights.push(cue.previous);
    let mut sim = circuit(&cue.weights, threshold, true)?;
    // Only the presynaptic cells are stimulated in the read-only fork.
    for i in 0..=n {
        sim.schedule_external_input(SimTime(1), NeuronId(2 * i as u64), 1.2)?;
    }
    sim.run_until(SimTime(3))?;
    let fired = |i: usize| {
        sim.network()
            .neuron(NeuronId(2 * i as u64 + 1))
            .expect("fixed readout")
            .last_spike()
            .is_some()
    };
    if !fired(n - 1) || fired(n) {
        return Err("readout failed its two reference probes".into());
    }
    Ok((0..n - 1).filter(|&i| fired(i)).collect())
}

fn present(mut row: Presentation) -> Result<Vec<f32>> {
    // The last pair copies the input to measure the response to a perfect
    // coincidence. No hypothesis is compared to the observation in code.
    row.predicted.push(row.observed);
    let len = row.predicted.len();
    if len != row.weights.len()
        || !(2..=16384).contains(&len)
        || row.weights.iter().any(|w| !(0.0..0.85).contains(w))
    {
        return Err("invalid or saturated memory".into());
    }
    let mut sim = circuit(&row.weights, 1.0, row.frozen)?;
    let slot = |value: u16| 100 * u64::from(value) + 1;
    let post = slot(row.observed) + 10;
    let mut until = post;
    for (i, prediction) in row.predicted.into_iter().enumerate() {
        let pre = 2 * i as u64;
        let time = slot(prediction);
        sim.schedule_external_input(SimTime(time), NeuronId(pre), 1.2)?;
        sim.schedule_external_input(SimTime(post), NeuronId(pre + 1), 1.2)?;
        until = until.max(time);
    }
    sim.run_until(SimTime(until + 2))?;
    Ok((0..len)
        .map(|i| {
            sim.network()
                .synapse(SynapseId(i as u64))
                .expect("fixed synapse")
                .weight()
                .get()
        })
        .collect())
}

fn main() -> Result<()> {
    let input = std::io::stdin().lock();
    let output = std::io::stdout().lock();
    match std::env::args().nth(1).as_deref() {
        None => serde_json::to_writer(output, &present(serde_json::from_reader(input)?)?)?,
        Some("--recall") => {
            serde_json::to_writer(output, &recall(serde_json::from_reader(input)?)?)?
        }
        _ => return Err("expected no flag or --recall".into()),
    }
    Ok(())
}

#[test]
fn adjacent_slots_do_not_potentiate_or_leak_into_later_observations() -> Result<()> {
    let trial = |weights, frozen| {
        present(Presentation {
            predicted: vec![4, 5, 6],
            observed: 5,
            weights,
            frozen,
        })
    };
    let start = vec![0.1; 4];
    assert_eq!(trial(start.clone(), true)?, start);
    let first = trial(start.clone(), false)?;
    assert_eq!(first[0], start[0]);
    assert_eq!(first[2], start[2]);
    assert!(first[1] > start[1]);
    assert_eq!(first[1], first[3]);
    let second = trial(first.clone(), false)?;
    assert!(second[1] > first[1]);
    assert_eq!(second[0], start[0]);
    Ok(())
}

#[test]
fn spike_readout_separates_every_single_miss_and_refuses_a_frozen_reference() -> Result<()> {
    let mut weights = vec![0.1; 66];
    assert!(
        recall(Recall {
            weights: weights.clone(),
            previous: 0.1
        })
        .is_err()
    );
    for trial in 0..64 {
        let previous = weights[65];
        let mut predicted = vec![1; 65];
        predicted[trial] = 0;
        weights = present(Presentation {
            predicted,
            observed: 1,
            weights,
            frozen: false,
        })?;
        let ids = recall(Recall {
            weights: weights.clone(),
            previous,
        })?;
        assert_eq!(ids, ((trial + 1)..65).collect::<Vec<_>>());
    }
    Ok(())
}
