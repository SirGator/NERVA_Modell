//! A bank of small two-state filters, one bank per learned answer.
//! Input consists of observations only. Trial conditions are not inputs.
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
const SWITCH: [f64; 4] = [1. / 128., 1. / 32., 1. / 8., 3. / 8.];
const NOISE: [f64; 5] = [0., 1. / 16., 1. / 8., 1. / 4., 3. / 8.];
const N: usize = SWITCH.len() * NOISE.len();
const SCALE: f64 = 1048576.;

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
enum Kind {
    Joint,
    Equal,
    Single,
    Renew,
    Erase,
    Fast,
    Uniform,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
struct State {
    mass: [[f64; 2]; N],
    active: u8,
}

fn cell() -> Result<Neuron> {
    Ok(Neuron::new(
        NeuronId(0),
        Position3D::ORIGIN,
        Polarity::Excitatory,
        None,
        NeuronConfig {
            resting_potential: 0.,
            reset_potential: 0.,
            threshold: 2.,
            ..Default::default()
        },
        SimTime::ZERO,
    )?)
}

impl State {
    fn new(mode: Kind) -> Self {
        let mut mass = [[1. / N as f64, 0.]; N];
        if mode == Kind::Single {
            mass.fill([0.; 2]);
            mass[2 * NOISE.len() + 2] = [1., 0.];
        }
        State { mass, active: 0 }
    }

    fn validate(&self) -> Result<()> {
        let total: f64 = self.mass.iter().flatten().copied().sum();
        if self.active > 1
            || !self
                .mass
                .iter()
                .flatten()
                .all(|v| v.is_finite() && *v >= 0.)
            || (total - 1.).abs() > 1e-10
        {
            return Err("invalid mass".into());
        }
        Ok(())
    }

    // Redistribute uncertainty about the process without changing the
    // answer marginal. Erase is a control which also forgets the answer.
    fn redistribute(&mut self, mode: Kind) {
        let rate = match mode {
            Kind::Renew | Kind::Erase => 1. / 64.,
            Kind::Fast => 1. / 16.,
            Kind::Uniform => 1.,
            _ => return,
        };
        let [a, b] = self
            .mass
            .iter()
            .fold([0., 0.], |[a, b], [x, y]| [a + x, b + y]);
        let mean = if mode == Kind::Erase {
            [(a + b) / (2 * N) as f64; 2]
        } else {
            [a / N as f64, b / N as f64]
        };
        for pair in &mut self.mass {
            for side in 0..2 {
                pair[side] = (1. - rate) * pair[side] + rate * mean[side];
            }
        }
    }

    fn update(&mut self, obs: u8, mode: Kind) -> Result<f64> {
        if obs > 1 {
            return Err("need a binary observation".into());
        }
        self.redistribute(mode);
        let mut total = 0.;
        for (i, pair) in self.mass.iter_mut().enumerate() {
            let change = SWITCH[i / NOISE.len()];
            let error = NOISE[i % NOISE.len()];
            let [a, b] = *pair;
            let likelihood = if obs == 0 { 1. - error } else { error };
            let left = ((1. - change) * a + change * b) * likelihood;
            let right = ((1. - change) * b + change * a) * (1. - likelihood);
            *pair = if mode == Kind::Equal {
                let t = (left + right) * N as f64;
                [left / t, right / t]
            } else {
                [left, right]
            };
            total += pair[0] + pair[1];
        }
        if !(total.is_finite() && total > 0.) {
            return Err("empty evidence".into());
        }
        for pair in &mut self.mass {
            pair[0] /= total;
            pair[1] /= total;
        }
        Ok(total)
    }

    fn observe(&mut self, obs: u8, mode: Kind, blank: &Neuron) -> Result<i32> {
        self.update(obs, mode)?;
        self.read(blank)
    }

