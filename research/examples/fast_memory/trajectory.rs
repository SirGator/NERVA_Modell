//! Sentence-level feedback from the learner's own legal path. Contacts
//! keep their original two rails. The dynamic program and step size are
//! supplied explicitly; this is supervised, loss-augmented training.
use super::continuation::{Changes, Prior, Stats};
use super::{Lesson, Readout, Result, validate};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeSet;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Request {
    inputs: usize,
    outputs: usize,
    sentences: Vec<Vec<Lesson>>,
    predecessors: Vec<Vec<usize>>,
    rounds: Vec<Vec<usize>>,
    #[serde(default)]
    prior: Option<Prior>,
}

fn valid(prev: usize, tag: usize) -> bool {
    tag == 0 || tag % 2 == 1 || prev == tag || prev + 1 == tag
}

fn check(req: &Request) -> Result<()> {
    let n = req.sentences.len();
    let m = req.outputs;
    if !(3..=super::MAX_OUTPUTS).contains(&m)
        || m.is_multiple_of(2)
        || req.predecessors.len() != m + 1
        || req.sentences.is_empty()
        // English MTOP has 119,161 positions before any rehearsal.
        || req.sentences.iter().map(Vec::len).sum::<usize>() > 130_000
        || !(1..=32).contains(&req.rounds.len())
    {
        return Err("unsupported path course".into());
    }
    let mut transition = BTreeSet::new();
    for cues in &req.predecessors {
        validate(cues, req.inputs)?;
        if !cues.iter().all(|i| transition.insert(*i)) {
            return Err("duplicate transition".into());
        }
    }
    for sentence in &req.sentences {
        if !(1..=256).contains(&sentence.len()) {
            return Err("invalid sentence length".into());
        }
        let mut prev = m;
        for (cues, y) in sentence {
            validate(cues, req.inputs)?;
            if *y >= m || !valid(prev, *y) || cues.iter().any(|i| transition.contains(i)) {
                return Err("illegal teacher or input".into());
            }
            prev = *y;
        }
    }
    for round in &req.rounds {
        let mut used = vec![false; n];
        if round.len() != n
            || round
                .iter()
                .any(|&i| i >= n || std::mem::replace(&mut used[i], true))
        {
            return Err("wrong order".into());
        }
    }
    Ok(())
}

// The first row at index m is the start state. A tie takes the lowest
// predecessor and then the lowest final tag, as in the Python decoder.
fn competitor(words: &[Vec<f32>], edges: &[Vec<f32>], gold: &[Lesson]) -> (Vec<usize>, f64) {
    let m = edges.len() - 1;
    let mut parents = vec![0; words.len() * m];
    let mut best = vec![0.0_f64; m];
    let mut next = vec![0.0_f64; m];
    let mut teacher = 0.;
    let mut prev = m;
    for (pos, (x, (_, y))) in words.iter().zip(gold).enumerate() {
        teacher += f64::from(edges[prev][*y]) + f64::from(x[*y]);
        prev = *y;
        let row = &mut parents[pos * m..(pos + 1) * m];
        next.fill(f64::NEG_INFINITY);
        if pos == 0 {
            for j in 0..m {
                if valid(m, j) {
                    next[j] = f64::from(edges[m][j]);
                }
            }
        } else {
            for (p, &prior) in best.iter().enumerate() {
                if !prior.is_finite() {
                    continue;
                }
                let mut offer = |j: usize| {
                    let score = prior + f64::from(edges[p][j]);
                    if score > next[j] {
                        next[j] = score;
                        row[j] = p;
                    }
                };
                offer(0);
                for j in (1..m).step_by(2) {
                    offer(j);
                }
                if p > 0 {
                    offer(p + p % 2);
                }
            }
        }
        for j in 0..m {
            next[j] += f64::from(x[j]) + f64::from(j != *y);
        }
        std::mem::swap(&mut next, &mut best);
    }
    let mut j = (1..m).fold(0, |k, t| if best[t] > best[k] { t } else { k });
    let gap = (best[j] - teacher).max(0.);
    let mut path = vec![0; words.len()];
    for pos in (0..words.len()).rev() {
        path[pos] = j;
        j = parents[pos * m + j];
    }
    (path, gap)
}

fn difference(
    sequence: &[Lesson],
    predicted: &[usize],
    cues: &[Vec<usize>],
) -> (Changes, BTreeSet<usize>) {
    let mut changes = Changes::new();
    let mut touched = BTreeSet::new();
    let mut p = cues.len() - 1;
    let mut q = p;
    for ((word, y), &guess) in sequence.iter().zip(predicted) {
        let target = *y;
        if target != guess {
            for &i in word {
                *changes.entry((i, target)).or_default() += 1;
                *changes.entry((i, guess)).or_default() -= 1;
            }
        }
        if p != q || target != guess {
            touched.insert(p);
            touched.insert(q);
            for &i in &cues[p] {
                *changes.entry((i, target)).or_default() += 1;
            }
            for &i in &cues[q] {
                *changes.entry((i, guess)).or_default() -= 1;
            }
        }
        p = target;
        q = guess;
    }
    changes.retain(|_, v| *v != 0);
    (changes, touched)
}

