//! Offline comparison of learned visual associations in one native NERVA graph.
mod engine;
mod layout;
#[cfg(test)]
mod tests;

use engine::{Settings, Stimulus, build, changes, present, weights};
use layout::*;
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{self, BufRead, Write};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Lesson {
    cue: Vec<usize>,
    #[serde(default)]
    second: Vec<usize>,
    #[serde(default)]
    after: u64,
    effect: usize,
    #[serde(default)]
    frozen: bool,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Probe {
    cue: Vec<usize>,
    #[serde(default)]
    second: Vec<usize>,
    #[serde(default)]
    after: u64,
    #[serde(default)]
    stagger: u64,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    layout: Layout,
    #[serde(default)]
    settings: Settings,
    #[serde(default)]
    lessons: Vec<Lesson>,
    #[serde(default)]
    probes: Vec<Probe>,
    #[serde(default)]
    at: Vec<usize>,
    #[serde(default)]
    inspect: bool,
}

fn run(job: Job) -> Result<Value> {
    let (rows, trades) = wire(job.seed, &job.layout)?;
    let mut result = json!({"seed":job.seed,"layout":job.layout,"settings":job.settings,
                          "cells":CELLS,"contacts":CONTACTS, "trades":trades});
    if job.inspect {
        result["internal"] = json!(rows);
        let afferents = eyes(job.seed, job.layout.ports);
        result["afferent_delays"] = json!(job.layout.sensory_delays(&afferents));
        result["afferents"] = json!(afferents);
        result["delays"] = json!(
            (0..INNER)
                .map(|t| std::array::from_fn::<_, K, _>(|j| job.layout.delay(t, j)))
                .collect::<Vec<_>>()
        );
        result["motor_inputs"] = json!(
            job.layout
                .motor_inputs(job.seed)
                .iter()
                .map(|r| r.to_vec())
                .collect::<Vec<_>>()
        );
    }
    if job.at.is_empty() && job.inspect && job.lessons.is_empty() && job.probes.is_empty() {
        return Ok(result);
    }
    if job.at.is_empty()
        || job.at.windows(2).any(|p| p[0] >= p[1])
        || job.at.last() != Some(&job.lessons.len())
        || job.probes.is_empty()
    {
        return Err("unmatched learning schedule or empty probes".into());
    }
    let mut sim = build(job.seed, &rows, &job.settings, &job.layout)?;
    let initial = weights(&sim);
    let mut records = Vec::new();
    let mut practice = Vec::new();
    for step in 0..=job.lessons.len() {
        if job.at.contains(&step) {
            let mut tests = Vec::new();
            for probe in &job.probes {
                let mut copy = sim.diagnostic_fork()?;
                copy.freeze_learning();
                tests.push(present(
                    &mut copy,
                    step,
                    Stimulus {
                        cue: &probe.cue,
                        second: &probe.second,
                        after: probe.after,
                        stagger: probe.stagger,
                    },
                    None,
                    job.layout.parts,
                )?);
            }
            records.push(json!({"step":step,"responses":tests,"change":changes(&initial,&sim)}));
        }
        if let Some(item) = job.lessons.get(step) {
            sim.set_learning_enabled(!item.frozen);
            let response = present(
                &mut sim,
                step,
                Stimulus {
                    cue: &item.cue,
                    second: &item.second,
                    after: item.after,
                    stagger: 0,
                },
                Some((item.effect, &job.settings)),
                job.layout.parts,
            )?;
            // Report early and off-target activity without feeding it back into training.
            let mut off = 0;
            let mut early = 0;
            let mut on_time = 0;
            for (i, &time) in response.motor.iter().enumerate() {
                if time != 0 {
                    let intended = i / POOL == item.effect;
                    off += usize::from(!intended);
                    early += usize::from(time as u64 <= job.settings.interval);
                    on_time += usize::from(intended && time as u64 == 1 + job.settings.interval);
                }
            }
            practice.push(json!([off, early, on_time]));
        }
    }
    result["series"] = json!(records);
    result["practice"] = json!(practice);
    Ok(result)
}

fn main() -> Result<()> {
    let mut stdout = io::BufWriter::new(io::stdout().lock());
    for line in io::stdin().lock().lines() {
        let value = run(serde_json::from_str(&line?)?)?;
        serde_json::to_writer(&mut stdout, &value)?;
        writeln!(stdout)?;
        stdout.flush()?;
    }
    Ok(())
}
