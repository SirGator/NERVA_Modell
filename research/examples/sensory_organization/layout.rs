//! Equal incoming and outgoing recurrent degree. External wires have separate random streams.
use crate::Result;
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

pub const EYE: usize = 128;
pub const INNER: usize = 480;
pub const ACTIONS: usize = 4;
pub const POOL: usize = 8;
pub const OUTPUT: usize = ACTIONS * POOL;
pub const CELLS: usize = EYE + INNER + OUTPUT;
pub const K: usize = 12;
pub const AFFERENTS: usize = 8;
pub const MOTOR_IN: usize = INNER / POOL;
pub const CONTACTS: usize = INNER * (K + AFFERENTS) + MOTOR_IN * OUTPUT;
pub type Row = [usize; K];

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Tissue {
    #[default]
    Mixed,
    Fields,
    Layers,
    Clusters,
    Loop,
    Center,
    Fan,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Route {
    #[default]
    Ring,
    Spread,
    Reciprocal,
    Pairs,
    /// Two independent loops, 0 <-> 2 and 1 <-> 3.
    Separate,
    /// Two reciprocal relays. Each of 0,1 projects to both 2 and 3.
    Via,
    /// 0 -> 2 -> 1 -> 3 -> 0.
    Cycle,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Ports {
    #[default]
    Distributed,
    /// Receptor and motor contacts terminate or originate in parts 0 and 1.
    Core,
    /// Receptors reach parts 0 and 1. Only parts 2 and 3 contact the motor cells.
    Relay,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Timing {
    #[default]
    Uniform,
    Split,
    Reverse,
    Interleaved,
    Inverted,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum AfferentTiming {
    #[default]
    Direct,
    Midpoint,
    PerCell,
    PerContact,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Layout {
    pub parts: usize,
    pub bridges: usize,
    /// Optional first hemisphere size. With this generator bridges is the
    /// network average, so each direction receives exactly 240 * bridges slots.
    #[serde(default)]
    pub split_at: usize,
    #[serde(default)]
    pub route: Route,
    #[serde(default)]
    pub tissue: Vec<Tissue>,
    #[serde(default)]
    pub regular: bool,
    /// Partition observations only, leaving the single-part circuit exactly intact.
    #[serde(default)]
    pub labels_only: bool,
    #[serde(default)]
    pub ports: Ports,
    #[serde(default)]
    pub timing: Timing,
    /// Optional experimental restriction by source part and receiving part.
    /// An empty matrix allows learning at every recurrent contact.
    #[serde(default)]
    pub learning: Vec<Vec<bool>>,
    #[serde(default)]
    pub afferent_timing: AfferentTiming,
    #[serde(default)]
    pub spread_us: u64,
    /// Optional spread for the final 16 of 30 complete receptor sweeps.
    #[serde(default)]
    pub second_spread_us: u64,
    /// Equal presynaptic sets for corresponding cells of the four output
    /// groups. Synapses, states and local updates remain independent.
    #[serde(default)]
    pub matched_outputs: bool,
}

impl Layout {
    pub fn part(&self, cell: usize) -> usize {
        if self.split_at == 0 {
            cell / (INNER / self.parts)
        } else {
            usize::from(cell >= self.split_at)
        }
    }

    pub fn width(&self) -> Result<usize> {
        if self.split_at != 0
            && (self.parts != 2
                || self.route != Route::Ring
                || self.labels_only
                || self.regular
                || !self.tissue.is_empty()
                || self.bridges > 3
                || !(60..=INNER - 60).contains(&self.split_at)
                || !self.split_at.is_multiple_of(5))
        {
            return Err("unsupported two-hemisphere allocation".into());
        }
        if self.spread_us > 4800
            || self.second_spread_us > 4800
            || self.second_spread_us % 2 != 0
            || (self.second_spread_us > 0 && self.spread_us == 0)
            || self.spread_us % 2 != 0
            || (self.spread_us == 0) != (self.afferent_timing == AfferentTiming::Direct)
        {
            return Err("invalid visual delay distribution".into());
        }
        if !self.learning.is_empty()
            && (self.labels_only
                || self.learning.len() != self.parts
                || self.learning.iter().any(|r| r.len() != self.parts))
        {
            return Err("invalid plasticity matrix".into());
        }
        let relay = matches!(self.route, Route::Separate | Route::Via | Route::Cycle)
            || self.ports != Ports::Distributed
            || self.timing != Timing::Uniform;
        if !matches!(self.parts, 1 | 2 | 3 | 4 | 6 | 8 | 16)
            || (relay && (self.parts != 4 || self.bridges == 0 || self.labels_only))
            || (self.route == Route::Via && self.bridges % 2 != 0)
            || self.bridges > 6
            || (self.parts == 1 && self.bridges > 0)
            || (self.route == Route::Pairs && self.parts % 2 != 0)
            || (self.labels_only
                && (self.bridges != 0
                    || !self.tissue.is_empty()
                    || self.route != Route::Ring
                    || self.regular))
            || !matches!(self.tissue.len(), 0 | 1) && self.tissue.len() != self.parts
        {
            return Err("unsupported partition, route or tissue list".into());
        }
        let width = INNER / self.parts;
        if self.tissue.iter().any(|t| *t != Tissue::Mixed) && !matches!(width, 120 | 240 | 480) {
            return Err("six fields require at least twenty cells per field".into());
        }
        Ok(width)
    }

    pub fn shape(&self, part: usize) -> Tissue {
        match self.tissue.as_slice() {
            [] => Tissue::Mixed,
            [one] => *one,
            shapes => shapes[part],
        }
    }

    pub fn plastic(&self, s: usize, t: usize) -> bool {
        self.learning.is_empty() || self.learning[self.part(s)][self.part(t)]
    }

    pub fn motor_inputs(&self, seed: u64) -> Vec<[usize; MOTOR_IN]> {
        let mut rows = motors(seed, self.ports);
        if self.matched_outputs {
            for i in POOL..OUTPUT {
                rows[i] = rows[i % POOL];
            }
        }
        rows
    }

    /// Match total delays at every input electrode. In the per-contact
    /// condition exactly half of each receiving cell's inputs are slow too.
    pub fn sensory_delays(&self, rows: &[Vec<usize>]) -> Vec<Vec<u64>> {
        if self.second_spread_us > 0 {
            // Both subgraphs have even degree at every electrode and every recipient.
            let cut = 14 * EYE / rows[0].len();
            let mut segment = self.clone();
            segment.second_spread_us = 0;
            let mut result = segment.sensory_delays(&rows[..cut]);
            segment.spread_us = self.second_spread_us;
            result.extend(segment.sensory_delays(&rows[cut..]));
            return result;
        }
        let mut delays = rows
            .iter()
            .map(|row| vec![350; row.len()])
            .collect::<Vec<_>>();
        match self.afferent_timing {
            AfferentTiming::Direct => {}
            AfferentTiming::Midpoint => {
                for row in &mut delays {
                    row.fill(350 + self.spread_us / 2);
                }
            }
            AfferentTiming::PerCell => {
                // Every sweep of 128 contacts contains all receptors once.
                let mut count = 0;
                for row in &mut delays {
                    if (count / EYE) % 2 == 1 {
                        row.fill(350 + self.spread_us);
                    }
                    count += row.len();
                }
            }
            AfferentTiming::PerContact => {
                // Both degrees are even. Alternate fast and slow along
                // closed walks of the bipartite electrode/recipient graph.
                let mut incidence = vec![Vec::<(usize, usize, usize)>::new(); EYE + INNER];
                for (i, r) in rows.iter().enumerate() {
                    for (j, &e) in r.iter().enumerate() {
                        incidence[e].push((EYE + i, i, j));
                        incidence[EYE + i].push((e, i, j));
                    }
                }
                let mut used = rows
                    .iter()
                    .map(|r| vec![false; r.len()])
                    .collect::<Vec<_>>();
                for start in 0..EYE {
                    let mut current = start;
                    while let Some((next, i, j)) = incidence[current].pop() {
                        if !std::mem::replace(&mut used[i][j], true) {
                            if current < EYE {
                                delays[i][j] += self.spread_us;
                            }
                            current = next;
                        }
                    }
                    debug_assert_eq!(current, start);
                }
            }
        }
        delays
    }

    fn source_part(&self, p: usize, offset: usize) -> usize {
        let n = self.parts;
        match self.route {
            Route::Ring => (p + n - 1) % n,
            Route::Spread => (p + n - 1 - offset % (n - 1)) % n,
            Route::Reciprocal => (p + if offset % 2 == 0 { n - 1 } else { 1 }) % n,
            Route::Pairs => p ^ 1,
            Route::Separate => p ^ 2,
            Route::Via => p ^ (2 + offset % 2),
            Route::Cycle => [3, 2, 0, 1][p],
        }
    }

    /// Match the mean and, for the three split conditions, the histogram
    /// of delays on all bridges into parts 2 and 3. Other edges are identical.
    pub fn delay(&self, t: usize, slot: usize) -> u64 {
        if self.timing == Timing::Uniform || slot < K - self.bridges || t < INNER / 2 {
            return 600;
        }
        let fast = match self.timing {
            Timing::Uniform => unreachable!(),
            Timing::Split => t < 3 * INNER / 4,
            Timing::Reverse => t >= 3 * INNER / 4,
            // Blocks of five preserve the 4:1 sign split in every field.
            Timing::Interleaved => (t / 5) % 2 == 0,
            Timing::Inverted => (t / 5) % 2 != 0,
        };
        if fast { 240 } else { 960 }
    }
}

impl Tissue {
    /// Each slot is a permutation of the six fields. The argument is a target field.
    pub(super) fn source(self, t: usize, slot: usize) -> usize {
        match self {
            Self::Mixed => 0,
            Self::Fields => (t + slot) % 6,
            Self::Layers => match slot % 3 {
                0 => t ^ 1,
                1 if (1..=4).contains(&t) => ((t - 1) ^ 1) + 1,
                _ => t,
            },
            Self::Clusters if slot % 4 == 0 => (t + 5) % 6,
            Self::Clusters => t,
            Self::Loop => {
                let left = if slot % 3 == 2 { t } else { (t + 4) % 6 };
                left ^ (slot % 2)
            }
            Self::Center => {
                let rim = 2 + 2 * (slot % 2);
                match t {
                    0 | 1 => rim + t,
                    x if x == rim || x == rim + 1 => t - rim,
                    _ => t,
                }
            }
            Self::Fan => {
                let middle = 1 + slot % 4;
                if t == 0 {
                    5
                } else if t == middle {
                    0
                } else if t == 5 {
                    middle
                } else {
                    t
                }
            }
        }
    }
}

pub struct Draw(pub u64);
impl Draw {
    pub fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut x = self.0;
        x = (x ^ (x >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        x = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
        x ^ (x >> 31)
    }

    pub fn index(&mut self, n: usize) -> usize {
        ((self.next() as u128 * n as u128) >> 64) as usize
    }

    pub fn shuffle<T>(&mut self, xs: &mut [T]) {
        for i in (1..xs.len()).rev() {
            let j = self.index(i + 1);
            xs.swap(i, j);
        }
    }
}

pub fn inhibitory(i: usize) -> bool {
    i % 5 == 4
}

/// Keep the same sign at every destination and slot across all designs.
pub(super) fn shifts(
    rng: &mut Draw,
    width: usize,
    same: bool,
    slot: usize,
    used: &[usize],
) -> Result<usize> {
    let offsets = (slot % 5..width)
        .step_by(5)
        .filter(|&x| !(same && x == 0) && !used.contains(&x))
        .collect::<Vec<_>>();
    if offsets.is_empty() {
        return Err("not enough distinct shift permutations".into());
    }
    Ok(offsets[rng.index(offsets.len())])
}

pub(super) fn trade(rows: &mut [Row], a: (usize, usize), b: (usize, usize)) -> bool {
    let (u, i) = a;
    let (v, j) = b;
    let (x, y) = (rows[u][i], rows[v][j]);
    if u != v
        && u != y
        && v != x
        && inhibitory(x) == inhibitory(y)
        && !rows[u].contains(&y)
        && !rows[v].contains(&x)
    {
        rows[u][i] = y;
        rows[v][j] = x;
        return true;
    }
    false
}

#[derive(Default, Debug, Serialize)]
pub struct Trades {
    pub proposed: usize,
    pub accepted: usize,
}

#[cfg(test)]
pub fn recurrent(seed: u64, layout: &Layout) -> Result<Vec<Row>> {
    Ok(wire(seed, layout)?.0)
}

pub fn wire(seed: u64, layout: &Layout) -> Result<(Vec<Row>, Trades)> {
    let width = layout.width()?;
    if layout.split_at != 0 {
        return crate::split::wire(seed, layout);
    }
    if layout.labels_only {
        return wire(
            seed,
            &Layout {
                parts: 1,
                ..Layout::default()
            },
        );
    }
    let mut stats = Trades::default();
    let local = K - layout.bridges;
    let slots = std::array::from_fn::<_, K, _>(|i| i);
    let (internal_slots, bridge_slots) = slots.split_at(local);
    let mut rows = vec![[INNER; K]; INNER];
    for p in 0..layout.parts {
        let shape = layout.shape(p);
        let fields = if shape == Tissue::Mixed { 1 } else { 6 };
        let m = width / fields;
        // Splitting the generators keeps every other region and all bridges unchanged.
        let key = seed ^ (p as u64).wrapping_mul(0x46c9_aced_1584_3cd7);
        let mut rng = Draw(key ^ 0xc407_bead);
        let mut bridge = Draw(key ^ 0x99a3_0001);
        let mut used = BTreeMap::<(usize, usize), Vec<usize>>::new();
        let mut trades = BTreeMap::<(usize, usize), Vec<(usize, usize)>>::new();
        for t in 0..fields {
            for &j in internal_slots {
                let s = shape.source(t, j);
                let taken = used.entry((t, s)).or_default();
                let d = shifts(&mut rng, m, t == s, j, taken)?;
                taken.push(d);
                for i in 0..m {
                    let target = p * width + t * m + i;
                    rows[target][j] = p * width + s * m + (i + d) % m;
                    trades.entry((t, s)).or_default().push((target, j));
                }
            }
        }
        let mut external = BTreeMap::<usize, Vec<usize>>::new();
        for &j in bridge_slots {
            let s = layout.source_part(p, j - local);
            // Use identical offsets within a part for direct, independent
            // and joint four-part circuits, even when origins alternate.
            let key = if layout.route == Route::Via { 0 } else { s };
            let taken = external.entry(key).or_default();
            let d = shifts(&mut bridge, width, false, j, taken)?;
            taken.push(d);
            for i in 0..width {
                rows[p * width + i][j] = s * width + (i + d) % width;
            }
        }
        if !layout.regular {
            for choices in trades.values() {
                for _ in 0..(8 * choices.len()) {
                    let a = choices[rng.index(choices.len())];
                    let b = choices[rng.index(choices.len())];
                    stats.proposed += 1;
                    stats.accepted += usize::from(trade(&mut rows, a, b));
                }
            }
        }
    }
    validate(&rows, layout)?;
    Ok((rows, stats))
}

pub fn validate(rows: &[Row], layout: &Layout) -> Result<()> {
    let width = layout.width()?;
    if layout.split_at != 0 {
        return crate::split::validate(rows, layout);
    }
    if layout.labels_only {
        return validate(
            rows,
            &Layout {
                parts: 1,
                ..Layout::default()
            },
        );
    }
    if rows.len() != INNER {
        return Err("invalid tissue size".into());
    }
    let mut outgoing = [0; INNER];
    for (t, row) in rows.iter().enumerate() {
        for (j, &s) in row.iter().enumerate() {
            let source = if j < K - layout.bridges {
                t / width
            } else {
                layout.source_part(t / width, j - (K - layout.bridges))
            };
            if s >= INNER
                || s == t
                || row[..j].contains(&s)
                || inhibitory(s) != inhibitory(t + j)
                || s / width != source
            {
                return Err("invalid recurrent source, polarity or exchange".into());
            }
            outgoing[s] += 1;
        }
    }
    if outgoing != [K; INNER] {
        return Err("unbalanced recurrent degree".into());
    }
    Ok(())
}

pub fn eyes(seed: u64, ports: Ports) -> Vec<Vec<usize>> {
    let mut rng = Draw(seed ^ 0x9cf7_a320);
    let mut ids = (0..EYE).collect::<Vec<_>>();
    // Thirty copies of every receptor, in disjoint blocks of 8 or 16.
    let fan_in = if ports == Ports::Distributed {
        AFFERENTS
    } else {
        2 * AFFERENTS
    };
    let mut result = Vec::new();
    for _ in 0..INNER * AFFERENTS / EYE {
        rng.shuffle(&mut ids);
        for chunk in ids.chunks_exact(fan_in) {
            result.push(chunk.to_vec());
        }
    }
    result.resize_with(INNER, Vec::new);
    result
}

pub fn motors(seed: u64, ports: Ports) -> Vec<[usize; MOTOR_IN]> {
    let mut rng = Draw(seed ^ 0x0aff_b27a);
    let mut result = vec![[0; MOTOR_IN]; OUTPUT];
    // Either one contact per source, or two to distinct cells in the same pool.
    let (begin, end) = match ports {
        Ports::Distributed => (0, INNER),
        Ports::Core => (0, INNER / 2),
        Ports::Relay => (INNER / 2, INNER),
    };
    for pool in result.as_chunks_mut::<POOL>().0 {
        for sign in [false, true] {
            let mut ids = (begin..end)
                .filter(|&i| inhibitory(i) == sign)
                .collect::<Vec<_>>();
            rng.shuffle(&mut ids);
            let count = ids.len() / POOL;
            let start = if sign { MOTOR_IN * 4 / 5 } else { 0 };
            for (i, group) in ids.chunks_exact(count).enumerate() {
                pool[i][start..start + count].copy_from_slice(group);
                if ports != Ports::Distributed {
                    for (j, &id) in group.iter().enumerate() {
                        let second = (i + 1 + j % (POOL - 1)) % POOL;
                        pool[second][start + count + j] = id;
                    }
                }
            }
        }
    }
    result
}
