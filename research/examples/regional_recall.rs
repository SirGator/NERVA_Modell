//! Two successive input records. Build each graph from the first record
//! before reading any demonstrations. No answer is provided during testing.
use nerva::development::regionalization::{CoincidenceBank, Drive, Growth, Tissue};
use serde::Deserialize;
use serde_json::json;
use std::io::{self, BufRead, Write};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Development {
    #[serde(default)]
    permutation: Option<Vec<usize>>,
    seed: u64,
    width: usize,
    windows: Vec<Vec<u64>>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Pair {
    history: Vec<u64>,
    cue: Vec<u64>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Lesson {
    input: Pair,
    withheld: [u64; 4],
    complete: [u64; 4],
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Probe {
    lessons: Vec<Lesson>,
    tests: Vec<Pair>,
    delays: Vec<usize>,
}

fn last(g: &Tissue, trial: &Pair, delay: usize, rule: Drive) -> Result<Vec<u64>> {
    let mut trace = trial.history.clone();
    for _ in 0..delay {
        let next = g.relay(&trace, None)?;
        if next == trace {
            break;
        }
        trace = next;
    }
    Ok(g.relay(&trace, Some((&trial.cue, rule)))?)
}

fn main() -> Result<()> {
    let mut lines = io::stdin().lock().lines();
    let mut out = io::stdout().lock();
    let develop: Development = serde_json::from_str(&lines.next().ok_or("missing development")??)?;
    let n = develop
        .windows
        .first()
        .ok_or("no development windows")?
        .len();
    let mut frozen = Vec::new();
    if let Some(order) = &develop.permutation {
        let mut sorted = order.clone();
        sorted.sort_unstable();
        if sorted.into_iter().ne(0..n) {
            return Err("invalid control permutation".into());
        }
    }
    for (name, mode) in [
        ("A", Growth::Fixed),
        ("B", Growth::Coactive),
        ("D", Growth::Regulated),
    ] {
        let mut g = Tissue::new(n, develop.width, develop.seed, mode)?;
        let mut replaced = Vec::new();
        for pre in &develop.windows {
            let post = g.relay(pre, None)?;
            replaced.push(g.develop(pre, &post)?.replaced);
        }
        let mut row = json!({"name":name,"edges":g.incoming().collect::<Vec<_>>(),"threshold":g.thresholds(),
            "seed":develop.seed,"changed":replaced});
        let mut levels = vec![("original", g.thresholds().to_vec())];
        if let Some(order) = &develop.permutation {
            g.calibrate(&develop.windows)?;
            let scrambled = order.iter().map(|&i| g.thresholds()[i]).collect::<Vec<_>>();
            levels.extend([
                ("constant", vec![4; n]),
                ("local", g.thresholds().to_vec()),
                ("permuted", scrambled),
            ]);
            row["local"] = json!(g.thresholds());
        }
        serde_json::to_writer(&mut out, &row)?;
        writeln!(out)?;
        frozen.push((name, g, levels));
    }
    out.flush()?;
    let probe: Probe = serde_json::from_str(&lines.next().ok_or("missing probes")??)?;
    if probe.lessons.is_empty()
        || probe.tests.is_empty()
        || probe.delays.is_empty()
        || probe.delays.iter().any(|&k| k > 32)
    {
        return Err("invalid schedule".into());
    }
    for (name, g, levels) in &mut frozen {
        for (layout, values) in levels {
            g.set_thresholds(values)?;
            let mut initial = None;
            for &delay in &probe.delays {
                for (drive, rule) in [
                    ("integrate", Drive::Integrate),
                    ("coincide", Drive::Coincide),
                ] {
                    if develop.permutation.is_some() && rule != Drive::Coincide {
                        continue;
                    }
                    let mut held = CoincidenceBank::<4>::new(n)?;
                    let mut full = CoincidenceBank::<4>::new(n)?;
                    for lesson in &probe.lessons {
                        let spikes = last(g, &lesson.input, delay, rule)?;
                        held.observe(&spikes, &lesson.withheld)?;
                        full.observe(&spikes, &lesson.complete)?;
                    }
                    let mut replies = Vec::new();
                    if develop.permutation.is_some() && delay == 1 {
                        initial = Some(held.clone());
                    }
                    let mut transfer = Vec::new();
                    for test in &probe.tests {
                        let spikes = last(g, test, delay, rule)?;
                        replies.push([held.respond(&spikes)?, full.respond(&spikes)?]);
                        if let Some(bank) = &initial {
                            transfer.push(bank.respond(&spikes)?);
                        }
                    }
                    let mut entry =
                        json!({"name":name,"delay":delay,"drive":drive,"replies":replies});
                    if develop.permutation.is_some() {
                        entry["layout"] = json!(layout);
                        entry["transfer"] = json!(transfer);
                    }
                    serde_json::to_writer(&mut out, &entry)?;
                    writeln!(out)?;
                }
            }
        }
    }
    Ok(())
}
