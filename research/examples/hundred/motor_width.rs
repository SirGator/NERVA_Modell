//! H104. Passive motor pairs for offline replay only. No path writes back to the core.
use super::{AdRule, Key, MotorPulse, Neuron, Result, SimTime, Value, decode_ad, json};

const WIDTHS: [usize; 4] = [64, 256, 1024, 4096];

fn sources(n: usize, width: usize, key: usize) -> impl Iterator<Item = usize> {
    let step = n / (2 * width);
    (0..width).map(move |j| (2 * j + 1) * step / 5 * 5 + 1 + key)
}

pub struct Pair {
    width: usize,
    motor: Vec<Neuron>,
    pulses: Vec<MotorPulse>,
}

impl Pair {
    pub fn from_checkpoint(motor: &[Neuron]) -> [Self; 4] {
        WIDTHS.map(|width| Self {
            width,
            motor: motor.to_vec(),
            pulses: vec![],
        })
    }

    pub fn sample(&mut self, spikes: &[u8], at: SimTime) -> Result<Value> {
        let w = self.width;
        let mut active: [Vec<usize>; 2] = [vec![], vec![]];
        let mut hits = [0u32; 2];
        for (i, key) in [Key::A, Key::D].into_iter().enumerate() {
            active[i].extend(sources(spikes.len(), w, i).filter(|&j| spikes[j] != 0));
            let weight = 0.075f32 * 64.0 / w as f32;
            if !active[i].is_empty()
                && self.motor[i]
                    .integrate_input(at, active[i].len() as f32 * weight)?
                    .is_some()
            {
                hits[i] = 1;
                self.pulses.push(MotorPulse {
                    channel: key.channel(),
                    at_us: at.0,
                    amplitude: 1.,
                });
            }
        }
        Ok(json!({"width":w, "active":active, "motor":hits}))
    }

    pub fn finish(&mut self, start: u64, end: u64) -> Result<Vec<String>> {
        let choice = decode_ad(&self.pulses, start, end, AdRule::CountThenFirstSpike, 0)?;
        self.pulses.clear();
        Ok(choice.into_iter().map(|k| k.qcode().to_string()).collect())
    }
}

#[test]
fn disjoint_positive_sources_and_exact_control() {
    for n in [100_000, 100_000_000] {
        for w in WIDTHS {
            let ids: std::collections::BTreeSet<_> =
                (0..2).flat_map(|k| sources(n, w, k)).collect();
            assert_eq!(ids.len(), 2 * w);
            assert!(ids.iter().all(|i| *i < n && i % 5 != 0));
        }
        for k in 0..2 {
            assert!(sources(n, 64, k).eq(super::motor_sources(n, k)));
        }
    }
}
