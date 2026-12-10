//! Capacity and retention of a single growing recruitment pool per layer.

use super::{
    FRAME_US, Layers, ProbeTiming, REPETITIONS, SETTLE_US, Timing, WINDOW_US, connection,
    development::{
        AUTONOMOUS_ARMS, ESTABLISHED_ARM, INTERLEAVING_ARMS, RETENTION_GAP_US, SIX_AFFERENT_ARM,
        StructuralRecruitment, degree_limits, start,
    },
    run_probe,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
    scenarios::continual::next,
};
use nerva::{
    core::{Network, NeuronId, SimTime},
    runtime::ObservationEvent,
};
use serde::Serialize;
use serde_json::{Value, json};
use std::collections::{BTreeMap, BTreeSet};

mod cold;
mod generalization;
mod prediction;
mod recombination;
pub use cold::ColdRecruitment;
pub use generalization::RecruitedGeneralization;
pub use prediction::{
    RecruitedContextGrowth, RecruitedContextPrediction, RecruitedContextReplacement,
    RecruitedPrediction, RecruitedPredictionAdaptation,
};
pub use recombination::{
    RecruitedConflictingFeedback, RecruitedContextualRecombination,
    RecruitedContinualRecombination, RecruitedExclusiveRelay, RecruitedLearnedRelay,
    RecruitedOverlappingRecombination, RecruitedRecombination, RecruitedRelayCycle,
    RecruitedRelayExchange, RecruitedRelayFeedback, RecruitedSaturatedRecombination,
    RecruitedSharedSlotCycle,
};

pub const PARAMETERS: [&str; 1] = ["input_neurons"];
const ARMS: [&str; 5] = [
    "blocked",
    "interleaved",
    "revisited",
    "grow_only",
    "long_utility",
];
const METRICS: [&str; 13] = [
    "target_pairs",
    "target_mixtures",
    "learned_pairs",
    "retained_pairs_short",
    "learned_mixtures_short",
    "retained_pairs_long",
    "retained_mixtures_long",
    "formed_edges",
    "pruned_silent",
    "pruned_positive",
    "peak_edges",
    "edges_short",
    "edges_long",
];
const LONG_GAP_US: u64 = 120_000_000;
const MAX_ONSET_JITTER_US: u64 = 175_000;

pub struct ScaledRecruitment;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize)]
struct Response {
    hidden: Option<u64>,
    output: Option<u64>,
}

fn one(ids: &BTreeSet<u64>) -> Option<u64> {
    if ids.len() == 1 {
        ids.first().copied()
    } else {
        None
    }
}

fn response(
    network: &Network,
    layers: Layers,
    timing: &ProbeTiming<'_>,
    at: u64,
    cue: &[u64],
) -> Result<Response> {
    let simulation = run_probe(network, timing, at, cue)?;
    if simulation.has_pending_non_homeostasis_events() {
        return Err(error("unsettled probe in scaling experiment"));
    }
    let mut hidden = BTreeSet::new();
    let mut output = BTreeSet::new();
    for event in simulation.event_log() {
        if let ObservationEvent::SpikeEmitted(spike) = event {
            let id = spike.neuron_id.0;
            if layers.processing().contains(&id) {
                hidden.insert(id);
            }
            if layers.motor().contains(&id) {
                output.insert(id);
            }
        }
    }
    Ok(Response {
        hidden: one(&hidden),
        output: one(&output),
    })
}

struct Probes<'a> {
    layers: Layers,
    timing: ProbeTiming<'a>,
}

impl Probes<'_> {
    fn pairs(&self, network: &Network, at: u64, pairs: &[[u64; 2]]) -> Result<Vec<[Response; 3]>> {
        pairs
            .iter()
            .map(|pair| {
                Ok([
                    response(network, self.layers, &self.timing, at, &pair[..1])?,
                    response(network, self.layers, &self.timing, at, &pair[1..])?,
                    response(network, self.layers, &self.timing, at, pair)?,
                ])
            })
            .collect()
    }

    fn mixtures(
        &self,
        network: &Network,
        at: u64,
        mixtures: &[[u64; 2]],
    ) -> Result<Vec<[Response; 2]>> {
        mixtures
            .iter()
            .map(|&pair| {
                Ok([
                    response(network, self.layers, &self.timing, at, &pair)?,
                    response(network, self.layers, &self.timing, at, &[pair[1], pair[0]])?,
                ])
            })
            .collect()
    }
}

