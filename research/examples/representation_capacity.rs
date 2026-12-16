//! LR-0090-E. Sensor, relay and cortical traces on the same physical episodes.
#[allow(dead_code)]
mod tissue {
    include!("../relay_transfer/circuit.rs");
    include!("../activity_regulation/circuit.rs");
    include!("../representation_capacity/native.rs");
}

use serde::Deserialize;
use std::io::{BufRead, Write};
use tissue::{Drive, Result, Shape, Study};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    width: usize,
    mass_tenths: u16,
    training_period: u64,
    train: Vec<Drive>,
    references: Vec<Vec<Drive>>,
    probes: Vec<Vec<Drive>>,
    shapes: Vec<Shape>,
    learn: bool,
}

fn run(job: Job) -> Result<Study> {
    if !matches!(job.width, 8 | 16)
        || !matches!(job.training_period, 4_000 | 24_000)
        || job.train.is_empty()
        || job.references.len() != job.probes.len()
        || job.references.len() < 2
        || ![105, 210, 315, 420].contains(&job.mass_tenths)
        || job.shapes.is_empty()
    {
        return Err("unsupported investigation design".into());
    }
    tissue::capacity(
        job.seed,
        job.width,
        job.mass_tenths,
        job.training_period,
        &job.train,
        &job.references,
        &job.probes,
        &job.shapes,
        job.learn,
    )
}

fn main() -> Result<()> {
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        serde_json::to_writer(&mut out, &run(serde_json::from_str(&line?)?)?)?;
        out.write_all(b"\n")?;
        out.flush()?;
    }
    Ok(())
}
