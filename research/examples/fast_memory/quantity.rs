//! Rank candidate derivations from final answers. One volley for the question,
//! one per operand or relation, reused across derivations. No reference answer
//! or operator label on the prediction path.
use super::continuation::{Changes, Stats};
use super::{MAX_LESSONS, Readout, Result, Snapshot, validate};
use serde::Deserialize;
use serde_json::{Value, json};

const CHANNELS: usize = 9;
// [operation, first operand, optional second operand, optional relation].
// Index zero always contributes exactly once as the global question volley.
type Path = [u16; 4];

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Case {
    cues: Vec<Vec<usize>>,
    paths: Vec<Path>,
}

#[derive(Deserialize)]
#[serde(tag = "phase", rename_all = "snake_case", deny_unknown_fields)]
pub(super) enum Request {
    Train {
        width: usize,
        cases: Vec<Case>,
        good: Vec<Vec<usize>>,
        rounds: Vec<Vec<usize>>,
        fixed: bool,
    },
    Predict {
        state: Snapshot,
        cases: Vec<Case>,
    },
}

fn components(path: Path) -> impl Iterator<Item = usize> {
    let [_, a, b, c] = path;
    std::iter::once(0).chain([a, b, c].into_iter().filter(|v| *v != 0).map(usize::from))
}

impl Case {
    fn check(&self, width: usize) -> Result<()> {
        if !(2..=1024).contains(&self.cues.len()) || !(1..=4096).contains(&self.paths.len()) {
            return Err("invalid quantity case size".into());
        }
        for cue in &self.cues {
            validate(cue, width)?;
        }
        for &p in &self.paths {
            let [op, a, b, c] = p;
            if usize::from(op) >= CHANNELS
                || a == 0
                || components(p).any(|i| i >= self.cues.len())
                || a == b
                || a == c
                || (b != 0 && b == c)
                || (c != 0 && b == 0)
            {
                return Err("invalid quantity path".into());
            }
        }
        Ok(())
    }

    fn fire(&self, net: &mut Readout) -> Result<Vec<Vec<f32>>> {
        self.cues.iter().map(|cue| net.present(cue)).collect()
    }

    fn adjust(&self, changes: &mut Changes, index: usize, weight: i32) {
        let path = self.paths[index];
        for i in components(path) {
            for &k in &self.cues[i] {
                *changes.entry((k, usize::from(path[0]))).or_default() += weight;
            }
        }
    }

    fn rank(&self, volts: &[Vec<f32>], good: &[usize], fixed: bool) -> Option<(usize, usize, f64)> {
        let mut accept = None;
        let mut reject = None;
        let mut next = good.iter().copied().peekable();
        for (i, &p) in self.paths.iter().enumerate() {
            let score = components(p)
                .map(|k| f64::from(volts[k][usize::from(p[0])]))
                .sum::<f64>();
            let slot = if next.next_if_eq(&i).is_some() {
                // In the fixed control other correct derivations remain neutral.
                if fixed && accept.is_some() {
                    continue;
                }
                &mut accept
            } else {
                &mut reject
            };
            if slot.is_none_or(|(_, s)| score > s) {
                *slot = Some((i, score));
            }
        }
        let (yes, a) = accept?;
        let (no, b) = reject?;
        Some((yes, no, a - b))
    }
}