fn unique_symbols(candidates: Vec<Option<u64>>) -> Vec<Option<u64>> {
    let mut counts = BTreeMap::<u64, usize>::new();
    for &candidate in candidates.iter().flatten() {
        *counts.entry(candidate).or_default() += 1;
    }
    candidates
        .into_iter()
        .map(|symbol| symbol.filter(|key| counts[key] == 1))
        .collect()
}

fn pair_symbols(pairs: &[[Response; 3]]) -> Vec<Option<u64>> {
    unique_symbols(
        pairs
            .iter()
            .map(|&[left, right, full]| {
                left.output
                    .filter(|_| left.output == right.output && left.output == full.output)
            })
            .collect(),
    )
}

fn learned_path(network: &Network, pair: [u64; 2], observed: Response) -> bool {
    let (Some(hidden), Some(output)) =
        (observed.hidden.map(NeuronId), observed.output.map(NeuronId))
    else {
        return false;
    };
    [
        (NeuronId(pair[0]), hidden),
        (NeuronId(pair[1]), hidden),
        (hidden, output),
    ]
    .into_iter()
    .all(|(from, to)| connection(network, from, to).is_some_and(|edge| edge.weight().get() > 0.0))
}

fn mixed_symbols(
    before: &Network,
    network: &Network,
    pairs: &[[u64; 2]],
    observed: &[[Response; 2]],
    old_symbols: &BTreeSet<u64>,
) -> Vec<Option<u64>> {
    unique_symbols(
        pairs
            .iter()
            .zip(observed)
            .map(|(&pair, &[forward, reverse])| {
                forward.output.filter(|symbol| {
                    forward == reverse
                        && !old_symbols.contains(symbol)
                        && learned_path(network, pair, forward)
                        && !learned_path(before, pair, forward)
                })
            })
            .collect(),
    )
}

fn maintained(before: &[Option<u64>], after: &[Option<u64>]) -> usize {
    before
        .iter()
        .zip(after)
        .filter(|(old, new)| old.is_some() && old == new)
        .count()
}

/// Same repeated stimuli, either grouped by pattern or visited round-robin.
fn presentations(
    patterns: &[[u64; 2]],
    interleaved: bool,
) -> impl Iterator<Item = ([u64; 2], u64)> {
    let count = patterns.len() as u64;
    (0..count * REPETITIONS).map(move |step| {
        let (index, repetition) = if interleaved {
            (step % count, step / count)
        } else {
            (step / REPETITIONS, step % REPETITIONS)
        };
        (patterns[index as usize], repetition)
    })
}

fn chain_patterns(inputs: u64) -> (Vec<[u64; 2]>, Vec<[u64; 2]>) {
    let pairs = (0..inputs)
        .step_by(2)
        .map(|i| [i, i + 1])
        .collect::<Vec<_>>();
    let mixtures = pairs
        .windows(2)
        .map(|pair| [pair[0][0], pair[1][0]])
        .collect();
    (pairs, mixtures)
}

fn shuffle<T>(values: &mut [T], rng: &mut u64) {
    for index in (1..values.len()).rev() {
        let swap = (next(rng) % (index as u64 + 1)) as usize;
        values.swap(index, swap);
    }
}

fn revisits_old_pairs(arm: &str) -> bool {
    matches!(
        arm,
        "revisited"
            | "spike_driven_revisited"
            | "spike_driven_revisited_long_hold"
            | SIX_AFFERENT_ARM
            | ESTABLISHED_ARM
    )
}

fn training_timing(arm: &str) -> Timing {
    if matches!(arm, "coincident_separated" | "spike_driven_separated") {
        Timing::Separated
    } else {
        Timing::Inside
    }
}

impl Scenario for ScaledRecruitment {
    type Config = u64;

