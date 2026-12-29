//! Reversible image-symbol pairing. Runs exclusively on in-memory frames.
//! See research/token_ports/protocol.md for the fixed exposure schedule.
#[path = "token_binding/competition.rs"]
mod competition;
#[path = "token_binding/continuous.rs"]
mod continuous;
#[path = "token_binding/evidence.rs"]
mod evidence;
#[path = "token_binding/four.rs"]
mod four;
#[path = "token_binding/separation.rs"]
mod separation;
use nerva::{
    core::{NeuronId, NeuronRole, Polarity, SimTime, SynapseId},
    development::{ActivityFormationConfig, FormationSelection, SpikeFormation},
    ports::{TokenPorts, read_spike_traces},
    primitives::Weight,
};
use nerva_qemu::capture::Frame;
use nerva_vm::{
    Result,
    model::{KeyboardLayout, Model, ModelConfig, SensorConfig, SpikeCoding},
};
use std::{
    cmp::Reverse,
    collections::{BTreeMap, BTreeSet},
};

type Contact = (NeuronId, NeuronId, f32);

fn tissue(seed: u64, coverage: bool, strong: bool) -> Result<(Model, TokenPorts)> {
    with_ports(seed, coverage, strong, 2)
}

fn with_ports(
    seed: u64,
    coverage: bool,
    strong: bool,
    width: usize,
) -> Result<(Model, TokenPorts)> {
    with_visual_parameters(seed, coverage, strong, width, VisualParameters::default())
}

#[derive(Clone, Copy)]
struct VisualParameters {
    gain: f32,
    membrane_ms: u32,
}

impl Default for VisualParameters {
    fn default() -> Self {
        Self {
            gain: 2.,
            membrane_ms: 35,
        }
    }
}

fn visual_tissue(seed: u64, visual: VisualParameters) -> Result<Model> {
    Model::with_sensor(
        ModelConfig {
            seed,
            keyboard: KeyboardLayout::Ad,
            processing_neurons: 512,
            feedback: false,
            balanced_visual_inputs: true,
            sensory_weight_scale: visual.gain,
            core_membrane_tau_us: visual.membrane_ms as f32 * 1000.,
            ..ModelConfig::default()
        }
        .frozen(),
        SensorConfig {
            resolution: 8,
            coding: SpikeCoding::Deterministic,
            ..Default::default()
        },
    )
}

fn with_visual_parameters(
    seed: u64,
    coverage: bool,
    strong: bool,
    width: usize,
    visual: VisualParameters,
) -> Result<(Model, TokenPorts)> {
    let model = visual_tissue(seed, visual)?;
    let net = model.network();
    let eligible = |id| {
        let n = net.neuron(id).unwrap();
        n.role() == Some(NeuronRole::Processing)
            && n.polarity() == Polarity::Excitatory
            && net.incoming_synapse_ids(id).iter().all(|&edge| {
                let source = net.synapse(edge).unwrap().pre();
                net.neuron(source).unwrap().role() != Some(NeuronRole::Sensory)
            })
    };
    let mut pairs: Vec<_> = net
        .synapses()
        .filter(|edge| {
            edge.pre() != edge.post()
                && eligible(edge.pre())
                && eligible(edge.post())
                && (!strong || edge.weight().get() >= 0.25)
        })
        .collect();
    if coverage {
        // Count anatomical access without examining a single pixel value,
        // spatial channel index, task label or neural response.
        let sources: Vec<_> = model
            .processing_ids()
            .iter()
            .copied()
            .filter(|&id| {
                !eligible(id) && net.neuron(id).unwrap().polarity() == Polarity::Excitatory
            })
            .collect();
        let radius = model.diagnostic_formation_geometry().0;
        let mut available = BTreeMap::new();
        for id in pairs.iter().flat_map(|edge| [edge.pre(), edge.post()]) {
            available.entry(id).or_insert_with(|| {
                let target = net.neuron(id).unwrap().position();
                let present: BTreeSet<_> = net
                    .incoming_synapse_ids(id)
                    .iter()
                    .map(|&s| net.synapse(s).unwrap().pre())
                    .collect();
                sources
                    .iter()
                    .filter(|&&other| {
                        !present.contains(&other)
                            && target.distance_to(net.neuron(other).unwrap().position()) <= radius
                    })
                    .count()
            });
        }
        pairs.sort_unstable_by_key(|edge| {
            let (i, o) = (available[&edge.pre()], available[&edge.post()]);
            (Reverse(i.min(o)), Reverse(i + o), edge.id())
        });
    }
    let mut inputs = Vec::new();
    let mut outputs = Vec::new();
    for edge in pairs {
        let (i, o) = (edge.pre(), edge.post());
        if [i, o]
            .into_iter()
            .all(|id| !inputs.contains(&id) && !outputs.contains(&id))
        {
            inputs.push(i);
            outputs.push(o);
            if inputs.len() == width {
                break;
            }
        }
    }
    if inputs.len() != width {
        return Err("not enough disjoint anatomical port pairs".into());
    }
    let ports = model.bind_token_ports(inputs, outputs)?;
    Ok((model, ports))
}

