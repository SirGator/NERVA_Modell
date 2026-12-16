//! LR-0090-C. Frozen sensory relay followed by a locally plastic population.
#[allow(dead_code)]
mod tissue {
    include!("../relay_transfer/circuit.rs");
    include!("../activity_regulation/circuit.rs");
    include!("../ensemble_specialization/tissue.rs");
}

#[allow(dead_code)]
#[path = "../sensor_adaptation/receptors.rs"]
mod receptors;

use receptors::{Grid, Receptors};
use serde::Deserialize;
use std::io::{BufRead, Read, Write};
use std::path::{Path, PathBuf};
use tissue::{Result, Study};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    family: u64,
    dose: u16,
    width: usize,
    height: usize,
    exposure: Vec<PathBuf>,
    references: Vec<PathBuf>,
    probes: Vec<PathBuf>,
    confirm: bool,
}

fn encode(images: &[PathBuf], w: usize, h: usize) -> Result<Vec<Vec<tissue::Pulse>>> {
    let grid = Grid::new(8, 8)?;
    let len = Grid::rgb_bytes(w, h)?;
    let read = |path: &Path| -> Result<_> {
        let mut bytes = Vec::with_capacity(len);
        std::fs::File::open(path)?
            .take(len as u64 + 1)
            .read_to_end(&mut bytes)?;
        let mut receptors = Receptors::new(grid);
        let pooled = receptors.pool(&bytes, w, h)?;
        let contrast = receptors.tick(&pooled, true).ok_or("missing contrast")?;
        let mut result = Vec::new();
        for (i, c) in contrast.contrast.into_iter().enumerate() {
            let source = 2 * i + usize::from(c < 0.);
            if c.abs() >= 0.018 {
                result.push((250, source));
            }
            if c.abs() >= 0.145 {
                result.push((3850, source));
            }
        }
        result.sort_unstable();
        Ok(result)
    };
    images.iter().map(|p| read(p)).collect()
}

fn run(job: Job) -> Result<Study> {
    if job.exposure.is_empty()
        || job.references.len() != job.probes.len()
        || !(2..=8).contains(&job.probes.len())
        || ![18, 30, 45].contains(&job.dose)
    {
        return Err("unsupported investigation settings".into());
    }
    let exposure = encode(&job.exposure, job.width, job.height)?;
    let references = encode(&job.references, job.width, job.height)?;
    let probes = encode(&job.probes, job.width, job.height)?;
    tissue::study(
        job.seed,
        job.family,
        job.dose,
        &exposure,
        &references,
        &probes,
        job.confirm,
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
