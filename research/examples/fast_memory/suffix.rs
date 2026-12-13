//! A byte FM-index of the reversed training sequence. The last column
//! is invertible. Treat every saved file as a full copy of the input.
use super::{D, Edge, Gate, Memory, Node, OUTPUTS, Result};
use std::io::Write;
use std::path::Path;

const INTERVAL: usize = 512;
const MAGIC: &[u8; 8] = b"NERVAFM1";
const GATES: usize = (D + 1) * 32 * 9;
type Histogram = [u32; OUTPUTS];

pub(super) struct Index {
    column: Vec<u8>,
    gap: usize,
    start: Histogram,
    ranks: Vec<Histogram>,
}

impl Index {
    fn build(data: &[u8]) -> Result<Self> {
        if data.is_empty() || data.len() >= u32::MAX as usize {
            return Err("invalid length".into());
        }
        let rev = data.iter().rev().copied().collect::<Vec<_>>();
        let mut order = (0..=data.len()).collect::<Vec<_>>();
        order.sort_unstable_by(|&a, &b| rev[a..].cmp(&rev[b..]));
        let mut column = Vec::with_capacity(order.len());
        let mut gap = 0;
        for i in order {
            if i == 0 {
                gap = column.len();
                column.push(0);
            } else {
                column.push(rev[i - 1]);
            }
        }
        Self::from_column(column, gap)
    }

    fn from_column(column: Vec<u8>, gap: usize) -> Result<Self> {
        if column.len() < 2
            || column.len() > u32::MAX as usize
            || gap == 0
            || gap >= column.len()
            || column[gap] != 0
        {
            return Err("invalid suffix index".into());
        }
        let mut ranks = Vec::with_capacity(1 + column.len() / INTERVAL);
        let mut counts = [0; OUTPUTS];
        ranks.push(counts);
        for (i, &byte) in column.iter().enumerate() {
            if i != gap {
                counts[byte as usize] += 1;
            }
            if (i + 1).is_multiple_of(INTERVAL) {
                ranks.push(counts);
            }
        }
        let mut start = [0; OUTPUTS];
        let mut offset = 1; // the empty suffix sorts before every byte
        for (i, n) in counts.into_iter().enumerate() {
            start[i] = offset;
            offset += n;
        }
        Ok(Self {
            column,
            gap,
            start,
            ranks,
        })
    }

    fn rank(&self, end: usize, key: usize) -> usize {
        let block = end / INTERVAL;
        let begin = block * INTERVAL;
        let mut n = self.ranks[block][key] as usize;
        n += self.column[begin..end]
            .iter()
            .filter(|&&b| b as usize == key)
            .count();
        n - usize::from(key == 0 && (begin..end).contains(&self.gap))
    }

    fn prefix(&self, end: usize) -> Histogram {
        let block = end / INTERVAL;
        let begin = block * INTERVAL;
        let mut counts = self.ranks[block];
        for &c in &self.column[begin..end] {
            counts[c as usize] += 1;
        }
        if (begin..end).contains(&self.gap) {
            counts[0] -= 1;
        }
        counts
    }

    fn continuations(&self, context: &[u8]) -> Histogram {
        let (mut lo, mut hi) = (0, self.column.len());
        // Backward search of reverse(context) visits bytes in original order.
        for &byte in context {
            let key = byte as usize;
            lo = self.start[key] as usize + self.rank(lo, key);
            hi = self.start[key] as usize + self.rank(hi, key);
            if lo == hi {
                return [0; OUTPUTS];
            }
        }
        let mut counts = self.prefix(hi);
        for (v, base) in counts.iter_mut().zip(self.prefix(lo)) {
            *v -= base;
        }
        counts
    }

    fn populate(&self, context: &[u8], active: &mut Memory) {
        active.nodes.clear();
        active.edges.clear();
        active.nodes.push(Node::default());
        active.edges.push(Edge::default());
        for depth in 0..=context.len().min(D) {
            let suffix = &context[context.len() - depth..];
            let counts = self.continuations(suffix);
            let sum = counts.iter().sum::<u32>();
            if sum == 0 {
                break;
            }
            if depth > 0 {
                active.branch(depth - 1, suffix[0]);
            }
            let node = &mut active.nodes[depth];
            node.count = sum;
            for (i, count) in counts.into_iter().enumerate() {
                if count == 0 {
                    continue;
                }
                active.edges.push(Edge {
                    next: node.first,
                    count,
                    symbol: i as u8,
                });
                node.first = (active.edges.len() - 1) as u32;
                node.types += 1;
            }
        }
    }

