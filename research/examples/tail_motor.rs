//! H144. Replay only the frozen motors using measured core and local arrivals.
use nerva::core::{Neuron, SimTime};
use serde::{Deserialize, Serialize};
use std::io;

const PORTS: usize = 29;
const TICKS: usize = 32;
const FULL: u32 = 65_536;

#[derive(Clone, Copy, Deserialize, PartialEq)]
#[serde(rename_all = "lowercase")]
enum Profile {
    Reference,
    Fast,
    Slow,
    Charge,
    Open,
}

impl Profile {
    fn effective(self, old: u32, sub: usize, fired: bool, copied: bool) -> u32 {
        if self == Self::Reference {
            u32::from(fired && (1..=8).contains(&sub))
        } else if sub == 0 && copied && self != Self::Open {
            0
        } else {
            old
        }
    }

    fn next(self, used: u32, sub: usize, fired: bool) -> u32 {
        if self == Self::Reference {
            0
        } else if sub == 0 && fired {
            FULL
        } else {
            let k = if self == Self::Fast { 56 } else { 63 };
            used * k / 64
        }
    }

    fn input(self, arrivals: u32, used: u32) -> f32 {
        let weight = match self {
            Self::Reference => 0.65,
            Self::Charge => 0.08125 / FULL as f32,
            _ => 0.65 / FULL as f32,
        };
        arrivals as f32 * 0.009375 + used as f32 * weight
    }
}

#[derive(Deserialize)]
struct Window {
    arrivals: [[u32; PORTS]; TICKS],
    fired: Vec<usize>,
    copy: [bool; PORTS],
}

#[derive(Deserialize)]
struct Replay {
    tick: u64,
    motor: Vec<Neuron>,
    tail: [u32; PORTS],
    profile: Profile,
    windows: Vec<Window>,
}

#[derive(Serialize)]
struct Tick {
    relay: [u32; PORTS],
    motor: [u8; PORTS],
    current: [f32; PORTS],
}

#[derive(Serialize)]
struct Outcome {
    tick: u64,
    motor: Vec<Neuron>,
    tail: [u32; PORTS],
    windows: Vec<Vec<Tick>>,
}

fn replay(trace: Replay) -> Outcome {
    let Replay {
        mut tick,
        mut motor,
        mut tail,
        profile,
        windows,
    } = trace;
    assert_eq!(motor.len(), PORTS);
    assert!(tail.iter().all(|&x| x <= FULL));
    let mut result = Vec::with_capacity(windows.len());
    for window in windows {
        let mut fired = [false; PORTS];
        for port in window.fired {
            assert!(!fired[port]);
            fired[port] = true;
        }
        let mut ticks = Vec::with_capacity(TICKS);
        for (sub, arrivals) in window.arrivals.iter().enumerate() {
            tick += 1;
            let mut relay = [0; PORTS];
            let mut spikes = [0; PORTS];
            for (p, cell) in motor.iter_mut().enumerate() {
                assert!(arrivals[p] <= 256);
                relay[p] = profile.effective(tail[p], sub, fired[p], window.copy[p]);
                if arrivals[p] != 0 || relay[p] != 0 {
                    let at = SimTime(tick * 10_000);
                    let value = profile.input(arrivals[p], relay[p]);
                    spikes[p] = u8::from(cell.integrate_input(at, value).unwrap().is_some());
                }
                tail[p] = profile.next(relay[p], sub, fired[p]);
            }
            ticks.push(Tick {
                relay,
                motor: spikes,
                current: std::array::from_fn(|p| motor[p].intrinsic_current()),
            });
        }
        result.push(ticks);
    }
    Outcome {
        tick,
        motor,
        tail,
        windows: result,
    }
}

fn main() {
    let trace = serde_json::from_reader(io::stdin().lock()).unwrap();
    serde_json::to_writer(io::stdout().lock(), &replay(trace)).unwrap();
}

#[cfg(test)]
mod tests {
    use super::{Profile::*, *};

    #[test]
    fn delay_decay_and_charge() {
        for p in [Fast, Slow, Charge, Open] {
            assert_eq!(p.effective(0, 0, true, false), 0);
            assert_eq!(p.next(0, 0, true), FULL);
            assert_eq!(p.effective(FULL, 1, true, false), FULL);
            assert_eq!(p.input(0, FULL), if p == Charge { 0.08125 } else { 0.65 });
            assert_eq!(
                p.next(FULL, 1, true),
                if p == Fast { 57_344 } else { 64_512 }
            );
            assert_eq!(p.next(1, 2, false), 0);
        }
    }

    #[test]
    fn copy_precedes_delivery_and_new_firing() {
        assert_eq!(Slow.effective(1025, 0, true, true), 0);
        assert_eq!(Slow.next(0, 0, true), FULL);
        assert_eq!(Slow.effective(1025, 1, false, true), 1025);
        assert_eq!(Open.effective(1025, 0, false, true), 1025);
        assert_eq!(Open.next(1025, 0, false), 1008);
        assert_eq!(Open.next(1025, 0, true), FULL);
        for i in 0..TICKS {
            assert_eq!(
                Reference.effective(0, i, true, true),
                u32::from((1..=8).contains(&i))
            );
        }
    }
}
