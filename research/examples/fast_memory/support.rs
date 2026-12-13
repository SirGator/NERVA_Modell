//! Two separate predictions: the selected text is correct, or no answer exists.
//! A missed but answerable question teaches zero on both channels.
//! At inference the existing Probe request returns both membrane potentials.

use super::{Contact, MAX_LESSONS, Readout, Result};
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Clone, Copy, Debug, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Outcome {
    Correct,
    Absent,
    Missed,
}

impl Outcome {
    fn targets(self) -> [f32; 2] {
        match self {
            Self::Correct => [1., 0.],
            Self::Absent => [0., 1.],
            Self::Missed => [0., 0.],
        }
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Course {
    inputs: usize,
    lessons: Vec<(Vec<usize>, Outcome)>,
    rounds: Vec<Vec<usize>>,
}

// At each active contact the same local postsynaptic residual is applied.
// A single presentation moves the two output voltages one quarter towards
// their respective targets when the same cue is presented again in isolation.
fn teach(net: &mut Readout, cue: &[usize], outcome: Outcome) -> Result<[f64; 2]> {
    let y = net.present(cue)?;
    let goals = outcome.targets();
    let mut error = [0.; 2];
    let n = net.inputs.len();
    for j in 0..2 {
        let residual = goals[j] - y[j];
        error[j] = f64::from(residual).powi(2);
        if residual == 0. {
            continue;
        }
        let step = 0.25 * residual / cue.len() as f32;
        for &i in cue {
            let row = &mut net.rows[i];
            let pos = match row.binary_search_by_key(&j, |c| c.output) {
                Ok(k) => k,
                Err(k) => {
                    row.insert(k, Contact::new(i, j, n, 2)?);
                    k
                }
            };
            row[pos].add(net.learned, step)?;
        }
    }
    net.learned += 1;
    Ok(error)
}

pub(super) fn train(course: Course) -> Result<Value> {
    let n = course.lessons.len();
    if !(1..=MAX_LESSONS).contains(&n) || !(1..=16).contains(&course.rounds.len()) {
        return Err("invalid support course".into());
    }
    let mut net = Readout::new(course.inputs, 2)?;
    let mut reports = Vec::new();
    for ids in course.rounds {
        if ids.len() != n {
            return Err("incomplete support course".into());
        }
        let mut seen = vec![false; n];
        let mut sum = [0.; 2];
        for i in ids {
            if i >= n || seen[i] {
                return Err("bad support permutation".into());
            }
            seen[i] = true;
            let (cue, target) = &course.lessons[i];
            let err = teach(&mut net, cue, *target)?;
            for j in 0..2 {
                sum[j] += err[j];
            }
        }
        reports.push(sum.map(|x| x / n as f64));
    }
    Ok(json!({"state":net.snapshot(true),"stats":reports}))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn separate_misses_from_missing_evidence() -> Result<()> {
        let mut n = Readout::new(4, 2)?;
        teach(&mut n, &[0, 2], Outcome::Correct)?;
        assert_eq!(n.present(&[0, 2])?, [0.25, 0.]);
        assert_eq!(n.present(&[1, 3])?, [0., 0.]);
        teach(&mut n, &[0, 2], Outcome::Missed)?;
        assert_eq!(n.present(&[0, 2])?, [0.1875, 0.]);
        teach(&mut n, &[0, 2], Outcome::Absent)?;
        assert_eq!(n.present(&[0, 2])?, [0.140625, 0.25]);
        assert_eq!(n.present(&[2, 3])?, [0.0703125, 0.125]);
        Ok(())
    }
    #[test]
    fn snapshot_averages_completed_presentations() -> Result<()> {
        let mut n = Readout::new(4, 2)?;
        teach(&mut n, &[0], Outcome::Absent)?;
        teach(&mut n, &[0], Outcome::Correct)?;
        let mut p = Readout::restore(&n.snapshot(true))?;
        assert_eq!(p.present(&[0])?, [0.125, 0.21875]);
        assert_eq!(p.present(&[1])?, [0., 0.]);
        Ok(())
    }
    #[test]
    fn no_partial_course_or_repeated_contact() {
        for ids in [vec![0, 0], vec![0], vec![0, 2]] {
            let c = Course {
                inputs: 4,
                lessons: vec![(vec![0], Outcome::Missed); 2],
                rounds: vec![ids],
            };
            assert!(train(c).is_err());
        }
        for cue in [vec![], vec![3, 3], vec![4]] {
            let c = Course {
                inputs: 4,
                lessons: vec![(cue, Outcome::Correct)],
                rounds: vec![vec![0]],
            };
            assert!(train(c).is_err());
        }
    }
}
