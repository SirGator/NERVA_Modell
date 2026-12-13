//! Learned binding and autoregressive word output. No sentence-pattern inventory.
//! Only the recurrent controller uses dense arithmetic. All discrete associations
//! and the final mixture of word probabilities are read via NERVA volleys.
use super::{Circuit, Result, Rule, choose};
use nerva::primitives::Weight;
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{self, BufRead, Write};

const E: usize = 16;
const H: usize = 48;
const R: usize = H / 2;
const RARE: usize = 1;
const BOS: usize = 2;
const EOS: usize = 3;
const LIMIT: usize = 24;
type Matrix = Vec<Vec<f32>>;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Parameters {
    #[serde(rename = "embedding.weight")]
    embeddings: Matrix,
    #[serde(rename = "encoder.weight_ih_l0")]
    left_in: Matrix,
    #[serde(rename = "encoder.weight_hh_l0")]
    left_rec: Matrix,
    #[serde(rename = "encoder.weight_ih_l0_reverse")]
    right_in: Matrix,
    #[serde(rename = "encoder.weight_hh_l0_reverse")]
    right_rec: Matrix,
    #[serde(rename = "roles.weight")]
    roles: Matrix,
    #[serde(rename = "gates.weight")]
    gates: Matrix,
    #[serde(rename = "gates.bias")]
    gates_bias: Vec<f32>,
    #[serde(rename = "initial.weight")]
    initial: Matrix,
    #[serde(rename = "initial.bias")]
    initial_bias: Vec<f32>,
    #[serde(rename = "decoder.weight_ih_l0")]
    dec_in: Matrix,
    #[serde(rename = "decoder.weight_hh_l0")]
    dec_rec: Matrix,
    #[serde(rename = "decoder.bias_ih_l0")]
    dec_input_bias: Vec<f32>,
    #[serde(rename = "decoder.bias_hh_l0")]
    dec_rec_bias: Vec<f32>,
    #[serde(rename = "attend.weight")]
    attention: Matrix,
    #[serde(rename = "emit.weight")]
    emit: Matrix,
    #[serde(rename = "emit.bias")]
    emit_bias: Vec<f32>,
    #[serde(rename = "probe.weight")]
    probe: Matrix,
    #[serde(rename = "topic.weight")]
    topic: Option<Matrix>,
    #[serde(rename = "refer.weight")]
    refer: Option<Matrix>,
    #[serde(rename = "refer.bias")]
    refer_bias: Option<Vec<f32>>,
    evidence: Vec<f32>,
    null: Vec<f32>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Model {
    vocabulary: Vec<String>,
    weights: Parameters,
    epoch: usize,
    seed: u64,
    #[serde(default)]
    extension: std::collections::BTreeMap<String, Vec<f32>>,
}

#[derive(Deserialize, Clone, Copy, PartialEq, Default)]
#[serde(rename_all = "snake_case")]
enum Mode {
    #[default]
    Full,
    Empty,
    One,
    Direct,
    Swap,
    Blind,
    NoFeedback,
    Local,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Story {
    sentences: Vec<Vec<String>>,
    question: Vec<String>,
    #[serde(default)]
    mode: Mode,
}

fn vector(x: &[f32], n: usize) -> bool {
    x.len() == n && x.iter().all(|v| v.is_finite() && v.abs() <= 100.)
}

impl Model {
    fn validate(&self) -> Result<()> {
        let v = self.vocabulary.len();
        if !(5..=192).contains(&v)
            || self.vocabulary[..4] != ["<pad>", "<rare>", "<bos>", "<eos>"]
            || self
                .vocabulary
                .iter()
                .enumerate()
                .any(|(i, w)| w.is_empty() || self.vocabulary[..i].contains(w))
        {
            return Err("invalid lexicon".into());
        }
        let p = &self.weights;
        match (&p.topic, &p.refer, &p.refer_bias) {
            (None, None, None) => {}
            (Some(topic), Some(refer), Some(bias))
                if topic.len() == 1
                    && vector(&topic[0], H)
                    && refer.len() == 3
                    && refer.iter().all(|row| vector(row, H))
                    && vector(bias, 3) => {}
            _ => return Err("invalid reference weights".into()),
        }
        for (mat, rows, cols) in [
            (&p.embeddings, v, E),
            (&p.left_in, R, E),
            (&p.right_in, R, E),
            (&p.left_rec, R, R),
            (&p.right_rec, R, R),
            (&p.roles, 2, H),
            (&p.gates, 2, H),
            (&p.initial, H, H),
            (&p.dec_in, 3 * H, H + E),
            (&p.dec_rec, 3 * H, H),
            (&p.attention, H, H),
            (&p.emit, v + 3, H),
            (&p.probe, 1, H),
        ] {
            if mat.len() != rows || mat.iter().any(|r| !vector(r, cols)) {
                return Err("invalid controller matrix".into());
            }
        }
        for (bias, length) in [
            (&p.gates_bias, 2),
            (&p.initial_bias, H),
            (&p.dec_input_bias, 3 * H),
            (&p.dec_rec_bias, 3 * H),
            (&p.emit_bias, v + 3),
            (&p.evidence, H),
            (&p.null, v - 3),
        ] {
            if !vector(bias, length) {
                return Err("invalid controller bias".into());
            }
        }
        if self.extension.iter().any(|(word, embedding)| {
            self.vocabulary.contains(word) || word.is_empty() || !vector(embedding, E)
        }) {
            return Err("invalid or overlapping additional input".into());
        }
        if p.embeddings[0].iter().any(|&v| v != 0.) {
            return Err("invalid padding".into());
        }
        Ok(())
    }

    fn literal(&self, w: &str) -> Option<usize> {
        self.vocabulary
            .iter()
            .position(|v| v == w)
            .filter(|&i| i > EOS)
    }
}

fn dot(x: &[f32], y: &[f32]) -> f32 {
    debug_assert_eq!(x.len(), y.len());
    x.iter().zip(y).map(|(a, b)| a * b).sum()
}

fn linear(w: &Matrix, b: &[f32], x: &[f32]) -> Vec<f32> {
    w.iter()
        .zip(b)
        .map(|(row, bias)| dot(row, x) + bias)
        .collect()
}

fn softmax(x: &[f32]) -> Vec<f32> {
    let high = x.iter().copied().fold(f32::NEG_INFINITY, f32::max);
    let mut y = x.iter().map(|&v| (v - high).exp()).collect::<Vec<_>>();
    let total: f32 = y.iter().sum();
    for a in &mut y {
        *a /= total;
    }
    y
}

fn sigmoid(x: f32) -> f32 {
    1. / (1. + (-x).exp())
}

struct Line {
    ids: Vec<usize>,
    features: Matrix,
    mean: Vec<f32>,
}

impl Line {
    fn pick(&self, w: &[f32]) -> usize {
        let mut best = f32::NEG_INFINITY;
        let mut index = 0;
        for (i, h) in self.features.iter().enumerate() {
            let score = dot(h, w);
            if score > best {
                best = score;
                index = i;
            }
        }
        self.ids[index]
    }
}

impl Parameters {
    fn encode(&self, ids: Vec<usize>, lexical: &[usize]) -> Line {
        let mut features = vec![vec![0.; H]; ids.len()];
        for (right, input, recur) in [
            (false, &self.left_in, &self.left_rec),
            (true, &self.right_in, &self.right_rec),
        ] {
            let mut hidden = [0.; R];
            for index in 0..ids.len() {
                let j = if right { ids.len() - index - 1 } else { index };
                let token = &self.embeddings[lexical[ids[j]]];
                let base = if right { R } else { 0 };
                let target = &mut features[j][base..base + R];
                for h in 0..R {
                    target[h] = (dot(&input[h], token) + dot(&recur[h], &hidden)).tanh();
                }
                hidden.copy_from_slice(target);
            }
        }
        let mean = (0..H)
            .map(|h| features.iter().map(|v| v[h]).sum::<f32>() / (ids.len() as f32))
            .collect();
        Line {
            ids,
            features,
            mean,
        }
    }

    fn step(&self, previous: usize, context: &[f32], state: &[f32]) -> Vec<f32> {
        let mut x = self.embeddings[previous].clone();
        x.extend(context);
        let a = linear(&self.dec_in, &self.dec_input_bias, &x);
        let b = linear(&self.dec_rec, &self.dec_rec_bias, state);
        (0..H)
            .map(|j| {
                let reset = sigmoid(a[j] + b[j]);
                let retain = sigmoid(a[j + H] + b[j + H]);
                let update = (a[j + 2 * H] + reset * b[j + 2 * H]).tanh();
                update + retain * (state[j] - update)
            })
            .collect()
    }
}

fn lookup(memory: &mut Circuit, key: usize) -> Result<Option<usize>> {
    Ok(choose(&memory.measure(&[key])?))
}

// Four simultaneous impulses for literals, question words and the two reads.
// Reset even silent channels between words, so an earlier answer cannot leak.
fn motor(output: &mut Circuit, rails: &Matrix) -> Result<Vec<f32>> {
    let mut updates = Vec::with_capacity(output.ports * 4);
    for (i, strengths) in rails.iter().enumerate() {
        for (port, &w) in strengths.iter().enumerate() {
            let (edge, _) = output.weight(2 * i, port);
            updates.push((edge, Weight::new(w)?));
        }
    }
    output.sim.set_synapse_weights(&updates)?;
    let observed = output.measure(&[0, 1, 2, 3])?;
    if (observed.iter().sum::<f32>() - 1.).abs() > 1e-5
        || observed.iter().any(|v| !v.is_finite() || *v < 0.)
    {
        return Err("invalid motor response".into());
    }
    Ok(observed)
}

impl Model {
    fn answer(&self, story: Story) -> Result<Value> {
        if story.sentences.len() > 128 || story.question.is_empty() {
            return Err("invalid episode".into());
        }
        let mut words = vec![];
        let p = &self.weights;
        let v = self.vocabulary.len();
        let mut lines = vec![];
        let mut lexical = vec![];
        let mut target = vec![];
        for line in story.sentences.into_iter().chain([story.question]) {
            if line.is_empty() || line.len() > 128 {
                return Err("invalid length".into());
            }
            let mut ids = vec![];
            for word in line {
                if word.is_empty()
                    || word.len() > 256
                    || word.chars().any(|c| c.is_whitespace() || c.is_control())
                    || self.vocabulary[..4].contains(&word)
                {
                    return Err("invalid token".into());
                }
                let id = match words.iter().position(|old| old == &word) {
                    Some(i) => i,
                    None => {
                        let next = words.len();
                        if next + v >= 256 {
                            return Err("local vocabulary exhausted".into());
                        }
                        let known = self.literal(&word);
                        let input = known.or_else(|| {
                            self.extension
                                .keys()
                                .position(|k| k == &word)
                                .map(|pos| v + pos)
                        });
                        lexical.push(input.unwrap_or(RARE));
                        target.push(known.unwrap_or(v + next));
                        words.push(word);
                        next
                    }
                };
                ids.push(id);
            }
            lines.push(p.encode(ids, &lexical));
        }
        let query = lines.pop().ok_or("missing question")?;
        let slots = words.len().max(2);
        let mut memory = Circuit::new(slots, slots)?;
        let mut output = Circuit::new(4, v + words.len())?;
        let mut writes = vec![];
        let mut links = vec![];
        let mut contact =
            if p.topic.is_some() && story.mode != Mode::Local && story.mode != Mode::Empty {
                Some(Circuit::new(1, slots)?)
            } else {
                None
            };
        for event in lines {
            let mut key = event.pick(&p.roles[0]);
            let mut source = event.pick(&p.roles[1]);
            if let (Some(cell), Some(topic), Some(refer), Some(bias)) =
                (&mut contact, &p.topic, &p.refer, &p.refer_bias)
            {
                let old = lookup(cell, 0)?;
                let pick = event.pick(&topic[0]);
                let active = linear(refer, bias, &event.mean);
                let use_key = active[0] >= 0.;
                let use_value = active[1] >= 0.;
                let save = active[2] >= 0.;
                links.push(json!([key, source, pick, old, use_key, use_value, save]));
                if use_key {
                    key = old.unwrap_or(key);
                }
                if use_value {
                    source = old.unwrap_or(source);
                }
                if save {
                    cell.write(&[0], pick, Rule::Delta)?;
                }
            }
            if story.mode == Mode::Swap {
                std::mem::swap(&mut key, &mut source);
            }
            let gates = linear(&p.gates, &p.gates_bias, &event.mean);
            let enabled = gates[0] >= 0. && story.mode != Mode::Empty;
            let follow = gates[1] >= 0. && story.mode != Mode::Direct;
            let value = if follow {
                lookup(&mut memory, source)?.unwrap_or(source)
            } else {
                source
            };
            if enabled {
                memory.write(&[key], value, Rule::Delta)?;
            }
            writes.push(json!([key, source, enabled, follow, value]));
        }
        let focus = query.pick(&p.probe[0]);
        let found = lookup(&mut memory, focus)?.is_some() && story.mode != Mode::Blind;
        let mut context = query.mean.clone();
        if found {
            for (item, inc) in context.iter_mut().zip(&p.evidence) {
                *item += inc;
            }
        }
        let mut hidden = linear(&p.initial, &p.initial_bias, &context);
        for value in &mut hidden {
            *value = value.tanh();
        }
        let mut previous = BOS;
        let mut result = vec![];
        let fallback = softmax(&p.null);
        let mut steps = vec![];
        let mut ended = false;
        for _ in 0..LIMIT {
            hidden = p.step(previous, &context, &hidden);
            let pointer = p
                .attention
                .iter()
                .map(|w| dot(w, &hidden))
                .collect::<Vec<_>>();
            let q = query.pick(&pointer);
            let first = lookup(&mut memory, q)?;
            let second = match first {
                Some(mid) if story.mode != Mode::One => lookup(&mut memory, mid)?.or(Some(mid)),
                other => other,
            };
            let logits = linear(&p.emit, &p.emit_bias, &hidden);
            let probs = softmax(&logits[3..]);
            let mut rails = vec![vec![0.; v + words.len()]; 4];
            rails[0][3..v].copy_from_slice(&probs[..v - 3]);
            for (i, word) in [Some(q), first, second].into_iter().enumerate() {
                let strength = probs[v - 3 + i];
                if let Some(position) = word {
                    rails[i + 1][target[position]] = strength;
                } else {
                    for (dst, prob) in rails[i + 1][3..v].iter_mut().zip(&fallback) {
                        *dst = strength * prob;
                    }
                }
            }
            let measured = motor(&mut output, &rails)?;
            let best = choose(&measured);
            steps.push(json!({"query":q,"first":first,"second":second,"port":best,
                              "strength":best.map(|i|measured[i])}));
            let Some(chosen) = best else {
                break;
            };
            if chosen == EOS {
                ended = true;
                break;
            }
            result.push(if chosen < v {
                &self.vocabulary[chosen]
            } else {
                &words[chosen - v]
            });
            previous = if story.mode == Mode::NoFeedback {
                BOS
            } else if chosen < v {
                chosen
            } else {
                RARE
            };
        }
        Ok(
            json!({"tokens":result,"ended":ended,"writes":writes,"links":links,"focus":focus,"bound":found,
                  "steps":steps,"seed":self.seed,"epoch":self.epoch}),
        )
    }
}

pub(super) fn run(model: &str) -> Result<()> {
    let mut frozen: Model = serde_json::from_slice(&std::fs::read(model)?)?;
    frozen.validate()?;
    frozen
        .weights
        .embeddings
        .extend(frozen.extension.values().cloned());
    let mut out = io::stdout().lock();
    for raw in io::stdin().lock().lines() {
        let doc = raw?;
        let result = frozen.answer(serde_json::from_str(&doc)?)?;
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
    fn rejects_answer_fields_and_role_labels() {
        let good = json!({"sentences":[["a","b"]],"question":["a","?"]});
        assert!(serde_json::from_value::<Story>(good.clone()).is_ok());
        for field in ["answer", "role", "kind", "location", "target", "label"] {
            let mut item = good.clone();
            item[field] = json!("c");
            assert!(serde_json::from_value::<Story>(item).is_err());
        }
    }

    #[test]
    fn motor_adds_paths_and_clears_previous_result() -> Result<()> {
        let mut output = Circuit::new(4, 3)?;
        let mut rails = vec![vec![0.; 3]; 4];
        rails[0][0] = 0.4;
        rails[1][1] = 0.2;
        rails[2][1] = 0.2;
        rails[3][1] = 0.2;
        let values = motor(&mut output, &rails)?;
        assert_eq!(choose(&values), Some(1));
        assert!((values[1] - 0.6).abs() < 1e-6);
        for row in &mut rails {
            row.fill(0.);
        }
        rails[0][2] = 1.;
        assert_eq!(motor(&mut output, &rails)?, vec![0., 0., 1.]);
        Ok(())
    }

    #[test]
    fn motor_refuses_missing_mass_and_ties() -> Result<()> {
        let mut output = Circuit::new(4, 2)?;
        let mut rails = vec![vec![0.; 2]; 4];
        assert!(motor(&mut output, &rails).is_err());
        rails[0] = vec![0.5, 0.5];
        assert_eq!(choose(&motor(&mut output, &rails)?), None);
        Ok(())
    }

    #[test]
    fn contact_keeps_and_replaces_address_zero() -> Result<()> {
        let mut slot = Circuit::new(1, 4)?;
        assert_eq!(lookup(&mut slot, 0)?, None);
        slot.write(&[0], 0, Rule::Delta)?;
        for _ in 0..5 {
            assert_eq!(lookup(&mut slot, 0)?, Some(0));
        }
        slot.write(&[0], 2, Rule::Delta)?;
        assert_eq!(lookup(&mut slot, 0)?, Some(2));
        Ok(())
    }

    #[test]
    fn transfer_uses_stored_destination() -> Result<()> {
        let mut memory = Circuit::new(4, 4)?;
        memory.write(&[0], 1, Rule::Delta)?;
        let value = lookup(&mut memory, 0)?.unwrap();
        memory.write(&[2], value, Rule::Delta)?;
        memory.write(&[0], 3, Rule::Delta)?;
        assert_eq!(lookup(&mut memory, 2)?, Some(1));
        assert_eq!(lookup(&mut memory, 0)?, Some(3));
        Ok(())
    }
}