fn picture(side: usize, omit: usize, light: u8) -> Result<Frame> {
    let mut pixels = vec![0; 8 * 8 * 3];
    for y in 0..8 {
        if y != omit {
            let start = 3 * (y * 8 + 4 * side);
            pixels[start..start + 12].fill(light);
        }
    }
    Frame::new(8, 8, pixels)
}

#[derive(Clone, Copy)]
struct Presentation {
    picture_us: u64,
    pulses: u64,
    rounds: usize,
}

impl Presentation {
    fn parse(args: &[String]) -> Result<Self> {
        let (picture_ms, pulses, rounds) = match args {
            [] => (24, 6, 4),
            [a, b, c] => (a.parse::<u64>()?, b.parse::<u64>()?, c.parse::<usize>()?),
            _ => return Err("expected PICTURE_MS PULSES ROUNDS".into()),
        };
        if !matches!(picture_ms, 24 | 48) || !matches!(pulses, 6 | 9) || !matches!(rounds, 4 | 8) {
            return Err("unsupported timing or contact limit".into());
        }
        Ok(Self {
            picture_us: 1000 * picture_ms,
            pulses,
            rounds,
        })
    }
}

#[derive(Clone, Copy)]
enum Exposure {
    Paired,
    Independent,
    Silent,
}

fn present_symbol(
    trial: &mut Model,
    blank: &Frame,
    ports: &TokenPorts,
    token: Option<usize>,
    config: Presentation,
) -> Result<SimTime> {
    if let Some(token) = token {
        for i in 0..config.pulses {
            trial.schedule_token(ports, token, 5100 * i, 1.5)?;
        }
    }
    let step = trial.step_for(blank, if config.pulses == 6 { 35000 } else { 50000 })?;
    Ok(SimTime(step.end_us))
}

fn observer(model: &Model, ports: &TokenPorts) -> Result<SpikeFormation> {
    let (radius, weight, _) = model.diagnostic_formation_geometry();
    observe_within(model, ports, radius, weight)
}

fn observe_within(
    model: &Model,
    ports: &TokenPorts,
    radius: f32,
    weight: f32,
) -> Result<SpikeFormation> {
    let targets: Vec<_> = ports
        .inputs()
        .iter()
        .chain(ports.outputs())
        .copied()
        .collect();
    let sources = model.processing_ids().iter().copied().filter(|&id| {
        !targets.contains(&id)
            && model.network().neuron(id).unwrap().polarity() == Polarity::Excitatory
    });
    let candidates = sources.flat_map(|id| targets.iter().map(move |&target| (id, target)));
    let delay_us = model.diagnostic_formation_geometry().2;
    let evidence = SpikeFormation::from_candidates(
        model.network(),
        candidates,
        ActivityFormationConfig {
            radius,
            initial_weight: Weight::new(weight)?,
            delay_us,
            candidates_per_target: model.processing_ids().len(),
            min_samples: 16,
            min_covariance: 0.01,
            max_new_synapses: targets.len(),
        },
    )?;
    Ok(evidence)
}

fn observe(
    model: &Model,
    ports: &TokenPorts,
    swap: usize,
    mode: Exposure,
    config: Presentation,
) -> Result<SpikeFormation> {
    let mut evidence = observer(model, ports)?;
    let blank = picture(0, 0, 0)?;
    for repeat in 0..2 {
        for side in 0..2 {
            for omit in 0..2 {
                for light in [210, 255] {
                    let mut trial = model.diagnostic_fork()?;
                    let first = trial.step_for(&picture(side, omit, light)?, config.picture_us)?;
                    evidence.sample(trial.network(), SimTime(first.end_us))?;
                    let token = match mode {
                        Exposure::Paired => Some(side ^ swap),
                        Exposure::Independent => Some(side ^ swap ^ repeat),
                        Exposure::Silent => None,
                    };
                    let second = present_symbol(&mut trial, &blank, ports, token, config)?;
                    evidence.sample(trial.network(), second)?;
                    evidence.end_recording();
                }
            }
        }
    }
    assert_eq!(evidence.samples(), 16);
    Ok(evidence)
}

fn develop(
    model: &Model,
    evidence: &SpikeFormation,
    budget: Option<&[Vec<Contact>]>,
    limit: usize,
) -> Result<(Model, Vec<Vec<Contact>>)> {
    let mut graph = model.diagnostic_fork()?;
    let rounds = apply(&mut graph, evidence, budget, limit)?;
    Ok((graph, rounds))
}

fn apply(
    graph: &mut Model,
    evidence: &SpikeFormation,
    budget: Option<&[Vec<Contact>]>,
    limit: usize,
) -> Result<Vec<Vec<Contact>>> {
    apply_within(
        graph,
        evidence,
        budget,
        limit,
        graph.diagnostic_formation_geometry().0,
    )
}

