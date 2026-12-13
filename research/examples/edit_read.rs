//! Local correction gate and a separate coincidence test for changing an address.
//! All currents of one decision arrive at the same simulated instant.
use nerva::{
    config::NeuronConfig,
    core::{Neuron, NeuronId, Polarity},
    math::Position3D,
    primitives::SimTime,
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::io::{self, BufRead, Write};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const SIGNAL: i32 = 256;
const UNIT: i32 = 4096;
const LIMIT: i64 = 65535;
const SCALE: i32 = SIGNAL * UNIT;

fn neuron(threshold: f32) -> Result<Neuron> {
    Ok(Neuron::new(
        NeuronId(0),
        Position3D::ORIGIN,
        Polarity::Excitatory,
        None,
        NeuronConfig {
            resting_potential: 0.,
            reset_potential: 0.,
            threshold,
            ..Default::default()
        },
        SimTime::ZERO,
    )?)
}

fn check_weights(weight: &[i32]) -> Result<()> {
    if weight.is_empty()
        || weight.len() > 256
        || weight.iter().map(|&v| i64::from(v).abs()).sum::<i64>() > LIMIT
    {
        return Err("invalid signed weight budget".into());
    }
    Ok(())
}

fn read(blank: &Neuron, weights: &[i32], input: &[u16]) -> Result<i32> {
    check_weights(weights)?;
    if input.len() != weights.len() || input.first() != Some(&(SIGNAL as u16)) {
        return Err("signal length or bias".into());
    }
    let mut gate = blank.clone();
    let mut shadow = 0;
    for (&w, &x) in weights.iter().zip(input) {
        if i32::from(x) > SIGNAL {
            return Err("signal outside lattice".into());
        }
        let current = w * i32::from(x);
        shadow += current;
        if current != 0
            && gate
                .integrate_input(SimTime(1000), current as f32 / SCALE as f32)?
                .is_some()
        {
            return Err("unexpected spike".into());
        }
    }
    let value = gate.membrane_potential() * SCALE as f32;
    if value != shadow as f32 {
        return Err("integer and neural score disagree".into());
    }
    Ok(value as i32)
}

// One local supervised delta step, normalised by total input energy.
// The common budget is a projection for bounding the integer accumulator.
fn correct(weights: &mut [i32], input: &[u16], error: i32) -> Result<()> {
    let energy: i64 = input.iter().map(|&v| i64::from(v).pow(2)).sum();
    for (w, &v) in weights.iter_mut().zip(input) {
        *w += (f64::from(error) * f64::from(v) / (5. * energy as f64)).round() as i32;
    }
    let used = weights.iter().map(|&w| i64::from(w).abs()).sum::<i64>();
    if used > LIMIT {
        for w in weights.iter_mut() {
            *w = (i64::from(*w) * LIMIT / used) as i32;
        }
    }
    check_weights(weights)
}

fn fit(inputs: Vec<Vec<u16>>, targets: Vec<bool>, orders: Vec<Vec<usize>>) -> Result<Value> {
    if inputs.len() != targets.len() || inputs.is_empty() || orders.len() != 64 {
        return Err("bad training series".into());
    }
    let mut weights = vec![0; inputs[0].len()];
    let blank = neuron(32.)?;
    let mut records = Vec::new();
    for (k, order) in orders.iter().enumerate() {
        let mut seen = vec![false; inputs.len()];
        for &idx in order {
            if idx >= inputs.len() || seen[idx] {
                return Err("bad training permutation".into());
            }
            seen[idx] = true;
            let value = read(&blank, &weights, &inputs[idx])?;
            let desired = if targets[idx] { SCALE } else { -SCALE };
            correct(&mut weights, &inputs[idx], desired - value)?;
        }
        if seen.contains(&false) {
            return Err("incomplete training pass".into());
        }
        if [1, 4, 16, 64].contains(&(k + 1)) {
            records.push(json!({"epoch":k+1,"weights":weights}));
        }
    }
    Ok(json!(records))
}

#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Trace {
    active: u32,
    strength: u8,
    pending: Option<u32>,
    count: u8,
}

#[derive(Clone, Copy, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Law {
    cap: u8,
    fixed: bool,
}

impl Law {
    fn check(&self) -> Result<()> {
        if !(1..=64).contains(&self.cap) {
            return Err("invalid protection limit".into());
        }
        Ok(())
    }
    fn initial(&self, active: u32) -> Trace {
        Trace {
            active,
            strength: if self.fixed { self.cap } else { 1 },
            pending: None,
            count: 0,
        }
    }
    fn valid(&self, s: Trace) -> bool {
        (1..=self.cap).contains(&s.strength)
            && (!self.fixed || s.strength == self.cap)
            && (s.pending.is_none() == (s.count == 0))
            && s.pending != Some(s.active)
            && s.count < s.strength
    }
    fn advance(
        &self,
        state: Trace,
        incoming: u32,
        force: bool,
        detector: &Neuron,
    ) -> Result<Trace> {
        if !self.valid(state) {
            return Err("invalid address state".into());
        }
        if force {
            return Ok(self.initial(incoming));
        }
        if incoming == state.active {
            return Ok(Trace {
                strength: (state.strength + 1).min(self.cap),
                pending: None,
                count: 0,
                ..state
            });
        }
        let run = if state.pending == Some(incoming) {
            state.count
        } else {
            0
        };
        // A stored trace and a fresh pulse meet at the gate. The threshold
        // is fixed at 64; earlier confirmations decrease the baseline drive.
        let mut gate = detector.clone();
        let base = 64 - state.strength + run;
        if gate
            .integrate_input(SimTime(1000), f32::from(base))?
            .is_some()
        {
            return Err("premature switch".into());
        }
        let fires = gate.integrate_input(SimTime(1000), 1.)?.is_some();
        if fires != (run + 1 >= state.strength) {
            return Err("switch disagreement".into());
        }
        Ok(if fires {
            self.initial(incoming)
        } else {
            Trace {
                pending: Some(incoming),
                count: run + 1,
                ..state
            }
        })
    }
}
#[derive(Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
enum Request {
    Fit {
        inputs: Vec<Vec<u16>>,
        targets: Vec<bool>,
        orders: Vec<Vec<usize>>,
    },
    Score {
        inputs: Vec<Vec<u16>>,
        weights: Vec<i32>,
    },
    Learn {
        law: Law,
        before: Option<Trace>,
        incoming: u32,
        force: bool,
    },
    Replay {
        laws: Vec<Law>,
        streams: Vec<Vec<u32>>,
    },
}

