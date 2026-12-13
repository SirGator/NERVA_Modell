//! Read signed word currents. A bank of NERVA cells carries the start to a candidate end.
//! Row zero is a separate null hypothesis. No labels or words enter this process.
use nerva::{
    config::NeuronConfig,
    core::{Neuron, NeuronId, Polarity},
    math::Position3D,
    primitives::SimTime,
};
use serde::Serialize;
use std::io::{self, Read, Write};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const DIM: usize = 16;
const Q: i64 = 1 << 20;
const SCALE: i64 = 4 * Q * Q;
const TIMES: [f32; 4] = [4000., 16000., 64000., 256000.];
type Features = [f32; 2 + 2 * DIM];

#[derive(Debug)]
struct Row {
    open: i64,
    close: i64,
    drive: [f32; DIM],
    start: [i64; DIM],
    weight: [i64; DIM],
    outward: i64,
    inward: i64,
}

fn quantize(value: f32, scale: i64) -> i64 {
    (f64::from(value) * scale as f64).round_ties_even() as i64
}

impl Row {
    fn new(raw: &Features) -> Result<Self> {
        if raw[..2].iter().any(|a| !a.is_finite() || a.abs() > 1024.)
            || raw[2..].iter().any(|a| !a.is_finite() || a.abs() > 1.)
        {
            return Err("currents outside bound".into());
        }
        let drive = std::array::from_fn(|i| raw[i + 2]);
        let start = drive.map(|v| quantize(v, Q));
        let weight: [i64; DIM] = std::array::from_fn(|i| quantize(raw[2 + DIM + i], Q));
        Ok(Self {
            open: quantize(raw[0], SCALE),
            close: quantize(raw[1], SCALE),
            drive,
            start,
            weight,
            outward: start.iter().map(|x| x.abs()).sum::<i64>() * Q,
            inward: weight.iter().map(|x| x.abs()).sum::<i64>() * Q,
        })
    }
}

fn resting() -> Result<Vec<Neuron>> {
    (0..DIM)
        .map(|d| {
            let config = NeuronConfig {
                membrane_tau_us: TIMES[d / 4],
                resting_potential: 0.,
                reset_potential: 0.,
                threshold: 2.,
                ..Default::default()
            };
            Ok(Neuron::new(
                NeuronId(d as u64),
                Position3D::ORIGIN,
                Polarity::Excitatory,
                None,
                config,
                SimTime::ZERO,
            )?)
        })
        .collect()
}

fn start(blank: &[Neuron], row: &Row, i: usize) -> Result<Vec<Neuron>> {
    let mut cells = blank.to_vec();
    let time = SimTime((i as u64 + 1) * 1000);
    for (cell, &x) in cells.iter_mut().zip(&row.drive) {
        if cell.integrate_input(time, x)?.is_some() || cell.membrane_potential() != x {
            return Err("invalid subthreshold state".into());
        }
    }
    Ok(cells)
}

