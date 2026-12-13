//! Two opposing motor potentials learned from local normalized corrections.
//! Queries have a disjoint schema without targets, labels or example order.
use super::{Circuit, Result, check};
use nerva::primitives::Weight;
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{self, BufRead, Write};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Fitting {
    inputs: usize,
    cues: Vec<Vec<usize>>,
    positive: Vec<bool>,
    order: Vec<Vec<usize>>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Query {
    weights: Vec<f32>,
    cues: Vec<Vec<usize>>,
}

fn update(net: &mut Circuit, indices: &[usize], w: &[f32]) -> Result<()> {
    let mut edits = Vec::with_capacity(indices.len() * 2);
    for &i in indices {
        let first = net.weight(2 * i, 0).0;
        let second = net.weight(2 * i, 1).0;
        edits.push((first, Weight::new(w[i].max(0.))?));
        edits.push((second, Weight::new((-w[i]).max(0.))?));
    }
    net.sim.set_synapse_weights(&edits)?;
    Ok(())
}

fn read(net: &mut Circuit, cue: &[usize], w: &[f32]) -> Result<f32> {
    let out = net.measure(cue)?;
    let v = out[0] - out[1];
    let shadow = cue.iter().map(|&i| f64::from(w[i])).sum::<f64>();
    if !v.is_finite() || (f64::from(v) - shadow).abs() > 1e-4 {
        return Err("synaptic readout disagrees with weight sum".into());
    }
    Ok(v)
}

fn fit(task: Fitting) -> Result<Value> {
    let n = task.cues.len();
    let pos = task.positive.iter().filter(|&&b| b).count();
    if !(1..=512).contains(&task.inputs)
        || !(2..=10000).contains(&n)
        || task.positive.len() != n
        || pos == 0
        || pos == n
        || task.order.len() != 20
    {
        return Err("bad evidence lesson".into());
    }
    for cue in &task.cues {
        check(cue, task.inputs)?;
    }
    let mut net = Circuit::new(task.inputs, 2)?;
    let mut w = vec![0.; task.inputs];
    let mut average = vec![0_f64; task.inputs];
    for (epoch, indices) in task.order.into_iter().enumerate() {
        let mut seen = vec![false; n];
        if indices.len() != n {
            return Err("incomplete order".into());
        }
        for j in indices {
            if j >= n || seen[j] {
                return Err("invalid order".into());
            }
            seen[j] = true;
            let cue = &task.cues[j];
            let prediction = read(&mut net, cue, &w)?;
            let target = if task.positive[j] { 1. } else { -1. };
            let class = if task.positive[j] { pos } else { n - pos };
            // Each class contributes the same nominal total step per pass.
            let rate = 0.15 * (pos.min(n - pos) as f32) / (class as f32);
            let error = rate * (target - prediction) / (cue.len() as f32);
            for &i in cue {
                w[i] += error;
            }
            update(&mut net, cue, &w)?;
        }
        if epoch >= 10 {
            for (sum, &v) in average.iter_mut().zip(&w) {
                *sum += f64::from(v);
            }
        }
    }
    let weights: Vec<f32> = average.into_iter().map(|x| (x / 10.) as f32).collect();
    Ok(json!({"weights":weights,"measurements":20*n}))
}

fn predict(query: Query) -> Result<Value> {
    let n = query.weights.len();
    if !(1..=512).contains(&n)
        || query.cues.is_empty()
        || query.cues.len() > 10000
        || query
            .weights
            .iter()
            .any(|x| !x.is_finite() || x.abs() > 64.)
    {
        return Err("invalid evidence readout".into());
    }
    let mut net = Circuit::new(n, 2)?;
    update(&mut net, &(0..n).collect::<Vec<_>>(), &query.weights)?;
    let mut values = Vec::with_capacity(query.cues.len());
    for cue in &query.cues {
        values.push(read(&mut net, cue, &query.weights)?);
    }
    Ok(json!({"scores":values}))
}

pub(super) fn run(learning: bool) -> Result<()> {
    let mut stdout = io::stdout().lock();
    for line in io::stdin().lock().lines() {
        let line = line?;
        let res = if learning {
            fit(serde_json::from_str(&line)?)?
        } else {
            predict(serde_json::from_str(&line)?)?
        };
        serde_json::to_writer(&mut stdout, &res)?;
        writeln!(stdout)?;
        stdout.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn opposing_synapses_recover_both_classes() -> Result<()> {
        let record = fit(Fitting {
            inputs: 3,
            cues: vec![vec![0, 1], vec![0, 2]],
            positive: vec![false, true],
            order: vec![vec![0, 1]; 20],
        })?;
        let out = predict(Query {
            weights: serde_json::from_value(record["weights"].clone())?,
            cues: vec![vec![0, 1], vec![0, 2]],
        })?;
        assert!(out["scores"][0].as_f64().unwrap() < 0.);
        assert!(out["scores"][1].as_f64().unwrap() > 0.);
        Ok(())
    }
    #[test]
    fn test_time_cannot_supply_a_label() {
        assert!(
            serde_json::from_value::<Query>(json!({"weights":[1.],"cues":[[0]],"positive":[true]}))
                .is_err()
        );
    }
    #[test]
    fn training_cannot_omit_a_row() {
        assert!(
            fit(Fitting {
                inputs: 2,
                cues: vec![vec![0], vec![1]],
                positive: vec![false, true],
                order: vec![vec![0, 0]; 20]
            })
            .is_err()
        );
    }
}
