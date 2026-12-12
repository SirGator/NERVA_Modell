//! NV100M01: magic, u32 JSON length, Head JSON, n × 44-byte records, u64 checksum.
//! All numbers are little endian. The checksum detects accidental corruption of
//! local snapshots. It does not authenticate the producer.
use super::{Cell, Head, plastic::Plastic};
use nerva_qemu::Result;
use std::{
    fs::{self, File},
    io::{Read, Write},
    path::Path,
    sync::atomic::{AtomicU64, Ordering},
};

const MAGIC: &[u8; 8] = b"NV100M01";
const MAX_HEAD: usize = 16 << 20;
const BLOCK: usize = 8192;
const BYTES: usize = 44;
type Record = [u8; BYTES];

// FNV-1a variant with one multiply per u32 of the cell payload. Metadata
// (magic, length, JSON) is hashed bytewise. Both are independent of blocking.
struct Checksum(u64);

impl Checksum {
    fn new(head: &[u8]) -> Self {
        let mut sum = Self(0xcbf29ce484222325);
        for &b in MAGIC
            .iter()
            .chain(&(head.len() as u32).to_le_bytes())
            .chain(head)
        {
            sum.add(u32::from(b));
        }
        sum
    }

    fn add(&mut self, word: u32) {
        self.0 = (self.0 ^ u64::from(word)).wrapping_mul(0x100000001b3);
    }
}

fn validate(words: &[u32; 11], tick: u32) -> Result<()> {
    let [v, activity, input, updated, last, count, _, _, _, _, clock] = *words;
    if !f32::from_bits(v).is_finite()
        || !(0.0..=f32::MAX).contains(&f32::from_bits(activity))
        || !(0.0..=f32::MAX).contains(&f32::from_bits(input))
        || !words[6..10]
            .iter()
            .all(|&w| (0.0..=2.0).contains(&f32::from_bits(w)))
    {
        return Err("invalid cell potential, activity, input or weight".into());
    }
    if updated > tick
        || last > updated
        || count > last
        || (count == 0) != (last == 0)
        || !(0..4).all(|i| (1..=10).contains(&((clock >> (5 * i)) & 31)))
    {
        return Err("invalid cell time, spike count or plasticity clock".into());
    }
    // Plasticity advances every tick, even when voltage integration is lazy.
    let post_age = if last == 0 {
        10
    } else {
        (tick - last).min(9) + 1
    };
    if clock >> 20 != post_age {
        return Err("plasticity clock disagrees with last spike".into());
    }
    Ok(())
}

fn encode(cell: &Cell, tick: u32, record: &mut Record, sum: &mut Checksum) -> Result<()> {
    let [a, b, c, d] = cell.plastic.weights.map(f32::to_bits);
    let words = [
        cell.voltage.to_bits(),
        cell.activity.to_bits(),
        cell.input.to_bits(),
        cell.updated,
        cell.last,
        cell.count,
        a,
        b,
        c,
        d,
        cell.plastic.clock(),
    ];
    validate(&words, tick)?;
    for (bytes, word) in record.as_chunks_mut::<4>().0.iter_mut().zip(words) {
        *bytes = word.to_le_bytes();
        sum.add(word);
    }
    Ok(())
}

fn decode(record: &Record, tick: u32, sum: &mut Checksum) -> Result<Cell> {
    let bytes = record.as_chunks::<4>().0;
    let words = std::array::from_fn(|i| u32::from_le_bytes(bytes[i]));
    validate(&words, tick)?;
    for word in words {
        sum.add(word);
    }
    let [v, activity, input, updated, last, count, a, b, c, d, clock] = words;
    let mut plastic = Plastic::new([a, b, c, d].map(f32::from_bits));
    plastic.restore_clock(clock);
    Ok(Cell {
        voltage: f32::from_bits(v),
        activity: f32::from_bits(activity),
        input: f32::from_bits(input),
        updated,
        last,
        count,
        plastic,
    })
}

