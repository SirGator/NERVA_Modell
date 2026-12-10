//! Frozen native recall of uniquely and ambiguously covered inputs.

use std::collections::BTreeSet;

use super::{
    ESTABLISHED_ARM, Layers, Learned, OFFSET_US, ProbeTiming, RecruitmentMatch, ScaledRecruitment,
    WINDOW_US, distinct_union, shuffle,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::core::{NeuronId, Polarity};
use serde::Serialize;
use serde_json::{Value, json};

const ARMS: [&str; 3] = ["single", "disjoint", "unique"];
// The middle edge of the path and one edge of the triangle are acquired early.
const PAIRS: [[usize; 2]; 7] = [[1, 2], [4, 5], [0, 1], [2, 3], [4, 6], [5, 6], [6, 7]];
const METRICS: [&str; 15] = [
    "learned_pairs",
    "full_paths",
    "overlap_target",
    "overlap_hits",
    "bridge_target",
    "bridge_hits",
    "ambiguous_target",
    "ambiguous_silent",
    "uncovered_target",
    "uncovered_silent",
    "isolated_a",
    "isolated_b",
    "combined",
    "combined_exact",
    "scalar_sum_error",
];

pub struct RecruitedOverlappingRecombination;

fn probe_arm(state: &mut Learned, arm: &str) {
    for pool in &mut state.pools {
        match arm {
            "unique" => pool.match_rule = RecruitmentMatch::UniquePoolCover,
            "disjoint" => pool.match_rule = RecruitmentMatch::RecombinedPoolCovered,
            _ => {}
        }
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
enum Kind {
    Overlap,
    RedundantBridge,
    Ambiguous,
    Uncovered,
}

#[derive(Serialize)]
struct Query {
    input: Vec<u64>,
    kind: Kind,
    irredundant_covers: Vec<Vec<usize>>,
    expected: Option<Vec<u64>>,
    actual: Vec<u64>,
}

// Deliberately use exhaustive enumeration for the 7-pattern reference family.
fn covers(pairs: &[[u64; 2]], cue: &[u64]) -> Vec<Vec<usize>> {
    let eligible = pairs
        .iter()
        .enumerate()
        .filter_map(|(id, pair)| pair.iter().all(|source| cue.contains(source)).then_some(id))
        .collect::<Vec<_>>();
    let mut minimal = Vec::new();
    for bits in 1_usize..1 << eligible.len() {
        let subset = eligible
            .iter()
            .copied()
            .enumerate()
            .filter_map(|(bit, id)| (bits & (1 << bit) != 0).then_some(id))
            .collect::<Vec<_>>();
        let observes = |source, ignored| {
            subset
                .iter()
                .any(|&id| Some(id) != ignored && pairs[id].contains(&source))
        };
        if cue.iter().all(|&source| observes(source, None))
            && subset
                .iter()
                .all(|&id| cue.iter().any(|&source| !observes(source, Some(id))))
        {
            minimal.push(subset);
        }
    }
    minimal
}

fn native_motifs(inputs: u64, seed: u64) -> (Vec<[u64; 8]>, Vec<[u64; 2]>) {
    let mut sources = (0..inputs).collect::<Vec<_>>();
    shuffle(&mut sources, &mut (seed ^ 0xD389_5137_2347_996D));
    let motifs = sources
        .chunks_exact(8)
        .map(|chunk| <[u64; 8]>::try_from(chunk).expect("eight source coordinates"))
        .collect::<Vec<_>>();
    let patterns = motifs
        .iter()
        .flat_map(|motif| PAIRS.map(|[a, b]| [motif[a], motif[b]]))
        .collect();
    (motifs, patterns)
}

pub(super) fn support(network: &super::Network, cell: u64) -> BTreeSet<u64> {
    network
        .incoming_synapse_ids(NeuronId(cell))
        .iter()
        .filter_map(|&id| network.synapse(id))
        .filter(|edge| {
            edge.is_enabled()
                && edge.weight().get() > 0.0
                && network
                    .neuron(edge.pre())
                    .is_some_and(|source| source.polarity() == Polarity::Excitatory)
        })
        .map(|edge| edge.pre().0)
        .collect()
}

fn queries(
    motif: &[u64; 8],
    pairs: &[[u64; 2]],
    motors: &[Option<u64>],
    learned: &Learned,
) -> Result<Vec<Query>> {
    let triples = (0..8).flat_map(|a| {
        (a + 1..8).flat_map(move |b| (b + 1..8).map(move |c| vec![motif[a], motif[b], motif[c]]))
    });
    let extended = triples.chain([motif[..4].to_vec(), motif[4..].to_vec()]);
    let mut queries = Vec::new();
    for cue in extended {
        let cover = covers(pairs, &cue);
        let (kind, expected) = match cover.as_slice() {
            [] => (Kind::Uncovered, None),
            [selected] => {
                let kind = if cue.len() == 3 {
                    Kind::Overlap
                } else {
                    Kind::RedundantBridge
                };
                let expected = selected
                    .iter()
                    .map(|&id| motors[id])
                    .collect::<Option<BTreeSet<_>>>()
                    .map(|outputs| outputs.into_iter().collect());
                (kind, expected)
            }
            _ => (Kind::Ambiguous, None),
        };
        let reversed = cue.iter().rev().copied().collect();
        for input in [cue, reversed] {
            let actual = learned.outputs(&input)?;
            queries.push(Query {
                input,
                kind,
                expected: expected.clone(),
                actual,
                irredundant_covers: cover.clone(),
            });
        }
    }
    Ok(queries)
}

impl Scenario for RecruitedOverlappingRecombination {
    type Config = u64;

    fn name(&self) -> &'static str {
        "recruited_native_overlapping_recombination"
    }

    fn default_config(&self) -> u64 {
        8
    }

    fn set_parameter(&self, config: &mut u64, key: &str, value: &Value) -> Result<()> {
        ScaledRecruitment.set_parameter(config, key, value)
    }

    fn validate(&self, config: &u64) -> Result<()> {
        if !(8..=64).contains(config) || !config.is_multiple_of(8) {
            return Err(error(
                "overlapping recombination requires 8..=64 inputs in groups of eight",
            ));
        }
        Ok(())
    }

    fn snapshot(&self, inputs: &u64, seed: u64, arm: &Intervention) -> Value {
        let mut snapshot = ScaledRecruitment.snapshot(
            inputs,
            seed,
            &Intervention {
                name: ESTABLISHED_ARM.into(),
            },
        );
        snapshot["protocol"] = json!("NERVA-Recruited-Overlapping-Recombination/1");
        snapshot
            .as_object_mut()
            .unwrap()
            .remove("revisit_old_pairs_in_mixture_phase");
        snapshot["pattern_construction"] = json!("eight_source_chain_and_triangle_with_tail");
        snapshot["cover"] = json!({
            "arm":arm.name, "pairs":PAIRS,"early_patterns":[0,1], "held_out":"all_triplets_and_the_two_component_quartets",
            "timing_offset_us":OFFSET_US, "training_arm":"single_for_all_runs", "retuning_only_in_frozen_probe": true,
        });
        snapshot
    }

    fn interventions(&self) -> Vec<Intervention> {
        ARMS.into_iter()
            .map(|name| Intervention { name: name.into() })
            .collect()
    }

    fn metric_names(&self) -> Vec<&'static str> {
        METRICS.to_vec()
    }

    fn run(&self, inputs: &u64, seed: u64, arm: &Intervention) -> Result<TrialMetrics> {
        self.validate(inputs)?;
        if !ARMS.contains(&arm.name.as_str()) {
            return Err(error("unknown overlapping recombination intervention"));
        }
        let layers = Layers { inputs: *inputs };
        let (motifs, patterns) = native_motifs(*inputs, seed);
        let early = patterns
            .chunks_exact(PAIRS.len())
            .flat_map(|group| [group[0], group[1]])
            .collect::<Vec<_>>();
        let mut learned = Learned::new(layers, seed, "strict_single", &[&early, &patterns])?;
        let timing = ProbeTiming {
            pools: &learned.pools,
            window_us: WINDOW_US,
            mixed_offset_us: OFFSET_US,
        };
        let observations = super::super::Probes { layers, timing }.mixtures(
            &learned.network,
            learned.at,
            &patterns,
        )?;
        let grounded = observations
            .into_iter()
            .zip(&patterns)
            .map(|([forward, reverse], &pair)| {
                let (hidden, motor) = forward.hidden.zip(forward.output)?;
                (forward == reverse
                    && support(&learned.network, hidden) == BTreeSet::from(pair)
                    && support(&learned.network, motor) == BTreeSet::from([hidden]))
                .then_some(motor)
            })
            .collect::<Vec<_>>();
        let prototypes = super::super::unique_symbols(grounded);
        let native_support_counts = [layers.processing(), layers.motor()].map(|cells| {
            cells
                .filter(|&cell| !support(&learned.network, cell).is_empty())
                .count()
        });
        probe_arm(&mut learned, &arm.name);
        let individual = patterns
            .iter()
            .map(|cue| learned.outputs(cue))
            .collect::<Result<Vec<_>>>()?;
        let full_paths = prototypes
            .iter()
            .zip(&individual)
            .filter(|(motor, observed)| {
                observed.as_slice().first() == motor.as_ref() && observed.len() == 1
            })
            .count();

        let mut results = Vec::new();
        for ((motif, pairs), outputs) in motifs
            .iter()
            .zip(patterns.chunks_exact(PAIRS.len()))
            .zip(prototypes.chunks_exact(PAIRS.len()))
        {
            results.extend(queries(motif, pairs, outputs, &learned)?);
        }
        let motif = motifs[0];
        let first = [[motif[0], motif[1]]];
        let second = [[motif[1], motif[2]]];
        let [mut left, mut right, mut joint] = [
            Learned::new(layers, seed, "strict_single", &[&first])?,
            Learned::new(layers, seed, "strict_single", &[&second])?,
            Learned::new(layers, seed, "strict_single", &[&first, &second])?,
        ];
        for state in [&mut left, &mut right, &mut joint] {
            probe_arm(state, &arm.name);
        }
        let cue = [motif[1], motif[0], motif[2]];
        let a = left.outputs(&cue)?;
        let b = right.outputs(&cue)?;
        let ab = joint.outputs(&cue)?;
        let expected = distinct_union(&joint.outputs(&first[0])?, &joint.outputs(&second[0])?);
        let count = |kind, check: fn(&Query) -> bool| {
            results
                .iter()
                .filter(|row| row.kind == kind && check(row))
                .count()
        };
        let hits = |row: &Query| row.expected.as_ref() == Some(&row.actual);
        let silent = |row: &Query| row.actual.is_empty();
        let metrics = [
            patterns.len(),
            full_paths,
            count(Kind::Overlap, |_| true),
            count(Kind::Overlap, hits),
            count(Kind::RedundantBridge, |_| true),
            count(Kind::RedundantBridge, hits),
            count(Kind::Ambiguous, |_| true),
            count(Kind::Ambiguous, silent),
            count(Kind::Uncovered, |_| true),
            count(Kind::Uncovered, silent),
            a.len(),
            b.len(),
            ab.len(),
            usize::from(expected.as_ref().is_some_and(|ids| ab == ids)),
            ab.len().abs_diff(a.len() + b.len()),
        ];
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(metrics)
                .map(|(key, value)| (key.into(), value as f64))
                .collect(),
            details: json!({"patterns":patterns,"early_patterns":early,"prototypes":prototypes,"individual":individual,
                "native_support_counts":native_support_counts,
                "network_fingerprint":crate::fingerprint_debug(&learned.network),"queries":results,
                "shared_history":{"probe":cue,"a":a,"b":b,"combined":ab,"expected":expected,
                    "private_source_mass_a":left.memory_mass(motif[0]),
                    "private_source_mass_b":right.memory_mass(motif[2]),
                    "unexposed_source_mass_a":left.memory_mass(motif[2]),
                    "unexposed_source_mass_b":right.memory_mass(motif[0])}}),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let all = |arm: &str, check: fn(&Value) -> bool| {
            let mut rows = records
                .iter()
                .filter(|row| row["job"]["intervention"] == arm)
                .peekable();
            rows.peek().is_some() && rows.all(|row| check(&row["metrics"]))
        };
        let grounded = !records.is_empty()
            && records.iter().all(|row| {
                let m = &row["metrics"];
                let history = &row["details"]["shared_history"];
                m["learned_pairs"] == m["full_paths"]
                    && row["details"]["native_support_counts"]
                        .as_array()
                        .is_some_and(|counts| {
                            counts
                                .iter()
                                .all(|count| count.as_f64() == m["learned_pairs"].as_f64())
                        })
                    && m["uncovered_target"] == m["uncovered_silent"]
                    && m["isolated_a"].as_f64() == Some(1.0)
                    && m["isolated_b"].as_f64() == Some(1.0)
                    && ["private_source_mass_a", "private_source_mass_b"]
                        .into_iter()
                        .all(|k| history[k].as_f64().is_some_and(|value| value >= 0.5))
                    && ["unexposed_source_mass_a", "unexposed_source_mass_b"]
                        .into_iter()
                        .all(|k| history[k].as_f64() == Some(0.0))
            });
        let unique = all("unique", |m| {
            m["overlap_target"] == m["overlap_hits"]
                && m["bridge_target"] == m["bridge_hits"]
                && m["ambiguous_target"] == m["ambiguous_silent"]
                && m["combined_exact"].as_f64() == Some(1.0)
                && m["scalar_sum_error"].as_f64() == Some(0.0)
        });
        let controls = all("single", |m| {
            ["overlap_hits", "bridge_hits", "combined"]
                .into_iter()
                .all(|k| m[k].as_f64() == Some(0.0))
        }) && all("disjoint", |m| {
            ["overlap_hits", "bridge_hits", "combined"]
                .into_iter()
                .all(|k| m[k].as_f64() == Some(0.0))
                && m["ambiguous_silent"]
                    .as_f64()
                    .zip(m["ambiguous_target"].as_f64())
                    .is_some_and(|(silent, total)| silent < total)
        });
        let matched = records
            .iter()
            .filter(|row| row["job"]["intervention"] != "single")
            .all(|row| {
                records.iter().any(|baseline| {
                    baseline["job"]["intervention"] == "single"
                        && baseline["job"]["seed"] == row["job"]["seed"]
                        && baseline["job"]["variant"] == row["job"]["variant"]
                        && baseline["details"]["network_fingerprint"]
                            == row["details"]["network_fingerprint"]
                        && baseline["details"]["individual"] == row["details"]["individual"]
                })
            });
        Ok(
            json!({"status":self.name(),"passed":replay && grounded && unique && controls && matched,
            "replay_checked":replay,"established_paths":grounded,"unique_covers":unique,
            "single_and_greedy_controls":controls,"matched_training":matched}),
        )
    }
}
