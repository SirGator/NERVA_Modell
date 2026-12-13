//! Eight level transitions per row, then a learned integer projection and CTC pulses.
//! No text, word index, page ID or question enters this executable.
use nerva::{
    config::NeuronConfig,
    core::{Neuron, NeuronId, Polarity, SimTime},
    math::Position3D,
};
use nerva_qemu::Result;
use serde::Deserialize;
use std::{
    fs,
    io::{self, Read, Write},
};

const HEIGHT: usize = 24;
const LEVELS: usize = 8;
const WIDTH: usize = 96;
const LIMIT: i32 = 16384;
const MAX_TICKS: usize = 65552;
const DT: u64 = 10000;

fn bank(n: usize, base: usize) -> Result<Vec<Neuron>> {
    (0..n)
        .map(|i| {
            Ok(Neuron::new(
                NeuronId((i + base) as u64),
                Position3D::ORIGIN,
                Polarity::Excitatory,
                None,
                NeuronConfig {
                    resting_potential: 0.,
                    reset_potential: 0.,
                    threshold: 1.,
                    refractory_period_us: 1000,
                    ..Default::default()
                },
                SimTime::ZERO,
            )?)
        })
        .collect()
}

fn impulse(cell: &mut Neuron, at: SimTime, value: f32) -> Result<()> {
    if cell.integrate_input(at, value)?.is_none() {
        return Err("unavailable pulse".into());
    }
    Ok(())
}