fn train(
    width: usize,
    cases: Vec<Case>,
    good: Vec<Vec<usize>>,
    rounds: Vec<Vec<usize>>,
    fixed: bool,
) -> Result<Value> {
    let n = cases.len();
    if !(1..=MAX_LESSONS).contains(&n) || n != good.len() || !(1..=8).contains(&rounds.len()) {
        return Err("invalid quantity lessons".into());
    }
    for (row, ids) in cases.iter().zip(&good) {
        row.check(width)?;
        validate(ids, row.paths.len())?;
    }
    let mut net = Readout::new(width, CHANNELS)?;
    let mut stats = Vec::new();
    for order in rounds {
        let mut report = Stats::default();
        let mut hits = 0;
        let mut seen = vec![false; n];
        if order.len() != n {
            return Err("incomplete quantity order".into());
        }
        for i in order {
            if i >= n || std::mem::replace(&mut seen[i], true) {
                return Err("invalid quantity order".into());
            }
            let row = &cases[i];
            let volts = row.fire(&mut net)?;
            if let Some((yes, no, margin)) = row.rank(&volts, &good[i], fixed) {
                hits += usize::from(margin > 0. || (margin == 0. && yes < no));
                if margin < 1. {
                    let mut d = Changes::new();
                    row.adjust(&mut d, yes, 1);
                    row.adjust(&mut d, no, -1);
                    d.retain(|_, v| *v != 0);
                    report.update(&mut net, None, d, 1. - margin)?;
                }
            } else {
                hits += 1;
            }
            net.learned += 1;
        }
        stats.push(json!({"hits":hits,"changes":report.report()}));
    }
    Ok(json!({"state":net.snapshot(true),"stats":stats}))
}

pub(super) fn run(req: Request) -> Result<Value> {
    match req {
        Request::Train {
            width,
            cases,
            good,
            rounds,
            fixed,
        } => train(width, cases, good, rounds, fixed),
        Request::Predict { state, cases } => {
            if state.outputs != CHANNELS || !(1..=10000).contains(&cases.len()) {
                return Err("invalid quantity prediction".into());
            }
            let mut net = Readout::restore(&state)?;
            let mut result = Vec::with_capacity(cases.len());
            for row in cases {
                row.check(net.rows.len())?;
                result.push(row.fire(&mut net)?);
            }
            Ok(json!(result))
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn row() -> Case {
        Case {
            cues: vec![vec![0], vec![1, 3], vec![2, 3], vec![2]],
            paths: vec![[2, 1, 0, 0], [2, 2, 0, 0], [6, 1, 2, 3]],
        }
    }

    #[test]
    fn compete_only_with_wrong_output() -> Result<()> {
        let c = row();
        let mut v = vec![vec![0.; CHANNELS]; 4];
        v[0][2] = 2.;
        v[0][6] = 1.;
        v[1][2] = 1.;
        v[2][6] = 4.;
        assert_eq!(c.rank(&v, &[0, 2], false), Some((2, 1, 3.)));
        assert_eq!(c.rank(&v, &[0, 2], true), Some((0, 1, 1.)));
        assert_eq!(c.rank(&v, &[0, 1, 2], false), None);
        Ok(())
    }

    #[test]
    fn common_cues_cancel_and_other_operations_are_unchanged() -> Result<()> {
        let doc = train(4, vec![row()], vec![vec![1]], vec![vec![0]], false)?;
        let state: Snapshot = serde_json::from_value(doc["state"].clone())?;
        assert!(state.rows[0].is_empty() && state.rows[3].is_empty());
        assert_eq!(state.rows[1], vec![(2, -0.5)]);
        assert_eq!(state.rows[2], vec![(2, 0.5)]);
        let v = run(Request::Predict {
            state,
            cases: vec![row()],
        })?;
        let vals = serde_json::from_value::<Vec<Vec<Vec<f32>>>>(v)?;
        assert_eq!(row().rank(&vals[0], &[1], false), Some((1, 2, 0.5)));
        Ok(())
    }

    #[test]
    fn reject_invalid_orders_labels_and_paths() {
        for p in [
            [9, 1, 0, 0],
            [0, 2, 2, 0],
            [6, 7, 0, 0],
            [6, 0, 2, 0],
            [6, 2, 0, 3],
        ] {
            let mut item = row();
            item.paths[0] = p;
            assert!(item.check(4).is_err());
        }
        for label in [vec![], vec![3], vec![1, 1]] {
            assert!(train(4, vec![row()], vec![label], vec![vec![0]], false).is_err());
        }
        assert!(train(4, vec![row()], vec![vec![0]], vec![vec![1]], false).is_err());
        assert!(
            train(
                4,
                vec![row(), row()],
                vec![vec![0], vec![0]],
                vec![vec![1, 1]],
                false
            )
            .is_err()
        );
    }
}
