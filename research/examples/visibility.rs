//! H109 offline sensor probe. Only the original stream advances the reference.
//! All paired alternatives end at the next episode boundary. No decoder or VM.
use nerva::{
    core::{Neuron, SimTime},
    io::{ChannelId, ReceptorSignal},
    transduction::{PoissonSensoryTransducer, SensoryTransducer},
};
use nerva_qemu::{
    Result,
    capture::Frame,
    vision_encoder::{Encoding, VisionEncoder},
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::BTreeMap;
use std::fs::File;
use std::io::{self, BufRead, Read, Write};
use std::path::{Path, PathBuf};

const CHANNELS: usize = 256;
const TICKS: usize = 32;

#[derive(Clone, Deserialize, Serialize)]
struct Front {
    n: usize,
    seed: u64,
    tick: u32,
    poisson: PoissonSensoryTransducer,
    sensory: Vec<Neuron>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Input {
    original: PathBuf,
    edits: BTreeMap<String, PathBuf>,
}

struct Response {
    signals: Vec<[u8; CHANNELS]>,
    times: Vec<Vec<(u64, u64)>>,
}

impl Front {
    fn load(path: &Path) -> Result<Self> {
        let mut file = File::open(path)?;
        let mut magic = [0; 8];
        let mut size = [0; 4];
        file.read_exact(&mut magic)?;
        file.read_exact(&mut size)?;
        let len = u32::from_le_bytes(size) as usize;
        if !matches!(&magic, b"NV105K01" | b"NV108B01")
            || len > 16 << 20
            || file.metadata()?.len() != 44_000_020 + len as u64
        {
            return Err("wrong state format".into());
        }
        let mut raw = vec![0; len];
        file.read_exact(&mut raw)?;
        let front: Self = serde_json::from_slice(&raw)?;
        if front.n != 1_000_000 || front.seed != 71 || front.sensory.len() != CHANNELS {
            return Err("unexpected sensor checkpoint".into());
        }
        Ok(front)
    }

    fn observe(&mut self, rates: &[f32]) -> Result<Response> {
        let start = SimTime(u64::from(self.tick) * 10_000 + 1);
        for (c, &value) in rates.iter().enumerate() {
            self.poisson.push(ReceptorSignal {
                channel: ChannelId(c as u64),
                at: start,
                value,
            })?;
        }
        let mut r = Response {
            signals: Vec::new(),
            times: Vec::new(),
        };
        for _ in 0..TICKS {
            self.tick += 1;
            let mut raw = Vec::new();
            self.poisson
                .advance_until(SimTime(u64::from(self.tick) * 10_000), &mut raw)?;
            let mut hits = [0u8; CHANNELS];
            let mut times = Vec::new();
            for spike in raw {
                let c = spike.channel.0 as usize;
                times.push((spike.at.0, spike.channel.0));
                if self.sensory[c]
                    .integrate_input(spike.at, spike.amplitude)?
                    .is_some()
                {
                    hits[c] += 1;
                }
            }
            r.signals.push(hits);
            r.times.push(times);
        }
        Ok(r)
    }
}

fn encode(path: &Path) -> Result<Vec<f32>> {
    let image = Frame::read_ppm(path)?;
    if (image.width(), image.height()) != (1280, 800) {
        return Err("unexpected dimensions".into());
    }
    let channels = VisionEncoder::new(16, 16, 120., Encoding::Brightness)?.encode(&image)?;
    if channels.len() != CHANNELS
        || channels
            .iter()
            .enumerate()
            .any(|(i, x)| x.channel != i as u64)
    {
        return Err("unexpected channel order".into());
    }
    Ok(channels.into_iter().map(|x| x.rate_hz).collect())
}

fn compare(a: &Response, b: &Response, before: &[f32], after: &[f32]) -> Value {
    let mut count = 0;
    let mut impact = 0.;
    for (&x, &y) in before.iter().zip(after) {
        if x != y {
            count += 1;
        }
        impact += (f64::from(x) - f64::from(y)).abs();
    }
    let raw = a.times.iter().zip(&b.times).position(|(x, y)| x != y);
    let signal = a.signals.iter().zip(&b.signals).position(|(x, y)| x != y);
    let different: usize = a
        .signals
        .iter()
        .zip(&b.signals)
        .map(|(x, y)| x.iter().zip(y).filter(|(u, v)| u != v).count())
        .sum();
    json!({"rates":count,"l1_hz":impact,"first_raw":raw,"first_signal":signal,"different_bins":different})
}

fn main() -> Result<()> {
    let args: Vec<PathBuf> = std::env::args_os().skip(1).map(PathBuf::from).collect();
    if args.len() != 2 {
        return Err("expected START END".into());
    }
    let mut original = Front::load(&args[0])?;
    let expected = Front::load(&args[1])?;
    let mut branches = BTreeMap::<String, Front>::new();
    let mut steps = 0;
    for line in io::stdin().lock().lines() {
        let input: Input = serde_json::from_str(&line?)?;
        if steps % 16 == 0 {
            branches.clear();
        }
        for key in input.edits.keys() {
            branches
                .entry(key.clone())
                .or_insert_with(|| original.clone());
        }
        if branches.len() > 6 || steps >= 96 {
            return Err("unexpected branch count or length".into());
        }
        let rates = encode(&input.original)?;
        let actual = original.observe(&rates)?;
        let mut outcomes = BTreeMap::new();
        for (key, branch) in &mut branches {
            let modified = input.edits.get(key).map(|p| encode(p)).transpose()?;
            let held = modified.as_ref().unwrap_or(&rates);
            let alt = branch.observe(held)?;
            outcomes.insert(key, compare(&actual, &alt, &rates, held));
        }
        let sparse = actual
            .signals
            .iter()
            .map(|row| {
                row.iter()
                    .enumerate()
                    .filter_map(|(i, &n)| (n > 0).then_some((i, n)))
                    .collect::<Vec<_>>()
            })
            .collect::<Vec<_>>();
        println!(
            "{}",
            json!({"tick":original.tick,"events":sparse,"contrast":outcomes})
        );
        io::stdout().flush()?;
        steps += 1;
    }
    if steps != 96 || serde_json::to_value(&original)? != serde_json::to_value(&expected)? {
        return Err("wrong end state or length".into());
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn equal_totals_can_hide_a_channel_change() {
        let response = |ch: usize| {
            let mut vector = [0; CHANNELS];
            vector[ch] = 1;
            Response {
                signals: vec![vector],
                times: vec![vec![(100, ch as u64)]],
            }
        };
        let row = compare(&response(2), &response(3), &[1., 2.], &[2., 1.]);
        assert_eq!(row["first_signal"], 0);
        assert_eq!(row["different_bins"], 2);
        let same = compare(&response(2), &response(2), &[1.], &[2.]);
        assert!(same["first_signal"].is_null());
        assert_eq!(same["rates"], 1);
    }
}