/// Publish only a fully written file, preserving any existing target.
pub fn save(path: &Path, head: &Head, cells: &[Cell]) -> Result<()> {
    if cells.len() != head.n {
        return Err("checkpoint population mismatch".into());
    }
    let json = serde_json::to_vec(head)?;
    if json.len() > MAX_HEAD {
        return Err("checkpoint header too large".into());
    }
    // Nonfinite JSON numbers serialize as null. Require a readable Head.
    serde_json::from_slice::<Head>(&json)?;
    static ID: AtomicU64 = AtomicU64::new(0);
    let temp = path.with_file_name(format!(
        ".nv100-{}-{}.tmp",
        std::process::id(),
        ID.fetch_add(1, Ordering::Relaxed)
    ));
    let mut file = File::create_new(&temp)?;
    let written = (|| -> Result<()> {
        file.write_all(MAGIC)?;
        file.write_all(&(json.len() as u32).to_le_bytes())?;
        file.write_all(&json)?;
        let mut sum = Checksum::new(&json);
        let mut buffer = vec![[0; BYTES]; BLOCK];
        for chunk in cells.chunks(BLOCK) {
            for (record, cell) in buffer.iter_mut().zip(chunk) {
                encode(cell, head.tick, record, &mut sum)?;
            }
            file.write_all(buffer[..chunk.len()].as_flattened())?;
        }
        file.write_all(&sum.0.to_le_bytes())?;
        file.sync_all()?;
        fs::hard_link(&temp, path)?;
        Ok(())
    })();
    let cleanup = fs::remove_file(temp);
    written?;
    cleanup?;
    #[cfg(unix)]
    File::open(
        path.parent()
            .filter(|p| !p.as_os_str().is_empty())
            .unwrap_or(Path::new(".")),
    )?
    .sync_all()?;
    Ok(())
}

pub fn load(path: &Path, n: usize, seed: u64) -> Result<(Head, Vec<Cell>)> {
    let mut file = File::open(path)?;
    let mut magic = [0; 8];
    let mut length = [0; 4];
    file.read_exact(&mut magic)?;
    file.read_exact(&mut length)?;
    let len = u32::from_le_bytes(length) as usize;
    let size = (n as u64)
        .checked_mul(BYTES as u64)
        .and_then(|bytes| bytes.checked_add(8 + 4 + len as u64 + 8));
    if &magic != MAGIC || len > MAX_HEAD || size != Some(file.metadata()?.len()) {
        return Err("checkpoint format or length mismatch".into());
    }
    let mut json = vec![0; len];
    file.read_exact(&mut json)?;
    let head: Head = serde_json::from_slice(&json)?;
    if head.n != n || head.seed != seed {
        return Err("checkpoint population or seed mismatch".into());
    }
    let mut sum = Checksum::new(&json);
    let mut cells = Vec::new();
    cells.try_reserve_exact(n)?;
    let mut buffer = vec![[0; BYTES]; BLOCK];
    while cells.len() < n {
        let records = &mut buffer[..BLOCK.min(n - cells.len())];
        file.read_exact(records.as_flattened_mut())?;
        for record in records {
            cells.push(decode(record, head.tick, &mut sum)?);
        }
    }
    let mut checksum = [0; 8];
    file.read_exact(&mut checksum)?;
    if sum.0 != u64::from_le_bytes(checksum) || file.read(&mut [0])? != 0 {
        return Err("checkpoint checksum mismatch or trailing bytes".into());
    }
    Ok((head, cells))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn cell_round_trip_and_continuation() -> Result<()> {
        let mut cell = Cell {
            voltage: -0.0,
            activity: 0.125,
            input: 0.7,
            updated: 2,
            last: 1,
            count: 1,
            plastic: Plastic::new([0., 0.25, 1.5, 2.]),
        };
        cell.plastic.step([false; 4], true);
        cell.plastic.step([true, false, false, true], false);
        let mut record = [0; BYTES];
        let mut saved = Checksum::new(b"{}");
        encode(&cell, 2, &mut record, &mut saved)?;
        let mut loaded = Checksum::new(b"{}");
        let mut copy = decode(&record, 2, &mut loaded)?;
        assert_eq!(saved.0, loaded.0);
        let mut again = [0; BYTES];
        encode(&copy, 2, &mut again, &mut Checksum::new(b"{}"))?;
        assert_eq!(record, again);
        assert_eq!(
            cell.plastic.step([true; 4], true),
            copy.plastic.step([true; 4], true)
        );
        assert_eq!(cell.plastic.weights, copy.plastic.weights);
        assert!(decode(&record, 1, &mut loaded).is_err());
        for (index, bad) in [
            (0, f32::NAN.to_bits()),
            (4, 3),
            (5, 0),
            (6, 3f32.to_bits()),
            (10, 0),
            (10, cell.plastic.clock()), // from the following tick
        ] {
            let mut corrupted = record;
            corrupted.as_chunks_mut::<4>().0[index] = bad.to_le_bytes();
            assert!(decode(&corrupted, 2, &mut loaded).is_err());
        }
        Ok(())
    }
}