    fn name(&self) -> &'static str {
        "recruited_native_scaling"
    }

    fn default_config(&self) -> Self::Config {
        4
    }

    fn set_parameter(&self, config: &mut Self::Config, key: &str, value: &Value) -> Result<()> {
        if key != PARAMETERS[0] {
            return Err(error(format!("unknown scaling parameter {key}")));
        }
        *config = value
            .as_u64()
            .ok_or_else(|| error("input_neurons must be an integer"))?;
        Ok(())
    }

    fn validate(&self, config: &Self::Config) -> Result<()> {
        if !(4..=64).contains(config) || !config.is_multiple_of(2) {
            return Err(error("input_neurons must be even and within 4..=64"));
        }
        Ok(())
    }

    fn snapshot(&self, inputs: &Self::Config, seed: u64, arm: &Intervention) -> Value {
        let mut snapshot = StructuralRecruitment.snapshot(&(), seed, arm);
        snapshot["protocol"] = json!("NERVA-Recruited-Scaling/1");
        snapshot["sizes"] = json!(Layers { inputs: *inputs }.counts());
        snapshot.as_object_mut().unwrap().remove("pool_priorities");
        snapshot.as_object_mut().unwrap().remove("pairs");
        snapshot["pattern_construction"] =
            json!("disjoint_adjacent_input_pairs_and_chain_mixtures");
        snapshot["revisit_old_pairs_in_mixture_phase"] = json!(revisits_old_pairs(&arm.name));
        snapshot["long_gap_us"] = json!(LONG_GAP_US);
        if INTERLEAVING_ARMS.contains(&arm.name.as_str()) {
            snapshot["protocol"] = json!("NERVA-Recruited-Interleaving/1");
            snapshot["training_timing"] = if arm.name == "coincident_separated" {
                json!([SETTLE_US])
            } else {
                json!(super::WITHIN_WINDOW_US)
            };
        }
        if AUTONOMOUS_ARMS.contains(&arm.name.as_str()) {
            snapshot["protocol"] = json!("NERVA-Recruited-DevelopmentClock/1");
            snapshot["onset_jitter_us"] = json!([0, MAX_ONSET_JITTER_US]);
            snapshot["training_timing"] = match training_timing(&arm.name) {
                Timing::Separated => json!([SETTLE_US]),
                _ => json!(super::WITHIN_WINDOW_US),
            };
        }
        snapshot
    }

    fn interventions(&self) -> Vec<Intervention> {
        ARMS.into_iter()
            .chain(INTERLEAVING_ARMS)
            .chain(AUTONOMOUS_ARMS)
            .map(|name| Intervention { name: name.into() })
            .collect()
    }

    fn metric_names(&self) -> Vec<&'static str> {
        METRICS.to_vec()
    }

    fn run(&self, inputs: &Self::Config, seed: u64, arm: &Intervention) -> Result<TrialMetrics> {
        let interleaving_experiment = INTERLEAVING_ARMS.contains(&arm.name.as_str());
        let clock_experiment = AUTONOMOUS_ARMS.contains(&arm.name.as_str());
        if !ARMS.contains(&arm.name.as_str()) && !interleaving_experiment && !clock_experiment {
            return Err(error("unknown scaling intervention"));
        }
        self.validate(inputs)?;
        let layers = Layers { inputs: *inputs };
        let (pairs, mixtures) = chain_patterns(*inputs);
        let interleaved = interleaving_experiment
            || clock_experiment
            || matches!(arm.name.as_str(), "interleaved" | "revisited");
        let timing = training_timing(&arm.name);
        let mixed_training = if revisits_old_pairs(&arm.name) {
            pairs.iter().chain(&mixtures).copied().collect::<Vec<_>>()
        } else {
            mixtures.clone()
        };
        let (mut simulation, pools, mut development) = start(layers, seed, &arm.name)?;
        let probes = Probes {
            layers,
            timing: ProbeTiming {
                pools: &pools,
                window_us: WINDOW_US,
                mixed_offset_us: WINDOW_US,
            },
        };
        let mut time = 1;
        let mut rng = seed ^ 0xD6E8_FEB8_6659_FD93;
        let mut jitter_rng = seed ^ 0xB5AD_4ECE_DA1C_E2A9;
        let mut onset = |frame| {
            if clock_experiment {
                frame + next(&mut jitter_rng) % (MAX_ONSET_JITTER_US + 1)
            } else {
                frame
            }
        };
        for (pair, repetition) in presentations(&pairs, interleaved) {
            development.present(
                &mut simulation,
                onset(time),
                pair,
                timing,
                repetition,
                &mut rng,
            )?;
            time += FRAME_US;
            simulation.drain_event_log();
        }
        let original = probes.pairs(simulation.network(), time + SETTLE_US, &pairs)?;
        let original_symbols = pair_symbols(&original);
        let before_mixed = simulation.network().clone();
        for (pair, repetition) in presentations(&mixed_training, interleaved) {
            development.present(
                &mut simulation,
                onset(time),
                pair,
                timing,
                repetition,
                &mut rng,
            )?;
            time += FRAME_US;
            simulation.drain_event_log();
        }

        let short = time + RETENTION_GAP_US;
        development.advance(&mut simulation, SimTime(short))?;
        development.assess_pause(&mut simulation)?;
        let edges_short = simulation.network().synapse_count();
        let short_pairs = probes.pairs(simulation.network(), short + SETTLE_US, &pairs)?;
        let short_mixed = probes.mixtures(simulation.network(), short + SETTLE_US, &mixtures)?;
        let old_outputs = original
            .iter()
            .chain(&short_pairs)
            .flatten()
            .filter_map(|probe| probe.output)
            .collect();
        let short_symbols = mixed_symbols(
            &before_mixed,
            simulation.network(),
            &mixtures,
            &short_mixed,
            &old_outputs,
        );
        simulation.drain_event_log();

        let long = time + LONG_GAP_US;
        // Drain observation logs across this stimulus-free interval.
        for boundary in (short..long).step_by(2_000_000).skip(1).chain([long]) {
            development.advance(&mut simulation, SimTime(boundary))?;
            simulation.drain_event_log();
        }
        development.assess_pause(&mut simulation)?;
        let edges_long = simulation.network().synapse_count();
        let long_pairs = probes.pairs(simulation.network(), long + SETTLE_US, &pairs)?;
        let long_mixed = probes.mixtures(simulation.network(), long + SETTLE_US, &mixtures)?;
        let long_old_outputs = long_pairs
            .iter()
            .flatten()
            .filter_map(|probe| probe.output)
            .collect();
        let long_symbols = mixed_symbols(
            &before_mixed,
            simulation.network(),
            &mixtures,
            &long_mixed,
            &long_old_outputs,
        );
        let [formed, silent, positive, peak] = development.topology_counts();
        let [_, hidden_count, output_count] = layers.counts();
        let [hidden_cap, motor_cap] = degree_limits(&arm.name);
        let max_edges = hidden_count as usize * hidden_cap + output_count as usize * motor_cap;
        if formed != silent + positive + edges_long || peak > max_edges {
            return Err(error("scaling topology ledger or degree budget violated"));
        }
        let values = [
            pairs.len(),
            mixtures.len(),
            original_symbols.iter().flatten().count(),
            maintained(&original_symbols, &pair_symbols(&short_pairs)),
            short_symbols.iter().flatten().count(),
            maintained(&original_symbols, &pair_symbols(&long_pairs)),
            maintained(&short_symbols, &long_symbols),
            formed,
            silent,
            positive,
            peak,
            edges_short,
            edges_long,
        ];
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(values)
                .map(|(key, value)| (key.into(), value as f64))
                .collect(),
            details: json!({"size":layers.counts(),"pairs":pairs,"mixtures":mixtures,
                "after_pair_training":original,"after_short_gap_pairs":short_pairs,"after_short_gap_mixtures":short_mixed,
                "after_long_gap_pairs":long_pairs,"after_long_gap_mixtures":long_mixed,"short_pair_symbols":pair_symbols(&short_pairs),
                "short_mixture_symbols":short_symbols,"long_mixture_symbols":long_symbols,
                "peak_edge_budget":max_edges,"topology_fingerprint":development.topology_fingerprint()}),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let mut arms = BTreeMap::<&str, Vec<&Value>>::new();
        for record in records {
            let arm = record["job"]["intervention"]
                .as_str()
                .ok_or_else(|| error("missing intervention"))?;
            arms.entry(arm).or_default().push(&record["metrics"]);
        }
        let passing = |long: bool| {
            arms.iter()
                .filter(|(_, group)| {
                    group.iter().all(|metrics| {
                        metrics["learned_pairs"] == metrics["target_pairs"]
                            && metrics["retained_pairs_short"] == metrics["target_pairs"]
                            && metrics["learned_mixtures_short"] == metrics["target_mixtures"]
                            && (!long
                                || (metrics["retained_pairs_long"] == metrics["target_pairs"]
                                    && metrics["retained_mixtures_long"]
                                        == metrics["target_mixtures"]))
                    })
                })
                .map(|(&arm, _)| arm)
                .collect::<Vec<_>>()
        };
        let short = passing(false);
        let long = passing(true);
        Ok(
            json!({"status":"native_scaling","passed":replay && !long.is_empty(),"replay_checked":replay,
            "short_horizon_arms":short,"long_horizon_arms":long}),
        )
    }
}
