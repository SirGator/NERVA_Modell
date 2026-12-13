//! EFR2. Replay the recorded exchange times and slots of retinal_regions arm B.
//! The companion control receives no source identities, only the timing plan.
//! Each trial starts from the original projection and protected directed cycle.
use nerva::{
    config::NeuronConfig,
    core::{Neuron, NeuronId, Polarity, SimTime},
    learning::SuccessorContact,
    math::Position3D,
};
use serde::Deserialize;
use serde_json::json;
use std::io::{self, BufRead};

const K: usize = 8;
const PIXELS: usize = 256;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Start {
    retina: Vec<usize>,
    source: Vec<[usize; K]>,
    // For each four-frame interval the same targets and slots as in B.
    plan: Vec<Vec<[usize; 2]>>,
    // The validation run receives the measured neighbours. The random run
    // receives an independent seed instead. Never pass both.
    observed: Option<Vec<Vec<usize>>>,
    seed: Option<u64>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Batch {
    frames: Vec<Vec<u8>>,
    learn: bool,
    #[serde(default)]
    cut: Vec<u8>,
}

struct Net {
    data: Start,
    cells: Vec<Neuron>,
    contacts: Vec<[SuccessorContact; K]>,
    seen: usize,
}

fn index(state: &mut u64, n: usize) -> usize {
    // SplitMix64 followed by rejection to obtain an unbiased index.
    let bound = n as u64;
    let reject = bound.wrapping_neg() % bound;
    loop {
        *state = state.wrapping_add(0x9e3779b97f4a7c15);
        let mut x = *state;
        x = (x ^ (x >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        x = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
        x ^= x >> 31;
        if x >= reject {
            return (x % bound) as usize;
        }
    }
}

fn allowed(n: usize, target: usize, row: &[usize; K]) -> Vec<usize> {
    (0..=32)
        .filter(|&j| j != 16)
        .map(|j| (target + n + j - 16) % n)
        .filter(|j| !row.contains(j))
        .collect()
}

impl Net {
    fn new(data: Start) -> Self {
        let n = data.retina.len();
        assert!(matches!(n, 1024 | 4096 | 16384));
        assert_eq!(n, data.source.len());
        assert!(data.retina.iter().all(|&p| p < PIXELS));
        assert_eq!(data.plan.len(), 48);
        assert_ne!(data.seed.is_some(), data.observed.is_some());
        if let Some(obs) = &data.observed {
            assert_eq!(obs.len(), data.plan.len());
            assert!(
                obs.iter()
                    .zip(&data.plan)
                    .all(|(sources, items)| sources.len() == items.len())
            );
        }
        let cells = (0..n)
            .map(|i| {
                Neuron::new(
                    NeuronId(i as u64),
                    Position3D::new(i as f32 * 0.06, 0., 0.),
                    Polarity::Excitatory,
                    None,
                    NeuronConfig::default(),
                    SimTime(0),
                )
                .unwrap()
            })
            .collect();
        Self {
            data,
            cells,
            contacts: vec![[SuccessorContact::default(); K]; n],
            seen: 0,
        }
    }

    fn exchange(&mut self, step: usize) -> Vec<usize> {
        let mut prior = None;
        let mut new_sources = Vec::new();
        let n = self.cells.len();
        for (j, &[target, slot]) in self.data.plan[step].iter().enumerate() {
            assert!(prior.is_none_or(|x| x < target));
            prior = Some(target);
            assert!((1..K).contains(&slot));
            let row = &mut self.data.source[target];
            let local = allowed(n, target, row);
            let source = match &self.data.observed {
                Some(observed) => observed[step][j],
                None => local[index(self.data.seed.as_mut().unwrap(), local.len())],
            };
            assert!(local.contains(&source));
            row[slot] = source;
            self.contacts[target][slot] = SuccessorContact::default();
            new_sources.push(source);
        }
        new_sources
    }

    fn response(&self, cells: &mut [Neuron], frame: &[u8], cut: &[u8]) -> [Vec<u8>; 3] {
        let n = cells.len();
        assert_eq!(frame.len(), PIXELS);
        assert!(frame.iter().all(|&a| a <= 1));
        assert_eq!(cut.len(), n);
        let mut waves: [Vec<u8>; 3] = std::array::from_fn(|_| vec![0; n]);
        for t in 0..3 {
            let time = SimTime((self.seen as u64 + 1) * 1_040_000 + t as u64 * 20_000);
            for (i, cell) in cells.iter_mut().enumerate() {
                let mut input = if t < 2 {
                    21. * frame[self.data.retina[i]] as f32
                } else {
                    0.
                };
                if t > 0 {
                    for (j, &source) in self.data.source[i].iter().enumerate() {
                        if cut[i] & (1 << j) == 0 && waves[t - 1][source] != 0 {
                            input += 2.6 + 0.8 * self.contacts[i][j].count() as f32;
                        }
                    }
                }
                waves[t][i] = u8::from(cell.integrate_input(time, input).unwrap().is_some());
            }
        }
        waves
    }

    fn train(&mut self, frame: &[u8]) -> serde_json::Value {
        let n = self.cells.len();
        let mut cells = std::mem::take(&mut self.cells);
        let [first, next, last] = self.response(&mut cells, frame, &vec![0; n]);
        self.cells = cells;
        let mut increments = 0;
        for (i, &hit) in next.iter().enumerate() {
            for (j, &source) in self.data.source[i].iter().enumerate() {
                increments += usize::from(self.contacts[i][j].update(first[source] != 0, hit != 0));
            }
        }
        self.seen += 1;
        let changes = if self.seen.is_multiple_of(4) {
            self.exchange(self.seen / 4 - 1)
        } else {
            Vec::new()
        };
        let count = |v: &[u8]| v.iter().filter(|&&b| b != 0).count();
        json!({"frame":self.seen,"spikes":[count(&first),count(&next),count(&last)],
               "increments":increments,"exchanges":changes.len(),"response":last,"sources":changes})
    }
    fn snapshot(&self) -> serde_json::Value {
        json!({"retina":self.data.retina,"source":self.data.source,"seen":self.seen,
               "levels":self.contacts.iter().map(|row|row.map(|c|c.count())).collect::<Vec<_>>(),
               "threshold":self.cells.iter().map(Neuron::threshold).collect::<Vec<_>>()})
    }
}

fn main() {
    let mut lines = io::stdin().lock().lines();
    let mut net = Net::new(serde_json::from_str(&lines.next().unwrap().unwrap()).unwrap());
    println!("{}", net.snapshot());
    for line in lines {
        let mut req: Batch = serde_json::from_str(&line.unwrap()).unwrap();
        if req.learn {
            assert!(req.cut.is_empty());
            let steps: Vec<_> = req.frames.iter().map(|f| net.train(f)).collect();
            println!("{}", json!({"state":net.snapshot(),"steps":steps}));
        } else {
            if req.cut.is_empty() {
                req.cut.resize(net.cells.len(), 0);
            }
            let rows: Vec<_> = req
                .frames
                .iter()
                .map(|f| {
                    let mut cells = net.cells.clone();
                    let [_, _, last] = net.response(&mut cells, f, &req.cut);
                    last
                })
                .collect();
            println!("{}", json!(rows));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn wraps_and_excludes_all_connected_sources() {
        let local = allowed(1024, 0, &[1, 2, 3, 200, 201, 300, 1023, 500]);
        assert_eq!(local.len(), 28);
        assert!(!local.contains(&0) && !local.contains(&1) && !local.contains(&1023));
        assert!(local.contains(&1008) && local.contains(&16) && !local.contains(&17));
    }

    #[test]
    fn identical_schedule_and_seed_give_identical_results() {
        let make = || Start {
            retina: (0..1024).map(|i| i % 256).collect(),
            source: (0..1024)
                .map(|i| std::array::from_fn(|j| (i + 100 + j) % 1024))
                .collect(),
            plan: vec![vec![[0, 2], [5, 7]]; 48],
            observed: None,
            seed: Some(71),
        };
        let (mut a, mut b) = (Net::new(make()), Net::new(make()));
        for t in 0..48 {
            let before = a.data.source[0][2];
            assert_eq!(a.exchange(t), b.exchange(t));
            assert_ne!(before, a.data.source[0][2]);
            assert_eq!(a.data.source[0][0], 100);
        }
    }
}
