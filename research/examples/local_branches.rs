//! LR-0084. Fixed point-neuron circuits for the two-branch threshold example.
//! No modification of neuron physics, no weight learning or classification input.
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::ObservationEvent,
};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const SOMA: u64 = 6;
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum Route {
    Flat,
    Grouped,
    Crossed,
}

#[derive(Default, Debug)]
struct Firing {
    inputs: usize,
    branches: [usize; 2],
    soma: usize,
}

fn simulate(route: Route, inhibition: bool, events: &[(u64, u64)]) -> Result<Firing> {
    let mut net = Network::new();
    for i in 0..9 {
        let polarity = if i >= 7 {
            Polarity::Inhibitory
        } else {
            Polarity::Excitatory
        };
        net.add_neuron(Neuron::new(
            NeuronId(i),
            Position3D::new(0., 0., 0.),
            polarity,
            None,
            NeuronConfig {
                threshold: 1.,
                reset_potential: 0.,
                resting_potential: 0.,
                membrane_tau_us: 4000.,
                refractory_period_us: 5000,
                ..Default::default()
            },
            SimTime::ZERO,
        )?)?;
    }
    let mut next = 0;
    let mut connect = |pre, post, magnitude, delay| -> Result<()> {
        net.add_synapse(Synapse::new(
            SynapseId(next),
            NeuronId(pre),
            NeuronId(post),
            Weight::new(magnitude)?,
            delay,
            false,
        )?)?;
        next += 1;
        Ok(())
    };
    for source in 0..4 {
        let target = match route {
            Route::Flat => SOMA,
            Route::Grouped => 4 + source % 2,
            Route::Crossed => 4 + ((source % 2) ^ (source / 2)),
        };
        connect(
            source,
            target,
            0.6,
            if route == Route::Flat { 2000 } else { 1000 },
        )?;
    }
    for i in 0..2 {
        connect(4 + i, SOMA, 1.2, 1000)?;
        connect(4 + i, 7 + i, 1.2, 100)?;
        connect(7 + i, 5 - i, if inhibition { 0.8 } else { 0.0 }, 100)?;
    }
    let mut sim = GraphBuilder::new(
        net,
        PairStdp::try_from_config(&LearningConfig::default())?,
        RuntimeConfig::default(),
        5.,
    )
    .build()?;
    sim.set_learning_enabled(false);
    for &(id, t) in events {
        sim.schedule_external_input(SimTime(t), NeuronId(id), 1.2)?;
    }
    sim.run_until(SimTime(6000))?;
    let mut f = Firing::default();
    for event in sim.drain_event_log().into_events() {
        if let ObservationEvent::SpikeEmitted(e) = event {
            match e.neuron_id.0 {
                0..=3 => f.inputs += 1,
                n @ 4..=5 => f.branches[(n - 4) as usize] += 1,
                SOMA => f.soma += 1,
                _ => {}
            }
        }
    }
    assert_eq!(f.inputs, events.len());
    Ok(f)
}

fn pairs() -> Result<()> {
    for route in [Route::Flat, Route::Grouped, Route::Crossed] {
        for gap in [0, 1000, 2000] {
            let mut observed = String::new();
            for a in 0..=1 {
                for b in 0..=1 {
                    let firing = simulate(route, false, &[(a, 1000), (2 + b, 1000 + gap)])?;
                    let grouped = match route {
                        Route::Flat => true,
                        Route::Grouped => a == b,
                        Route::Crossed => a != b,
                    };
                    let threshold = 0.6 * (-(gap as f64) / 4000.).exp() + 0.6 >= 1.;
                    assert_eq!(firing.soma, usize::from(grouped && threshold));
                    observed.push(if firing.soma == 1 { '1' } else { '0' });
                }
            }
            println!("{route:?} gap_us={gap} soma_00_01_10_11={observed}");
        }
    }
    Ok(())
}

fn competition() -> Result<()> {
    for (a, b) in [(1000, 1000), (1000, 2000), (2000, 1000)] {
        for active in [false, true] {
            let firing = simulate(Route::Grouped, active, &[(0, a), (2, a), (1, b), (3, b)])?;
            assert_eq!(
                firing.branches,
                [
                    usize::from(!active || a <= b),
                    usize::from(!active || b <= a)
                ]
            );
            assert_eq!(firing.soma, 1);
            println!("pair0_us={a} pair1_us={b} inhibition={active} {firing:?}");
        }
    }
    Ok(())
}

fn main() -> Result<()> {
    pairs()?;
    competition()
}

#[cfg(test)]
mod tests {
    #[test]
    fn threshold_table() -> super::Result<()> {
        super::pairs()
    }
    #[test]
    fn reciprocal_inhibition() -> super::Result<()> {
        super::competition()
    }
}
