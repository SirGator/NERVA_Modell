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
}

#[derive(Clone, Debug, Default, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Layout {
    pub parts: usize,
    pub bridges: usize,
    #[serde(default)]
    pub route: Route,
    #[serde(default)]
    pub tissue: Vec<Tissue>,
    #[serde(default)]
    pub regular: bool,
    /// Partition observations only, leaving the single-part circuit exactly intact.
    #[serde(default)]
    pub labels_only: bool,
}

impl Layout {
    pub fn width(&self) -> Result<usize> {
        if !matches!(self.parts, 1 | 2 | 3 | 4 | 6 | 8 | 16)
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

    fn from_part(&self, p: usize, offset: usize) -> usize {
        let n = self.parts;
        match self.route {
            Route::Ring => (p + n - 1) % n,
            Route::Spread => (p + n - 1 - offset % (n - 1)) % n,
            Route::Reciprocal => (p + if offset % 2 == 0 { n - 1 } else { 1 }) % n,
            Route::Pairs => p ^ 1,
        }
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
fn shifts(rng: &mut Draw, width: usize, same: bool, slot: usize, used: &[usize]) -> Result<usize> {
    let offsets = (slot % 5..width)
        .step_by(5)
        .filter(|&x| !(same && x == 0) && !used.contains(&x))
        .collect::<Vec<_>>();
    if offsets.is_empty() {
        return Err("not enough distinct shift permutations".into());
    }
    Ok(offsets[rng.index(offsets.len())])
}

fn trade(rows: &mut [Row], a: (usize, usize), b: (usize, usize)) -> bool {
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
            for j in 0..local {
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
        for j in local..K {
            let s = layout.from_part(p, j - local);
            let taken = external.entry(s).or_default();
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
                layout.from_part(t / width, j - (K - layout.bridges))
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

pub fn eyes(seed: u64) -> Vec<[usize; AFFERENTS]> {
    let mut rng = Draw(seed ^ 0x9cf7_a320);
    let mut ids = (0..EYE).collect::<Vec<_>>();
    // 30 copies of all 128 receptors, eight distinct inputs per target.
    let mut result = Vec::new();
    for _ in 0..INNER * AFFERENTS / EYE {
        rng.shuffle(&mut ids);
        for chunk in ids.chunks_exact(AFFERENTS) {
            result.push(chunk.try_into().unwrap());
        }
    }
    result
}

pub fn motors(seed: u64) -> Vec<[usize; MOTOR_IN]> {
    let mut rng = Draw(seed ^ 0x0aff_b27a);
    let mut result = vec![[0; MOTOR_IN]; OUTPUT];
    // Exactly one synapse from each internal cell to each motor population.
    for pool in result.chunks_exact_mut(POOL) {
        for sign in [false, true] {
            let mut ids = (0..INNER)
                .filter(|&i| inhibitory(i) == sign)
                .collect::<Vec<_>>();
            rng.shuffle(&mut ids);
            let count = ids.len() / POOL;
            let start = if sign { MOTOR_IN - count } else { 0 };
            for (row, group) in pool.iter_mut().zip(ids.chunks_exact(count)) {
                row[start..start + count].copy_from_slice(group);
            }
        }
    }
    result
}
