//! The persistent simulator commits its next actions BEFORE reading the
//! following observations. No unselected field is present on the wire.
use super::super::{DIRECT, Input, Rate, Regulated, STEP, WIDTH, network};
use super::paired_channel;
use crate::{Circuit, Result, id};
use nerva::{
    config::RuntimeConfig,
    core::{SimTime, SynapseId},
    primitives::Weight,
    runtime::Simulation,
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{self, BufRead, Write};

#[derive(Clone, Copy, PartialEq, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Policy {
    Learned,
    Visits,
    Combined,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Start {
    policy: Policy,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Sample {
    context: usize,
    value: usize,
    earlier: usize,
    later: usize,
}

struct Loop {
    sim: Simulation<Regulated>,
    visits: [[usize; 3]; WIDTH],
    policy: Policy,
    selected: [usize; WIDTH],
    rounds: usize,
}

impl Loop {
    fn new(policy: Policy) -> Result<Self> {
        let input = Input::Coincidence;
        let sim = Simulation::new(
            network(input)?,
            Regulated::new(Rate::FastPairs, 2 * input.count()),
            RuntimeConfig::default(),
            1024.,
        )?;
        Ok(Self {
            sim,
            visits: [[0; 3]; WIDTH],
            policy,
            selected: [0; WIDTH],
            rounds: 0,
        })
    }

    fn choose(&mut self) -> Result<Value> {
        let weights: Vec<_> = (0..2 * Input::Coincidence.count())
            .map(|i| {
                self.sim
                    .network()
                    .synapse(SynapseId(i as u64))
                    .unwrap()
                    .weight()
                    .get()
            })
            .collect();
        let mut motor = Circuit::new(WIDTH * (WIDTH + 1), 3)?;
        let mut edits = Vec::new();
        let mut potentials = Vec::new();
        for context in 0..WIDTH {
            let first = context * (WIDTH + 1);
            for field in 0..3 {
                if self.policy != Policy::Visits {
                    for x in 0..WIDTH {
                        let k = 2 * paired_channel(context, field + 1, x);
                        let strength = (weights[k + 1] - weights[k]).abs();
                        let (edge, _) = motor.weight(2 * (first + x), field);
                        edits.push((edge, Weight::new(strength)?));
                    }
                }
                if self.policy != Policy::Learned {
                    let novelty = 8. / (1 + self.visits[context][field]) as f32;
                    let (edge, _) = motor.weight(2 * (first + WIDTH), field);
                    edits.push((edge, Weight::new(novelty)?));
                }
            }
        }
        motor.sim.set_synapse_weights(&edits)?;
        for (context, choice) in self.selected.iter_mut().enumerate() {
            let first = context * (WIDTH + 1);
            let drives = motor.measure(&(first..=first + WIDTH).collect::<Vec<_>>())?;
            let mut selected = 0;
            for j in 1..3 {
                if drives[j] > drives[selected] {
                    selected = j;
                }
            }
            *choice = selected;
            potentials.push(drives);
        }
        Ok(json!({"round":self.rounds,"visits":self.visits,
            "actions":self.selected,"potentials":potentials,"weights":weights}))
    }

    fn teach(&mut self, rows: Vec<Sample>) -> Result<()> {
        if self.rounds >= 9 || rows.len() != WIDTH * WIDTH {
            return Err("invalid exposure length".into());
        }
        let mut masks = [0_u16; WIDTH];
        for row in &rows {
            if row.context >= WIDTH
                || row.value >= WIDTH
                || !matches!((row.earlier, row.later), (0, 1) | (1, 0))
            {
                return Err("invalid local observation".into());
            }
            masks[row.context] |= 1 << row.value;
        }
        if masks != [255; WIDTH] {
            return Err("incomplete or duplicated context".into());
        }
        let n = Input::Coincidence.count();
        for (i, row) in rows.iter().enumerate() {
            let t = (1 + self.rounds * WIDTH * WIDTH + i) as u64 * STEP;
            let group = self.selected[row.context] + 1;
            self.sim
                .schedule_external_input(SimTime(t - 1000), id(n + row.earlier), 36.)?;
            for neuron in [row.context, group * WIDTH + row.value] {
                self.sim
                    .schedule_external_input(SimTime(t - 20), id(neuron), 1.2)?;
            }
            self.sim
                .schedule_external_input(SimTime(t + 1000), id(n + row.later), 36.)?;
            self.sim.run_until(SimTime(t + 1000))?;
        }
        for (visits, &field) in self.visits.iter_mut().zip(&self.selected) {
            visits[field] += 1;
        }
        self.rounds += 1;
        let count = (self.rounds * WIDTH * WIDTH) as u64;
        let spikes = |i| self.sim.network().neuron(id(i)).unwrap().spike_count();
        if (0..DIRECT).map(spikes).sum::<u64>() != 2 * count
            || (DIRECT..n).map(spikes).sum::<u64>() != count
            || spikes(n) != count
            || spikes(n + 1) != count
        {
            return Err("spurious activity in a masked lesson".into());
        }
        Ok(())
    }
}

pub(crate) fn run() -> Result<()> {
    let mut lines = io::stdin().lock().lines();
    let first = lines.next().ok_or("missing policy")??;
    let start: Start = serde_json::from_str(&first)?;
    let mut state = Loop::new(start.policy)?;
    let mut out = io::stdout().lock();
    for step in 0..=9 {
        serde_json::to_writer(&mut out, &state.choose()?)?;
        writeln!(out)?;
        out.flush()?;
        if step == 9 {
            break;
        }
        let data = lines.next().ok_or("incomplete exposure")??;
        state.teach(serde_json::from_str(&data)?)?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn balanced() -> Vec<Sample> {
        (0..64)
            .map(|i| Sample {
                context: i / 8,
                value: i % 8,
                earlier: i % 2,
                later: 1 - i % 2,
            })
            .collect()
    }

    #[test]
    fn hidden_fields_are_not_teaching_channels() {
        for extra in ["field", "other", "cue", "target", "reward"] {
            let mut data = json!({"earlier":0,"later":1,"context":2,"value":6});
            data[extra] = json!(1);
            assert!(serde_json::from_value::<Sample>(data).is_err());
        }
    }

    #[test]
    fn novelty_can_break_capture_by_the_first_location() -> Result<()> {
        for policy in [Policy::Learned, Policy::Visits, Policy::Combined] {
            let mut state = Loop::new(policy)?;
            state.choose()?;
            assert_eq!(state.selected, [0; 8]);
            state.teach(balanced())?;
            state.choose()?;
            assert_eq!(state.selected, [usize::from(policy != Policy::Learned); 8]);
        }
        Ok(())
    }

    #[test]
    fn malformed_block_keeps_learning_state() -> Result<()> {
        let mut state = Loop::new(Policy::Combined)?;
        let before = state.choose()?;
        let mut rows = balanced();
        rows[63].value = 0;
        assert!(state.teach(rows).is_err());
        assert_eq!(before, state.choose()?);
        Ok(())
    }
}
