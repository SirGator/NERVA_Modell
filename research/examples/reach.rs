//! Exact structural deadlines, independent of weights, firing and training.
//! Ticks start at 1 for the direct motor inputs. Each additional tick permits
//! one more recurrent hop. Run one size per process under the limits below.
use serde::Serialize;
use std::{fs, path::Path, time::Instant};

const SIZES: [u32; 7] = [
    100_000,
    1_000_000,
    5_000_000,
    10_000_000,
    25_000_000,
    50_000_000,
    100_000_000,
];
const TICKS: u32 = 64;
const GIB: u64 = 1 << 30;
type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

#[derive(Clone, Copy, PartialEq, Eq, Serialize)]
enum Graph {
    H100,
    H103,
}

fn inverse(n: u32) -> u64 {
    // All supported sizes are powers of 2 times powers of 5.
    let m = u64::from(n);
    (1..11).map(|k| 1 + k * m).find(|v| v % 11 == 0).unwrap() / 11
}

fn sources(graph: Graph, i: u32, n: u32, inv: u64) -> [u32; 4] {
    let (a, b) = match graph {
        Graph::H100 => {
            let d = n / 8 + 17;
            ((i + n - d) % n, (i + d) % n)
        }
        Graph::H103 => (
            (inv * u64::from(i + n - 2) % u64::from(n)) as u32,
            (11 * i + 2) % n,
        ),
    };
    [
        if i == 0 { n - 1 } else { i - 1 },
        if i + 1 == n { 0 } else { i + 1 },
        a,
        b,
    ]
}

fn capacity(graph: Graph, n: u32, motors: u32) -> usize {
    // In the additive graph the two generators commute. The L1 disk
    // of radius TICKS-1 has 1+2*(TICKS-1)*TICKS integer points per seed.
    match graph {
        Graph::H100 => n.min(motors * (1 + 2 * (TICKS - 1) * TICKS)) as usize,
        Graph::H103 => n as usize,
    }
}

fn bytes(n: u32, cap: usize) -> u64 {
    8 * u64::from(n.div_ceil(64)) + 4 * cap as u64
}

#[derive(Serialize)]
struct Memory {
    buffers: u64,
    available: u64,
    cgroup_current: u64,
    cgroup_max: u64,
    address_limit: u64,
}

fn kib(file: &str, name: &str) -> Result<u64> {
    let content = fs::read_to_string(file)?;
    let line = content
        .lines()
        .find(|line| line.starts_with(name))
        .ok_or("missing Linux memory field")?;
    Ok(line
        .split_whitespace()
        .nth(1)
        .ok_or("missing value")?
        .parse::<u64>()?
        * 1024)
}

fn preflight(buffers: u64) -> Result<Memory> {
    let membership = fs::read_to_string("/proc/self/cgroup")?;
    let relative = membership
        .lines()
        .find_map(|s| s.strip_prefix("0::/"))
        .ok_or("requires cgroup v2")?;
    let cg = Path::new("/sys/fs/cgroup").join(relative);
    let read = |key: &str| -> Result<u64> { Ok(fs::read_to_string(cg.join(key))?.trim().parse()?) };
    let limits = fs::read_to_string("/proc/self/limits")?;
    let address_limit = limits
        .lines()
        .find_map(|l| l.strip_prefix("Max address space"))
        .and_then(|s| s.split_whitespace().next())
        .ok_or("missing address limit")?
        .parse::<u64>()?;
    let cgroup_max = read("memory.max")?;
    let cgroup_current = read("memory.current")?;
    let available = kib("/proc/meminfo", "MemAvailable:")?;
    let required = buffers + (64 << 20);
    if address_limit > 3 * GIB
        || cgroup_max > 3 * GIB
        || read("memory.swap.max")? != 0
        || available < required + GIB
        || cgroup_current + required > cgroup_max
        || kib("/proc/self/status", "VmSize:")? + required > address_limit
    {
        return Err("need LimitAS=3G MemoryMax=3G MemorySwapMax=0 and available RAM".into());
    }
    Ok(Memory {
        buffers,
        available,
        cgroup_current,
        cgroup_max,
        address_limit,
    })
}

#[derive(Serialize)]
struct Level {
    tick: u32,
    count: usize,
    new: usize,
    areas: [u32; 8],
    copies_ad: [u32; 2],
}

#[inline]
fn insert(i: u32, seen: &mut [u64], queue: &mut Vec<u32>) {
    let word = &mut seen[i as usize / 64];
    let mask = 1u64 << (i % 64);
    if *word & mask == 0 {
        assert!(queue.len() < queue.capacity());
        *word |= mask;
        queue.push(i);
    }
}