fn sense(ink: &[u8]) -> Result<Vec<u8>> {
    if ink.is_empty() || !ink.len().is_multiple_of(HEIGHT) || ink.len() > MAX_TICKS * HEIGHT {
        return Err("invalid visual strip".into());
    }
    let mut receptors = bank(HEIGHT * LEVELS * 2, 0)?;
    let mut previous = [0u8; HEIGHT];
    let mut trace = [0i8; HEIGHT];
    let mut output = Vec::with_capacity(2 * ink.len() + 4);
    let mut total = 0u32;
    for (t, col) in ink.as_chunks::<HEIGHT>().0.iter().enumerate() {
        let at = SimTime((t as u64 + 1) * DT);
        let mut change = [0i8; HEIGHT];
        for (i, &sample) in col.iter().enumerate() {
            let from = previous[i];
            if from == sample {
                continue;
            }
            let down = usize::from(sample < from);
            for k in 0..LEVELS {
                let level = (16 + 32 * k) as u8;
                if (from >= level) != (sample >= level) {
                    let id = (2 * i + down) * LEVELS + k;
                    impulse(&mut receptors[id], at, 1.)?;
                    change[i] += if down == 1 { -1 } else { 1 };
                    total += 1;
                }
            }
            previous[i] = sample;
            trace[i] += change[i];
            if trace[i] != ((u16::from(sample) + 16) / 32) as i8 {
                return Err("transition trace mismatch".into());
            }
        }
        output.extend(trace.iter().map(|&x| x as u8));
        output.extend(change.iter().map(|&x| x as u8));
    }
    output.extend(total.to_le_bytes());
    Ok(output)
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Readout {
    weights: Vec<Vec<i32>>,
    bias: Vec<i32>,
}

impl Readout {
    fn check(&self) -> Result<()> {
        if self.weights.len() != self.bias.len() || !(2..=256).contains(&self.bias.len()) {
            return Err("wrong alphabet size".into());
        }
        for (row, &bias) in self.weights.iter().zip(&self.bias) {
            let mass: i64 = row.iter().map(|&x| i64::from(x).abs()).sum();
            if row.len() != WIDTH
                || mass * i64::from(LIMIT) + i64::from(bias).abs() > i64::from(i32::MAX)
            {
                return Err("outside projection bound".into());
            }
        }
        Ok(())
    }

    fn emit(&self, states: &[u8]) -> Result<Vec<u8>> {
        if states.is_empty()
            || !states.len().is_multiple_of(2 * WIDTH)
            || states.len() > 2 * WIDTH * MAX_TICKS
        {
            return Err("invalid state stream".into());
        }
        let count = self.bias.len();
        let mut winners = bank(count, 2 * HEIGHT * LEVELS)?;
        let mut motors = bank(count, 2 * HEIGHT * LEVELS + count)?;
        let mut last = 0;
        let mut record = Vec::with_capacity(states.len() / WIDTH * 6);
        for (t, current) in states.as_chunks::<{ 2 * WIDTH }>().0.iter().enumerate() {
            let at = SimTime((t as u64 + 1) * DT);
            let mut features = [0i32; WIDTH];
            for (dst, bytes) in features.iter_mut().zip(current.as_chunks::<2>().0) {
                *dst = i32::from(i16::from_le_bytes(*bytes));
                if dst.abs() > LIMIT {
                    return Err("state outside bound".into());
                }
            }
            let mut top = i32::MIN;
            let mut next = i32::MIN;
            let mut k = 0;
            for (index, (row, &b)) in self.weights.iter().zip(&self.bias).enumerate() {
                let value = b + features.iter().zip(row).map(|(&x, &w)| x * w).sum::<i32>();
                if value > top {
                    next = top;
                    top = value;
                    k = index;
                } else if value > next {
                    next = value;
                }
            }
            let gap = top.abs_diff(next);
            // Equal maxima are represented as a blank. The integer difference
            // determines which cell can receive an above-threshold current.
            if gap == 0 {
                k = 0;
            } else {
                impulse(&mut winners[k], at, gap.min(1024) as f32)?;
            }
            let emit = if k != 0 && k != last {
                impulse(&mut motors[k], at, 1.)?;
                k
            } else {
                0
            };
            last = k;
            record.extend((k as u32).to_le_bytes());
            record.extend(gap.to_le_bytes());
            record.extend((emit as u32).to_le_bytes());
        }
        Ok(record)
    }
}

fn main() -> Result<()> {
    let file = std::env::args().nth(1).ok_or("projection missing")?;
    let rule: Readout = serde_json::from_slice(&fs::read(file)?)?;
    rule.check()?;
    let mut input = io::stdin().lock();
    let mut output = io::stdout().lock();
    let mut tag = [0u8];
    while input.read(&mut tag)? != 0 {
        let mut field = [0u8; 4];
        input.read_exact(&mut field)?;
        let n = u32::from_le_bytes(field) as usize;
        let width = match tag[0] {
            1 => HEIGHT,
            2 => 2 * WIDTH,
            _ => return Err("invalid operation".into()),
        };
        if !(1..=MAX_TICKS).contains(&n) {
            return Err("invalid ticks".into());
        }
        let mut data = vec![0u8; n * width];
        input.read_exact(&mut data)?;
        let result = if tag[0] == 1 {
            sense(&data)?
        } else {
            rule.emit(&data)?
        };
        output.write_all(&result)?;
        output.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn both_polarities_and_thresholds() -> Result<()> {
        let source = [0u8, 15, 16, 48, 240, 255, 239, 16, 0];
        let ink: Vec<u8> = source.into_iter().flat_map(|x| [x; HEIGHT]).collect();
        let out = sense(&ink)?;
        let changes: Vec<i8> = out
            .as_chunks::<{ HEIGHT * 2 }>()
            .0
            .iter()
            .map(|x| x[HEIGHT] as i8)
            .collect();
        assert_eq!(changes, [0, 0, 1, 1, 6, 0, -1, -6, -1]);
        assert_eq!(&out[out.len() - 4..], &(16 * HEIGHT as u32).to_le_bytes());
        Ok(())
    }
    #[test]
    fn blanks_and_repeated_characters() -> Result<()> {
        let mut r = Readout {
            weights: vec![vec![0; WIDTH]; 3],
            bias: vec![0, 0, 0],
        };
        r.weights[1][0] = 1;
        r.weights[2][0] = -1;
        r.check()?;
        let mut s = vec![0u8; 2 * WIDTH * 7];
        for (t, x) in [2i16, 3, 0, 1, -1, -1, 1].into_iter().enumerate() {
            s[2 * t * WIDTH..][..2].copy_from_slice(&x.to_le_bytes());
        }
        let out = r.emit(&s)?;
        let pulse: Vec<u8> = out.as_chunks::<12>().0.iter().map(|x| x[8]).collect();
        assert_eq!(pulse, [1, 0, 0, 1, 2, 0, 1]);
        Ok(())
    }
    #[test]
    fn refuses_unsafe_projections() {
        let mut r = Readout {
            weights: vec![vec![0; WIDTH]; 2],
            bias: vec![0, 0],
        };
        r.weights[1][24] = i32::MIN;
        assert!(r.check().is_err());
        r.weights[1][24] = 1;
        r.bias[0] = i32::MAX;
        assert!(r.emit(&[0xff, 0x7f].repeat(WIDTH)).is_err());
        assert!(sense(&[0]).is_err());
    }
}
