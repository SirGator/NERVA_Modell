//! Native delayed span proposals and a second population voting on their overlap.
//! Input has no words, correct answers, reference positions or labels.
use nerva::{
    config::NeuronConfig,
    core::{Neuron, NeuronId, Polarity},
    math::Position3D,
    primitives::SimTime,
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{self, BufRead, Write};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const KEEP: usize = 32;
const TICKETS: u32 = 8192;
const RESOLUTION: u32 = 2048;
const GAIN: f32 = 1.0 / ((TICKETS * RESOLUTION) as f32);
type Response = (usize, usize, f32);

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Task {
    first: Vec<[f32; 4]>,
    second: Vec<[f32; 4]>,
    rules: Vec<Rule>,
}

#[derive(Deserialize, Clone, Copy)]
#[serde(deny_unknown_fields)]
struct Rule {
    quarters: u32,
    temperature: f64,
    combine: bool,
    #[serde(default)]
    brevity: u32,
    #[serde(default)]
    exact: u32,
}

fn empty() -> Result<Neuron> {
    let params = NeuronConfig {
        membrane_tau_us: 64000.,
        resting_potential: 0.,
        reset_potential: 0.,
        threshold: 1e7,
        ..Default::default()
    };
    Ok(Neuron::new(
        NeuronId(0),
        Position3D::ORIGIN,
        Polarity::Excitatory,
        None,
        params,
        SimTime::ZERO,
    )?)
}

fn drive(cell: &mut Neuron, t: SimTime, impulse: f32) -> Result<f32> {
    if cell.integrate_input(t, impulse)?.is_some() || !cell.membrane_potential().is_finite() {
        return Err("invalid subthreshold reading".into());
    }
    Ok(cell.membrane_potential())
}

fn scan(values: &[[f32; 4]]) -> Result<Vec<Response>> {
    let blank = empty()?;
    let mut pending: Vec<(usize, Neuron)> = Vec::with_capacity(KEEP + 1);
    let mut best: Vec<Response> = Vec::with_capacity(2 * KEEP + 1);
    for (j, &[open, close, through, bonus]) in values.iter().enumerate() {
        if [open, close, through, bonus]
            .iter()
            .any(|x| !x.is_finite() || x.abs() > 1e4)
        {
            return Err("invalid input".into());
        }
        let t = SimTime((j as u64 + 1) * 1000);
        let mut start = blank.clone();
        drive(&mut start, t, open)?;
        let single = drive(&mut blank.clone(), t, open + close + bonus)?;
        for (i, cell) in &mut pending {
            let end = drive(&mut cell.clone(), t, through + close)?;
            best.push((*i, j, end));
            drive(cell, t, through)?;
        }
        best.push((j, j, single));
        best.sort_unstable_by(|a, b| b.2.total_cmp(&a.2).then(a.1.cmp(&b.1)).then(a.0.cmp(&b.0)));
        best.truncate(KEEP);
        pending.push((j, start));
        pending.sort_unstable_by(|a, b| {
            b.1.membrane_potential()
                .total_cmp(&a.1.membrane_potential())
                .then(a.0.cmp(&b.0))
        });
        pending.truncate(KEEP);
    }
    Ok(best)
}

// Largest remainders preserve each branch's budget, with stable order on ties.
fn apportion(list: &[Response], budget: u32, temperature: f64, brevity: u32) -> Result<Vec<u32>> {
    let mass: Vec<f64> = list
        .iter()
        .map(|x| {
            let len = (x.1 - x.0 + 1) as f64;
            let divisor = match brevity {
                0 => 1.,
                1 => len.sqrt(),
                _ => len,
            };
            ((f64::from(x.2) - f64::from(list[0].2)) / temperature).exp() / divisor
        })
        .collect();
    let sum: f64 = mass.iter().sum();
    let scaled: Vec<f64> = mass.iter().map(|v| v * f64::from(budget) / sum).collect();
    let mut units: Vec<u32> = scaled.iter().map(|v| v.floor() as u32).collect();
    let assigned: u32 = units.iter().sum();
    if assigned > budget || (budget - assigned) as usize > list.len() {
        return Err("invalid mass".into());
    }
    let mut order: Vec<usize> = (0..list.len()).collect();
    order.sort_by(|&a, &b| scaled[b].fract().total_cmp(&scaled[a].fract()));
    for &i in order.iter().take((budget - assigned) as usize) {
        units[i] += 1;
    }
    Ok(units)
}

#[derive(Clone, Copy, Debug, Eq, PartialEq, Ord, PartialOrd)]
struct Span {
    end: usize,
    start: usize,
}

impl Span {
    fn support(self, other: Self, exact: u32) -> u32 {
        if self == other {
            return RESOLUTION;
        }
        let intersection =
            (self.end.min(other.end) + 1).saturating_sub(self.start.max(other.start));
        let lengths = (self.end - self.start) + (other.end - other.start) + 2;
        ((4 - exact) as usize * 2 * RESOLUTION as usize * intersection / (4 * lengths)) as u32
    }
}

fn candidates(mut old: Vec<Span>, combine: bool) -> Vec<Span> {
    old.sort_unstable();
    old.dedup();
    if !combine {
        return old;
    }
    let mut starts: Vec<_> = old.iter().map(|v| v.start).collect();
    starts.sort_unstable();
    starts.dedup();
    let mut ends: Vec<_> = old.iter().map(|v| v.end).collect();
    ends.dedup();
    let mut all = Vec::new();
    for end in ends {
        for &start in &starts {
            if end < start {
                break;
            }
            all.push(Span { end, start });
        }
    }
    all
}

fn decide(a: &[Response], b: &[Response], rule: Rule) -> Result<Value> {
    if rule.quarters > 4
        || rule.brevity > 2
        || rule.exact > 2
        || ![0.5, 1.0, 1.5].contains(&rule.temperature)
    {
        return Err("unsupported rule".into());
    }
    let blank = empty()?;
    let mut active = Vec::new();
    let mut votes = Vec::new();
    let mut units = Vec::new();
    for (list, weight) in [(a, 4 - rule.quarters), (b, rule.quarters)] {
        let allocation = apportion(list, TICKETS / 4 * weight, rule.temperature, rule.brevity)?;
        if weight > 0 {
            for (&(start, end, _), &share) in list.iter().zip(&allocation) {
                let span = Span { end, start };
                active.push(span);
                if share > 0 {
                    votes.push((span, share));
                }
            }
        }
        units.push(allocation);
    }
    let pool = candidates(active, rule.combine);
    let mut winner = None;
    let mut best = -1_f32;
    let mut runner = -1_f32;
    for &candidate in &pool {
        let mut cell = blank.clone();
        let mut shadow = 0_u32;
        // Inputs arrive at the same instant, in units of 2^-24. Even
        // the largest possible partial sum is exactly representable.
        for &(span, count) in &votes {
            let current = span.support(candidate, rule.exact) * count;
            if current != 0 {
                drive(&mut cell, SimTime(1000), current as f32 * GAIN)?;
                shadow += current;
            }
        }
        let value = cell.membrane_potential();
        if shadow > TICKETS * RESOLUTION || value != shadow as f32 * GAIN {
            return Err("neuron disagrees with integer sum".into());
        }
        if value > best {
            runner = best;
            best = value;
            winner = Some(candidate);
        } else if value > runner {
            runner = value;
        }
    }
    let w = winner.ok_or("empty vote")?;
    Ok(
        json!({"start":w.start,"end":w.end,"value":(best/GAIN) as u32,
        "gap":(runner>=0.).then(||((best-runner)/GAIN) as u32),"count":pool.len(),"units":units}),
    )
}

fn run(task: Task) -> Result<Value> {
    let n = task.first.len();
    if !(1..=65536).contains(&n) || task.second.len() != n || task.rules.len() > 30 {
        return Err("invalid dimensions".into());
    }
    let first = scan(&task.first)?;
    let second = scan(&task.second)?;
    let votes = task
        .rules
        .into_iter()
        .map(|r| decide(&first, &second, r))
        .collect::<Result<Vec<_>>>()?;
    Ok(json!({"first":first,"second":second,"votes":votes}))
}

fn main() -> Result<()> {
    let mut out = io::stdout().lock();
    for line in io::stdin().lock().lines() {
        let result = run(serde_json::from_str(&line?)?)?;
        serde_json::to_writer(&mut out, &result)?;
        writeln!(out)?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn all_starts_agree_with_bounded_scan() -> Result<()> {
        let mut values = Vec::new();
        let mut seed = 821_u32;
        let mut draw = || {
            seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
            (seed as f32) / (u32::MAX as f32) - 0.5
        };
        for _ in 0..87 {
            values.push([draw(), draw(), draw(), draw()]);
        }
        let wanted = scan(&values)?;
        let mut all = Vec::new();
        for (i, &[open, close, _, bonus]) in values.iter().enumerate() {
            let mut cell = empty()?;
            drive(&mut cell, SimTime((i as u64 + 1) * 1000), open)?;
            all.push((
                i,
                i,
                drive(
                    &mut empty()?,
                    SimTime((i as u64 + 1) * 1000),
                    open + close + bonus,
                )?,
            ));
            for (j, &[_, end, through, _]) in values.iter().enumerate().skip(i + 1) {
                let t = SimTime((j as u64 + 1) * 1000);
                all.push((i, j, drive(&mut cell.clone(), t, through + end)?));
                drive(&mut cell, t, through)?;
            }
        }
        all.sort_by(|a, b| b.2.total_cmp(&a.2).then(a.1.cmp(&b.1)).then(a.0.cmp(&b.0)));
        assert_eq!(wanted, all[..KEEP]);
        Ok(())
    }

    #[test]
    fn ties_are_stable() -> Result<()> {
        let votes = apportion(&[(0, 0, 2.), (1, 1, 2.), (2, 2, 2.)], TICKETS, 1., 0)?;
        assert_eq!(votes, [2731, 2731, 2730]);
        let rows = scan(&[[0.; 4]; 40])?;
        assert_eq!(rows.len(), KEEP);
        assert_eq!(rows[0], (0, 0, 0.));
        assert_eq!(rows[1], (0, 1, 0.));
        assert_eq!(rows[2], (1, 1, 0.));
        Ok(())
    }

    #[test]
    fn endpoints_can_form_a_new_answer() -> Result<()> {
        let a = [(0, 2, 1.)];
        let b = [(2, 4, 1.)];
        let mut r = Rule {
            quarters: 2,
            temperature: 1.,
            combine: false,
            brevity: 0,
            exact: 0,
        };
        let first = decide(&a, &b, r)?;
        assert_eq!(first["start"], 0);
        assert_eq!(first["end"], 2);
        r.combine = true;
        let new = decide(&a, &b, r)?;
        assert_eq!(new["start"], 0);
        assert_eq!(new["end"], 4);
        assert_eq!(new["value"], 3 * (1 << 22));
        Ok(())
    }

    #[test]
    fn single_choice_and_zero_share() -> Result<()> {
        for q in 0..=4 {
            let rule = Rule {
                quarters: q,
                temperature: 0.5,
                combine: true,
                brevity: 0,
                exact: 0,
            };
            let r = decide(&[(0, 0, 0.)], &[(0, 0, 0.)], rule)?;
            assert_eq!(r["count"], 1);
            assert_eq!(r["value"], 1 << 24);
            assert_eq!(r["gap"], Value::Null);
        }
        let r = decide(
            &[(0, 0, 0.)],
            &[(1, 2, 0.)],
            Rule {
                quarters: 0,
                temperature: 1.5,
                combine: true,
                brevity: 0,
                exact: 0,
            },
        )?;
        assert_eq!(r["count"], 1);
        assert_eq!(r["end"], 0);
        Ok(())
    }

    #[test]
    fn brevity_and_exact_agreement_are_independent() -> Result<()> {
        let rows = [(0, 0, 1.), (0, 3, 1.)];
        let raw = apportion(&rows, 60, 1., 0)?;
        let sqrt = apportion(&rows, 60, 1., 1)?;
        let linear = apportion(&rows, 60, 1., 2)?;
        assert_eq!(raw, [30, 30]);
        assert_eq!(sqrt, [40, 20]);
        assert_eq!(linear, [48, 12]);
        let a = Span { start: 0, end: 0 };
        let b = Span { start: 0, end: 3 };
        assert_eq!(a.support(a, 2), RESOLUTION);
        assert_eq!(a.support(b, 2), 409);
        assert_eq!(a.support(b, 0), 819);
        let rule = Rule {
            quarters: 2,
            temperature: 1.,
            combine: false,
            brevity: 3,
            exact: 0,
        };
        assert!(decide(&rows, &rows, rule).is_err());
        Ok(())
    }

    #[test]
    fn reject_invalid_signals_and_answer_keys() {
        assert!(
            serde_json::from_str::<Task>(r#"{"first":[],"second":[],"rules":[],"answer":1}"#)
                .is_err()
        );
        assert!(scan(&[[0., 0., f32::NAN, 0.]]).is_err());
        assert!(
            run(Task {
                first: vec![],
                second: vec![],
                rules: vec![]
            })
            .is_err()
        );
        assert!(
            run(Task {
                first: vec![[1.; 4]],
                second: vec![],
                rules: vec![]
            })
            .is_err()
        );
    }
}