fn run(request: Request) -> Result<Value> {
    match request {
        Request::Fit {
            inputs,
            targets,
            orders,
        } => fit(inputs, targets, orders),
        Request::Score { inputs, weights } => {
            let cell = neuron(32.)?;
            check_weights(&weights)?;
            let potentials = inputs
                .iter()
                .map(|x| read(&cell, &weights, x))
                .collect::<Result<Vec<_>>>()?;
            Ok(json!(potentials))
        }
        Request::Learn {
            law,
            before,
            incoming,
            force,
        } => {
            law.check()?;
            let next = match before {
                None => law.initial(incoming),
                Some(s) => law.advance(s, incoming, force, &neuron(64.)?)?,
            };
            Ok(json!(next))
        }
        Request::Replay { laws, streams } => {
            let cell = neuron(64.)?;
            let mut result = Vec::new();
            for law in laws {
                law.check()?;
                let mut experiment = Vec::new();
                for s in &streams {
                    let (&initial, steps) = s.split_first().ok_or("missing first observation")?;
                    let mut state = law.initial(initial);
                    let mut choices = Vec::with_capacity(steps.len());
                    for &target in steps {
                        state = law.advance(state, target, false, &cell)?;
                        choices.push(state.active);
                    }
                    experiment.push(choices);
                }
                result.push(experiment);
            }
            Ok(json!(result))
        }
    }
}

fn main() -> Result<()> {
    let mut out = io::BufWriter::new(io::stdout().lock());
    for line in io::stdin().lock().lines() {
        let result = run(serde_json::from_str(&line?)?)?;
        serde_json::to_writer(&mut out, &result)?;
        writeln!(out)?;
        out.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn exact_even_with_cancellation() -> Result<()> {
        let blank = neuron(32.)?;
        assert_eq!(read(&blank, &[65535], &[256])?, 65535 * 256);
        assert_eq!(read(&blank, &[-32767, 32768], &[256, 256])?, 256);
        assert!(read(&blank, &[65536], &[256]).is_err());
        assert!(read(&blank, &[i32::MIN], &[256]).is_err());
        assert!(read(&blank, &[0, 1], &[256, 257]).is_err());
        Ok(())
    }
    #[test]
    fn correction_moves_both_ways() -> Result<()> {
        let cell = neuron(32.)?;
        let mut w = vec![0, 0];
        let signal = [256, 128];
        correct(&mut w, &signal, SCALE)?;
        let first = read(&cell, &w, &signal)?;
        assert!(first > 0 && first < SCALE);
        correct(&mut w, &signal, -SCALE - first)?;
        assert!(read(&cell, &w, &signal)? < first);
        Ok(())
    }
    #[test]
    fn protection_changes_after_confirmations() -> Result<()> {
        let cell = neuron(64.)?;
        for fixed in [false, true] {
            for cap in 1..=64 {
                let law = Law { cap, fixed };
                let mut s = law.initial(11);
                for _ in 1..cap {
                    s = law.advance(s, 11, false, &cell)?;
                }
                for _ in 1..cap {
                    s = law.advance(s, 55, false, &cell)?;
                    assert_eq!(s.active, 11);
                }
                assert_eq!(law.advance(s, 55, false, &cell)?, law.initial(55));
                assert_eq!(law.advance(s, 61, true, &cell)?, law.initial(61));
                assert_eq!(law.advance(s, 11, false, &cell)?.count, 0);
            }
        }
        Ok(())
    }
    #[test]
    fn different_rivals_do_not_pool() -> Result<()> {
        let cell = neuron(64.)?;
        let law = Law {
            cap: 3,
            fixed: true,
        };
        let mut s = law.initial(3);
        for incoming in [1, 1, 2, 2, 1, 2] {
            s = law.advance(s, incoming, false, &cell)?;
            assert_eq!(s.active, 3);
        }
        assert_eq!(s.count, 1);
        Ok(())
    }
    #[test]
    fn rejects_bad_trace_and_labels() -> Result<()> {
        let law = Law {
            cap: 3,
            fixed: false,
        };
        let bad = Trace {
            count: 1,
            ..law.initial(9)
        };
        assert!(law.advance(bad, 5, false, &neuron(64.)?).is_err());
        assert!(
            serde_json::from_str::<Request>(
                r#"{"kind":"score","weights":[3],"inputs":[[256]],"targets":[true]}"#
            )
            .is_err()
        );
        assert!(
            run(Request::Replay {
                laws: vec![law],
                streams: vec![vec![]]
            })
            .is_err()
        );
        Ok(())
    }
}