pub(super) fn run(req: Request) -> Result<Value> {
    check(&req)?;
    let n = req.inputs;
    let m = req.outputs;
    let (mut net, gain) = match req.prior {
        Some(old) => {
            let (net, gain) = old.restore(n, m)?;
            (net, Some(gain))
        }
        None => (Readout::new(n, m)?, None),
    };
    let mut transitions = req
        .predecessors
        .iter()
        .map(|cue| net.present(cue))
        .collect::<Result<Vec<_>>>()?;
    let mut stats = Vec::new();
    for round in &req.rounds {
        let mut report = Stats::default();
        for &idx in round {
            let sentence = &req.sentences[idx];
            let signals = sentence
                .iter()
                .map(|(x, _)| net.present(x))
                .collect::<Result<Vec<_>>>()?;
            let (path, gap) = competitor(&signals, &transitions, sentence);
            if gap > 0. {
                let (d, touched) = difference(sentence, &path, &req.predecessors);
                report.update(&mut net, gain.as_ref(), d, gap)?;
                for k in touched {
                    transitions[k] = net.present(&req.predecessors[k])?;
                }
            }
            net.learned += 1;
        }
        stats.push(report.report());
    }
    Ok(json!({"state":net.snapshot(true),"stats":stats}))
}

#[cfg(test)]
mod tests {
    use super::*;
    fn tiny() -> Request {
        Request {
            inputs: 6,
            outputs: 3,
            sentences: vec![vec![(vec![0], 1), (vec![1], 2)]],
            predecessors: vec![vec![2], vec![3], vec![4], vec![5]],
            rounds: vec![vec![0]],
            prior: None,
        }
    }

    #[test]
    fn illegal_initial_continuation_and_order_are_rejected() {
        let mut r = tiny();
        r.sentences[0][0].1 = 2;
        assert!(check(&r).is_err());
        let mut r = tiny();
        r.rounds[0].push(0);
        assert!(check(&r).is_err());
        let mut r = tiny();
        r.predecessors[0] = vec![0];
        assert!(check(&r).is_err());
    }

    #[test]
    fn loss_augmented_search_matches_exhaustive_paths() {
        let words = vec![vec![1., 2., 50.], vec![3., 1., 2.], vec![1., 0., 4.]];
        let edges = vec![
            vec![0., 2., 9.],
            vec![0., 0., 3.],
            vec![1., 2., 0.],
            vec![2., 0., 8.],
        ];
        let gold = vec![(vec![0], 1), (vec![1], 2), (vec![1], 0)];
        let score = |path: &[usize], margin: bool| {
            let mut last = 3;
            let mut value = 0.;
            for (i, &j) in path.iter().enumerate() {
                if !valid(last, j) {
                    return f64::NEG_INFINITY;
                }
                value += f64::from(words[i][j])
                    + f64::from(edges[last][j])
                    + f64::from(margin && j != gold[i].1);
                last = j;
            }
            value
        };
        let (p, gap) = competitor(&words, &edges, &gold);
        let mut highest = f64::NEG_INFINITY;
        for n in 0..27 {
            let path = [n % 3, (n / 3) % 3, n / 9];
            highest = highest.max(score(&path, true));
        }
        assert_eq!(score(&p, true), highest);
        assert_eq!(gap, highest - score(&[1, 2, 0], false));
    }

    #[test]
    fn repeated_contacts_cancel_before_normalizing() {
        let labels = vec![(vec![0], 0), (vec![0], 1)];
        let (d, _) = difference(&labels, &[1, 0], &tiny().predecessors);
        assert!(d.keys().all(|&(i, _)| i != 0));
        assert_eq!(d.len(), 4);
    }

    #[test]
    fn restored_start_edge_protects_the_first_lesson() -> Result<()> {
        let mut r = tiny();
        r.sentences[0].pop();
        r.prior = Some(serde_json::from_value(json!({
            "state":{"outputs":3,"rows":[[],[],[],[],[],[[1,2.0]]]},
            "counts":[1,1,1,1,1,1],"rule":"direct"
        }))?);
        let result = run(r)?;
        assert_eq!(result["stats"][0]["updates"], 0);
        assert_eq!(result["state"]["rows"][5], json!([[1, 2.0]]));
        Ok(())
    }

    #[test]
    fn frozen_path_can_only_recruit_new_inputs() -> Result<()> {
        let mut r = tiny();
        r.inputs = 7;
        r.sentences[0][0].0.push(6);
        r.prior = Some(serde_json::from_value(json!({
            "state":{"outputs":3,"rows":[[],[],[],[],[],[]]},
            "counts":[0,1,1,1,1,1],"rule":"locked"
        }))?);
        let result = run(r)?;
        assert_eq!(result["stats"][0]["updates"], 1);
        for i in 0..6 {
            assert_eq!(result["state"]["rows"][i], json!([]));
        }
        assert_eq!(result["state"]["rows"][6], json!([[0, -1.], [1, 1.]]));
        Ok(())
    }

    #[test]
    fn one_update_includes_both_predecessors() -> Result<()> {
        let result = run(tiny())?;
        // Gap 2, four pairs of changed contacts, hence step 1/4.
        let rows = &result["state"]["rows"];
        assert_eq!(rows[0], json!([[0, -0.25], [1, 0.25]]));
        assert_eq!(rows[2], json!([[0, -0.25]]));
        assert_eq!(rows[3], json!([[2, 0.25]]));
        assert_eq!(rows[5], json!([[0, -0.25], [1, 0.25]]));
        Ok(())
    }
}
