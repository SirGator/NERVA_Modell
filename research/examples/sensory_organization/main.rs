//! Offline comparison of learned visual associations in one native NERVA graph.
mod calibration;
mod development;
mod engine;
mod forecast;
mod foreground;
mod intervention;
mod layout;
mod partition;
mod split;
mod state;
#[cfg(test)]
mod tests;
mod timed_visual;

use engine::{Frame, Settings, Stimulus, Teaching, build, present, weights};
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
    #[serde(default)]
    frames: Vec<Frame>,
    /// An explicit null retains the common primer without exciting a target pool.
    /// Omitting this field entirely is a malformed lesson.
    #[serde(deserialize_with = "Option::deserialize")]
    effect: Option<usize>,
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
    frames: Vec<Frame>,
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
    /// Record activity passively on this run. Off by default for large panels.
    #[serde(default)]
    trace: bool,
    #[serde(default)]
    development: Option<development::Development>,
    #[serde(default)]
    calibration: Option<calibration::Calibration>,
    #[serde(default)]
    partition: Option<partition::Plan>,
    #[serde(default)]
    forecast: Option<forecast::Plan>,
    #[serde(default)]
    intervention: Option<intervention::Intervention>,
}

fn run(mut job: Job) -> Result<Value> {
    let (mut rows, trades) = wire(job.seed, &job.layout)?;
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
    if job.at.is_empty()
        && job.inspect
        && job.lessons.is_empty()
        && job.probes.is_empty()
        && job.calibration.is_none()
        && job.partition.is_none()
        && job.forecast.is_none()
        && job.development.is_none()
        && job.intervention.is_none()
    {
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
    if let Some(cfg) = &job.calibration {
        if job.development.is_some() || job.intervention.is_some() || !job.settings.inner_plastic {
            return Err("conflicting changes to calibrated contacts".into());
        }
        let contacts = calibration::detect(&sim, &rows, &job.layout, cfg)?;
        result["calibrated"] = json!(contacts);
        if !contacts.is_empty() {
            job.intervention = Some(intervention::Intervention {
                contacts,
                practice: true,
                baseline: true,
                at: vec![],
            });
        }
    }
    let mut schedule = development::Schedule::new(&job, &rows)?;
    intervention::prepare(&mut sim, &job)?;
    if let Some(plan) = &job.partition {
        plan.validate(&job)?;
    }
    let mut previous = None;
    let mut history = None;
    let mut records = Vec::new();
    let mut practice = Vec::new();
    let mut practice_trace = Vec::new();
    for step in 0..=job.lessons.len() {
        if job
            .partition
            .as_ref()
            .and_then(|p| p.guard.as_ref())
            .is_some_and(|g| g.since == step)
        {
            history = Some(weights(&sim));
        }
        if let Some(schedule) = &mut schedule {
            schedule.advance(&mut sim, &mut rows, step)?;
        }
        if job.at.contains(&step) {
            let mut observed = intervention::measure(&sim, step, &job, &initial)?;
            if let Some(plan) = &job.partition {
                if plan.after == step {
                    previous =
                        Some(plan.start(&mut sim, job.seed, history.as_deref(), &mut result)?);
                } else if let Some(checkpoint) = &previous {
                    checkpoint.measure(&sim, step, &job, plan, &mut observed)?;
                }
            }
            records.push(observed);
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
                    frames: &item.frames,
                    stagger: 0,
                },
                Some(Teaching {
                    effect: item.effect,
                    settings: &job.settings,
                }),
                &job.layout,
            )?;
            // Report early and off-target activity without feeding it back into training.
            let mut off = 0;
            let mut early = 0;
            let mut on_time = 0;
            for (i, &time) in response.motor.iter().enumerate() {
                if time != 0 {
                    let intended = Some(i / POOL) == item.effect;
                    off += usize::from(!intended);
                    early += usize::from(time as u64 <= job.settings.interval);
                    on_time += usize::from(intended && time as u64 == 1 + job.settings.interval);
                }
            }
            practice.push(json!([off, early, on_time]));
            if let Some(schedule) = &mut schedule {
                schedule.observe(&response.trace);
            }
            if job.trace {
                practice_trace.push(response.trace);
            }
        }
    }
    if let Some(plan) = &job.forecast {
        result["forecast"] = forecast::experiment(&job, &rows, &sim, plan)?;
    }
    result["series"] = json!(records);
    if let Some(schedule) = schedule {
        result["development"] = json!(schedule.log);
        if job.inspect {
            result["developed"] = json!(rows);
        }
    }
    result["practice"] = json!(practice);
    if job.trace {
        result["practice_trace"] = json!(practice_trace);
    }
    Ok(result)
}

fn main() -> Result<()> {
    let mut args = std::env::args_os().skip(1);
    let mode = args.next();
    let files = state::Files::parse(args)?;
    let mode = match mode.as_deref().and_then(|v| v.to_str()) {
        None if mode.is_none() => None,
        Some("--coupled") if files.save.is_some() || files.load.is_some() => {
            return Err("coupled studies do not accept checkpoints".into());
        }
        Some(s @ ("--timed-visual" | "--foreground" | "--coupled")) => Some(s),
        _ => return Err("unknown sensory study".into()),
    };
    let mut stdout = io::BufWriter::new(io::stdout().lock());
    let mut completed = false;
    let mut lines = io::stdin().lock().lines();
    while let Some(line) = lines.next() {
        if files.save.is_some() && lines.next().is_some() {
            return Err("only one study can save to a given path".into());
        }
        let line = line?;
        let value = match mode {
            Some("--timed-visual") => timed_visual::evaluate(serde_json::from_str(&line)?, &files)?,
            Some("--coupled") => timed_visual::coupled::evaluate(serde_json::from_str(&line)?)?,
            Some("--foreground") => foreground::evaluate(serde_json::from_str(&line)?, &files)?,
            _ => run(serde_json::from_str(&line)?)?,
        };
        serde_json::to_writer(&mut stdout, &value)?;
        writeln!(stdout)?;
        stdout.flush()?;
        completed = true;
    }
    if !completed && (files.load.is_some() || files.save.is_some()) {
        return Err("a checkpoint requires an input study".into());
    }
    Ok(())
}
