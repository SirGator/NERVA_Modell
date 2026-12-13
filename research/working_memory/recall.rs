//! The only dynamic input is a vector of 256 spike counts from the ring.
//! No pixel values, receptor spikes, labels or phase are inputs to this module.
use super::{DT, V, neuron};
use nerva::{
    config::NeuronConfig,
    core::{Neuron, NeuronId, Polarity, SimTime},
    math::Position3D,
};
use nerva_qemu::Result;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    collections::VecDeque,
    fs::{self, File},
    io::{Read, Seek, SeekFrom, Write},
};

const LIMIT: i64 = 65535;
const SCALE: f32 = 1048576.;
const SIZE: usize = 8;
const SILENT: usize = 29;

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "lowercase")]
enum Curve {
    Linear,
    Root,
    Triple,
    Eighth,
    Quarter,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
struct Rule {
    curve: Curve,
    weights: Vec<Vec<i32>>,
    routes: [[i32; 3]; 3],
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Policy {
    version: usize,
    population: Rule,
    receptors: serde::de::IgnoredAny,
}

impl Rule {
    fn validate(&self) -> Result<()> {
        if self.weights.len() != 30
            || !self.weights.iter().all(|w| {
                w.len() == V + 1 && w.iter().map(|&x| i64::from(x).abs()).sum::<i64>() <= LIMIT
            })
            || !self
                .routes
                .iter()
                .flatten()
                .all(|&x| (0..=65535).contains(&x))
        {
            return Err("invalid visual learning parameters".into());
        }
        Ok(())
    }
}

fn feature(curve: Curve, pulses: u32, n: usize) -> i32 {
    let a = u64::from(pulses) * V as u64;
    let b = 4 * n as u64;
    match curve {
        Curve::Linear => (256 * a / b).min(256) as i32,
        Curve::Triple => (768 * a / b).min(256) as i32,
        Curve::Root => (65536 * a / b).isqrt().min(256) as i32,
        Curve::Eighth => i32::from(a * 8 >= b) * 256,
        Curve::Quarter => i32::from(a * 4 >= b) * 256,
    }
}

fn blank() -> Result<Neuron> {
    Ok(Neuron::new(
        NeuronId(0),
        Position3D::ORIGIN,
        Polarity::Excitatory,
        None,
        NeuronConfig {
            resting_potential: 0.,
            reset_potential: 0.,
            threshold: 32.,
            ..Default::default()
        },
        SimTime::ZERO,
    )?)
}

fn drive(base: &Neuron, inputs: &[i32; V + 1], weights: &[i32], at: SimTime) -> Result<i32> {
    let mut read = base.clone();
    let mut exact = 0;
    for (&x, &w) in inputs.iter().zip(weights) {
        let v = x * w;
        exact += v;
        if v != 0 && read.integrate_input(at, v as f32 / SCALE)?.is_some() {
            return Err("unexpected projection spike".into());
        }
    }
    let potential = read.membrane_potential() * SCALE;
    if potential != exact as f32 {
        return Err("readout lost precision".into());
    }
    Ok(potential as i32)
}

fn unique(values: &[i32]) -> Option<usize> {
    let &high = values.iter().max()?;
    let mut winners = values.iter().enumerate().filter(|(_, v)| **v == high);
    let first = winners.next()?.0;
    winners.next().is_none().then_some(first)
}

// Lateral inhibition subtracts the strongest other drive. A tied maximum
// or a subthreshold drive produces no impulse. An emitted spike resets
// the corresponding LIF cell. Other cells receive no excitatory residual.
fn compete(values: &[i32], cells: &mut [Neuron], at: SimTime) -> Result<Option<usize>> {
    if cells.len() != values.len() || values.len() < 2 {
        return Err("wrong competitors".into());
    }
    let mut fired = None;
    for (i, c) in cells.iter_mut().enumerate() {
        let other = values
            .iter()
            .enumerate()
            .filter(|(j, _)| i != *j)
            .map(|(_, x)| *x)
            .max()
            .unwrap();
        let delta = values[i] - other;
        if delta > 0 && c.integrate_input(at, delta as f32)?.is_some() && fired.replace(i).is_some()
        {
            return Err("multiple winners".into());
        }
    }
    Ok(fired)
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Reader {
    n: usize,
    seed: u64,
    tick: u32,
    rule: Rule,
    slots: VecDeque<[i32; 26]>,
    direction: Option<usize>,
    gates: Vec<Neuron>,
    motor: Vec<Neuron>,
}

fn signature(data: &[u8]) -> u64 {
    data.iter().fold(0xcbf29ce484222325, |h, x| {
        (h ^ u64::from(*x)).wrapping_mul(0x100000001b3)
    })
}

fn core_tag(path: &str) -> Result<[u8; 8]> {
    let mut f = File::open(path)?;
    f.seek(SeekFrom::End(-8))?;
    let mut tag = [0; 8];
    f.read_exact(&mut tag)?;
    Ok(tag)
}

impl Reader {
    fn new(n: usize, seed: u64, rule: Rule) -> Result<Self> {
        rule.validate()?;
        let first = n + V + 4;
        Ok(Self {
            n,
            seed,
            tick: 0,
            rule,
            slots: VecDeque::new(),
            direction: None,
            gates: (first..first + 3).map(neuron).collect::<Result<_>>()?,
            motor: (first + 3..first + 29).map(neuron).collect::<Result<_>>()?,
        })
    }
    pub(super) fn open(n: usize, seed: u64, tick: u32, policy: &str, load: &str) -> Result<Self> {
        let spec: Policy = serde_json::from_slice(&fs::read(policy)?)?;
        let _ = spec.receptors;
        if spec.version != 1 {
            return Err("unknown policy version".into());
        }
        spec.population.validate()?;
        if load == "-" {
            return Self::new(n, seed, spec.population);
        }
        let bytes = fs::read(format!("{load}.working"))?;
        if bytes.len() < 16
            || bytes.len() > 4 << 20
            || bytes[..8] != core_tag(load)?
            || bytes[8..16] != signature(&bytes[16..]).to_le_bytes()
        {
            return Err("incompatible or damaged working memory".into());
        }
        let state: Self = serde_json::from_slice(&bytes[16..])?;
        if state.n != n
            || state.seed != seed
            || state.tick != tick
            || state.rule != spec.population
            || state.slots.len() > SIZE
            || state.motor.len() != 26
            || state.gates.len() != 3
            || state
                .direction
                .is_some_and(|d| d > 1 || state.slots.is_empty())
            || !state
                .slots
                .iter()
                .flatten()
                .all(|&x| i64::from(x).abs() <= 256 * LIMIT)
        {
            return Err("working memory does not match the ring".into());
        }
        Ok(state)
    }
    pub(super) fn can_save(&self, path: &str) -> Result<()> {
        if std::path::Path::new(&format!("{path}.working")).try_exists()? {
            return Err("working memory already exists".into());
        }
        Ok(())
    }
    pub(super) fn save(&self, path: &str) -> Result<()> {
        let data = serde_json::to_vec(self)?;
        let mut f = File::create_new(format!("{path}.working"))?;
        f.write_all(&core_tag(path)?)?;
        f.write_all(&signature(&data).to_le_bytes())?;
        f.write_all(&data)?;
        f.sync_all()?;
        Ok(())
    }

    fn advance(&mut self, values: &[i32; 30], at: SimTime) -> Result<Value> {
        for trace in &mut self.slots {
            for x in trace {
                *x = (*x * 63) / 64;
            }
        }
        let event = unique(values).unwrap_or(SILENT);
        let mut output = None;
        if let Some(dir) = self.direction {
            let trace = if dir == 0 {
                self.slots.pop_front()
            } else {
                self.slots.pop_back()
            }
            .ok_or("empty activation")?;
            output = compete(&trace, &mut self.motor, at)?;
            if self.slots.is_empty() {
                self.direction = None;
            }
        } else if event < 26 {
            if self.slots.len() == SIZE {
                self.slots.pop_front();
            }
            self.slots.push_back(values[..26].try_into()?);
        } else if event < SILENT {
            match compete(&self.rule.routes[event - 26], &mut self.gates, at)? {
                Some(d @ 0..=1) if !self.slots.is_empty() => self.direction = Some(d),
                _ => self.slots.clear(),
            }
        }
        Ok(
            json!({"event":event,"output":output,"stored":self.slots.len(),"direction":self.direction}),
        )
    }
    pub(super) fn step(&mut self, population: &[u32; V]) -> Result<Value> {
        self.tick = self.tick.checked_add(4).ok_or("clock exhausted")?;
        let at = SimTime(u64::from(self.tick) * DT);
        let mut inputs = [256; V + 1];
        for (x, &count) in inputs[1..].iter_mut().zip(population) {
            *x = feature(self.rule.curve, count, self.n);
        }
        let mut values = [0; 30];
        let base = blank()?;
        for (slot, weights) in values.iter_mut().zip(&self.rule.weights) {
            *slot = drive(&base, &inputs, weights, at)?;
        }
        self.advance(&values, at)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn circuit() -> Result<Reader> {
        Reader::new(
            4096,
            71,
            Rule {
                curve: Curve::Eighth,
                weights: vec![vec![0; 257]; 30],
                routes: [[0, 1, 0], [1, 0, 0], [0, 0, 1]],
            },
        )
    }
    fn event(c: &mut Reader, i: usize) -> Result<Value> {
        c.tick += 4;
        let mut scores = [0; 30];
        scores[i] = 1 << 20;
        c.advance(&scores, SimTime(u64::from(c.tick) * DT))
    }
    #[test]
    fn repeated_letters_and_opposite_orders() -> Result<()> {
        for (code, want) in [(26, vec![4, 7, 7]), (27, vec![7, 7, 4]), (28, vec![])] {
            let mut c = circuit()?;
            for i in [7, 7, 4].into_iter().chain([29; 16]).chain([code]) {
                assert!(event(&mut c, i)?["output"].is_null());
            }
            let mut result = Vec::new();
            for _ in 0..10 {
                if let Some(i) = event(&mut c, 29)?["output"].as_u64() {
                    result.push(i);
                }
            }
            assert_eq!(result, want);
            assert!(c.slots.is_empty());
        }
        Ok(())
    }
    #[test]
    fn displacement_and_blank_ties() -> Result<()> {
        assert_eq!(unique(&[3, 3, 2]), None);
        let mut c = circuit()?;
        for i in 0..12 {
            event(&mut c, i)?;
        }
        assert_eq!(c.slots.len(), 8);
        event(&mut c, 27)?;
        for expected in 4..12 {
            assert_eq!(event(&mut c, 29)?["output"], expected);
        }
        Ok(())
    }
    #[test]
    fn bounded_potentials() -> Result<()> {
        let base = blank()?;
        let mut w = vec![0; V + 1];
        w[0] = 65535;
        assert_eq!(drive(&base, &[256; V + 1], &w, SimTime(DT))?, 65535 * 256);
        let mut c = circuit()?;
        c.rule.weights[0][0] = 65536;
        assert!(c.rule.validate().is_err());
        assert_eq!(feature(Curve::Eighth, 195, 100000), 0);
        assert_eq!(feature(Curve::Eighth, 196, 100000), 256);
        Ok(())
    }
    #[test]
    fn a_dead_trace_cannot_drive_a_key() -> Result<()> {
        let mut c = circuit()?;
        event(&mut c, 5)?;
        for _ in 0..1500 {
            event(&mut c, SILENT)?;
        }
        event(&mut c, 26)?;
        assert!(event(&mut c, SILENT)?["output"].is_null());
        Ok(())
    }
}
