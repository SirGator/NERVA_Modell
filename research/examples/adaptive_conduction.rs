//! LR-0090-G. Local development of afferent delays on the F reference graph.
#[allow(dead_code)]
mod tissue {
    include!("../relay_transfer/circuit.rs");
    include!("../activity_regulation/circuit.rs");
    include!("../representation_capacity/native.rs");
    include!("../cortex_timing/native.rs");
    include!("../adaptive_conduction/native.rs");
}

use serde::Deserialize;
use std::io::{BufRead, Write};
use tissue::{Drive, Result};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    family: u64,
    exposure: Vec<Drive>,
    references: Vec<Vec<Drive>>,
    probes: Vec<Vec<Drive>>,
}

fn main() -> Result<()> {
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        let job: Job = serde_json::from_str(&line?)?;
        serde_json::to_writer(
            &mut out,
            &tissue::adaptive_conduction(
                job.seed,
                job.family,
                &job.exposure,
                &job.references,
                &job.probes,
            )?,
        )?;
        out.write_all(b"\n")?;
        out.flush()?;
    }
    Ok(())
}