    fn read(&mut self, blank: &Neuron) -> Result<i32> {
        let mut c = blank.clone();
        let mut shadow = 0_i32;
        for pair in &self.mass {
            let input = ((pair[1] - pair[0]) * SCALE).round() as i32;
            shadow += input;
            if input != 0
                && c.integrate_input(SimTime(1000), input as f32 / SCALE as f32)?
                    .is_some()
            {
                return Err("unintended spike".into());
            }
        }
        let score = c.membrane_potential() * SCALE as f32;
        if score != shadow as f32 {
            return Err("trace and integer sum disagree".into());
        }
        if score != 0. {
            self.active = u8::from(score > 0.);
        }
        Ok(shadow)
    }
}

// Independent hypotheses for how often a source changes its reliability.
// The only evidence used to weight them is the observed symbol itself.
const CLOCKS: [Kind; 3] = [Kind::Joint, Kind::Renew, Kind::Fast];

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
struct Adaptive {
    banks: [State; 3],
    relative_log: [f64; 3],
    active: u8,
}

impl Adaptive {
    fn new() -> Self {
        Self {
            banks: CLOCKS.map(State::new),
            relative_log: [0.; 3],
            active: 0,
        }
    }
    fn validate(&self) -> Result<()> {
        for bank in &self.banks {
            bank.validate()?;
        }
        if self.active > 1
            || !self.relative_log.iter().all(|v| v.is_finite() && *v <= 0.)
            || !self.relative_log.contains(&0.)
        {
            return Err("invalid mixture".into());
        }
        Ok(())
    }
    fn weights(&self) -> [f64; 3] {
        let w = self.relative_log.map(f64::exp);
        let total: f64 = w.iter().sum();
        w.map(|v| v / total)
    }
    fn update(&mut self, obs: u8) -> Result<[f64; 4]> {
        let prior = self.weights();
        let mut likelihood = [0.; 4];
        for i in 0..3 {
            let prob = self.banks[i].update(obs, CLOCKS[i])?;
            likelihood[i] = prob;
            likelihood[3] += prob * prior[i];
            self.relative_log[i] += prob.ln();
        }
        let best = self
            .relative_log
            .into_iter()
            .fold(f64::NEG_INFINITY, f64::max);
        for value in &mut self.relative_log {
            *value -= best;
        }
        Ok(likelihood)
    }
    fn combined(&self, weights: [f64; 3], active: u8) -> State {
        let mut result = State {
            mass: [[0.; 2]; N],
            active,
        };
        for (bank, w) in self.banks.iter().zip(weights) {
            for (dst, src) in result.mass.iter_mut().zip(&bank.mass) {
                dst[0] += src[0] * w;
                dst[1] += src[1] * w;
            }
        }
        result
    }
    fn read(&mut self, blank: &Neuron) -> Result<i32> {
        let mut result = self.combined(self.weights(), self.active);
        let score = result.read(blank)?;
        self.active = result.active;
        Ok(score)
    }
}

fn compare(streams: &[Vec<u8>], blank: &Neuron) -> Result<Value> {
    let mut group = Vec::new();
    for events in streams {
        if events.first() != Some(&0) {
            return Err("unconfirmed start".into());
        }
        let mut state = Adaptive::new();
        let mut fixed = 0;
        let mut answers: [Vec<u8>; 5] = std::array::from_fn(|_| Vec::new());
        let mut losses = [0.; 4];
        for &obs in &events[1..] {
            for (loss, prob) in losses.iter_mut().zip(state.update(obs)?) {
                *loss -= prob.ln();
            }
            for (bank, series) in state.banks.iter_mut().zip(&mut answers) {
                bank.read(blank)?;
                series.push(bank.active);
            }
            state.read(blank)?;
            answers[3].push(state.active);
            let mut average = state.combined([1. / 3.; 3], fixed);
            average.read(blank)?;
            fixed = average.active;
            answers[4].push(fixed);
        }
        state.validate()?;
        group.push(json!({"answers":answers,"weights":state.weights(),"losses":losses}));
    }
    Ok(json!(group))
}

#[derive(Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
enum Request {
    Step {
        before: Option<Box<State>>,
        observations: Vec<u8>,
        #[serde(default)]
        renew: bool,
    },
    Replay {
        streams: Vec<Vec<u8>>,
    },
    Vary {
        streams: Vec<Vec<u8>>,
    },
    Adapt {
        before: Option<Box<Adaptive>>,
        observations: Vec<u8>,
        #[serde(default)]
        equal_weights: bool,
    },
    Compare {
        streams: Vec<Vec<u8>>,
    },
}

fn replay(streams: &[Vec<u8>], modes: &[Kind], blank: &Neuron) -> Result<Value> {
    let mut groups = Vec::new();
    for &mode in modes {
        let mut results = Vec::new();
        for events in streams {
            if events.first() != Some(&0) {
                return Err("unconfirmed start".into());
            }
            let mut state = State::new(mode);
            let mut values = Vec::new();
            for &obs in &events[1..] {
                state.observe(obs, mode, blank)?;
                values.push(state.active);
            }
            state.validate()?;
            results.push(values);
        }
        groups.push(results);
    }
    Ok(json!(groups))
}

fn run(task: Request) -> Result<Value> {
    let blank = cell()?;
    match task {
        Request::Compare { streams } => compare(&streams, &blank),
        Request::Adapt {
            before,
            observations,
            equal_weights,
        } => {
            let mut state = before.map(|s| *s).unwrap_or_else(Adaptive::new);
            state.validate()?;
            let mut values = Vec::new();
            for obs in observations {
                state.update(obs)?;
                if equal_weights {
                    state.relative_log = [0.; 3];
                }
                values.push(state.read(&blank)?);
            }
            state.validate()?;
            Ok(json!({"state":state,"currents":values}))
        }
        Request::Step {
            before,
            observations,
            renew,
        } => {
            let mode = if renew { Kind::Renew } else { Kind::Joint };
            let mut s = before
                .map(|state| *state)
                .unwrap_or_else(|| State::new(Kind::Joint));
            s.validate()?;
            let mut values = Vec::new();
            for v in observations {
                values.push(s.observe(v, mode, &blank)?);
            }
            s.validate()?;
            Ok(json!({"state":s,"currents":values}))
        }
        Request::Replay { streams } => {
            replay(&streams, &[Kind::Joint, Kind::Equal, Kind::Single], &blank)
        }
        Request::Vary { streams } => replay(
            &streams,
            &[
                Kind::Joint,
                Kind::Renew,
                Kind::Erase,
                Kind::Fast,
                Kind::Uniform,
            ],
            &blank,
        ),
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
    fn label_swap_reverses_currents() -> Result<()> {
        let blank = cell()?;
        for mode in [
            Kind::Single,
            Kind::Joint,
            Kind::Equal,
            Kind::Renew,
            Kind::Fast,
            Kind::Erase,
            Kind::Uniform,
        ] {
            let mut s = State::new(mode);
            let mut t = s.clone();
            for pair in &mut t.mass {
                pair.swap(0, 1);
            }
            t.active = 1;
            for x in [0, 0, 1, 1, 0, 1, 1, 1, 1, 0, 0, 0] {
                assert_eq!(
                    s.observe(x, mode, &blank)?,
                    -t.observe(1 - x, mode, &blank)?
                );
                assert_ne!(s.active, t.active);
            }
            s.validate()?;
            t.validate()?;
        }
        Ok(())
    }
    #[test]
    fn preservation_and_real_change() -> Result<()> {
        let blank = cell()?;
        let mut s = State::new(Kind::Joint);
        for x in [0, 0, 0, 1, 0] {
            s.observe(x, Kind::Joint, &blank)?;
        }
        assert_eq!(s.active, 0);
        let mut t: State = serde_json::from_slice(&serde_json::to_vec(&s)?)?;
        for _ in 0..50 {
            assert_eq!(
                s.observe(1, Kind::Joint, &blank)?,
                t.observe(1, Kind::Joint, &blank)?
            );
        }
        assert_eq!(s, t);
        assert_eq!(s.active, 1);
        Ok(())
    }
    #[test]
    fn equal_does_not_change_relative_influence() -> Result<()> {
        let mut s = State::new(Kind::Equal);
        let blank = cell()?;
        for x in [0, 1, 0, 1, 1, 0] {
            s.observe(x, Kind::Equal, &blank)?;
        }
        assert!(
            s.mass
                .iter()
                .all(|p| (p[0] + p[1] - 1. / N as f64).abs() < 1e-13)
        );
        Ok(())
    }
    #[test]
    fn renewal_preserves_each_answer_and_recovers_hypotheses() -> Result<()> {
        let mut s = State::new(Kind::Single);
        s.mass[2 * NOISE.len() + 2] = [0.75, 0.25];
        s.redistribute(Kind::Renew);
        s.validate()?;
        for (i, total) in [0.75, 0.25].into_iter().enumerate() {
            assert!((s.mass.iter().map(|p| p[i]).sum::<f64>() - total).abs() < 1e-14);
            assert!(s.mass.iter().all(|p| p[i] >= total / (64 * N) as f64));
        }
        Ok(())
    }

    #[test]
    fn switching_stream_matches_reopened_steps() -> Result<()> {
        let stream = vec![0, 0, 1, 1, 1, 1, 0, 0, 0, 1, 0, 1, 0, 1, 1, 1, 0];
        let result = run(Request::Vary {
            streams: vec![stream.clone()],
        })?;
        let mut before = None;
        for (i, &v) in stream[1..].iter().enumerate() {
            let item = run(Request::Step {
                before,
                observations: vec![v],
                renew: true,
            })?;
            assert_eq!(item["state"]["active"], result[1][0][i]);
            before = Some(serde_json::from_value(item["state"].clone())?);
        }
        Ok(())
    }

    #[test]
    fn mixture_persists_and_respects_sequence_bound() -> Result<()> {
        let mut stream = vec![0; 180];
        stream.extend((0..256).map(|i| (i % 3 == 0) as u8));
        let batch = run(Request::Compare {
            streams: vec![stream.clone()],
        })?;
        let row = &batch[0];
        for (index, equal_weights) in [(3, false), (4, true)] {
            let mut before = None;
            for (i, &obs) in stream[1..].iter().enumerate() {
                let result = run(Request::Adapt {
                    before,
                    observations: vec![obs],
                    equal_weights,
                })?;
                assert_eq!(result["state"]["active"], row["answers"][index][i]);
                before = Some(serde_json::from_slice(&serde_json::to_vec(
                    &result["state"],
                )?)?);
            }
        }
        for i in 0..3 {
            assert!(
                row["losses"][3].as_f64().unwrap()
                    <= row["losses"][i].as_f64().unwrap() + 3_f64.ln() + 1e-10
            );
        }
        Ok(())
    }

    #[test]
    fn log_weights_reject_invalid_and_allow_recovery() -> Result<()> {
        let mut state = Adaptive::new();
        state.relative_log = [-1000., 0., -50.];
        assert_eq!(state.weights()[0], 0.);
        // The probability of never redistributing over n steps is
        // (63/64)^n, so 60,000 steps cannot offset 1,000 nats.
        for _ in 0..200_000 {
            state.update(0)?;
        }
        assert!(state.weights()[0] > 0.999);
        state.validate()?;
        state.relative_log[1] = 0.5;
        assert!(state.validate().is_err());
        Ok(())
    }

    #[test]
    fn invalid_inputs() -> Result<()> {
        let mut s = State::new(Kind::Joint);
        s.mass[4][1] = -0.3;
        assert!(s.validate().is_err());
        assert!(
            run(Request::Step {
                before: None,
                observations: vec![2],
                renew: false
            })
            .is_err()
        );
        assert!(
            serde_json::from_str::<Request>(r#"{"kind":"replay","streams":[[0,1]],"hazard":0.1}"#)
                .is_err()
        );
        Ok(())
    }
}
