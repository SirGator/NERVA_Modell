mod checkpoint;
mod cohort;
mod evidence;
#[allow(dead_code)]
#[path = "../../native/src/graph.rs"]
mod feature_graph;
mod graph;
#[allow(dead_code)]
#[path = "../../downstream/src/pools.rs"]
mod pools;
mod prospective_motor;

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

#[derive(Clone, Copy, Default, Deserialize, Eq, PartialEq, Serialize)]
#[serde(rename_all = "snake_case")]
enum Control {
    #[default]
    Intact,
    Frozen,
    CutReceipt,
}

impl Control {
    fn learns(self) -> bool {
        !matches!(self, Self::Frozen)
    }
}

#[derive(Clone, Copy, Default, Deserialize, Eq, PartialEq, Serialize)]
#[serde(rename_all = "snake_case")]
enum Architecture {
    #[default]
    Address,
    Cohort,
    CohortPermuted,
}

impl Architecture {
    fn is_address(&self) -> bool {
        matches!(self, Self::Address)
    }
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
    fn validate(&self, ports: usize) -> Result<()> {
        if self.motor.is_some_and(|p| p >= ports) {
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
    #[serde(default)]
    architecture: Architecture,
    evidence: Option<evidence::Policy>,
    magnitude_relay: Option<cohort::MagnitudeRelay>,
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
    #[serde(skip_serializing_if = "Option::is_none")]
    cohort_audit: Option<cohort::Audit>,
    #[serde(skip_serializing_if = "Option::is_none")]
    local_evidence: Option<evidence::Counts>,
    #[serde(skip_serializing_if = "Option::is_none")]
    parallel: Option<cohort::ParallelTrace>,
}

#[derive(Serialize)]
struct Record {
    control: Control,
    #[serde(skip_serializing_if = "Architecture::is_address")]
    architecture: Architecture,
    #[serde(skip_serializing_if = "Option::is_none")]
    evidence: Option<evidence::Policy>,
    #[serde(skip_serializing_if = "Option::is_none")]
    magnitude_relay: Option<cohort::MagnitudeRelay>,
    cells: usize,
    contacts: usize,
    regions: usize,
    training: Vec<Trace>,
    probes: Vec<Trace>,
    #[serde(skip_serializing_if = "Option::is_none")]
    checkpoint: Option<checkpoint::Receipt>,
}

trait Pathway {
    fn regions(&self) -> usize;
    fn episode(
        &self,
        tissue: &mut graph::Tissue,
        base: u64,
        triple: &Triple,
        receipts: bool,
    ) -> Result<Trace>;
    fn probe(&self, tissue: &graph::Tissue, base: u64, triple: &Triple) -> Result<Trace>;
}

impl Pathway for Graph {
    fn regions(&self) -> usize {
        self.centres.len()
    }
    fn episode(
        &self,
        tissue: &mut graph::Tissue,
        base: u64,
        triple: &Triple,
        receipts: bool,
    ) -> Result<Trace> {
        Graph::episode(self, tissue, base, triple, receipts)
    }
    fn probe(&self, tissue: &graph::Tissue, base: u64, triple: &Triple) -> Result<Trace> {
        Graph::probe(self, tissue, base, triple)
    }
}

#[cfg(test)]
fn run(job: Job) -> Result<Record> {
    run_with_options(job, &checkpoint::Options::default())
}

fn run_with_options(job: Job, options: &checkpoint::Options) -> Result<Record> {
    if job.training.len() > 512
        || (!options.writes_checkpoint() && job.probes.is_empty())
        || job.probes.len() > 512
    {
        return Err("expected at most 512 acquisitions and one to 512 probes".into());
    }
    let ports = if job.architecture.is_address() {
        2
    } else {
        cohort::PORTS
    };
    for triple in job.training.iter().chain(&job.probes) {
        triple.validate(ports)?;
    }
    if job
        .training
        .iter()
        .any(|triple| !matches!(triple.cut, Cut::None) || triple.c.is_none())
    {
        return Err("acquisition needs a third frame and no probe cut".into());
    }
    if job.magnitude_relay.is_some()
        && (!matches!(job.architecture, Architecture::Cohort)
            || !matches!(job.evidence, Some(evidence::Policy::ThreeState)))
    {
        return Err("magnitude relay requires the standard three-state cohort".into());
    }
    if let Some(policy) = job.evidence {
        if job.architecture.is_address() {
            return Err("the local evidence variant requires a cohort".into());
        }
        run_evidence(job, policy, options)
    } else if job.architecture.is_address() {
        let (graph, tissue) = Graph::build()?;
        run_path(graph, tissue, job, options)
    } else {
        let (graph, tissue) =
            cohort::Graph::build(matches!(job.architecture, Architecture::CohortPermuted))?;
        run_path(graph, tissue, job, options)
    }
}

fn episode_end(start: u64, job: &Job) -> Result<u64> {
    let end = start
        .checked_add(job.training.len() as u64)
        .ok_or("checkpoint sequence overflow")?;
    end.checked_add(u64::from(!job.probes.is_empty()))
        .and_then(|n| n.checked_mul(WINDOW_US))
        .ok_or("checkpoint time overflow")?;
    Ok(end)
}

fn run_evidence(
    job: Job,
    policy: evidence::Policy,
    options: &checkpoint::Options,
) -> Result<Record> {
    let mode = checkpoint::EvidenceMode {
        policy,
        relay: job.magnitude_relay,
    };
    let (graph, template) = cohort::Graph::build_evidence(
        matches!(job.architecture, Architecture::CohortPermuted),
        policy,
        job.magnitude_relay,
    )?;
    let (start, mut tissue) =
        options.start_evidence(job.architecture, job.control, mode, template)?;
    let end = episode_end(start, &job)?;
    let mut record = Record {
        control: job.control,
        architecture: job.architecture,
        evidence: Some(policy),
        magnitude_relay: job.magnitude_relay,
        cells: tissue.network().neuron_count(),
        contacts: tissue.network().synapse_count(),
        regions: graph.field_count(),
        training: Vec::with_capacity(job.training.len()),
        probes: Vec::with_capacity(job.probes.len()),
        checkpoint: None,
    };
    tissue.set_learning_enabled(job.control.learns());
    let receipts = !matches!(job.control, Control::CutReceipt);
    for (n, triple) in job.training.iter().enumerate() {
        let before = tissue.plasticity_rule().counts();
        let mut trace = graph.episode_with(
            &mut tissue,
            (start + n as u64) * WINDOW_US,
            triple,
            receipts,
        )?;
        trace.local_evidence = Some(tissue.plasticity_rule().counts().since(before));
        record.training.push(trace);
    }
    let snapshot = options.snapshot_evidence(job.architecture, job.control, mode, end, &tissue)?;
    tissue.freeze_learning();
    for triple in &job.probes {
        let mut trace = graph.probe_with(&tissue, end * WINDOW_US, triple)?;
        trace.local_evidence = Some(evidence::Counts::default());
        record.probes.push(trace);
    }
    record.checkpoint = snapshot.map(checkpoint::Snapshot::publish).transpose()?;
    Ok(record)
}

fn run_path(
    graph: impl Pathway,
    template: graph::Tissue,
    job: Job,
    options: &checkpoint::Options,
) -> Result<Record> {
    let (start, mut tissue) = options.start(job.architecture, job.control, template)?;
    let end = episode_end(start, &job)?;
    let mut record = Record {
        control: job.control,
        architecture: job.architecture,
        evidence: None,
        magnitude_relay: None,
        cells: tissue.network().neuron_count(),
        contacts: tissue.network().synapse_count(),
        regions: graph.regions(),
        training: Vec::with_capacity(job.training.len()),
        probes: Vec::with_capacity(job.probes.len()),
        checkpoint: None,
    };
    tissue.set_learning_enabled(job.control.learns());
    let receipts = !matches!(job.control, Control::CutReceipt);
    for (n, triple) in job.training.iter().enumerate() {
        record.training.push(graph.episode(
            &mut tissue,
            (start + n as u64) * WINDOW_US,
            triple,
            receipts,
        )?);
    }
    let snapshot = options.snapshot(job.architecture, job.control, end, &tissue)?;
    tissue.freeze_learning();
    for triple in &job.probes {
        record
            .probes
            .push(graph.probe(&tissue, end * WINDOW_US, triple)?);
    }
    record.checkpoint = snapshot.map(checkpoint::Snapshot::publish).transpose()?;
    Ok(record)
}

fn main() -> Result<()> {
    let args = std::env::args_os().skip(1).collect::<Vec<_>>();
    if args.len() == 1 && args[0] == "--prospective-motor" {
        return prospective_motor::serve(std::io::stdin().lock(), std::io::stdout().lock());
    }
    let options = checkpoint::Options::parse(args)?;
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run_with_options(job, &options)?)?;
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
            architecture: Architecture::Address,
            evidence: None,
            magnitude_relay: None,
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
                architecture: Architecture::Address,
                evidence: None,
                magnitude_relay: None,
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

    #[test]
    fn learned_cohorts_preserve_phases_and_change_magnitude_with_the_same_prefix() -> Result<()> {
        let short = Triple {
            c: Some(frame(6, 23)),
            ..fixture(0)
        };
        let long = Triple {
            c: Some(frame(7, 24)),
            motor: Some(3),
            ..short.clone()
        };
        let training = (0..3)
            .flat_map(|_| [short.clone(), long.clone()])
            .collect::<Vec<_>>();
        let trials = run(Job {
            control: Control::Intact,
            architecture: Architecture::Cohort,
            evidence: None,
            magnitude_relay: None,
            training: training.clone(),
            probes: vec![
                short.clone(),
                long.clone(),
                Triple {
                    c: None,
                    ..long.clone()
                },
                Triple {
                    cut: Cut::Prior,
                    ..long.clone()
                },
                Triple {
                    cut: Cut::Anchor,
                    ..long.clone()
                },
                Triple {
                    cut: Cut::Copy,
                    ..long.clone()
                },
            ],
        })?;
        assert!(trials.training[0].forecast.is_empty());
        assert!(trials.training.iter().any(|t| t.weight_changes > 0));
        assert!(!trials.probes[0].early.slow.is_empty() && trials.probes[0].early.fast.is_empty());
        assert!(!trials.probes[1].early.fast.is_empty() && trials.probes[1].early.slow.is_empty());
        assert_eq!(trials.probes[0].prefix, trials.probes[1].prefix);
        let early = &trials.probes[1];
        let withheld = &trials.probes[2];
        assert_eq!(early.early, withheld.early);
        assert_eq!(early.forecast, withheld.forecast);
        assert_eq!(withheld.receipt_count, 0);
        for trace in &trials.probes[..2] {
            let audit = trace.cohort_audit.as_ref().unwrap();
            assert!(audit.routed_events > 0);
            assert_eq!(audit.multi_route_carriers, 0);
            assert_eq!(audit.routed_events, audit.distinct_field_phases);
        }
        for cut in &trials.probes[3..] {
            assert_eq!(cut.copies, early.copies);
            assert_eq!(cut.prefix, early.prefix);
            assert_eq!(cut.outcome, early.outcome);
            assert_eq!(cut.late, early.late);
            assert!(cut.forecast.is_empty() && cut.early == Fields::default());
        }
        for control in [Control::Frozen, Control::CutReceipt] {
            let null = run(Job {
                control,
                architecture: Architecture::Cohort,
                evidence: None,
                magnitude_relay: None,
                training: training.clone(),
                probes: vec![long.clone()],
            })?;
            assert_eq!((null.cells, null.contacts), (trials.cells, trials.contacts));
            assert!(
                null.probes[0].forecast.is_empty() && null.probes[0].early == Fields::default()
            );
            assert_eq!(null.probes[0].late, early.late);
        }
        Ok(())
    }

    #[test]
    fn carried_magnitude_retains_its_local_prior_and_needs_learned_direction() -> Result<()> {
        use cohort::MagnitudeRelay::{Carry, Dual, DualSham, Sham};

        let onward = fixture(0);
        let back = fixture(1);
        let short = Triple {
            c: Some(frame(6, 23)),
            motor: Some(2),
            ..onward.clone()
        };
        let long = Triple {
            c: Some(frame(7, 24)),
            motor: Some(3),
            ..onward.clone()
        };
        let examples = [onward, back, short, long];
        let training = examples
            .iter()
            .cloned()
            .cycle()
            .take(12)
            .collect::<Vec<_>>();
        let mut probes = examples
            .iter()
            .map(|case| Triple {
                c: None,
                ..case.clone()
            })
            .collect::<Vec<_>>();
        probes.push(Triple {
            cut: Cut::Copy,
            ..probes[0].clone()
        });
        probes.extend(examples.iter().cloned());
        let run_arm = |control, relay| {
            run(Job {
                control,
                architecture: Architecture::Cohort,
                evidence: Some(evidence::Policy::ThreeState),
                magnitude_relay: Some(relay),
                training: training.clone(),
                probes: probes.clone(),
            })
        };
        let carry = run_arm(Control::Intact, Carry)?;
        let sham = run_arm(Control::Intact, Sham)?;
        assert_eq!((carry.cells, carry.contacts), (sham.cells, sham.contacts));
        for (i, sign) in [1, -1, 1, 1].into_iter().enumerate() {
            let blind = &carry.probes[i];
            assert!(!blind.early.fast.is_empty() && !blind.early.slow.is_empty());
            assert!(
                blind
                    .forecast
                    .iter()
                    .all(|feature| feature.time_us == 20_300
                        && feature.dx == sign * if feature.x == 5 { 1 } else { 2 })
            );
            assert_eq!(blind.forecast, carry.probes[5 + i].forecast);
            assert_eq!(blind.early, carry.probes[5 + i].early);
            assert_eq!(carry.probes[5 + i].outcome, sham.probes[5 + i].outcome);
            assert_eq!(carry.probes[5 + i].late, sham.probes[5 + i].late);
        }
        assert!(carry.probes[4].forecast.is_empty());
        assert_ne!(
            carry.probes[2].early, sham.probes[2].early,
            "fixed carry must forgo the learned smaller step where the prior was fast"
        );
        assert_ne!(sham.probes[2].early, sham.probes[3].early);
        let mut dual = run_arm(Control::Intact, Dual)?;
        let mut padded = run_arm(Control::Intact, DualSham)?;
        assert_eq!((dual.cells, dual.contacts), (padded.cells, padded.contacts));
        for (((combined, pad), original), fixed) in dual
            .training
            .iter_mut()
            .chain(&mut dual.probes)
            .zip(padded.training.iter_mut().chain(&mut padded.probes))
            .zip(sham.training.iter().chain(&sham.probes))
            .zip(carry.training.iter().chain(&carry.probes))
        {
            let parallel = combined.parallel.take().expect("parallel response");
            let inactive = pad.parallel.take().expect("reserved parallel response");
            assert_eq!(combined, original);
            assert_eq!(pad, original);
            assert_eq!(parallel.forecast, fixed.forecast);
            assert_eq!(parallel.early, fixed.early);
            assert_eq!(
                parallel.routed_events,
                fixed.cohort_audit.as_ref().unwrap().routed_events
            );
            assert_eq!(inactive, cohort::ParallelTrace::default());
        }
        for control in [Control::Frozen, Control::CutReceipt] {
            let null = run_arm(control, Dual)?;
            assert_eq!((dual.cells, dual.contacts), (null.cells, null.contacts));
            assert!(null.probes.iter().all(|row| row.forecast.is_empty()
                && row.parallel.as_ref() == Some(&cohort::ParallelTrace::default())));
        }
        Ok(())
    }
}