fn explore(n: u32, graph: Graph, keys: &[u32]) -> Result<Vec<Level>> {
    let inv = inverse(n);
    let mut seen = Vec::new();
    let mut queue = Vec::new();
    let cap = capacity(graph, n, 64 * keys.len() as u32);
    let words = n.div_ceil(64) as usize;
    seen.try_reserve_exact(words)?;
    queue.try_reserve_exact(cap)?;
    assert_eq!((seen.capacity(), queue.capacity()), (words, cap));
    seen.resize(words, 0u64);
    for j in 0..64 {
        let base = (2 * j + 1) * (n / 128);
        for &key in keys {
            insert(base - base % 5 + 1 + key, &mut seen, &mut queue);
        }
    }
    assert_eq!(queue.len(), 64 * keys.len());
    let mut levels = Vec::with_capacity(TICKS as usize);
    let mut areas = [0; 8];
    let mut copies_ad = [0; 2];
    let mut start = 0;
    for tick in 1..=TICKS {
        let end = queue.len();
        for &i in &queue[start..end] {
            let j = i % (n / 8);
            areas[(i / (n / 8)) as usize] += 1;
            // Each region sends the feedback pulse to its first 16 even
            // and 16 odd local indices, matching integrate_region.
            if j < 32 {
                copies_ad[(j % 2) as usize] += 1;
            }
        }
        assert_eq!(areas.iter().sum::<u32>() as usize, end);
        levels.push(Level {
            tick,
            count: end,
            new: end - start,
            areas,
            copies_ad,
        });
        if tick < TICKS && end < n as usize {
            for at in start..end {
                for src in sources(graph, queue[at], n, inv) {
                    insert(src, &mut seen, &mut queue);
                }
            }
        }
        start = end;
    }
    assert_eq!(
        seen.iter().map(|w| w.count_ones() as usize).sum::<usize>(),
        queue.len()
    );
    Ok(levels)
}

#[derive(Serialize)]
struct Sweep {
    graph: Graph,
    pool: &'static str,
    memory: Memory,
    elapsed_ms: u128,
    first_full: Option<u32>,
    levels: Vec<Level>,
}

fn main() -> Result<()> {
    let mut args = std::env::args().skip(1);
    let n: u32 = args.next().ok_or("usage: reach N")?.parse()?;
    if !SIZES.contains(&n) || args.next().is_some() {
        return Err("expected one H100 population size".into());
    }
    let mut sweeps = Vec::new();
    for graph in [Graph::H100, Graph::H103] {
        for (pool, keys) in [("AD", &[0, 1][..]), ("A", &[0][..]), ("D", &[1][..])] {
            let memory = preflight(bytes(n, capacity(graph, n, 64 * keys.len() as u32)))?;
            let start = Instant::now();
            let levels = explore(n, graph, keys)?;
            let first_full = levels
                .iter()
                .find(|r| r.count == n as usize)
                .map(|r| r.tick);
            // Any centered residue modulo n fits in eight balanced base-11
            // digits. Relative to f^8(seed), apply f then at most five unit
            // translations per digit. This gives at most 48 edges.
            if graph == Graph::H103 {
                assert!(first_full.is_some_and(|t| t <= 49));
            }
            sweeps.push(Sweep {
                graph,
                pool,
                memory,
                elapsed_ms: start.elapsed().as_millis(),
                first_full,
                levels,
            });
        }
    }
    println!(
        "{}",
        serde_json::json!({"n":n,"sweeps":sweeps,"peak_bytes":kib("/proc/self/status","VmHWM:")?})
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::BTreeSet;

    #[test]
    fn bounded_and_reversible() {
        for n in SIZES {
            assert_eq!(11 * inverse(n) % u64::from(n), 1);
            assert!(bytes(n, capacity(Graph::H103, n, 128)) <= 412_500_000);
            for i in [0, 1, 2, n / 8 - 1, n / 2, n - 2, n - 1] {
                for g in [Graph::H100, Graph::H103] {
                    let near = sources(g, i, n, inverse(n));
                    assert_eq!(BTreeSet::from(near).len(), 4);
                    for j in near {
                        assert_ne!(i, j);
                        assert!(sources(g, j, n, inverse(n)).contains(&i));
                    }
                }
            }
        }
    }

    #[test]
    fn additive_reference() -> Result<()> {
        let rows = explore(100_000, Graph::H100, &[0, 1])?;
        assert_eq!(
            (rows[0].count, rows[3].count, rows[23].count),
            (128, 2048, 42017)
        );
        Ok(())
    }

    #[test]
    fn independent_affine_reverse_edges() -> Result<()> {
        let n = 4096;
        let rows = explore(n, Graph::H103, &[0, 1])?;
        let mut known: BTreeSet<_> = (0..64)
            .flat_map(|j| {
                let base = (2 * j + 1) * (n / 128) / 5 * 5;
                [base + 1, base + 2]
            })
            .collect();
        for row in rows {
            assert_eq!(row.count, known.len());
            for k in 0..2 {
                let targets = (0..8).flat_map(|r| (0..16).map(move |j| r * (n / 8) + 2 * j + k));
                assert_eq!(
                    row.copies_ad[k as usize],
                    targets.filter(|i| known.contains(i)).count() as u32
                );
            }
            if known.len() == n as usize {
                break;
            }
            // Inspect both endpoints of forward edges, without using inverse().
            let mut next = known.clone();
            for i in 0..n {
                for j in [(i + 1) % n, (11 * i + 2) % n] {
                    if known.contains(&i) {
                        next.insert(j);
                    }
                    if known.contains(&j) {
                        next.insert(i);
                    }
                }
            }
            known = next;
        }
        assert_eq!(known.len(), n as usize);
        Ok(())
    }
}
