//! A population that recruits the common timing pulse from incoming spikes.
//! The readout is blind to electrode identities. Incoming and recurrent
//! contacts can learn independently and receive no teaching projection.
use super::{EYE, Result, clock};
use crate::{
    engine::{Brain, connect},
    layout::Draw,
};
use nerva::{
    config::NeuronConfig,
    core::{Network, Neuron, NeuronId, Polarity, SimTime},
    math::Position3D,
};
use serde::{Deserialize, Serialize};
use std::ops::Range;

pub(super) const N: usize = 384;
pub(super) const K: usize = 8;
const FIRST: usize = clock::SIZE;
pub(super) const SIZE: usize = FIRST + N;
pub(super) const RELAY_SIZE: usize = SIZE + N / 2;
const TO_RELAY: u64 = 20;
pub(super) const EXTRA: usize = N * (2 * K + 6) - EYE * 6;
type Wiring = Vec<[usize; K]>;

/// Retain the direct sensory drive and subtract delayed evidence of a
/// previous volley. All decision cells see the same inhibitory signal.
#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Suppression {
    pub strength: f32,
    pub delay: u64,
}

impl Suppression {
    pub(super) fn valid(self) -> bool {
        (0.0..=1.6).contains(&self.strength) && (1..=16000).contains(&self.delay)
    }
}

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub(super) enum Shape {
    Mixed,
    Clusters,
    Layers,
}

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Settings {
    pub parts: usize,
    pub bridges: usize,
    pub shape: Shape,
    pub drive: f32,
    pub recurrent: f32,
    pub threshold: f32,
    pub integration: f32,
    pub learn_input: bool,
    pub learn_inner: bool,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub suppression: Option<Suppression>,
    /// Two adjacent excitatory timing cells converge on one inhibitory
    /// relay. PairStdp can then act on the recurrent excitatory contacts.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub paired_relay: bool,
}

fn shuffle(n: usize, rng: &mut Draw) -> Vec<usize> {
    let mut ids: Vec<_> = (0..n).collect();
    rng.shuffle(&mut ids);
    ids
}

fn afferents(seed: u64) -> Wiring {
    let mut rng = Draw(seed ^ 0x79a4_9ce3);
    let order = shuffle(N, &mut rng);
    let mut rows = vec![[0; K]; N];
    for bank in order.as_chunks::<EYE>().0 {
        let electrodes = shuffle(EYE, &mut rng);
        let shifts = shuffle(EYE, &mut rng);
        for (i, &dst) in bank.iter().enumerate() {
            rows[dst] = std::array::from_fn(|k| electrodes[(i + shifts[k]) % EYE]);
        }
    }
    rows
}

impl Settings {
    pub(super) fn size(&self) -> usize {
        if self.paired_relay { RELAY_SIZE } else { SIZE }
    }

    pub(super) fn contacts(&self) -> usize {
        if self.paired_relay {
            return N * (2 * K + 1) + N / 2 * 6;
        }
        EXTRA
            + if self.suppression.is_some() {
                EYE * 6
            } else {
                0
            }
    }

    pub(super) fn valid(&self) -> bool {
        matches!(self.parts, 1 | 2 | 3 | 4 | 6 | 8 | 16)
            && self.bridges <= 4
            && self.suppression.is_none_or(Suppression::valid)
            && (!self.paired_relay || self.suppression.is_some_and(|s| s.delay > TO_RELAY))
            && (self.parts > 1 || self.bridges == 0)
            && (0.0..=1.).contains(&self.drive)
            && (0.0..=1.).contains(&self.recurrent)
            && (0.01..=8.).contains(&self.threshold)
            && (50.0..=5000.0).contains(&self.integration)
    }

    fn connections(&self, seed: u64) -> Wiring {
        let width = N / self.parts;
        let mut rng = Draw(seed ^ 0x138c_ac57);
        let mut order: Vec<_> = (0..N).collect();
        for part in order.chunks_exact_mut(width) {
            rng.shuffle(part);
        }
        // Each slot is a permutation between source and destination
        // groups. Thus every cell sends and receives exactly K contacts.
        let (groups, from) = match self.shape {
            Shape::Mixed => (1, [0; K]),
            Shape::Clusters => (2, [0, 0, 0, 1, 0, 0, 0, 1]),
            Shape::Layers => (4, [3, 0, 3, 1, 3, 0, 3, 1]),
        };
        let m = width / groups;
        let mut rows = vec![[0; K]; N];
        for part in 0..self.parts {
            let mut offsets: Vec<_> = (1..m).collect();
            rng.shuffle(&mut offsets);
            let mut used = [0; 4];
            for k in 0..K {
                let jump = from[k];
                let delta = offsets[used[jump]];
                used[jump] += 1;
                for i in 0..width {
                    let dst = order[part * width + i];
                    let src = if k >= K - self.bridges {
                        let hop = if k % 2 == 0 { 1 } else { self.parts - 1 };
                        (part + hop) % self.parts * width + (i + k) % width
                    } else {
                        part * width + ((i / m + jump) % groups) * m + (i + delta) % m
                    };
                    rows[dst][k] = order[src];
                }
            }
        }
        rows
    }

