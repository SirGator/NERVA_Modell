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
    let mut net = Network::new();
    for (i, weight) in row.weights.into_iter().enumerate() {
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
                    threshold: 1.0,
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
        enabled: !row.frozen,
        a_plus: 0.01,
        a_minus: 0.0,
        stdp_window_us: 30,
        ..Default::default()
    });
    let mut sim = Simulation::new(net, rule, RuntimeConfig::default(), 1024.0)?;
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
    let weights = present(serde_json::from_reader(std::io::stdin().lock())?)?;
    serde_json::to_writer(std::io::stdout().lock(), &weights)?;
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
