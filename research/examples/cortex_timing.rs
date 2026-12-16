//! LR-0090-F. Read-only stage measurements during single-parameter interventions.
#[allow(dead_code)]
mod tissue {
    include!("../relay_transfer/circuit.rs");
    include!("../activity_regulation/circuit.rs");
    include!("../representation_capacity/native.rs");
    include!("../cortex_timing/native.rs");
}

use serde::Deserialize;
use std::io::{BufRead, Write};
use tissue::{Drive, Pipeline, Result, TimedStudy};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    stimuli: Pipeline,
    train: Option<Vec<Drive>>,
}

fn main() -> Result<()> {
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        let job: Job = serde_json::from_str(&line?)?;
        let observation: TimedStudy = tissue::timing_study(job.seed, job.stimuli, job.train)?;
        serde_json::to_writer(&mut out, &observation)?;
        out.write_all(b"\n")?;
        out.flush()?;
    }
    Ok(())
}