    pub(super) fn allocated(&self) -> usize {
        size_of::<Self>() + self.column.capacity() + self.ranks.capacity() * size_of::<Histogram>()
    }

    fn record(&self, gates: &[Gate], mut out: impl Write) -> Result<()> {
        out.write_all(MAGIC)?;
        out.write_all(&(self.gap as u32).to_le_bytes())?;
        out.write_all(&(self.column.len() as u32).to_le_bytes())?;
        for gate in gates {
            out.write_all(&gate.log_scale.to_le_bytes())?;
        }
        out.write_all(&self.column)?;
        out.flush()?;
        Ok(())
    }

    pub(super) fn save(train: &[u8], path: &Path) -> Result<()> {
        let gates = Memory::train(train)?.gates;
        let index = Index::build(train)?;
        let mut opts = std::fs::OpenOptions::new();
        opts.write(true).create_new(true);
        #[cfg(unix)]
        {
            use std::os::unix::fs::OpenOptionsExt;
            opts.mode(0o600);
        }
        index.record(&gates, std::io::BufWriter::new(opts.open(path)?))
    }

    pub(super) fn load(bytes: &[u8]) -> Result<(Self, Memory)> {
        let head = 16 + GATES * 8;
        if bytes.len() < head || &bytes[..8] != MAGIC {
            return Err("invalid index version".into());
        }
        let gap = u32::from_le_bytes(bytes[8..12].try_into()?) as usize;
        let size = u32::from_le_bytes(bytes[12..16].try_into()?) as usize;
        if size != bytes.len() - head {
            return Err("index length mismatch".into());
        }
        let mut gates = Vec::with_capacity(GATES);
        for &record in bytes[16..head].as_chunks::<8>().0 {
            let log_scale = f64::from_le_bytes(record);
            if !(-6.0..=6.0).contains(&log_scale) {
                return Err("invalid mixing parameter".into());
            }
            gates.push(Gate {
                log_scale,
                energy: 0.,
            });
        }
        let index = Self::from_column(bytes[head..].to_vec(), gap)?;
        let scratch = Memory {
            gates,
            nodes: Vec::with_capacity(D + 1),
            edges: Vec::with_capacity(1 + (D + 1) * OUTPUTS),
        };
        Ok((index, scratch))
    }
}

pub(super) fn activate(m: &mut Memory, index: Option<&Index>, context: &[u8]) -> Vec<usize> {
    if let Some(tree) = index {
        tree.populate(context, m);
    }
    m.path(context)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_counts_for_all_positions_even_at_boundaries() -> Result<()> {
        for data in [
            b"\x00".to_vec(),
            b"ababab\0abab".to_vec(),
            vec![7; 511],
            vec![0; 512],
            (0u16..1040)
                .map(|i| (i.wrapping_mul(71) % 256) as u8)
                .collect(),
        ] {
            let original = Memory::train(&data)?;
            let index = Index::build(&data)?;
            let mut encoded = vec![];
            index.record(&original.gates, &mut encoded)?;
            let (loaded, mut m) = Index::load(&encoded)?;
            for i in 0..=data.len() {
                let context = &data[..i];
                let path = activate(&mut m, Some(&loaded), context);
                let full = original.path(context);
                assert_eq!(path.len(), full.len());
                for (a, b) in path.iter().zip(&full) {
                    let dist = |storage: &Memory, k: usize| {
                        let mut hist = [0u32; OUTPUTS];
                        let mut item = storage.nodes[k].first;
                        while item != 0 {
                            let e = &storage.edges[item as usize];
                            hist[e.symbol as usize] = e.count;
                            item = e.next;
                        }
                        hist
                    };
                    assert_eq!(dist(&m, *a), dist(&original, *b));
                }
                assert_eq!(
                    m.distribution(&path, D, true),
                    original.distribution(&full, D, true)
                );
            }
            assert!(Index::load(&encoded[..encoded.len() - 1]).is_err());
            encoded[16..24].copy_from_slice(&f64::NAN.to_le_bytes());
            assert!(Index::load(&encoded).is_err());
        }
        Ok(())
    }
}
