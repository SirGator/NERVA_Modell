//! Apply a second course directly to a published readout. The address prefix and
//! its usage counters refer to the first course. The suffix starts unconnected.
//! The scale is computed after cancellation of repeated path features.
use super::{
    Contact, Lesson, MAX_INPUTS, MAX_LESSONS, Readout, Result, Snapshot, strongest, validate,
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeMap;

pub(super) type Changes = BTreeMap<(usize, usize), i32>;

#[derive(Clone, Copy, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
enum Rule {
    Direct,
    Uniform,
    Local,
    Locked,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Prior {
    state: Snapshot,
    counts: Vec<u32>,
    rule: Rule,
}

pub(super) struct Gain {
    factors: Vec<f64>,
    uniform: bool,
}

impl Prior {
    pub(super) fn restore(mut self, width: usize, outputs: usize) -> Result<(Readout, Gain)> {
        let n = self.state.rows.len();
        if n == 0
            || n > width
            || width > MAX_INPUTS
            || self.state.outputs != outputs
            || self.counts.len() != n
        {
            return Err("invalid transfer dimensions".into());
        }
        let mut factors = vec![1.; width];
        for (f, n) in factors.iter_mut().zip(self.counts) {
            *f = match self.rule {
                Rule::Direct => 1.,
                Rule::Locked => 0.,
                Rule::Local | Rule::Uniform => 1. / (1. + f64::from(n)),
            };
        }
        self.state.rows.resize_with(width, Vec::new);
        Ok((
            Readout::restore(&self.state)?,
            Gain {
                factors,
                uniform: self.rule == Rule::Uniform,
            },
        ))
    }
}

#[derive(Default)]
pub(super) struct Stats {
    updates: usize,
    collisions: usize,
    clipped: usize,
}

impl Stats {
    pub(super) fn report(self) -> Value {
        json!({"updates":self.updates,"collisions":self.collisions,"clipped":self.clipped})
    }

    pub(super) fn update(
        &mut self,
        net: &mut Readout,
        gain: Option<&Gain>,
        d: Changes,
        gap: f64,
    ) -> Result<()> {
        let mut raw = 0.;
        let mut norm = 0.;
        for (&(i, _), &v) in &d {
            let square = f64::from(v).powi(2);
            raw += square;
            norm += square * gain.map_or(1., |g| g.factors[i]);
        }
        if norm == 0. {
            self.collisions += 1;
            return Ok(());
        }
        let step = (gap / norm).min(1.);
        self.clipped += usize::from(gap > norm);
        let n = net.rows.len();
        let m = net.outputs.len();
        for ((i, j), amount) in d {
            let factor = gain.map_or(1., |g| if g.uniform { norm / raw } else { g.factors[i] });
            if factor == 0. {
                continue;
            }
            let row = &mut net.rows[i];
            let k = match row.binary_search_by_key(&j, |c| c.output) {
                Ok(k) => k,
                Err(k) => {
                    row.insert(k, Contact::new(i, j, n, m)?);
                    k
                }
            };
            row[k].add(net.learned, (step * factor * f64::from(amount)) as f32)?;
        }
        self.updates += 1;
        Ok(())
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Request {
    prior: Prior,
    inputs: usize,
    lessons: Vec<Lesson>,
    rounds: Vec<Vec<usize>>,
}

pub(super) fn run(req: Request) -> Result<Value> {
    let n = req.lessons.len();
    let m = req.prior.state.outputs;
    if !(1..=MAX_LESSONS).contains(&n) || !(1..=32).contains(&req.rounds.len()) {
        return Err("invalid transfer course".into());
    }
    for (cue, y) in &req.lessons {
        validate(cue, req.inputs)?;
        if *y >= m {
            return Err("invalid target".into());
        }
    }
    let (mut net, gain) = req.prior.restore(req.inputs, m)?;
    let mut reports = Vec::new();
    for order in req.rounds {
        if order.len() != n {
            return Err("invalid order length".into());
        }
        let mut seen = vec![false; n];
        let mut stats = Stats::default();
        for idx in order {
            if idx >= n || std::mem::replace(&mut seen[idx], true) {
                return Err("expected permutation".into());
            }
            let (cue, target) = &req.lessons[idx];
            let x = net.present(cue)?;
            let other = strongest(&x, Some(*target));
            let gap = 1. + f64::from(x[other]) - f64::from(x[*target]);
            if gap > 0. {
                let d = cue
                    .iter()
                    .flat_map(|&i| [((i, *target), 1), ((i, other), -1)])
                    .collect();
                stats.update(&mut net, Some(&gain), d, gap)?;
            }
            net.learned += 1;
        }
        reports.push(stats.report());
    }
    Ok(json!({"state":net.snapshot(true),"stats":reports}))
}

#[cfg(test)]
mod tests {
    use super::*;
    fn job(rule: Rule) -> Request {
        Request {
            prior: Prior {
                state: Snapshot {
                    outputs: 2,
                    rows: vec![vec![(0, 0.5)]],
                },
                counts: vec![2],
                rule,
            },
            inputs: 2,
            lessons: vec![(vec![0, 1], 1)],
            rounds: vec![vec![0]],
        }
    }

    #[test]
    fn protected_and_fresh_inputs_preserve_teacher_progress() -> Result<()> {
        for rule in [Rule::Direct, Rule::Uniform, Rule::Local, Rule::Locked] {
            let value = run(job(rule))?;
            let saved: Snapshot = serde_json::from_value(value["state"].clone())?;
            let mut net = Readout::restore(&saved)?;
            let y = net.present(&[0, 1])?;
            assert!((y[1] - y[0] - 1.).abs() < 1e-6);
            let old = net.present(&[0])?;
            match rule {
                Rule::Direct | Rule::Uniform => assert_eq!(old, [0.125, 0.375]),
                Rule::Locked => assert_eq!(old, [0.5, 0.]),
                Rule::Local => assert_eq!(old, [0.3125, 0.1875]),
            }
        }
        Ok(())
    }

    #[test]
    fn no_plastic_direction_is_reported_without_growth() -> Result<()> {
        let mut req = job(Rule::Locked);
        req.lessons[0].0 = vec![0];
        let value = run(req)?;
        assert_eq!(value["stats"][0]["collisions"], 1);
        assert_eq!(value["state"]["rows"], json!([[[0, 0.5]], []]));
        Ok(())
    }

    #[test]
    fn cap_and_matching_control_observe_the_same_local_shortfall() -> Result<()> {
        for rule in [Rule::Local, Rule::Uniform] {
            let mut req = job(rule);
            req.prior.state.rows[0][0].1 = 9.;
            let value = run(req)?;
            assert_eq!(value["stats"][0]["clipped"], 1);
            let saved: Snapshot = serde_json::from_value(value["state"].clone())?;
            let y = Readout::restore(&saved)?.present(&[0, 1])?;
            assert!((y[1] - y[0] + 9. - 8. / 3.).abs() < 1e-5);
        }
        Ok(())
    }

    #[test]
    fn invalid_continuations_are_rejected() {
        let mut req = job(Rule::Local);
        req.prior.counts.clear();
        assert!(run(req).is_err());
        let mut req = job(Rule::Local);
        req.inputs = 1;
        assert!(run(req).is_err());
        let mut req = job(Rule::Local);
        req.lessons[0].1 = 2;
        assert!(run(req).is_err());
        let mut req = job(Rule::Local);
        req.rounds[0][0] = 1;
        assert!(run(req).is_err());
    }
}