    pub(super) fn add_cells(&self, net: &mut Network) -> Result<()> {
        for i in FIRST..self.size() {
            let relay = i >= SIZE;
            net.add_neuron(Neuron::new(
                NeuronId(i as u64),
                Position3D::new(0.45, 0.35, 0.35),
                if relay || (self.suppression.is_some() && !self.paired_relay) {
                    Polarity::Inhibitory
                } else {
                    Polarity::Excitatory
                },
                None,
                NeuronConfig {
                    threshold: if relay { 1. } else { self.threshold },
                    reset_potential: 0.,
                    resting_potential: 0.,
                    membrane_tau_us: if relay { 200. } else { self.integration },
                    refractory_period_us: 32000,
                    ..Default::default()
                },
                SimTime::ZERO,
            )?)?;
        }
        Ok(())
    }

    pub(super) fn wire(&self, net: &mut Network, seed: u64) -> Result<()> {
        let (weight, delay) = self.suppression.map_or((1., 30), |s| (s.strength, s.delay));
        let (source, delay) = if self.paired_relay {
            for i in 0..N {
                connect(net, FIRST + i, SIZE + i / 2, 1.25, TO_RELAY, false)?;
            }
            (SIZE, delay - TO_RELAY)
        } else {
            (FIRST, delay)
        };
        for id in source..self.size() {
            for dst in clock::START..clock::SIZE {
                connect(net, id, dst, weight, delay, false)?;
            }
        }
        // The two potentially plastic banks are last, in destination order.
        for (bank, base, w, plastic) in [
            (afferents(seed), clock::RAW, self.drive, self.learn_input),
            (
                self.connections(seed),
                FIRST,
                self.recurrent,
                self.learn_inner,
            ),
        ] {
            for (i, row) in bank.iter().enumerate() {
                for &src in row {
                    connect(net, base + src, FIRST + i, w, 20, plastic)?;
                }
            }
        }
        Ok(())
    }
}

pub(super) fn banks(sim: &Brain) -> Option<[Range<usize>; 2]> {
    if !matches!(
        super::dual::base(sim.network().neuron_count()),
        SIZE | RELAY_SIZE
    ) {
        return None;
    }
    let last = sim.network().synapse_count();
    let mid = last - N * K;
    Some([mid - N * K..mid, mid..last])
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::BTreeSet;

    #[test]
    fn every_layout_preserves_incoming_outgoing_and_crossing_degrees() {
        for seed in [29, 30011, 77] {
            let inputs = afferents(seed);
            let mut fanout = [0; EYE];
            for row in inputs {
                assert_eq!(row.into_iter().collect::<BTreeSet<_>>().len(), K);
                for i in row {
                    fanout[i] += 1;
                }
            }
            assert_eq!(fanout, [3 * K; EYE]);
            for parts in [1, 2, 3, 4, 6, 8, 16] {
                for bridges in 0..=4 {
                    for shape in [Shape::Mixed, Shape::Layers, Shape::Clusters] {
                        let cfg = Settings {
                            parts,
                            bridges,
                            shape,
                            drive: 0.9,
                            recurrent: 0.04,
                            threshold: 0.95,
                            integration: 400.,
                            learn_inner: true,
                            suppression: None,
                            paired_relay: false,
                            learn_input: true,
                        };
                        assert_eq!(cfg.valid(), parts > 1 || bridges == 0);
                        if !cfg.valid() {
                            continue;
                        }
                        let rows = cfg.connections(seed);
                        let mut degree = [0; N];
                        let mut external = [0; N];
                        let width = N / parts;
                        for (dst, sources) in rows.into_iter().enumerate() {
                            assert_eq!(sources.into_iter().collect::<BTreeSet<_>>().len(), K);
                            assert!(!sources.contains(&dst));
                            assert_eq!(
                                sources
                                    .iter()
                                    .filter(|&&id| id / width != dst / width)
                                    .count(),
                                bridges
                            );
                            for src in sources {
                                degree[src] += 1;
                                external[src] += usize::from(dst / width != src / width);
                            }
                        }
                        assert_eq!(degree, [K; N]);
                        assert_eq!(external, [bridges; N]);
                    }
                }
            }
        }
    }
}
