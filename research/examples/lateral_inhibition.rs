//! LR-0090-A. Compare inhibitory destinations on the fixed LR-0089 scaffold.

#[path = "../lateral_inhibition/circuit.rs"]
mod circuit;
#[allow(dead_code)]
#[path = "../sensor_adaptation/receptors.rs"]
mod receptors;

use circuit::{BANK, Circuit, Config, Cut, Draw, Result};
use receptors::{Grid, Receptors};
use serde::Deserialize;
use std::io::{BufRead, Read, Write};
use std::path::PathBuf;

const LEVELS: [f32; 8] = [0.018, 0.035, 0.065, 0.10, 0.145, 0.22, 0.34, 0.50];
const FIRST_PULSE: u64 = 250;
const SLOT_US: u64 = 900;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    family: u64,
    width: usize,
    height: usize,
    pictures: Vec<PathBuf>,
    configurations: Vec<Config>,
    witness: bool,
}

type Pulse = (u64, usize);

fn encode_pictures(job: &Job) -> Result<Vec<Vec<Pulse>>> {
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
        let mut photo_pulses = Vec::new();
        for (i, c) in signals.contrast.iter().copied().enumerate() {
            let cell = 2 * i + usize::from(c < 0.);
            for (slot, &threshold) in LEVELS.iter().enumerate() {
                if c.abs() >= threshold {
                    photo_pulses.push((FIRST_PULSE + SLOT_US * slot as u64, cell));
                }
            }
        }
        photo_pulses.sort_unstable();
        pulses.push(photo_pulses);
    }
    Ok(pulses)
}

fn weak_picture(pulses: &[Pulse]) -> Vec<Pulse> {
    pulses
        .iter()
        .copied()
        .filter(|(t, _)| matches!((t - FIRST_PULSE) / SLOT_US, 0 | 4))
        .collect()
}

fn run(job: Job) -> Result<serde_json::Value> {
    if !(1..=18).contains(&job.configurations.len()) {
        return Err("invalid experiment inventory".into());
    }
    let full = encode_pictures(&job)?;
    let weak = full.iter().map(|p| weak_picture(p)).collect::<Vec<_>>();
    let mut draw = Draw(job.family ^ 0x900abb);
    let common = (0..BANK)
        .filter(|_| draw.unit() < 1. / 3.)
        .collect::<Vec<_>>();
    let mut variants = Vec::new();
    for settings in job.configurations {
        let c = Circuit::inhibition_probe(job.seed, settings)?;
        let inventory = c.inventory(settings)?;
        let direction = if job.witness {
            Some(c.witness()?)
        } else {
            None
        };
        let mut cases = Vec::new();
        for crowded in [false, true] {
            let arm = c.from_rest(if crowded { &common } else { &[] })?;
            let blank = arm.observe(&[], Cut::None)?;
            for (weak, images) in [(false, &full), (true, &weak)] {
                let trials = images
                    .iter()
                    .map(|p| arm.observe(p, Cut::None))
                    .collect::<Result<Vec<_>>>()?;
                cases.push(serde_json::json!({"crowded":crowded,"weak":weak,"blank":blank,"trials":trials}));
            }
        }
        variants.push(serde_json::json!({"setting":settings,"inventory":inventory,
            "conditions":cases,"witness":direction}));
    }
    Ok(serde_json::json!({"variants":variants,"background":common,
        "strong_pulses":full,"weak_pulses":weak,"window_us":circuit::WINDOW}))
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
