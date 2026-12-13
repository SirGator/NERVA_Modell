//! Read a sequence of currents without materializing the triangular span table.
//! The caller supplies four drives per position. No words, labels or proposed
//! answer boundaries cross this interface. The NERVA cells stay subthreshold.
use super::{Result, id};
use nerva::{
    config::NeuronConfig,
    core::{Neuron, Polarity},
    math::Position3D,
    primitives::SimTime,
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{self, BufRead, Write};

const STEP: u64 = 1000;
const TAU: f32 = 64000.;
const MAX_TOKENS: usize = 65536;

#[derive(Clone, Copy, PartialEq, Default, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Mode {
    #[default]
    Full,
    NoInner,
    Word,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Input {
    currents: Vec<[f32; 4]>,
    #[serde(default)]
    mode: Mode,
    #[serde(default)]
    trace: bool,
}

fn empty() -> Result<Neuron> {
    let params = NeuronConfig {
        membrane_tau_us: TAU,
        resting_potential: 0.,
        reset_potential: 0.,
        threshold: 1e7,
        ..Default::default()
    };
    Ok(Neuron::new(
        id(0),
        Position3D::ORIGIN,
        Polarity::Excitatory,
        None,
        params,
        SimTime::ZERO,
    )?)
}

fn drive(cell: &mut Neuron, t: SimTime, impulse: f32) -> Result<f32> {
    if cell.integrate_input(t, impulse)?.is_some() {
        return Err("unexpected threshold crossing".into());
    }
    Ok(cell.membrane_potential())
}

fn scan(input: Input) -> Result<Value> {
    let n = input.currents.len();
    if !(1..=MAX_TOKENS).contains(&n) {
        return Err("invalid current sequence length".into());
    }
    let blank = empty()?;
    // The strongest surviving start suffices for the answer. Keep another
    // for the runner-up, which can close on exactly the same word.
    let mut pending: Vec<(usize, Neuron)> = Vec::with_capacity(3);
    let mut finalists: Vec<(usize, usize, f32)> = Vec::with_capacity(5);
    let mut best = (0, 0, f32::NEG_INFINITY);
    let mut second_end = f32::NEG_INFINITY;
    let mut log = vec![];
    for (j, [open, close, through, bonus]) in input.currents.into_iter().enumerate() {
        if [open, close, through, bonus]
            .iter()
            .any(|x| !x.is_finite() || x.abs() > 1e4)
        {
            return Err("invalid drive".into());
        }
        let t = SimTime((j as u64 + 1) * STEP);
        let mut new = blank.clone();
        let launch = drive(&mut new, t, open)?;
        let single = drive(&mut blank.clone(), t, open + close + bonus)?;
        let mut end = (j, single);
        let pulse = if input.mode == Mode::NoInner {
            0.
        } else {
            through
        };
        for (i, cell) in &mut pending {
            // Sum simultaneous inputs once per cell. Do not feed the
            // closing impulse or the singleton bonus to the next word.
            let voltage = drive(&mut cell.clone(), t, pulse + close)?;
            drive(cell, t, pulse)?;
            if voltage > end.1 || (voltage == end.1 && *i < end.0) {
                end = (*i, voltage);
            }
            finalists.push((*i, j, voltage));
        }
        finalists.push((j, j, single));
        finalists
            .sort_unstable_by(|a, b| b.2.total_cmp(&a.2).then(a.1.cmp(&b.1)).then(a.0.cmp(&b.0)));
        finalists.truncate(2);
        if input.mode != Mode::Word {
            pending.push((j, new));
            pending.sort_unstable_by(|a, b| {
                b.1.membrane_potential()
                    .total_cmp(&a.1.membrane_potential())
                    .then(a.0.cmp(&b.0))
            });
            pending.truncate(2);
        }
        if end.1 > best.2 {
            second_end = best.2;
            best = (end.0, j, end.1);
        } else {
            second_end = second_end.max(end.1);
        }
        if input.trace {
            let (start, charge) = pending
                .first()
                .map_or((j, launch), |(i, v)| (*i, v.membrane_potential()));
            log.push(json!([start, charge, end.0, end.1]));
        }
    }
    let gap = (n > 1).then_some(best.2 - second_end);
    let runner = finalists.get(1);
    let margin = runner.map(|r| best.2 - r.2);
    Ok(
        json!({"start":best.0,"end":best.1,"strength":best.2,"other_end_gap":gap,
              "count":n,"runner":runner,"margin":margin,"trace":log}),
    )
}

pub(super) fn run() -> Result<()> {
    let mut stdout = io::stdout().lock();
    for line in io::stdin().lock().lines() {
        let input: Input = serde_json::from_str(&line?)?;
        serde_json::to_writer(&mut stdout, &scan(input)?)?;
        writeln!(stdout)?;
        stdout.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn brute(values: &[[f32; 4]], mode: Mode) -> (usize, usize, f64) {
        let leak = (-1.0_f64 / 64.).exp();
        let mut winner = (0, 0, f64::NEG_INFINITY);
        for j in 0..values.len() {
            let first = if mode == Mode::Word { j } else { 0 };
            for i in first..=j {
                let mut v = f64::from(values[i][0]);
                for row in &values[i + 1..j + 1] {
                    v *= leak;
                    if mode != Mode::NoInner {
                        v += f64::from(row[2]);
                    }
                }
                v += f64::from(values[j][1]);
                if i == j {
                    v += f64::from(values[j][3]);
                }
                if v > winner.2 {
                    winner = (i, j, v);
                }
            }
        }
        winner
    }

    #[test]
    fn all_intervals_agree_on_generated_traces() -> Result<()> {
        let mut seed = 6001_u32;
        for n in 1..=35 {
            let data: Vec<[f32; 4]> = (0..n)
                .map(|_| {
                    std::array::from_fn(|_| {
                        seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
                        (seed >> 8) as f32 / 4194304. - 2.
                    })
                })
                .collect();
            for mode in [Mode::Full, Mode::NoInner, Mode::Word] {
                let out = scan(Input {
                    currents: data.clone(),
                    trace: true,
                    mode,
                })?;
                let (i, j, v) = brute(&data, mode);
                assert_eq!(out["start"], i);
                assert_eq!(out["end"], j);
                assert!((out["strength"].as_f64().unwrap() - v).abs() < 2e-5);
                assert_eq!(out["trace"].as_array().unwrap().len(), n);
            }
        }
        Ok(())
    }

    #[test]
    fn closest_alternative_can_have_the_same_end() -> Result<()> {
        let v = scan(Input {
            currents: vec![[2., -7., 0., 0.], [1., 4., 0., 0.]],
            trace: false,
            mode: Mode::Full,
        })?;
        assert_eq!(v["start"], 0);
        assert_eq!(v["end"], 1);
        assert_eq!(v["runner"][0], 1);
        assert_eq!(v["runner"][1], 1);
        assert!(v["margin"].as_f64().unwrap() < 1.);
        assert!(v["other_end_gap"].as_f64().unwrap() > 10.);
        Ok(())
    }

    #[test]
    fn singleton_cannot_inflate_a_later_span() -> Result<()> {
        let winner = scan(Input {
            currents: vec![[1., 0., 0., 20.], [0., 3., 1., 0.]],
            trace: false,
            mode: Mode::Full,
        })?;
        assert_eq!(winner["end"], 0);
        assert_eq!(winner["strength"], 21.);
        Ok(())
    }

    #[test]
    fn negative_candidates_and_first_tie_survive() -> Result<()> {
        let v = scan(Input {
            currents: vec![[-2., -3., -4., -1.]],
            trace: false,
            mode: Mode::Full,
        })?;
        assert_eq!(v["strength"], -6.);
        assert!(v["other_end_gap"].is_null());
        let v = scan(Input {
            currents: vec![[0.; 4]; 9],
            trace: false,
            mode: Mode::Full,
        })?;
        assert_eq!(v["start"], 0);
        assert_eq!(v["end"], 0);
        assert_eq!(v["other_end_gap"], 0.);
        Ok(())
    }

    #[test]
    fn forbids_label_fields_and_invalid_drive() {
        assert!(
            serde_json::from_value::<Input>(json!({"currents":[[1.,2.,3.,4.]],"answer":"x"}))
                .is_err()
        );
        for currents in [
            vec![],
            vec![[f32::NAN; 4]],
            vec![[f32::INFINITY; 4]],
            vec![[1e7; 4]],
        ] {
            assert!(
                scan(Input {
                    currents,
                    trace: false,
                    mode: Mode::Full
                })
                .is_err()
            );
        }
    }
}
