//! H135. Replay motor arrivals independently of the visual field and recurrent core.
//! The counterfactual lasts one window only. No alternative choice is fed back.
use nerva::{
    config::HomeostasisConfig,
    core::{Neuron, SimTime},
    learning::LocalHomeostasis,
};
use serde::{Deserialize, Serialize};
use std::io;

const PORTS: usize = 29;
const TICKS: usize = 32;
const DT: u64 = 10_000;
const ANCHOR: u64 = 4144;

#[derive(Deserialize)]
struct Window {
    arrivals: [[u32; PORTS]; TICKS],
    fired: Vec<usize>,
}

#[derive(Deserialize)]
struct Trace {
    tick: u64,
    learning: bool,
    coupled: bool,
    initial: Vec<Neuron>,
    windows: Vec<Window>,
}

#[derive(Serialize)]
struct Tick {
    tick: u64,
    relay: [u8; PORTS],
    motor: [u8; PORTS],
    maintenance: bool,
    current: [f32; PORTS],
}

#[derive(Serialize)]
struct Pair {
    observed: Vec<Tick>,
    switched: Vec<Tick>,
    observed_end: Vec<Neuron>,
    switched_end: Vec<Neuron>,
}

fn advance(
    motors: &mut [Neuron],
    rule: &mut LocalHomeostasis,
    start: u64,
    window: &Window,
    coupled: bool,
    learning: bool,
) -> Vec<Tick> {
    let mut fired = [false; PORTS];
    for &p in &window.fired {
        assert!(!fired[p]);
        fired[p] = true;
    }
    let mut ticks = Vec::with_capacity(TICKS);
    for (sub, arrivals) in window.arrivals.iter().enumerate() {
        let tick = start + sub as u64 + 1;
        let time = SimTime(tick * DT);
        let mut relay = [0; PORTS];
        let mut motor = [0; PORTS];
        for (port, cell) in motors.iter_mut().enumerate() {
            assert!(arrivals[port] <= 256);
            relay[port] = u8::from(coupled && fired[port] && (1..=8).contains(&sub));
            if arrivals[port] != 0 || relay[port] != 0 {
                let input = arrivals[port] as f32 * 0.01875 + relay[port] as f32 * 0.65;
                motor[port] = u8::from(cell.integrate_input(time, input).unwrap().is_some());
            }
        }
        let maintenance = learning && (tick - ANCHOR).is_multiple_of(10);
        if maintenance {
            for cell in motors.iter_mut() {
                rule.maintain(cell, time).unwrap();
                assert!(cell.predicted_intrinsic_spike_at(time).is_none());
            }
        }
        let current = std::array::from_fn(|i| motors[i].intrinsic_current());
        assert!(current.iter().all(|v| (-25.0..=25.0).contains(v)));
        ticks.push(Tick {
            tick,
            relay,
            motor,
            maintenance,
            current,
        });
    }
    ticks
}

fn replay(trace: Trace) -> Vec<Pair> {
    let conf = HomeostasisConfig {
        enabled: trace.learning,
        intrinsic_adjustment_rate: 1.0,
        min_intrinsic_current: -25.0,
        max_intrinsic_current: 25.0,
        ..HomeostasisConfig::default()
    };
    conf.validate().unwrap();
    assert_eq!(conf.update_interval_us, 10 * DT);
    assert!(trace.tick >= ANCHOR);
    let mut actual = trace.initial;
    assert_eq!(actual.len(), PORTS);
    let mut rule = LocalHomeostasis::new(&conf);
    let mut pairs = Vec::with_capacity(trace.windows.len());
    for (i, window) in trace.windows.iter().enumerate() {
        let start = trace.tick + (i * TICKS) as u64;
        let mut switched_end = actual.clone();
        let mut other_rule = rule.clone();
        let observed = advance(
            &mut actual,
            &mut rule,
            start,
            window,
            trace.coupled,
            trace.learning,
        );
        let switched = advance(
            &mut switched_end,
            &mut other_rule,
            start,
            window,
            !trace.coupled,
            trace.learning,
        );
        pairs.push(Pair {
            observed,
            switched,
            observed_end: actual.clone(),
            switched_end,
        });
    }
    pairs
}

fn main() {
    let trace: Trace = serde_json::from_reader(io::stdin().lock()).unwrap();
    serde_json::to_writer(io::stdout().lock(), &replay(trace)).unwrap();
}

#[cfg(test)]
mod tests {
    use super::*;
    use nerva::{
        config::NeuronConfig,
        core::{NeuronId, Polarity},
        math::Position3D,
    };

    fn trace(learning: bool) -> Trace {
        let initial = (0..PORTS)
            .map(|p| {
                Neuron::new(
                    NeuronId(p as u64),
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
                    SimTime(20_524 * DT),
                )
                .unwrap()
            })
            .collect();
        let mut arrivals = [[0; PORTS]; TICKS];
        arrivals[1][0] = 18;
        arrivals[1][1] = 19;
        let windows = vec![
            Window {
                arrivals,
                fired: vec![0, 1, 2],
            },
            Window {
                arrivals,
                fired: vec![],
            },
        ];
        Trace {
            tick: 20_528,
            learning,
            coupled: true,
            initial,
            windows,
        }
    }

    #[test]
    fn delay_and_combined_threshold() {
        let data = replay(trace(false));
        let pair = &data[0];
        for (s, bin) in pair.observed.iter().enumerate() {
            assert_eq!(
                bin.relay,
                std::array::from_fn(|p| u8::from(p < 3 && (1..=8).contains(&s)))
            );
            assert!(!bin.maintenance);
        }
        assert_eq!(&pair.observed[1].motor[..3], &[0, 1, 0]);
        assert_eq!(pair.observed[2].motor[2], 1);
        assert!(
            pair.switched
                .iter()
                .all(|b| b.motor == [0; PORTS] && b.relay == [0; PORTS])
        );
    }

    #[test]
    fn continuous_clock_and_independent_forks() {
        let data = replay(trace(true));
        let times: Vec<_> = data
            .iter()
            .flat_map(|p| &p.observed)
            .filter(|b| b.maintenance)
            .map(|b| b.tick)
            .collect();
        assert_eq!(times, [20534, 20544, 20554, 20564, 20574, 20584]);
        assert_ne!(data[0].observed_end, data[0].switched_end);
        assert_eq!(data[1].observed_end, data[1].switched_end);
        let mut t = trace(true);
        t.coupled = false;
        let reverse = replay(t);
        assert_eq!(data[0].switched_end, reverse[0].observed_end);
        assert_eq!(data[0].observed_end, reverse[0].switched_end);
    }
}
