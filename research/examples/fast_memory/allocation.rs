//! Simultaneous sensory volleys. NERVA cells and dual synapses, sparse
//! event delivery, explicit external competition and teaching.
#[path = "alignment.rs"]
mod alignment;
#[path = "clarification.rs"]
mod clarification;
#[path = "continuation.rs"]
mod continuation;
#[path = "events.rs"]
mod events;
#[path = "feedback.rs"]
mod feedback;
#[path = "phrases.rs"]
mod phrases;
#[path = "quantity.rs"]
mod quantity;
#[path = "roles.rs"]
mod roles;
#[path = "slots.rs"]
mod slots;
#[path = "support.rs"]
mod support;
#[path = "trajectory.rs"]
mod trajectory;
use super::{Result, id};
use nerva::{
    config::NeuronConfig,
    core::{Neuron, Polarity, SimTime, Synapse, SynapseId},
    math::Position3D,
    primitives::Weight,
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::io::{self, BufRead, Write};

const GAP: u64 = 50000;
// Two successive word inventories may each add up to 187,200 inputs.
const MAX_INPUTS: usize = 400_000;
const LIMIT: usize = 100_000;
// MTOP de-DE has 106,963 training tokens and 149 flat BIO labels.
const MAX_LESSONS: usize = 120_000;
const MAX_OUTPUTS: usize = 160;

fn cell(index: usize, sign: Polarity, threshold: f32) -> Result<Neuron> {
    Ok(Neuron::new(
        id(index),
        Position3D::ORIGIN,
        sign,
        None,
        NeuronConfig {
            resting_potential: 0.,
            reset_potential: 0.,
            threshold,
            membrane_tau_us: 300.,
            refractory_period_us: 100,
            ..Default::default()
        },
        SimTime::ZERO,
    )?)
}

fn channel_pair(i: usize) -> Result<[Neuron; 2]> {
    Ok([
        cell(2 * i, Polarity::Excitatory, 1.)?,
        cell(2 * i + 1, Polarity::Inhibitory, 1.)?,
    ])
}

fn validate(cue: &[usize], n: usize) -> Result<()> {
    if cue.is_empty()
        || cue.len() > 2048
        || cue.last().is_some_and(|&j| j >= n)
        || cue.windows(2).any(|p| p[0] >= p[1])
    {
        return Err("cue must be a nonempty sorted set within the input range".into());
    }
    Ok(())
}

fn strongest(scores: &[f32], except: Option<usize>) -> usize {
    let mut best = usize::from(except == Some(0));
    for (i, &v) in scores.iter().enumerate() {
        if Some(i) != except && v > scores[best] {
            best = i;
        }
    }
    best
}

fn decide(scores: &[f32]) -> Option<usize> {
    let top = strongest(scores, None);
    let next = strongest(scores, Some(top));
    (scores[top] - scores[next] > 1e-6 * scores[top].abs().max(1.)).then_some(top)
}

#[derive(Clone, Copy, Debug, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Rule {
    Margin,
    Mistake,
}

struct Contact {
    output: usize,
    plus: Synapse,
    minus: Synapse,
    // Integral of published signed efficacy over completed examples.
    area: f64,
    from: usize,
}

