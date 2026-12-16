//! Pre-simulation rewiring using geometry and the seed only.
use super::{BLOCK, BODY, COPY, DEGREE, Draw, Job, Layout, N, Result, Site, internal, update_hash};
use serde::Serialize;

const WIDTH: usize = 16;
const HEIGHT: usize = 15;
const SOURCES: usize = WIDTH * HEIGHT;
const PER_SOURCE: usize = 16;
const OFFSETS: [(i32, i32); PER_SOURCE] = [
    (0, 0),
    (1, 0),
    (-1, 0),
    (0, 1),
    (0, -1),
    (1, 1),
    (-1, -1),
    (1, -1),
    (-1, 1),
    (2, 0),
    (-2, 0),
    (0, 2),
    (0, -2),
    (2, 1),
    (-2, -1),
    (1, -2),
];

fn offset(center: usize, index: usize) -> usize {
    let (dx, dy) = OFFSETS[index];
    let x = (center % WIDTH) as i32;
    let y = (center / WIDTH) as i32;
    (x + dx).rem_euclid(WIDTH as i32) as usize + WIDTH * (y + dy).rem_euclid(HEIGHT as i32) as usize
}

#[derive(Clone, Copy, Default)]
pub(super) struct Contact {
    pub pre: usize,
    pub weight: f32,
}
type Row = [Contact; DEGREE];
type Slot = (usize, usize);

#[derive(Serialize, Default)]
pub(super) struct Geometry {
    recipients: usize,
    assigned: usize,
    k: usize,
    source_mass: f64,
    selected_mass: f64,
    distance: f64,
    shuffled_sources: usize,
    max_in_shift: f64,
    max_out_shift: f64,
    common_hash: u64,
    slot_sign_hash: u64,
    degree_hash: u64,
    source_hash: u64,
    target_hash: u64,
}

pub(super) struct Wiring {
    pub rows: Vec<Row>,
    pub recipients: Vec<bool>,
    pub audit: Geometry,
}

// 64 positive f32 magnitudes in [0.016,0.394] sum exactly in f64.
struct Distribution {
    degree: Vec<usize>,
    out: Vec<f64>,
    inn: Vec<f64>,
}

fn measure(rows: &[Row]) -> Result<Distribution> {
    let mut m = Distribution {
        degree: vec![0; N],
        out: vec![0.; N],
        inn: vec![0.; N],
    };
    let mut seen = vec![usize::MAX; N];
    for (post, row) in rows.iter().enumerate() {
        if (COPY..BLOCK).contains(&post) {
            continue;
        }
        for &Contact { pre, weight } in row {
            if pre == post || !internal(pre) || seen[pre] == post {
                return Err("loop, invalid or duplicate source".into());
            }
            seen[pre] = post;
            m.degree[pre] += 1;
            m.out[pre] += f64::from(weight);
            m.inn[post] += f64::from(weight);
        }
    }
    Ok(m)
}

fn max_shift(a: &[f64], b: &[f64]) -> f64 {
    a.iter()
        .zip(b)
        .map(|(x, y)| (x - y).abs())
        .fold(0., f64::max)
}

fn replace(job: Job, sites: &[Site], rows: &mut [Row], recipients: &mut [bool]) -> Result<usize> {
    let k = PER_SOURCE / job.g;
    let mut donors: Vec<Vec<Slot>> = vec![vec![]; SOURCES];
    let mut targets: Vec<Vec<(usize, Vec<usize>)>> = vec![vec![]; SOURCES];
    for (post, row) in rows.iter().enumerate() {
        if !internal(post) {
            continue;
        }
        for (i, c) in row.iter().enumerate() {
            if c.pre < SOURCES {
                donors[c.pre].push((post, i));
            }
        }
        let center = post % BLOCK;
        if post >= BLOCK
            && center < SOURCES
            && targets[center].len() < job.g
            && row.iter().all(|c| c.pre >= BODY)
        {
            let mut indices = (0..DEGREE).collect::<Vec<_>>();
            if job.layout != Layout::Plain {
                indices.sort_by(|&a, &b| row[b].weight.total_cmp(&row[a].weight));
            }
            indices.truncate(k);
            targets[center].push((post, indices));
            recipients[post] = true;
        }
    }
    if targets.iter().any(|places| places.len() != job.g) {
        return Err("insufficient posts without existing sensory inputs".into());
    }
    for edges in &mut donors {
        edges.sort_by(|&(a, i), &(b, j)| rows[b][j].weight.total_cmp(&rows[a][i].weight));
    }

    // One directed double-edge exchange per slot. The displaced source
    // must not already contact its new target or target itself.
    let mut assigned = vec![vec![]; SOURCES];
    for layer in 0..job.g {
        for j in 0..k {
            for (center, places) in targets.iter().enumerate() {
                let source = offset(center, j);
                let (target, indices) = &places[layer];
                let pos = indices[j];
                let displaced = rows[*target][pos];
                let donors = &mut donors[source];
                let ix = donors
                    .iter()
                    .position(|&(d, _)| {
                        d != displaced.pre && rows[d].iter().all(|c| c.pre != displaced.pre)
                    })
                    .ok_or("no simple degree-preserving exchange")?;
                let (d, di) = donors.remove(ix);
                let from = rows[d][di];
                if from.pre != source {
                    return Err("reused donor".into());
                }
                if job.layout == Layout::Carry {
                    rows[*target][pos] = from;
                    rows[d][di] = displaced;
                } else {
                    rows[*target][pos].pre = source;
                    rows[d][di].pre = displaced.pre;
                }
                assigned[source].push((*target, pos));
            }
        }
    }
    if assigned.iter().any(|v| v.len() != PER_SOURCE) {
        return Err("unbalanced assignment".into());
    }
    if !job.shuffled {
        return Ok(0);
    }
    // Permute whole receptor assignments within polarity. In carry, a
    // receptor's magnitude travels with it even after this permutation.
    let mut draw = Draw(job.seed ^ 0x7f01ccab);
    let mut moved = 0;
    for sign in [false, true] {
        let ids = (0..SOURCES)
            .filter(|&i| sites[i].negative == sign)
            .collect::<Vec<_>>();
        let perm = draw.sample(ids.len(), None, ids.len());
        let pool = ids
            .iter()
            .map(|&s| {
                assigned[s]
                    .iter()
                    .map(|&(d, i)| rows[d][i])
                    .collect::<Vec<_>>()
            })
            .collect::<Vec<_>>();
        for (&s, p) in ids.iter().zip(perm) {
            moved += usize::from(ids[p] != s);
            for (&(d, i), &new) in assigned[s].iter().zip(&pool[p]) {
                rows[d][i].pre = new.pre;
                if job.layout == Layout::Carry {
                    rows[d][i].weight = new.weight;
                }
            }
        }
    }
    Ok(moved)
}

