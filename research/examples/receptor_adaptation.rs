//! External measurement host for LR-0088. The request names only RGB frames
//! and sampling times. Task labels and all scoring stay in the observer.

#[path = "../sensor_adaptation/receptors.rs"]
mod receptors;

use receptors::{Grid, Receptors, Signals};
use serde::{Deserialize, Serialize};
use std::io::{BufRead, Read, Write};
use std::path::PathBuf;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    width: usize,
    height: usize,
    columns: usize,
    rows: usize,
    series: Vec<Exposure>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Exposure {
    path: PathBuf,
    ticks: usize,
    samples: Vec<usize>,
}

#[derive(Serialize)]
struct Record {
    exposure: usize,
    elapsed: usize,
    tick: usize,
    signals: Signals,
}

fn run(job: Job) -> Result<Vec<Record>> {
    let len = Grid::rgb_bytes(job.width, job.height)?;
    let mut receptors = Receptors::new(Grid::new(job.columns, job.rows)?);
    let mut records = Vec::new();
    let mut tick = 0;
    for (exposure, stimulus) in job.series.iter().enumerate() {
        if !(1..=8192).contains(&stimulus.ticks)
            || stimulus.samples.windows(2).any(|s| s[0] >= s[1])
            || stimulus
                .samples
                .iter()
                .any(|&s| !(1..=stimulus.ticks).contains(&s))
            || !stimulus.path.is_file()
        {
            return Err("invalid exposure".into());
        }
        let mut rgb = Vec::with_capacity(len);
        std::fs::File::open(&stimulus.path)?
            .take(len as u64 + 1)
            .read_to_end(&mut rgb)?;
        let input = receptors.pool(&rgb, job.width, job.height)?;
        let mut samples = stimulus.samples.iter().copied().peekable();
        for elapsed in 1..=stimulus.ticks {
            tick += 1;
            let emit = samples.peek() == Some(&elapsed);
            if let Some(signals) = receptors.tick(&input, emit) {
                samples.next();
                records.push(Record {
                    exposure,
                    elapsed,
                    tick,
                    signals,
                });
            }
        }
    }
    Ok(records)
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