impl Contact {
    fn new(i: usize, j: usize, n: usize, m: usize) -> Result<Self> {
        let mk = |pre: usize| {
            Synapse::new(
                SynapseId((pre * m + j) as u64),
                id(pre),
                id(2 * n + j),
                Weight::ZERO,
                10,
                true,
            )
        };
        Ok(Self {
            output: j,
            plus: mk(2 * i)?,
            minus: mk(2 * i + 1)?,
            area: 0.,
            from: 0,
        })
    }
    fn current(&self) -> f32 {
        f32::from(self.plus.signed_amplitude(Polarity::Excitatory))
            + f32::from(self.minus.signed_amplitude(Polarity::Inhibitory))
    }
    fn publish(&mut self, w: f32) -> Result<()> {
        if !w.is_finite() || w.abs() > 100_000. {
            return Err("invalid signed contact".into());
        }
        self.plus.set_weight(Weight::new(w.max(0.))?)?;
        self.minus.set_weight(Weight::new((-w).max(0.))?)?;
        Ok(())
    }
    fn add(&mut self, time: usize, delta: f32) -> Result<()> {
        let old = self.current();
        self.area += (time - self.from) as f64 * f64::from(old);
        self.from = time;
        self.publish(old + delta)
    }
    fn value(&self, elapsed: usize, average: bool) -> f32 {
        if !average || elapsed == 0 {
            return self.current();
        }
        ((self.area + (elapsed - self.from) as f64 * f64::from(self.current())) / elapsed as f64)
            as f32
    }
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Snapshot {
    outputs: usize,
    rows: Vec<Vec<(usize, f32)>>,
}

struct Readout {
    inputs: Vec<[Neuron; 2]>,
    outputs: Vec<Neuron>,
    rows: Vec<Vec<Contact>>,
    clock: u64,
    learned: usize,
}

impl Readout {
    fn new(n: usize, m: usize) -> Result<Self> {
        if !(1..=MAX_INPUTS).contains(&n) || !(2..=MAX_OUTPUTS).contains(&m) {
            return Err("invalid dimensions".into());
        }
        let inputs = (0..n).map(channel_pair).collect::<Result<_>>()?;
        let outputs = (0..m)
            .map(|j| cell(2 * n + j, Polarity::Excitatory, 1e9))
            .collect::<Result<_>>()?;
        Ok(Self {
            inputs,
            outputs,
            rows: (0..n).map(|_| Vec::new()).collect(),
            clock: 0,
            learned: 0,
        })
    }
    fn restore(v: &Snapshot) -> Result<Self> {
        let n = v.rows.len();
        let mut model = Self::new(n, v.outputs)?;
        for (i, row) in v.rows.iter().enumerate() {
            if row.windows(2).any(|p| p[0].0 >= p[1].0) {
                return Err("duplicate or unordered contacts".into());
            }
            for &(j, w) in row {
                if j >= v.outputs {
                    return Err("invalid output".into());
                }
                let mut syn = Contact::new(i, j, n, v.outputs)?;
                syn.publish(w)?;
                model.rows[i].push(syn);
            }
        }
        Ok(model)
    }
    fn snapshot(&self, average: bool) -> Snapshot {
        let rows = self
            .rows
            .iter()
            .map(|r| {
                r.iter()
                    .map(|c| (c.output, c.value(self.learned, average)))
                    .collect()
            })
            .collect();
        Snapshot {
            outputs: self.outputs.len(),
            rows,
        }
    }
    fn present(&mut self, cue: &[usize]) -> Result<Vec<f32>> {
        validate(cue, self.inputs.len())?;
        self.clock += GAP;
        let mut volts = vec![0.; self.outputs.len()];
        for &i in cue {
            for sender in &mut self.inputs[i] {
                if sender.integrate_input(SimTime(self.clock), 1.2)?.is_none() {
                    return Err("missing presynaptic pulse".into());
                }
            }
            for c in &self.rows[i] {
                volts[c.output] += c.current();
            }
        }
        for (output, v) in self.outputs.iter_mut().zip(&mut volts) {
            if output
                .integrate_input(SimTime(self.clock + 10), *v)?
                .is_some()
                || output.membrane_potential() != *v
            {
                return Err("residual voltage or spontaneous spike".into());
            }
            *v = output.membrane_potential();
        }
        Ok(volts)
    }
    fn correct(&mut self, cue: &[usize], target: usize, rule: Rule, volts: &[f32]) -> Result<bool> {
        self.scaled_correction(cue, target, rule, volts, |_| 1.)
    }
    fn scaled_correction(
        &mut self,
        cue: &[usize],
        target: usize,
        rule: Rule,
        volts: &[f32],
        gain: impl Fn(usize) -> f32,
    ) -> Result<bool> {
        let n = self.inputs.len();
        let m = self.outputs.len();
        if target >= m {
            return Err("invalid teaching channel".into());
        }
        let alternative = strongest(volts, Some(target));
        let advantage = volts[target] - volts[alternative];
        let step = match rule {
            Rule::Margin => (1. - advantage).max(0.) * 0.5,
            Rule::Mistake => f32::from(advantage <= 0.),
        } / cue.len() as f32;
        if step > 0. {
            for &i in cue {
                let row = &mut self.rows[i];
                let delta = step * gain(i);
                for (j, delta) in [(target, delta), (alternative, -delta)] {
                    let idx = match row.binary_search_by_key(&j, |c| c.output) {
                        Ok(k) => k,
                        Err(k) => {
                            row.insert(k, Contact::new(i, j, n, m)?);
                            k
                        }
                    };
                    row[idx].add(self.learned, delta)?;
                }
            }
        }
        self.learned += 1;
        Ok(step > 0.)
    }
    fn evaluate(&mut self, cues: &[Vec<usize>]) -> Result<Vec<Option<usize>>> {
        cues.iter().map(|q| Ok(decide(&self.present(q)?))).collect()
    }
}

type Lesson = (Vec<usize>, usize);

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Training {
    inputs: usize,
    outputs: usize,
    rule: Rule,
    lessons: Vec<Lesson>,
    rounds: Vec<Vec<usize>>,
    checkpoints: Vec<usize>,
    probes: Vec<Vec<usize>>,
    #[serde(default)]
    save: Option<bool>,
}

fn fit(t: Training) -> Result<Value> {
    let n = t.lessons.len();
    let passes = t.rounds.len();
    if !(1..=MAX_LESSONS).contains(&n)
        || !(1..=32).contains(&passes)
        || t.probes.len() > LIMIT
        || t.checkpoints.iter().any(|&v| v == 0 || v > passes)
    {
        return Err("invalid course".into());
    }
    let mut learner = Readout::new(t.inputs, t.outputs)?;
    let mut updates = 0;
    let mut frames = Vec::new();
    for (i, order) in t.rounds.iter().enumerate() {
        if order.len() != n {
            return Err("wrong number of teaching events".into());
        }
        let mut seen = vec![false; n];
        for &k in order {
            if k >= n || seen[k] {
                return Err("expected a permutation".into());
            }
            seen[k] = true;
            let (cue, y) = &t.lessons[k];
            let volts = learner.present(cue)?;
            updates += usize::from(learner.correct(cue, *y, t.rule, &volts)?);
        }
        if t.checkpoints.contains(&(i + 1)) {
            let raw = learner.evaluate(&t.probes)?;
            let mut mean = Readout::restore(&learner.snapshot(true))?;
            let avg = mean.evaluate(&t.probes)?;
            frames.push(json!({"epoch":i+1,"updates":updates,"raw":raw,"mean":avg}));
        }
    }
    let state = t.save.map(|average| learner.snapshot(average));
    Ok(json!({"frames":frames,"updates":updates,"state":state}))
}

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
enum Request {
    Fit(Training),
    Clarify(clarification::Request),
    Align(alignment::Request),
    Roles(roles::Request),
    Feedback(feedback::Request),
    Continue(continuation::Request),
    Phrases(phrases::Request),
    Events(events::Request),
    Review(events::review::Request),
    Support(support::Course),
    Quantity(quantity::Request),
    Trajectory(trajectory::Request),
    Stream(slots::Stream),
    Probe {
        state: Snapshot,
        probes: Vec<Vec<usize>>,
    },
}

fn execute(job: Request) -> Result<Value> {
    match job {
        Request::Fit(t) => fit(t),
        Request::Clarify(s) => clarification::run(s),
        Request::Align(s) => alignment::run(s),
        Request::Roles(s) => roles::run(s),
        Request::Feedback(s) => feedback::run(s),
        Request::Continue(s) => continuation::run(s),
        Request::Phrases(s) => phrases::run(s),
        Request::Events(s) => events::run(s),
        Request::Review(s) => events::review::run(s),
        Request::Support(s) => support::train(s),
        Request::Quantity(s) => quantity::run(s),
        Request::Trajectory(s) => trajectory::run(s),
        Request::Stream(s) => slots::run(s),
        Request::Probe { state, probes } => {
            if probes.len() > LIMIT {
                return Err("too many probes".into());
            }
            let mut net = Readout::restore(&state)?;
            let currents = probes
                .iter()
                .map(|q| net.present(q))
                .collect::<Result<Vec<_>>>()?;
            let choices = currents.iter().map(|v| decide(v)).collect::<Vec<_>>();
            Ok(json!({"currents":currents,"choices":choices}))
        }
    }
}

pub(super) fn run() -> Result<()> {
    let mut out = io::stdout().lock();
    for line in io::stdin().lock().lines() {
        let r: Request = serde_json::from_str(&line?)?;
        serde_json::to_writer(&mut out, &execute(r)?)?;
        writeln!(out)?;
        out.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn full_role_bank_round_trip() -> Result<()> {
        let mut a = Readout::new(1, 149)?;
        a.correct(&[0], 148, Rule::Margin, &[0.; 149])?;
        let mut b = Readout::restore(&a.snapshot(true))?;
        assert_eq!(decide(&b.present(&[0])?), Some(148));
        assert!(Readout::new(1, MAX_OUTPUTS + 1).is_err());
        Ok(())
    }
    #[test]
    fn teaching_reaches_the_competing_margin_and_no_other_contact() -> Result<()> {
        let mut a = Readout::new(4, 3)?;
        let v = a.present(&[0, 2])?;
        assert_eq!(decide(&v), None);
        assert!(a.correct(&[0, 2], 1, Rule::Margin, &v)?);
        assert_eq!(a.present(&[0, 2])?, [-0.5, 0.5, 0.]);
        assert_eq!(a.present(&[1, 3])?, [0., 0., 0.]);
        let v = a.present(&[0, 2])?;
        a.correct(&[0, 2], 2, Rule::Margin, &v)?;
        let y = a.present(&[0, 2])?;
        assert_eq!(y, [-0.5, -0.25, 0.75]);
        let mut avg = Readout::restore(&a.snapshot(true))?;
        assert_eq!(avg.present(&[0, 2])?, [-0.5, 0.125, 0.375]);
        Ok(())
    }
    #[test]
    fn reject_bad_features_and_state() -> Result<()> {
        let mut a = Readout::new(3, 3)?;
        for x in [&[][..], &[0, 0], &[2, 1], &[3]] {
            assert!(a.present(x).is_err());
        }
        assert!(
            Readout::restore(&Snapshot {
                outputs: 2,
                rows: vec![vec![(0, 1.), (0, 2.)]]
            })
            .is_err()
        );
        assert!(
            Readout::restore(&Snapshot {
                outputs: 2,
                rows: vec![vec![(2, 1.)]]
            })
            .is_err()
        );
        Ok(())
    }
}
