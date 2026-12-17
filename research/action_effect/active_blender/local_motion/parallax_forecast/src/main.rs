#[allow(dead_code)]
#[path = "../../native/src/graph.rs"]
mod feature_graph;
mod graph;
#[allow(dead_code)]
#[path = "../../downstream/src/pools.rs"]
mod pools;

use feature_graph::{ADDRESSES, Feature, Pulse};
use graph::{Graph, WINDOW_US};
use serde::{Deserialize, Serialize};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

#[derive(Clone, Copy, Default, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Cut {
    #[default]
    None,
    Prior,
    Anchor,
    Copy,
}

#[derive(Clone, Copy, Default, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
enum Control {
    #[default]
    Intact,
    Frozen,
    CutReceipt,
}

#[derive(Clone, Deserialize)]
#[serde(deny_unknown_fields)]
struct Triple {
    a: Vec<Pulse>,
    b: Vec<Pulse>,
    c: Option<Vec<Pulse>>,
    motor: Option<usize>,
    #[serde(default)]
    cut: Cut,
}

impl Triple {
    fn validate(&self) -> Result<()> {
        if self.motor.is_some_and(|p| p >= 2) {
            return Err("unavailable motor-copy port".into());
        }
        for frame in [&self.a, &self.b].into_iter().chain(self.c.as_ref()) {
            if frame.len() > 2 * ADDRESSES
                || frame.windows(2).any(|p| p[0] >= p[1])
                || frame
                    .iter()
                    .any(|&(at, address)| !(1..=3_000).contains(&at) || address >= ADDRESSES)
            {
                return Err("expected a canonical signed tonic frame".into());
            }
        }
        Ok(())
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    #[serde(default)]
    control: Control,
    training: Vec<Triple>,
    probes: Vec<Triple>,
}

#[derive(Debug, Eq, PartialEq, Serialize)]
struct Motion {
    time_us: u64,
    x: usize,
    y: usize,
    channel: usize,
    dx: i32,
}

impl From<(u64, Feature)> for Motion {
    fn from((time_us, Feature { x, y, channel, dx }): (u64, Feature)) -> Self {
        Self {
            time_us,
            x,
            y,
            channel,
            dx,
        }
    }
}

#[derive(Debug, Eq, PartialEq, Serialize)]
struct Field {
    time_us: u64,
    x: usize,
    y: usize,
    direction: i32,
}

#[derive(Debug, Default, Eq, PartialEq, Serialize)]
struct Fields {
    fast: Vec<Field>,
    slow: Vec<Field>,
}

#[derive(Debug, Default, Eq, PartialEq, Serialize)]
struct Trace {
    copies: Vec<Pulse>,
    gate_count: usize,
    prefix: Vec<Motion>,
    prefix_fields: Fields,
    forecast: Vec<Motion>,
    early: Fields,
    outcome: Vec<Motion>,
    late: Fields,
    receipt_count: usize,
    weight_changes: usize,
}

#[derive(Serialize)]
struct Record {
    control: Control,
    cells: usize,
    contacts: usize,
    regions: usize,
    training: Vec<Trace>,
    probes: Vec<Trace>,
}

fn run(job: Job) -> Result<Record> {
    if job.training.len() > 512 || job.probes.is_empty() || job.probes.len() > 512 {
        return Err("expected at most 512 acquisitions and one to 512 probes".into());
    }
    for triple in job.training.iter().chain(&job.probes) {
        triple.validate()?;
    }
    if job
        .training
        .iter()
        .any(|triple| !matches!(triple.cut, Cut::None) || triple.c.is_none())
    {
        return Err("acquisition needs a third frame and no probe cut".into());
    }
    let (graph, mut tissue) = Graph::build()?;
    let mut record = Record {
        control: job.control,
        cells: tissue.network().neuron_count(),
        contacts: tissue.network().synapse_count(),
        regions: graph.centres.len(),
        training: Vec::with_capacity(job.training.len()),
        probes: Vec::with_capacity(job.probes.len()),
    };
    tissue.set_learning_enabled(!matches!(job.control, Control::Frozen));
    let receipts = !matches!(job.control, Control::CutReceipt);
    for (n, triple) in job.training.iter().enumerate() {
        record
            .training
            .push(graph.episode(&mut tissue, n as u64 * WINDOW_US, triple, receipts)?);
    }
    tissue.freeze_learning();
    for triple in &job.probes {
        record
            .probes
            .push(graph.probe(&tissue, job.training.len() as u64 * WINDOW_US, triple)?);
    }
    Ok(record)
}

fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(job)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use feature_graph::{CHANNELS, WIDTH};