pub(super) fn wire(
    job: Job,
    sites: &[Site],
    draw: &mut Draw,
    pool: &mut [usize],
) -> Result<Wiring> {
    let mut rows = vec![[Contact::default(); DEGREE]; N];
    for (post, row) in rows.iter_mut().enumerate() {
        if (COPY..BLOCK).contains(&post) {
            continue;
        }
        for (slot, pre) in row.iter_mut().zip(draw.sources(pool, Some(post), DEGREE)) {
            let d = sites[pre].planar(sites[post]);
            let weight = if internal(post) {
                0.024 + 0.37 / (1. + (d / 2.5).powi(4))
            } else {
                0.016
            };
            *slot = Contact { pre, weight };
        }
    }
    let before = measure(&rows)?;
    let mut recipients = vec![false; N];
    let init = 0xcbf29ce484222325;
    let mut audit = Geometry {
        common_hash: init,
        slot_sign_hash: init,
        ..Default::default()
    };
    if job.layout != Layout::Base {
        audit.shuffled_sources = replace(job, sites, &mut rows, &mut recipients)?;
        audit.k = PER_SOURCE / job.g;
        audit.recipients = recipients.iter().filter(|&&b| b).count();
        if audit.recipients != SOURCES * job.g {
            return Err("wrong number of recipients".into());
        }
    }
    let after = measure(&rows)?;
    audit.source_mass = after.out[..SOURCES].iter().sum();
    audit.max_out_shift = max_shift(&after.out, &before.out);
    audit.max_in_shift = max_shift(&after.inn, &before.inn);
    if before.degree != after.degree
        || before.inn.iter().sum::<f64>() != after.inn.iter().sum::<f64>()
        || (job.layout == Layout::Carry && audit.max_out_shift != 0.)
        || (job.layout != Layout::Carry && audit.max_in_shift != 0.)
    {
        return Err("degree or budget changed".into());
    }
    audit.degree_hash = after
        .degree
        .iter()
        .fold(init, |a, &x| update_hash(a, x as u64));
    audit.source_hash = after
        .out
        .iter()
        .fold(init, |a, x| update_hash(a, x.to_bits()));
    audit.target_hash = after
        .inn
        .iter()
        .fold(init, |a, x| update_hash(a, x.to_bits()));
    let mut fan = vec![0; SOURCES];
    for (post, row) in rows.iter().enumerate() {
        if (COPY..BLOCK).contains(&post) {
            continue;
        }
        let mut count = 0;
        for (index, c) in row.iter().enumerate() {
            if recipients[post] && c.pre < SOURCES {
                count += 1;
                fan[c.pre] += 1;
                audit.assigned += 1;
                audit.selected_mass += f64::from(c.weight);
                audit.distance += f64::from(sites[post].planar(sites[c.pre]));
                let tag = ((post * DEGREE + index) as u64) * 2 + u64::from(sites[c.pre].negative);
                audit.slot_sign_hash = update_hash(audit.slot_sign_hash, tag);
            } else {
                let tag = ((c.pre as u64) << 32) | u64::from(c.weight.to_bits());
                audit.common_hash = update_hash(audit.common_hash, tag);
            }
        }
        if recipients[post] && count != audit.k {
            return Err("wrong convergence".into());
        }
    }
    if job.layout != Layout::Base {
        if fan.iter().any(|&v| v != PER_SOURCE) {
            return Err("wrong fan-out".into());
        }
        audit.distance /= audit.assigned as f64;
    }
    Ok(Wiring {
        rows,
        recipients,
        audit,
    })
}

#[test]
fn periodic_offsets_balance_every_prefix() {
    for k in [2, 4, 8, 16] {
        let mut fan = [0; SOURCES];
        for center in 0..SOURCES {
            let mut seen = [false; SOURCES];
            for j in 0..k {
                let s = offset(center, j);
                assert!(!seen[s]);
                seen[s] = true;
                fan[s] += 1;
            }
        }
        assert!(fan.iter().all(|&n| n == k));
    }
}
