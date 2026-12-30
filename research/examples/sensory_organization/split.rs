//! Two variable-width hemispheres with exactly the same total exchange in both directions.
use crate::{Result, layout::*};
use std::collections::BTreeMap;

type Slot = (usize, usize);

fn cross(rows: &[Row], left: &[Slot], right: &[Slot], rng: &mut Draw) -> Result<Vec<Row>> {
    if left.len() != right.len() {
        return Err("unmatched sign budget".into());
    }
    // Match whole contacts once. If a pair cannot be completed without a duplicate,
    // start over with the same slots. The degree quotas never change.
    let mut a = left.to_vec();
    let mut b = right.to_vec();
    'attempt: for _ in 0..64 {
        rng.shuffle(&mut a);
        rng.shuffle(&mut b);
        let mut next = rows.to_vec();
        for (i, &u) in a.iter().enumerate() {
            let Some(k) = (i..b.len()).find(|&j| trade(&mut next, u, b[j])) else {
                continue 'attempt;
            };
            b.swap(i, k);
        }
        return Ok(next);
    }
    Err("could not realize the requested bridge quotas".into())
}

pub fn wire(seed: u64, layout: &Layout) -> Result<(Vec<Row>, Trades)> {
    let quota = layout.bridges * INNER / 2;
    let mut rows = vec![[INNER; K]; INNER];
    let mut external: [[Vec<Slot>; 2]; 2] = Default::default();
    let mut pools = BTreeMap::<(usize, bool), Vec<Slot>>::new();
    let mut stats = Trades::default();
    for (p, (start, end)) in [(0, layout.split_at), (layout.split_at, INNER)]
        .into_iter()
        .enumerate()
    {
        let mut rng = Draw(seed ^ 0x21d0_144d ^ (p as u64).wrapping_mul(0x8654_d12d));
        let size = end - start;
        // A full permutation adds one incoming and one outgoing contact per cell.
        // On the partial permutation, blocks of five preserve the 4:1 sign budget.
        let mut groups = (0..size / 5).collect::<Vec<_>>();
        let mut choices = Draw(seed ^ 0x27ec_e810 ^ p as u64);
        choices.shuffle(&mut groups);
        let mut offsets = Vec::new();
        for slot in 0..K {
            let d = shifts(&mut rng, size, true, slot, &offsets)?;
            offsets.push(d);
            for (i, row) in rows[start..end].iter_mut().enumerate() {
                let t = start + i;
                let s = start + (i + d) % size;
                row[slot] = s;
                let selected = slot * size + groups[i / 5] * 5 < quota;
                if selected {
                    external[p][usize::from(inhibitory(s))].push((t, slot));
                }
                pools.entry((p, selected)).or_default().push((t, slot));
            }
        }
    }
    let mut rng = Draw(seed ^ 0x4af2_dd9b);
    for polarity in 0..2 {
        rows = cross(
            &rows,
            &external[0][polarity],
            &external[1][polarity],
            &mut rng,
        )?;
    }
    for items in pools.values() {
        for _ in 0..8 * items.len() {
            let a = items[rng.index(items.len())];
            let b = items[rng.index(items.len())];
            stats.proposed += 1;
            stats.accepted += usize::from(trade(&mut rows, a, b));
        }
    }
    validate(&rows, layout)?;
    Ok((rows, stats))
}

pub fn validate(rows: &[Row], layout: &Layout) -> Result<()> {
    if rows.len() != INNER {
        return Err("incorrect two-part population".into());
    }
    let mut incoming = [0; INNER];
    let mut outgoing = [0; INNER];
    let mut degree = [0; INNER];
    let mut inhibition = [0; 2];
    let quota = layout.bridges * INNER / 2;
    for (t, row) in rows.iter().enumerate() {
        for (j, &s) in row.iter().enumerate() {
            if s >= INNER || t == s || row[..j].contains(&s) || inhibitory(s) != inhibitory(t + j) {
                return Err("invalid two-part contact".into());
            }
            if layout.part(s) != layout.part(t) {
                incoming[t] += 1;
                outgoing[s] += 1;
                inhibition[layout.part(t)] += usize::from(inhibitory(s));
            }
            degree[s] += 1;
        }
    }
    if degree != [K; INNER] || inhibition != [quota / 5; 2] {
        return Err("wrong sign or outgoing degree".into());
    }
    for values in [&incoming, &outgoing] {
        for group in [&values[..layout.split_at], &values[layout.split_at..]] {
            let size = group.len();
            if group.iter().sum::<usize>() != quota
                || group
                    .iter()
                    .any(|&v| !(quota / size..=quota.div_ceil(size)).contains(&v))
            {
                return Err("uneven exchange across hemispheres".into());
            }
        }
    }
    Ok(())
}