    fn frame(slow: usize, fast: usize) -> Vec<Pulse> {
        let mut packets = Vec::new();
        for y in 0..5 {
            for x in [slow, fast] {
                packets.push((500, (y * WIDTH + x) * CHANNELS));
            }
        }
        packets
    }

    fn fixture(port: usize) -> Triple {
        Triple {
            a: frame(4, 20),
            b: frame(5, 22),
            c: Some(if port == 0 {
                frame(6, 24)
            } else {
                frame(4, 20)
            }),
            motor: Some(port),
            cut: Cut::None,
        }
    }

    #[test]
    fn local_motion_predictions_need_all_three_paths_before_the_last_image() -> Result<()> {
        let original = fixture(0);
        let first = original.clone();
        let reverse = fixture(1);
        let trials = run(Job {
            control: Control::Intact,
            training: (0..3)
                .flat_map(|_| [first.clone(), reverse.clone()])
                .collect(),
            probes: vec![
                first.clone(),
                reverse,
                Triple {
                    c: None,
                    ..first.clone()
                },
                Triple {
                    cut: Cut::Prior,
                    ..first.clone()
                },
                Triple {
                    cut: Cut::Anchor,
                    ..first.clone()
                },
                Triple {
                    cut: Cut::Copy,
                    ..first
                },
            ],
        })?;
        assert!(trials.training[0].forecast.is_empty());
        assert!(trials.training.iter().any(|t| t.weight_changes > 0));
        for (port, trial) in trials.probes[..2].iter().enumerate() {
            assert_eq!(trial.forecast.len(), 10);
            let sign = if port == 0 { 1 } else { -1 };
            assert!(
                trial
                    .forecast
                    .iter()
                    .all(|f| f.time_us == 20_200 && f.dx == sign * if f.x == 5 { 1 } else { 2 })
            );
            assert!(!trial.early.fast.is_empty() && !trial.early.slow.is_empty());
            assert_eq!(trial.receipt_count, 10);
        }
        let learned = &trials.probes[0];
        let absent = &trials.probes[2];
        assert_eq!(learned.forecast, absent.forecast);
        assert_eq!(learned.early, absent.early);
        assert!(absent.outcome.is_empty() && absent.receipt_count == 0);
        for cut in &trials.probes[3..] {
            assert_eq!(cut.copies, learned.copies);
            assert_eq!(cut.prefix, learned.prefix);
            assert_eq!(cut.outcome, learned.outcome);
            assert_eq!(cut.late, learned.late);
            assert_eq!(cut.gate_count, 0);
            assert!(cut.forecast.is_empty() && cut.early == Fields::default());
        }
        assert!(trials.probes.iter().all(|t| t.weight_changes == 0));
        Ok(())
    }

    #[test]
    fn no_acquisition_from_viewing_or_copy_alone() -> Result<()> {
        for control in [Control::Frozen, Control::CutReceipt] {
            let trials = run(Job {
                control,
                training: vec![fixture(0); 3],
                probes: vec![fixture(0)],
            })?;
            assert!(trials.probes[0].forecast.is_empty());
            assert_eq!(trials.probes[0].receipt_count, 10);
            assert_eq!(
                trials.training[0].receipt_count,
                if matches!(control, Control::Frozen) {
                    10
                } else {
                    0
                }
            );
        }
        Ok(())
    }
}