fn apply_within(
    graph: &mut Model,
    evidence: &SpikeFormation,
    budget: Option<&[Vec<Contact>]>,
    limit: usize,
    radius: f32,
) -> Result<Vec<Vec<Contact>>> {
    let mut rounds = Vec::new();
    for r in 0..limit {
        // The observer already limits each round to one synapse per port.
        let plan = evidence.plan(graph.network(), SynapseId(0), usize::MAX)?;
        let receivers = budget.map(|schedule| {
            schedule[r]
                .iter()
                .map(|edge| edge.1)
                .collect::<BTreeSet<_>>()
        });
        let mut edges: Vec<_> = plan
            .synapses
            .iter()
            .filter(|s| receivers.as_ref().is_none_or(|ids| ids.contains(&s.post())))
            .map(|s| (s.pre(), s.post(), s.weight().get()))
            .collect();
        if let Some(ids) = receivers {
            assert_eq!(ids.len(), edges.len());
        }
        edges.sort_by_key(|edge| edge.1);
        graph.diagnostic_insert_formed_synapses_within(&edges, radius)?;
        rounds.push(edges);
    }
    Ok(rounds)
}

fn report_structure(
    ports: &TokenPorts,
    seed: u64,
    swap: usize,
    arm: &str,
    rounds: &[Vec<Contact>],
) {
    let ids = ports
        .inputs()
        .iter()
        .chain(ports.outputs())
        .map(|id| id.0.to_string())
        .collect::<Vec<_>>()
        .join(",");
    let edges = rounds
        .iter()
        .map(|batch| {
            batch
                .iter()
                .map(|(i, j, _)| format!("{}>{}", i.0, j.0))
                .collect::<Vec<_>>()
                .join(",")
        })
        .collect::<Vec<_>>()
        .join("/");
    let edges = if edges.is_empty() { "-" } else { &edges };
    eprintln!("{seed}\t{swap}\t{arm}\t{ids}\t{edges}");
}

fn evaluate(
    graph: &Model,
    ports: &TokenPorts,
    seed: u64,
    swap: usize,
    arm: &str,
    rounds: &[Vec<Contact>],
) -> Result<()> {
    report_structure(ports, seed, swap, arm, rounds);
    for side in 0..2 {
        for omit in 2..8 {
            for light in [190, 235] {
                let mut trial = graph.diagnostic_fork()?;
                let run = trial.step(&picture(side, omit, light)?)?;
                let a = read_spike_traces(trial.network(), ports.inputs(), SimTime(run.end_us))?;
                let b = trial.token_activities(ports)?;
                println!(
                    "{seed}\t{swap}\t{arm}\t{side}\t{omit}\t{light}\t{}\t{}\t{}\t{}",
                    a[0], a[1], b[0], b[1]
                );
            }
        }
    }
    Ok(())
}

fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    if let [flag, rest @ ..] = args.as_slice()
        && flag == "--continuous"
    {
        return continuous::run(rest);
    }
    if let [flag, rest @ ..] = args.as_slice()
        && flag == "--four"
    {
        return four::run(rest);
    }
    if args == ["--evidence"] {
        return evidence::run();
    }
    println!("seed\tswap\tarm\tside\tomit\tlight\tin0\tin1\tout0\tout1");
    eprintln!("seed\tswap\tarm\tports\tcontacts_per_round");
    let (layout, start, config) = match args.as_slice() {
        [] => ("base", 15001, Presentation::parse(&[])?),
        [layout, series, extra @ ..] => (
            layout.as_str(),
            match series.as_str() {
                "development" => 15001,
                "confirmation" => 15011,
                "exposure" => 15021,
                _ => return Err("unknown graph series".into()),
            },
            Presentation::parse(extra)?,
        ),
        _ => return Err("expected [LAYOUT SERIES [PICTURE_MS PULSES ROUNDS]]".into()),
    };
    let (coverage, strong) = match layout {
        "base" => (false, false),
        "coverage" => (true, false),
        "strong" => (false, true),
        "both" => (true, true),
        _ => return Err("unknown port selection".into()),
    };
    let count = if start == 15021 { 20 } else { 10 };
    for seed in start..start + count {
        let (model, ports) = tissue(seed, coverage, strong)?;
        for swap in 0..2 {
            evaluate(&model, &ports, seed, swap, "base", &[])?;
            let paired = observe(&model, &ports, swap, Exposure::Paired, config)?;
            let (graph, edges) = develop(&model, &paired, None, config.rounds)?;
            evaluate(&graph, &ports, seed, swap, "paired", &edges)?;
            let random = paired.with_selection(FormationSelection::Random { seed });
            let (graph, control) = develop(&model, &random, Some(&edges), config.rounds)?;
            evaluate(&graph, &ports, seed, swap, "random", &control)?;
            for (name, mode) in [
                ("independent", Exposure::Independent),
                ("silent", Exposure::Silent),
            ] {
                let evidence = observe(&model, &ports, swap, mode, config)?;
                let (graph, edges) = develop(&model, &evidence, None, config.rounds)?;
                evaluate(&graph, &ports, seed, swap, name, &edges)?;
            }
        }
    }
    Ok(())
}
