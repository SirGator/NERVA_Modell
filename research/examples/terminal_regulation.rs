//! H123. Replay archived arrival counts at the native motor neurons.
//! No stimulus generator, decoder, teacher, VM or recurrent feedback here.
use nerva::{
    config::{HomeostasisConfig, NeuronConfig},
    core::{Neuron, NeuronId, Polarity, SimTime},
    learning::LocalHomeostasis,
    math::Position3D,
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io;

const P: usize = 29;
const START: u64 = 480_000;
const DT: u64 = 10_000;

#[derive(Deserialize)]
struct Trace {
    n: u64,
    initial: Vec<Neuron>,
    arrivals: Vec<[u32; P]>,
}

fn fresh(id: u64) -> Neuron {
    Neuron::new(
        NeuronId(id),
        Position3D::ORIGIN,
        Polarity::Excitatory,
        None,
        NeuronConfig {
            resting_potential: 0.,
            reset_potential: 0.,
            threshold: 1.,
            membrane_tau_us: 20_000.,
            refractory_period_us: 5_000,
            activity_trace_tau_us: 50_000.,
            intrinsic: Default::default(),
        },
        SimTime::ZERO,
    )
    .unwrap()
}

fn run(trace: &Trace, rate: Option<f32>) -> Value {
    let conf = HomeostasisConfig {
        enabled: rate.is_some(),
        intrinsic_adjustment_rate: rate.unwrap_or_default(),
        min_intrinsic_current: -25.,
        max_intrinsic_current: 25.,
        ..HomeostasisConfig::default()
    };
    conf.validate().unwrap();
    assert_eq!(conf.update_interval_us, 10 * DT);
    let mut motors = trace.initial.clone();
    if motors.len() == 2 {
        // The H106 decoder acquired 27 new terminals at the H103 boundary.
        for k in 2..P {
            motors.push(fresh(trace.n + 256 + 2 * k as u64));
        }
    }
    assert_eq!(motors.len(), P);
    let mut rule = LocalHomeostasis::new(&conf);
    if rate.is_some() {
        for cell in &mut motors {
            cell.reset_homeostasis_time_anchor(SimTime(START)).unwrap();
        }
    }
    let mut spikes = Vec::new();
    let mut maintenance = Vec::new();
    let mut states = Vec::new();
    for (j, arrivals) in trace.arrivals.iter().enumerate() {
        let elapsed = (j as u64 + 1) * DT;
        let time = SimTime(START + elapsed);
        let mut fired = [0u8; P];
        for (port, cell) in motors.iter_mut().enumerate() {
            let count = arrivals[port];
            assert!(count <= 256);
            if count > 0 {
                fired[port] = cell
                    .integrate_input(time, count as f32 * 0.01875)
                    .unwrap()
                    .is_some() as u8;
            }
        }
        spikes.push(fired);
        if conf.enabled && elapsed.is_multiple_of(conf.update_interval_us) {
            let mut metrics = Vec::with_capacity(P);
            for cell in &mut motors {
                rule.maintain(cell, time).unwrap();
                let s = cell.homeostatic_state();
                assert!((-25.0..=25.0).contains(&s.intrinsic_current));
                assert!(cell.predicted_intrinsic_spike_at(time).is_none());
                metrics.push([
                    s.intrinsic_current,
                    s.firing_avg,
                    s.input_avg,
                    s.structural_drive,
                ]);
            }
            maintenance.push(metrics);
        }
        if j + 1 == trace.arrivals.len() || j + 1 == 64 * 32 {
            states.push(json!(&motors));
        }
    }
    json!({"spikes": spikes, "maintenance":maintenance, "states":states, "rate":rate})
}

fn main() {
    let trace: Trace = serde_json::from_reader(io::stdin().lock()).unwrap();
    let data = [None, Some(0.001), Some(0.1), Some(1.0)].map(|r| run(&trace, r));
    serde_json::to_writer(io::stdout().lock(), &data).unwrap();
}

#[cfg(test)]
mod tests {
    use super::*;
    fn trace(count: u32) -> Trace {
        Trace {
            n: 1_000_000,
            initial: (0..P).map(|p| fresh(p as u64)).collect(),
            arrivals: vec![[count; P]; 100],
        }
    }

    #[test]
    fn silent_without_drive() {
        let r = run(&trace(0), Some(1.));
        assert_eq!(r["spikes"], json!(vec![[0u8; P]; 100]));
        assert_eq!(r["maintenance"][9][0][0], 0.);
    }

    #[test]
    fn adjustment_first_affects_the_next_interval() {
        let t = trace(10);
        let r = run(&t, Some(1.));
        assert_eq!(r["maintenance"].as_array().unwrap().len(), 10);
        assert_eq!(r["maintenance"][0][0][0], 0.5);
        assert_eq!(r["maintenance"][9][0][0], 5.);
        assert_eq!(run(&t, None)["maintenance"], json!([]));
    }

    #[test]
    fn ports_do_not_share_regulation() {
        let mut t = trace(10);
        for row in &mut t.arrivals {
            row[0] = 100;
        }
        let r = run(&t, Some(1.));
        assert_eq!(r["maintenance"][9][0][0], -25.);
        assert_eq!(r["maintenance"][9][1][0], 5.);
    }
}
