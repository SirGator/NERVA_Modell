//! Mechanistic diagnostic on the frozen LR-0089 pulse sequences.

#[allow(dead_code)]
mod circuit {
    include!("../relay_transfer/circuit.rs");

    impl Circuit {
        pub fn with_bridge_gain(mut self, factor: f32) -> Result<Self> {
            let w = (0..BANK)
                .flat_map(|i| [3, 4].map(|j| SynapseId((9 * i + j) as u64)))
                .map(|id| {
                    let original = self
                        .sim
                        .network()
                        .synapse(id)
                        .ok_or("missing bridge")?
                        .weight();
                    Ok((id, Weight::new(original.get() * factor)?))
                })
                .collect::<Result<Vec<_>>>()?;
            self.sim.set_synapse_weights(&w)?;
            Ok(self)
        }

        // Separate continuation for persistence. At 10 ms the normal trial
        // ends. Both arms have then received the same set of source pulses.
        pub fn persistence(&self, features: &[(u64, usize)]) -> Result<[usize; 2]> {
            let mut sim = self.sim.diagnostic_fork()?;
            for t in (ORIGIN..ORIGIN + WINDOW).step_by(CONTRAST_INTERVAL as usize) {
                Self::pulse(&mut sim, t, &self.background)?;
            }
            for &(t, source) in features {
                Self::pulse(&mut sim, ORIGIN + t, &[source])?;
            }
            sim.run_until(SimTime(ORIGIN + WINDOW + 15_000 - 1))?;
            let mut output = [0usize; 2];
            for event in sim.drain_event_log().into_events() {
                if let ObservationEvent::SpikeEmitted(spike) = event
                    && spike.time.0 >= ORIGIN + WINDOW
                    && (2 * BANK..3 * BANK).contains(&(spike.neuron_id.0 as usize))
                {
                    output[usize::from(spike.time.0 >= ORIGIN + WINDOW + 5000)] += 1;
                }
            }
            Ok(output)
        }
    }
}

use circuit::{BANK, Circuit, Cut, Layout, Result, WINDOW};
use serde::Deserialize;
use std::io::{BufRead, Write};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    background: Vec<usize>,
    weak: Vec<Vec<(u64, usize)>>,
    strong: Vec<Vec<(u64, usize)>>,
}

fn run(job: Job) -> Result<serde_json::Value> {
    if job.background.iter().any(|&i| i >= BANK)
        || job.weak.len() != job.strong.len()
        || !matches!(job.weak.len(), 8 | 12)
        || job
            .weak
            .iter()
            .chain(&job.strong)
            .flatten()
            .any(|&(t, i)| t >= WINDOW || i >= BANK)
    {
        return Err("invalid replay pulse stream".into());
    }
    let mut arms = Vec::new();
    for gain in [1., 1.5, 1.95] {
        for layout in [Layout::Direct, Layout::Relay] {
            let c = Circuit::new(job.seed, layout, true)?.with_bridge_gain(gain)?;
            let budget = c.budget()?;
            let prepared = c.prepare(&job.background)?;
            let blank = prepared.observe(&[], Cut::None)?;
            let blank_persist = prepared.persistence(&[])?;
            for (weak, series) in [(true, &job.weak), (false, &job.strong)] {
                let trials = series
                    .iter()
                    .map(|p| prepared.observe(p, Cut::None))
                    .collect::<Result<Vec<_>>>()?;
                let persistent = series
                    .iter()
                    .map(|p| prepared.persistence(p))
                    .collect::<Result<Vec<_>>>()?;
                arms.push(serde_json::json!({"gain":gain,"layout":layout,"weak":weak,
                    "budget":budget,"blank":blank,"trials":trials, "blank_persist":blank_persist,
                    "persistence":persistent}));
            }
        }
    }
    Ok(serde_json::json!(arms))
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