fn read(cells: &[Neuron], a: &Row, b: &Row, j: usize) -> Result<(i64, i64)> {
    let time = SimTime((j as u64 + 1) * 1000);
    let mut retained = 0;
    let mut fixed = 0;
    for ((cell, &x), &w) in cells.iter().zip(&a.start).zip(&b.weight) {
        let mut sample = cell.clone();
        sample.advance_to(time)?;
        let value = sample.membrane_potential();
        let q = quantize(value, Q);
        if !value.is_finite() || q.abs() > x.abs() {
            return Err("trace did not contract".into());
        }
        retained += q * w;
        fixed += x * w;
    }
    Ok((retained, fixed))
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
struct Pick {
    left: usize,
    right: usize,
    value: i64,
}

impl Pick {
    fn ahead(self, other: Self) -> bool {
        self.value > other.value
            || (self.value == other.value && (self.left, self.right) < (other.left, other.right))
    }
}

#[derive(Default)]
struct Top {
    first: Option<Pick>,
    second: Option<Pick>,
}

impl Top {
    fn offer(&mut self, entry: Pick) {
        if self.first.is_none_or(|v| entry.ahead(v)) {
            self.second = self.first.replace(entry);
        } else if self.second.is_none_or(|v| entry.ahead(v)) {
            self.second = Some(entry);
        }
    }
    fn needed(&self, bound: i64) -> bool {
        self.second.is_none_or(|v| bound >= v.value)
    }
    fn finish(self, null: i64) -> Decision {
        let winner = self.first.expect("nonempty span list");
        Decision {
            left: winner.left - 1,
            right: winner.right - 1,
            value: winner.value,
            null,
            gap: self.second.map(|r| winner.value - r.value),
        }
    }
}

#[derive(Serialize, Debug, PartialEq, Eq)]
struct Decision {
    left: usize,
    right: usize,
    value: i64,
    null: i64,
    gap: Option<i64>,
}

#[derive(Serialize, Debug)]
struct Answer {
    additive: Decision,
    paired: Option<Decision>,
    held: Option<Decision>,
    inspected: usize,
}

fn solve(raw: &[Features], paired: bool, prune: bool) -> Result<Answer> {
    if !(2..=513).contains(&raw.len()) {
        return Err("invalid window".into());
    }
    let rows = raw.iter().map(Row::new).collect::<Result<Vec<_>>>()?;
    let mut direct = Top::default();
    let mut decayed = Top::default();
    let mut held = Top::default();
    let zero = &rows[0];
    let blank = resting()?;
    let null = zero.open + zero.close;
    let mut inspected = 0;
    for (i, a) in rows.iter().enumerate().skip(1) {
        let mut cells = None;
        for (j, b) in rows.iter().enumerate().skip(i) {
            let value = a.open + b.close;
            let base = Pick {
                left: i,
                right: j,
                value,
            };
            direct.offer(base);
            if !paired {
                continue;
            }
            let bound = value + a.outward.min(b.inward);
            if prune && !decayed.needed(bound) && !held.needed(bound) {
                continue;
            }
            if cells.is_none() {
                cells = Some(start(&blank, a, i)?);
            }
            let (change, still) = read(cells.as_ref().unwrap(), a, b, j)?;
            inspected += 1;
            decayed.offer(Pick {
                value: value + change,
                ..base
            });
            held.offer(Pick {
                value: value + still,
                ..base
            });
        }
    }
    let additive = direct.finish(null);
    if !paired {
        return Ok(Answer {
            additive,
            paired: None,
            held: None,
            inspected,
        });
    }
    let (shift, still) = read(&start(&blank, zero, 0)?, zero, zero, 0)?;
    Ok(Answer {
        additive,
        paired: Some(decayed.finish(null + shift)),
        held: Some(held.finish(null + still)),
        inspected,
    })
}

fn main() -> Result<()> {
    let stdin = io::stdin();
    let mut input = stdin.lock();
    let mut output = io::BufWriter::new(io::stdout().lock());
    loop {
        let mut header = [0u8; 5];
        if input.read(&mut header[..1])? == 0 {
            break;
        }
        input.read_exact(&mut header[1..])?;
        let n = u32::from_le_bytes(header[1..].try_into()?) as usize;
        if !(2..=513).contains(&n) || header[0] > 1 {
            return Err("invalid frame".into());
        }
        let mut rows = vec![[0.; 2 + 2 * DIM]; n];
        let mut block = [0u8; 4 * (2 + 2 * DIM)];
        for row in &mut rows {
            input.read_exact(&mut block)?;
            for (dst, bytes) in row.iter_mut().zip(block.as_chunks::<4>().0) {
                *dst = f32::from_le_bytes(*bytes);
            }
        }
        let answer = solve(&rows, header[0] == 1, true)?;
        serde_json::to_writer(&mut output, &answer)?;
        writeln!(output)?;
        output.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn negative_trace_and_delayed_endpoint() -> Result<()> {
        let mut x = [0.; 34];
        x[2] = -1.;
        x[18] = 1.;
        let a = Row::new(&x)?;
        let bank = start(&resting()?, &a, 1)?;
        assert_eq!(read(&bank, &a, &a, 1)?, (-Q * Q, -Q * Q));
        let (decay, held) = read(&bank, &a, &a, 5)?;
        assert_eq!(decay, -quantize((-1f32).exp(), Q) * Q);
        assert_eq!(held, -Q * Q);
        assert_eq!(read(&bank, &a, &a, 1)?, (-Q * Q, -Q * Q));
        Ok(())
    }

    #[test]
    fn crossed_preferences() -> Result<()> {
        let mut rows = [[0.; 34]; 5];
        rows[1][0] = 1.;
        rows[2][0] = 0.98;
        rows[1][2] = 1.;
        rows[2][2] = -1.;
        rows[3][18] = 1.;
        rows[4][18] = -1.;
        for k in [3, 4] {
            rows[k][1] = 3.;
            let s = solve(&rows, true, true)?;
            assert_eq!(s.additive.left, 0);
            let winner = s.paired.unwrap();
            assert_eq!((winner.left, winner.right), (k - 3, k - 1));
            rows[k][1] = 0.;
        }
        Ok(())
    }

    #[test]
    fn pruning_preserves_winner_and_runner_up() -> Result<()> {
        let mut seed = 103u32;
        let mut draw = || {
            seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
            (seed as f64 / u32::MAX as f64 * 2. - 1.) as f32
        };
        for n in [2, 3, 9, 23, 60] {
            let input: Vec<Features> = (0..n)
                .map(|_| std::array::from_fn(|i| draw() * if i < 2 { 9. } else { 1. }))
                .collect();
            let fast = solve(&input, true, true)?;
            let full = solve(&input, true, false)?;
            assert_eq!(fast.additive, full.additive);
            assert_eq!(fast.paired, full.paired);
            assert_eq!(fast.held, full.held);
            assert_eq!(full.inspected, (n - 1) * n / 2);
            if n > 8 {
                assert!(fast.inspected < full.inspected);
            }
        }
        Ok(())
    }

    #[test]
    fn ties_extremes_and_invalid_inputs() -> Result<()> {
        let all = [[1.; 34]; 5];
        let result = solve(&all, true, true)?;
        assert_eq!(
            result.paired.unwrap(),
            Decision {
                left: 0,
                right: 0,
                value: 6 * SCALE,
                null: 6 * SCALE,
                gap: Some(0)
            }
        );
        let mut edge = all;
        edge[2][0] = 1024.;
        edge[2][1] = 1024.;
        assert_eq!(
            solve(&edge, true, true)?.paired.unwrap().value,
            2052 * SCALE
        );
        assert!(solve(&edge[..1], true, true).is_err());
        edge[2][1] = f32::NAN;
        assert!(solve(&edge, false, true).is_err());
        edge[2][1] = 1.;
        edge[2][3] = 1.01;
        assert!(solve(&edge, true, true).is_err());
        Ok(())
    }
}
