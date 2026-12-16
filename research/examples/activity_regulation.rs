//! LR-0090-B. The slow local rule changes only the receiver's base threshold.
#[allow(dead_code)]
mod circuit {
    include!("../relay_transfer/circuit.rs");
    include!("../activity_regulation/circuit.rs");
}
#[allow(dead_code)]
#[path = "../sensor_adaptation/receptors.rs"]
mod receptors;

use circuit::{BANK, Circuit, Draw, Policy, Pulse, Result};
use receptors::{Grid, Receptors};
use serde::Deserialize;
use std::io::{BufRead, Read, Write};
use std::path::PathBuf;

const LEVELS: [f32; 8] = [0.018, 0.035, 0.065, 0.10, 0.145, 0.22, 0.34, 0.50];

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    family: u64,
    width: usize,
    height: usize,
    pictures: Vec<PathBuf>,
    rates: Vec<u16>,
    shuffled: bool,
}

fn encode(job: &Job) -> Result<Vec<Vec<Pulse>>> {
    if !matches!(job.pictures.len(), 8 | 12) {
        return Err("unsupported image pack".into());
    }
    let grid = Grid::new(8, 8)?;
    let len = Grid::rgb_bytes(job.width, job.height)?;
    let mut pulses = Vec::new();
    for path in &job.pictures {
        if !path.is_file() {
            return Err("expected regular RGB file".into());
        }
        let mut bytes = Vec::with_capacity(len);
        std::fs::File::open(path)?
            .take(len as u64 + 1)
            .read_to_end(&mut bytes)?;
        let mut receptors = Receptors::new(grid);
        let x = receptors.pool(&bytes, job.width, job.height)?;
        let signals = receptors
            .tick(&x, true)
            .ok_or("missing receptor emission")?;
        let mut features = Vec::new();
        for (i, c) in signals.contrast.iter().copied().enumerate() {
            let neuron = 2 * i + usize::from(c < 0.);
            for (slot, &bound) in LEVELS.iter().enumerate() {
                if c.abs() >= bound {
                    features.push((250 + 900 * slot as u64, neuron));
                }
            }
        }
        features.sort_unstable();
        pulses.push(features);
    }
    Ok(pulses)
}

fn run(job: Job) -> Result<serde_json::Value> {
    if job.rates.is_empty()
        || job.rates.iter().any(|r| !matches!(r, 4 | 8 | 16))
        || (job.shuffled && job.rates.len() != 1)
        || job.rates.windows(2).any(|p| p[0] >= p[1])
    {
        return Err("invalid policy design".into());
    }
    let strong = encode(&job)?;
    let weak = strong
        .iter()
        .map(|p| {
            p.iter()
                .copied()
                .filter(|(t, _)| matches!(*t, 250 | 3850))
                .collect::<Vec<_>>()
        })
        .collect::<Vec<_>>();
    let mut random = Draw(job.family ^ 0x900abb);
    let common = (0..BANK)
        .filter(|_| random.unit() < 1. / 3.)
        .collect::<Vec<_>>();
    let mut random = Draw(job.family ^ 0xa51d27);
    let tape = (0..circuit::EPOCHS)
        .map(|round| {
            let mut p = Vec::new();
            for i in 0..BANK {
                if random.unit() < 0.22 {
                    p.push((250, i));
                    if random.unit() < 0.5 {
                        p.push((3850, i));
                    }
                }
            }
            if round % 4 == 0 {
                for j in 0..8 {
                    p.extend(common.iter().map(|&id| (900 * j, id)));
                }
            }
            p.sort_unstable();
            p
        })
        .collect::<Vec<_>>();
    let mut arms = Vec::new();
    for offset in [0, 2] {
        let mut policies = vec![Policy::Fixed, Policy::Fast];
        policies.extend(job.rates.iter().map(|&r| Policy::Local(r)));
        for policy in policies {
            let c = Circuit::activity_probe(job.seed, offset, policy)?;
            let inventory = c.inventory_signature()?;
            let (prepared, trace) = c.expose(&tape, policy)?;
            let mut tests = vec![(policy, prepared.clone_at_boundary()?)];
            if job.shuffled && matches!(policy, Policy::Local(_)) {
                let mut control = prepared.clone_at_boundary()?;
                control.shuffle_thresholds(job.family ^ 0x6bfd311)?;
                tests.push((Policy::Shuffled(job.rates[0]), control));
            }
            for (kind, c) in tests {
                let final_bases = c.thresholds()?;
                let mut cases = Vec::new();
                for crowded in [false, true] {
                    let bg = if crowded { common.as_slice() } else { &[] };
                    let blank = c.probe(bg, &[])?;
                    for (dilute, scene) in [(false, &strong), (true, &weak)] {
                        let trials = scene
                            .iter()
                            .map(|p| c.probe(bg, p))
                            .collect::<Result<Vec<_>>>()?;
                        cases.push(serde_json::json!({"crowded":crowded,"weak":dilute,"blank":blank,"trials":trials}));
                    }
                }
                arms.push(
                    serde_json::json!({"offset":offset,"policy":kind,"inventory":inventory,
                    "history":trace,"final_bases":final_bases,"conditions":cases}),
                );
            }
        }
    }
    Ok(
        serde_json::json!({"arms":arms,"background":common,"tape":tape,"weak":weak,"strong":strong,
        "clock":{"period_us":circuit::PERIOD,"epochs":circuit::EPOCHS,"washout_us":circuit::WASHOUT,
                 "window_us":circuit::WINDOW}}),
    )
}

fn main() -> Result<()> {
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        let result = run(serde_json::from_str(&line?)?)?;
        serde_json::to_writer(&mut out, &result)?;
        out.write_all(b"\n")?;
        out.flush()?;
    }
    Ok(())
}
