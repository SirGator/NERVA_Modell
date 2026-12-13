//! EFR1, a synchronous laboratory harness. No question, key, label or target enters this process.
//! Run from intrinsic/retinal_regions.py. Each line contains a batch of binary retinal frames.
//! Probe trials fork the same state and disable plasticity. Cuts address synapses only in probes.
use nerva::{
    config::NeuronConfig,
    core::{Neuron, NeuronId, Polarity, SimTime},
    learning::SuccessorContact,
    math::Position3D,
    neuromodulation::{ChemicalConfig, ChemicalField, ChemicalSpecies},
    primitives::ModulatorId,
};
use serde::Deserialize;
use serde_json::json;
use std::io::{self, BufRead};

const K: usize = 8;
const PIXELS: usize = 256;
type Row = [usize; K];
type Evidence = [SuccessorContact; K];

struct Rng(u64);
impl Rng {
    fn index(&mut self, n: usize) -> usize {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
        ((z ^ (z >> 31)) % n as u64) as usize
    }
    fn shuffle(&mut self, a: &mut [usize]) {
        for j in (1..a.len()).rev() {
            a.swap(j, self.index(j + 1));
        }
    }
}

// Use translation invariance to tabulate the unit response at one relay delay.
// The experiment truncates the field beyond four neighbours in either direction.
fn kernel() -> [f32; 9] {
    let mut field = ChemicalField::new(ChemicalConfig::default()).unwrap();
    let species = ChemicalSpecies::Acetylcholine;
    field
        .release(
            ModulatorId(0),
            species,
            Position3D::new(0., 0., 0.),
            1.,
            SimTime(0),
        )
        .unwrap();
    let mut w = std::array::from_fn(|j| {
        let p = Position3D::new((j as f32 - 4.) * 0.06, 0., 0.);
        field.sample(p, SimTime(20_000)).unwrap().amount(species)
    });
    let total = w.iter().sum::<f32>();
    for a in &mut w {
        *a /= total;
    }
    w
}

struct Tissue {
    arm: u8,
    rng: Rng,
    retina: Vec<usize>,
    source: Vec<Row>,
    contacts: Vec<Evidence>,
    history: Vec<u16>,
    cells: Vec<Neuron>,
    field: [f32; 9],
    seen: usize,
}

impl Tissue {
    fn new(n: usize, seed: u64, arm: u8) -> Self {
        assert!(matches!(n, 1024 | 4096 | 16384) && b"ABCD".contains(&arm));
        let mut rng = Rng(seed);
        let mut retina: Vec<_> = (0..n).map(|i| i % PIXELS).collect();
        rng.shuffle(&mut retina);
        let mut perm: Vec<_> = (0..n).collect();
        rng.shuffle(&mut perm);
        let mut source = vec![[0; K]; n];
        for (p, &i) in perm.iter().enumerate() {
            source[i][0] = perm[(p + 1) % n];
            for j in 1..K {
                loop {
                    let s = rng.index(n);
                    if s != i && !source[i][..j].contains(&s) {
                        source[i][j] = s;
                        break;
                    }
                }
            }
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
            arm,
            rng,
            retina,
            source,
            cells,
            field: kernel(),
            history: vec![0; n],
            contacts: vec![[SuccessorContact::default(); K]; n],
            seen: 0,
        }
    }

    // One sensory volley, a second presentation with recurrent arrivals and
    // one purely recurrent step. A 1 s inter-frame gap lets fast state decay.
    fn response(&self, cells: &mut [Neuron], frame: &[u8], cut: &[u8]) -> [Vec<u8>; 3] {
        assert!(frame.len() == PIXELS && frame.iter().all(|&x| x <= 1));
        let n = cells.len();
        let mut spikes: [Vec<u8>; 3] = std::array::from_fn(|_| vec![0; n]);
        for t in 0..3 {
            let at = SimTime((self.seen as u64 + 1) * 1_040_000 + t as u64 * 20_000);
            for (i, cell) in cells.iter_mut().enumerate() {
                let mut input = if t < 2 {
                    21. * frame[self.retina[i]] as f32
                } else {
                    0.
                };
                if t > 0 {
                    let last = &spikes[t - 1];
                    for j in 0..K {
                        if cut[i] & (1 << j) == 0 && last[self.source[i][j]] != 0 {
                            input += 2.6 + 0.8 * self.contacts[i][j].count() as f32;
                        }
                    }
                    if self.arm >= b'C' {
                        let near = last[(i + n - 1) % n] + last[(i + 1) % n];
                        let local: f32 = self
                            .field
                            .iter()
                            .enumerate()
                            .map(|(j, w)| w * last[(i + n + j - 4) % n] as f32)
                            .sum();
                        // Local competition plus a short-range suppressive field.
                        input -= 0.8 * near as f32 + 2. * local;
                    }
                }
                spikes[t][i] = u8::from(cell.integrate_input(at, input).unwrap().is_some());
            }
        }
        spikes
    }

