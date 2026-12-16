//! LR-0089. Route the same receptor pulses through a symmetric active circuit.

#[path = "../relay_transfer/circuit.rs"]
mod circuit;
#[allow(dead_code)]
#[path = "../sensor_adaptation/receptors.rs"]
mod receptors;

use circuit::{BANK, Circuit, Layout, Result};
use receptors::{Grid, Receptors};
use serde::Deserialize;
use std::io::{BufRead, Read, Write};
use std::path::PathBuf;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    family: u64,
    width: usize,
    height: usize,
    pictures: Vec<PathBuf>,
}

type Pulse = (u64, usize);

const FEATURE_BASE: u64 = 250;
const INTERVAL: u64 = 900;
const LEVELS: [f32; 8] = [0.018, 0.035, 0.065, 0.10, 0.145, 0.22, 0.34, 0.50];

fn pictures(job: &Job) -> Result<Vec<Vec<Pulse>>> {
    if !(1..=16).contains(&job.pictures.len()) {
        return Err("unsupported picture count".into());
    }
    let grid = Grid::new(8, 8)?;
    let len = Grid::rgb_bytes(job.width, job.height)?;
    let mut features = Vec::new();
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
        let mut pulses = Vec::new();
        for (i, c) in signals.contrast.into_iter().enumerate() {
            let cell = 2 * i + usize::from(c < 0.);
            for (slot, &threshold) in LEVELS.iter().enumerate() {
                if c.abs() >= threshold {
                    pulses.push((FEATURE_BASE + INTERVAL * slot as u64, cell));
                }
            }
        }
        pulses.sort_unstable();
        features.push(pulses);
    }
    Ok(features)
}

fn weak(pulses: &[Pulse]) -> Vec<Pulse> {
    pulses
        .iter()
        .copied()
        .filter(|(t, _)| matches!((t - FEATURE_BASE) / INTERVAL, 0 | 4))
        .collect()
}

fn run(job: Job) -> Result<serde_json::Value> {
    let strong = pictures(&job)?;
    let weak_features = strong.iter().map(|p| weak(p)).collect::<Vec<_>>();
    let mut random = circuit::Draw(job.family ^ 0x89b637);
    let background = (0..BANK)
        .filter(|_| random.unit() < 1. / 3.)
        .collect::<Vec<_>>();
    let mut arms = Vec::new();
    for adaptive in [false, true] {
        for layout in [Layout::Direct, Layout::Relay] {
            let baseline = Circuit::new(job.seed, layout, adaptive)?;
            let budget = baseline.budget()?;
            let mut conditions = Vec::new();
            for crowded in [false, true] {
                let sources = if crowded { background.as_slice() } else { &[] };
                let prepared = baseline.prepare(sources)?;
                let blank = prepared.observe(&[], circuit::Cut::None)?;
                for (dilute, series) in [(false, &strong), (true, &weak_features)] {
                    let trials = series
                        .iter()
                        .map(|p| prepared.observe(p, circuit::Cut::None))
                        .collect::<Result<Vec<_>>>()?;
                    let cuts = if adaptive && crowded && dilute && layout == Layout::Relay {
                        [circuit::Cut::Return, circuit::Cut::Parallel]
                            .into_iter()
                            .map(|cut| {
                                series
                                    .iter()
                                    .map(|p| prepared.observe(p, cut))
                                    .collect::<Result<Vec<_>>>()
                            })
                            .collect::<Result<Vec<_>>>()?
                    } else {
                        Vec::new()
                    };
                    conditions.push(serde_json::json!({"crowded":crowded, "weak":dilute,
                        "blank":blank, "trials":trials, "cuts":cuts}));
                }
            }
            arms.push(serde_json::json!({"layout":layout,"adaptive":adaptive,"budget":budget,"conditions":conditions}));
        }
    }
    Ok(
        serde_json::json!({"arms":arms,"background":background,"strong_pulses":strong,
        "weak_pulses":weak_features,"window_us":circuit::WINDOW}),
    )
}

fn main() -> Result<()> {
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        let response = run(serde_json::from_str(&line?)?)?;
        serde_json::to_writer(&mut out, &response)?;
        out.write_all(b"\n")?;
        out.flush()?;
    }
    Ok(())
}
