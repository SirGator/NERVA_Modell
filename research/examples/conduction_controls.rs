//! Additional LR-0090-G controls at matched per-cell delay-change budgets.
#[allow(dead_code)]
mod tissue {
    include!("../relay_transfer/circuit.rs");
    include!("../activity_regulation/circuit.rs");
    include!("../representation_capacity/native.rs");
    include!("../cortex_timing/native.rs");
    include!("../adaptive_conduction/native.rs");
    include!("../adaptive_conduction/controls.rs");
}

use serde::Deserialize;
use std::io::{BufRead, Write};
use tissue::{Drive, Result};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    family: u64,
    aligned: Vec<(u64, u64, u64)>,
    references: Vec<Vec<Drive>>,
    probes: Vec<Vec<Drive>>,
}

fn main() -> Result<()> {
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        let job: Job = serde_json::from_str(&line?)?;
        serde_json::to_writer(
            &mut out,
            &tissue::matched_shift_controls(
                job.seed,
                job.family,
                &job.aligned,
                &job.references,
                &job.probes,
            )?,
        )?;
        out.write_all(b"\n")?;
        out.flush()?;
    }
    Ok(())
}