    fn grow(&mut self) -> usize {
        let n = self.cells.len();
        let mut changed = 0;
        for i in 0..n {
            let h = self.history[i];
            if self.arm == b'D' {
                let shift = (h.count_ones() as f32 - 6.) * 0.25;
                self.cells[i].set_threshold(-50. + shift).unwrap();
            }
            if self.arm == b'A' {
                continue;
            }
            let score = |s: usize| 16 - (h ^ self.history[s]).count_ones();
            let slot = (1..K).min_by_key(|&j| score(self.source[i][j])).unwrap();
            let margin = u32::from(self.arm == b'D' && self.contacts[i][slot].confirmed());
            let offset = self.rng.index(32);
            let far = self.rng.index(n);
            let global = self.rng.index(4) == 0;
            let s = if self.arm == b'D' && global {
                far
            } else {
                (i + n + offset + usize::from(offset >= 16) - 16) % n
            };
            if s != i
                && !self.source[i].contains(&s)
                && (h & self.history[s]).count_ones() >= 2
                && score(s) > score(self.source[i][slot]) + margin
            {
                self.source[i][slot] = s;
                self.contacts[i][slot] = SuccessorContact::default();
                changed += 1;
            }
        }
        changed
    }

    fn train(&mut self, frame: &[u8]) -> serde_json::Value {
        let n = self.cells.len();
        let mut cells = std::mem::take(&mut self.cells);
        let [first, next, last] = self.response(&mut cells, frame, &vec![0; n]);
        self.cells = cells;
        let mut increments = 0;
        for (i, &hit) in next.iter().enumerate() {
            self.history[i] = (self.history[i] << 1) | u16::from(hit);
            for j in 0..K {
                increments += usize::from(
                    self.contacts[i][j].update(first[self.source[i][j]] != 0, hit != 0),
                );
            }
        }
        self.seen += 1;
        let exchanges = if self.seen.is_multiple_of(4) {
            self.grow()
        } else {
            0
        };
        let count = |v: &[u8]| v.iter().map(|&x| u64::from(x)).sum::<u64>();
        json!({"frame":self.seen,"spikes":[count(&first),count(&next),count(&last)],
               "increments":increments,"exchanges":exchanges,"response":last})
    }

    fn snapshot(&self) -> serde_json::Value {
        json!({"source":self.source,"retina":self.retina,"seen":self.seen,
               "levels":self.contacts.iter().map(|row| row.map(|c|c.count())).collect::<Vec<_>>(),
               "threshold":self.cells.iter().map(Neuron::threshold).collect::<Vec<_>>()})
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Batch {
    learn: bool,
    frames: Vec<Vec<u8>>,
    #[serde(default)]
    cut: Vec<u8>,
}
fn main() {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let mut net = Tissue::new(
        args[0].parse().unwrap(),
        args[1].parse().unwrap(),
        args[2].parse::<char>().unwrap() as u8,
    );
    println!("{}", net.snapshot());
    for line in io::stdin().lock().lines() {
        let mut req: Batch = serde_json::from_str(&line.unwrap()).unwrap();
        if req.learn {
            assert!(req.cut.is_empty());
            let steps: Vec<_> = req.frames.iter().map(|x| net.train(x)).collect();
            println!("{}", json!({"state":net.snapshot(),"steps":steps}));
        } else {
            if req.cut.is_empty() {
                req.cut.resize(net.cells.len(), 0);
            }
            assert_eq!(req.cut.len(), net.cells.len());
            let replies: Vec<_> = req
                .frames
                .iter()
                .map(|x| {
                    let mut cells = net.cells.clone();
                    let [_, _, last] = net.response(&mut cells, x, &req.cut);
                    last
                })
                .collect();
            println!("{}", json!(replies));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn protected_and_unique() {
        for arm in b"ABCD" {
            let mut t = Tissue::new(1024, 71, *arm);
            let graph = t.source.clone();
            let frame: Vec<_> = (0..256).map(|p| u8::from(p % 2 == 0)).collect();
            for _ in 0..24 {
                t.train(&frame);
            }
            assert_eq!(t.source == graph, *arm == b'A');
            let mut i = 0;
            for step in 1..=1024 {
                let row = t.source[i];
                assert_eq!(row[0], graph[i][0]);
                assert!(!row.contains(&i));
                for j in 1..8 {
                    assert!(!row[..j].contains(&row[j]));
                }
                i = row[0];
                assert_eq!(i == 0, step == 1024);
            }
        }
    }

    #[test]
    fn cut_all_leaves_only_the_sensory_volley() {
        let t = Tissue::new(1024, 83, b'A');
        let mut cells = t.cells.clone();
        let [first, next, last] = t.response(&mut cells, &[1; 256], &[255; 1024]);
        assert_eq!(first, vec![1; 1024]);
        assert_eq!(next, first);
        assert_eq!(last, vec![0; 1024]);
        assert_eq!(
            t.response(&mut t.cells.clone(), &[1; 256], &[0; 1024])[2],
            first
        );
    }

    #[test]
    fn absent_activity_cannot_grow_contacts() {
        let mut t = Tissue::new(1024, 97, b'D');
        let graph = t.source.clone();
        for _ in 0..16 {
            t.train(&[0; 256]);
        }
        assert_eq!(t.source, graph);
        assert!(t.contacts.iter().flatten().all(|c| c.count() == 0));
        assert!(t.cells.iter().all(|c| c.spike_count() == 0));
    }
}
