//! Grow bundles from movement timing alone. Each candidate exchanges two contacts
//! of the same kind at two recipients. It can never create a new source or target.

use super::{Brain, COPY, EYE, Plan, RELAY, Result, SENSE, WINDOW, graph::SIDE_START};
use crate::layout::Draw;
use nerva::{
    core::{NeuronId, SimTime, SynapseId},
    development::{DevelopmentPlan, FormationConfig, PlannedFormation, PlannedPruning},
    primitives::Weight,
    runtime::ObservationEvent,
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeSet;

type Row = [usize; 6];
type Matrix = [[i32; 16]; 16];
type Trace = [u16; 16];

#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Rule {
    Fixed,
    Align,
    Shuffle,
    Random,
    Scatter,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Formation {
    rule: Rule,
    rounds: usize,
    inputs: Vec<Vec<usize>>,
}

fn contact(i: usize, k: usize) -> SynapseId {
    SynapseId((SIDE_START + 22 * i + 16 + k) as u64)
}

fn inspect(sim: &Brain, p: &Plan) -> Result<Vec<Row>> {
    let mut groups = Vec::new();
    for target in 0..SENSE - RELAY {
        let mut row = [0; 6];
        for (k, v) in row.iter_mut().enumerate() {
            let edge = sim
                .network()
                .synapse(contact(target, k))
                .ok_or("missing movement contact")?;
            let src = edge.pre().0 as usize;
            if !(COPY..RELAY).contains(&src)
                || edge.post() != NeuronId((RELAY + target) as u64)
                || edge.delay_us() != 400
                || edge.weight().get() != p.movement
                || !edge.is_enabled()
                || edge.is_plastic() != p.learn_inputs
            {
                return Err("wrong copy endpoint, delay, strength or plasticity".into());
            }
            *v = src - COPY;
        }
        if row.iter().collect::<BTreeSet<_>>().len() != 6 {
            return Err("repeated movement input".into());
        }
        groups.push(row);
    }
    Ok(groups)
}

fn observe(sim: &Brain, inputs: &[Vec<usize>]) -> Result<Vec<Trace>> {
    let mut traces = Vec::new();
    for q in inputs {
        let mut probe = sim.diagnostic_fork()?;
        probe.freeze_learning();
        for &i in q {
            probe.schedule_external_input(SimTime(1), NeuronId(i as u64), 1.6)?;
        }
        probe.run_until(SimTime(WINDOW))?;
        let mut observed = [0; 16];
        for event in probe.drain_event_log().into_events() {
            if let ObservationEvent::SpikeEmitted(s) = event {
                let i = s.neuron_id.0 as usize;
                if (COPY..RELAY).contains(&i) {
                    if observed[i - COPY] != 0 {
                        return Err("repeated copy during development".into());
                    }
                    observed[i - COPY] = s.time.0.try_into()?;
                }
            }
        }
        traces.push(observed);
    }
    Ok(traces)
}

fn coincidences(trace: &[Trace]) -> Matrix {
    let mut counts = [[0; 16]; 16];
    for q in trace {
        for (i, &x) in q.iter().enumerate() {
            for (j, &y) in q.iter().enumerate().take(i) {
                if x != 0 && y != 0 && x.abs_diff(y) <= 200 {
                    counts[i][j] += 1;
                    counts[j][i] += 1;
                }
            }
        }
    }
    counts
}

fn value(row: &Row, pairs: &Matrix) -> i32 {
    row.iter()
        .enumerate()
        .map(|(i, &s)| row[..i].iter().map(|&x| pairs[x][s]).sum::<i32>())
        .sum()
}

fn step(left: &mut Row, right: &mut Row, weights: &Matrix, rule: Rule, order: &[usize]) -> bool {
    let start = value(left, weights) + value(right, weights);
    let mut best = 0;
    let mut choice = None;
    for &code in order {
        let (i, j) = (code / 6, code % 6);
        if left.contains(&right[j]) || right.contains(&left[i]) {
            continue;
        }
        let mut x = *left;
        let mut y = *right;
        std::mem::swap(&mut x[i], &mut y[j]);
        let gain = value(&x, weights) + value(&y, weights) - start;
        let diff = match rule {
            Rule::Align | Rule::Shuffle => gain,
            Rule::Scatter => -gain,
            Rule::Random => 1,
            Rule::Fixed => 0,
        };
        if diff > best {
            best = diff;
            choice = Some((x, y));
        }
    }
    if let Some((x, y)) = choice {
        *left = x;
        *right = y;
        true
    } else {
        false
    }
}

fn counts(rows: &[Row]) -> [usize; 16] {
    let mut result = [0; 16];
    for &s in rows.iter().flatten() {
        result[s] += 1;
    }
    result
}

fn arrange(seed: u64, rows: &mut [Row], trace: &[Trace], rule: Rule, rounds: usize) -> Vec<usize> {
    let lookup = coincidences(trace);
    let mut random = Draw(seed ^ 0x855c_314f);
    let mut indices: Vec<_> = (0..rows.len()).collect();
    let mut proposals: Vec<_> = (0..36).collect();
    let mut changes = Vec::new();
    for _ in 0..rounds {
        random.shuffle(&mut indices);
        let mut n = 0;
        for &[a, b] in indices.as_chunks::<2>().0 {
            random.shuffle(&mut proposals);
            let mut x = rows[a];
            let mut y = rows[b];
            if step(&mut x, &mut y, &lookup, rule, &proposals) {
                rows[a] = x;
                rows[b] = y;
                n += 1;
            }
        }
        changes.push(n);
    }
    changes
}

fn replace(sim: &mut Brain, p: &Plan, rows: &[Row]) -> Result<()> {
    let mut test = sim.diagnostic_fork()?;
    let mut cut = DevelopmentPlan::default();
    let mut grow = DevelopmentPlan::default();
    for (i, r) in rows.iter().enumerate() {
        let target = NeuronId((RELAY + i) as u64);
        for (j, &src) in r.iter().enumerate() {
            cut.prunings.push(PlannedPruning {
                synapse_id: contact(i, j),
                target,
            });
            grow.formations.push(PlannedFormation {
                source: NeuronId((COPY + src) as u64),
                target,
                score: 0.,
            });
        }
    }
    let rules = FormationConfig {
        initial_weight: Weight::new(p.movement)?,
        delay_us: 400,
        plastic: p.learn_inputs,
        drive_consumption: 0.,
        ..Default::default()
    };
    let first = contact(0, 0);
    cut.commit(&mut test, &rules, first)?;
    let planted = grow.commit(&mut test, &rules, first)?;
    if planted.len() != 768
        || sim.network().synapse_count() != test.network().synapse_count()
        || inspect(&test, p)? != rows
    {
        return Err("movement topology was not restored as planned".into());
    }
    *sim = test;
    Ok(())
}

impl Formation {
    pub(super) fn apply(&self, sim: &mut Brain, p: &Plan, seed: u64) -> Result<Value> {
        if self.inputs.is_empty()
            || self.inputs.len() > 128
            || !(1..=64).contains(&self.rounds)
            || self.inputs.iter().any(|q| {
                q.iter().any(|&i| i >= EYE) || q.iter().collect::<BTreeSet<_>>().len() != q.len()
            })
            || sim.current_time() != SimTime::ZERO
            || sim.pending_event_count() != 0
        {
            return Err("invalid development history or active graph".into());
        }
        let before = inspect(sim, p)?;
        let observed = observe(sim, &self.inputs)?;
        let mut trace = observed.clone();
        if self.rule == Rule::Shuffle {
            let mut rng = Draw(seed ^ 0x368a_1451);
            let mut order: Vec<_> = (0..trace.len()).collect();
            for cell in 0..16 {
                rng.shuffle(&mut order);
                for (i, q) in trace.iter_mut().enumerate() {
                    q[cell] = observed[order[i]][cell];
                }
            }
        }
        let mut after = before.clone();
        let accepted = arrange(seed, &mut after, &trace, self.rule, self.rounds);
        if counts(&before) != counts(&after) {
            return Err("movement output degree changed".into());
        }
        replace(sim, p, &after)?;
        Ok(
            json!({"before":before,"after":after,"observed":observed,"used":trace,"accepted":accepted}),
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn gains_use_only_coincidence_not_source_addresses() {
        let mask = [1, 4, 5, 7, 9, 10, 12, 15];
        let a = std::array::from_fn(|i| if mask.contains(&i) { 1600 } else { 0 });
        let b = std::array::from_fn(|i| if mask.contains(&i) { 0 } else { 1024 });
        let data = [a, b];
        let mut rows = [[1, 4, 5, 3, 6, 8], [7, 9, 10, 0, 2, 11]];
        let initial = counts(&rows);
        let edits = arrange(11, &mut rows, &data, Rule::Align, 6);
        assert_eq!(edits.iter().sum::<usize>(), 3);
        assert_eq!(counts(&rows), initial);
        for row in rows {
            assert!(
                row.iter()
                    .all(|i| mask.contains(i) == mask.contains(&row[0]))
            );
        }
        assert_eq!(
            arrange(11, &mut rows, &[[0; 16]], Rule::Align, 4),
            vec![0; 4]
        );
    }
}
