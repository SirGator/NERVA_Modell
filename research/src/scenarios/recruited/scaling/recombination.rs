//! Native superposition of independently acquired, disjoint cue pairs.

use super::super::development::start_configured;
use super::{
    ESTABLISHED_ARM, Layers, Network, ProbeTiming, SETTLE_US, ScaledRecruitment, Timing, WINDOW_US,
    chain_patterns, cold::Schedule, generalization::motor_outputs, shuffle,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::{
    core::NeuronId,
    runtime::{RecruitmentMatch, RecruitmentPool},
};
use serde::Serialize;
use serde_json::{Value, json};

const ARMS: [&str; 4] = [
    "strict_single",
    "processing_only",
    "recombined",
    "recombined_at_probe",
];
const OFFSET_US: u64 = 37;
const METRICS: [&str; 15] = [
    "trained_classes",
    "distinct_constituents",
    "joint_target",
    "joint_exact",
    "joint_silent",
    "joint_single_component",
    "uncovered_target",
    "uncovered_silent",
    "a_only_count",
    "b_only_count",
    "ab_count",
    "ab_exact",
    "a_memory_mass",
    "b_memory_mass",
    "scalar_sum_error",
];

mod contextual;
mod overlapping;
pub use contextual::{
    RecruitedConflictingFeedback, RecruitedContextualRecombination,
    RecruitedContinualRecombination, RecruitedExclusiveRelay, RecruitedLearnedRelay,
    RecruitedRelayCycle, RecruitedRelayExchange, RecruitedRelayFeedback,
    RecruitedSaturatedRecombination, RecruitedSharedSlotCycle,
};
pub use overlapping::RecruitedOverlappingRecombination;

pub struct RecruitedRecombination;

fn configure(pools: &mut [RecruitmentPool], hidden_union: bool, output_union: bool) {
    for pool in pools {
        if pool.minimum_sources == 2 {
            pool.match_rule = if hidden_union {
                RecruitmentMatch::RecombinedPoolCovered
            } else {
                RecruitmentMatch::EstablishedPoolCovered
            };
        } else if output_union {
            pool.match_rule = RecruitmentMatch::RecombinedPoolCovered;
        }
    }
}

struct Learned {
    network: Network,
    pools: Vec<RecruitmentPool>,
    layers: Layers,
    at: u64,
}

impl Learned {
    fn new(layers: Layers, seed: u64, arm: &str, blocks: &[&[[u64; 2]]]) -> Result<Self> {
        let (mut simulation, mut pools, mut development) =
            start_configured(layers, seed, ESTABLISHED_ARM, |rule, pools| {
                configure(
                    pools,
                    matches!(arm, "processing_only" | "recombined"),
                    arm == "recombined",
                );
                Ok(rule)
            })?;
        let mut schedule = Schedule::new(seed, seed ^ 0xD5B4_8703_67C2_C93D);
        for &block in blocks {
            schedule.present(
                &mut simulation,
                &mut development,
                block,
                Timing::Inside,
                true,
            )?;
        }
        if arm == "recombined_at_probe" {
            configure(&mut pools, true, true);
        }
        Ok(Self {
            network: simulation.into_parts().0,
            pools,
            layers,
            at: schedule.time + SETTLE_US,
        })
    }

    fn outputs(&self, cue: &[u64]) -> Result<Vec<u64>> {
        let timing = ProbeTiming {
            pools: &self.pools,
            window_us: WINDOW_US,
            mixed_offset_us: OFFSET_US,
        };
        motor_outputs(&self.network, &timing, self.layers, self.at, cue)
    }

    fn memory_mass(&self, input: u64) -> f64 {
        self.network
            .outgoing_synapse_ids(NeuronId(input))
            .iter()
            .filter_map(|&id| self.network.synapse(id))
            .filter(|edge| edge.is_enabled() && self.layers.processing().contains(&edge.post().0))
            .map(|edge| f64::from(edge.weight().get()))
            .sum()
    }
}

fn distinct_union(first: &[u64], second: &[u64]) -> Option<[u64; 2]> {
    match (first, second) {
        ([a], [b]) if a != b => {
            let mut ids = [*a, *b];
            ids.sort_unstable();
            Some(ids)
        }
        _ => None,
    }
}

#[derive(Serialize)]
struct Combination {
    input: [u64; 4],
    expected: Option<[u64; 2]>,
    actual: Vec<u64>,
    with_uncovered_source: Vec<u64>,
}

impl Scenario for RecruitedRecombination {
    type Config = u64;

    fn name(&self) -> &'static str {
        "recruited_native_recombination"
    }

    fn default_config(&self) -> u64 {
        ScaledRecruitment.default_config()
    }

    fn set_parameter(&self, config: &mut u64, key: &str, value: &Value) -> Result<()> {
        ScaledRecruitment.set_parameter(config, key, value)
    }

    fn validate(&self, config: &u64) -> Result<()> {
        ScaledRecruitment.validate(config)
    }

    fn snapshot(&self, inputs: &u64, seed: u64, arm: &Intervention) -> Value {
        let mut snapshot = ScaledRecruitment.snapshot(
            inputs,
            seed,
            &Intervention {
                name: ESTABLISHED_ARM.into(),
            },
        );
        snapshot["protocol"] = json!("NERVA-Recruited-Recombination/1");
        snapshot
            .as_object_mut()
            .unwrap()
            .remove("revisit_old_pairs_in_mixture_phase");
        snapshot["pattern_construction"] = json!("disjoint_pairs_only");
        snapshot["recombination"] = json!({
            "intervention":arm.name,
            "main_exposure":"all_pairs_shuffled_no_joint_patterns",
            "joint_probe":"all_two_distinct_pairs_two_interleaved_orders",
            "uncovered_probe":"one_complete_pair_and_one_sensor_from_other_pair",
            "offset_us":OFFSET_US,
            "history_probe":"a_only_b_only_and_then_a_followed_by_b_with_same_probe",
            "assumed_minimum_memory_mass":0.5,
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
            return Err(error("unknown recombination intervention"));
        }
        let layers = Layers { inputs: *inputs };
        let (mut cues, _) = chain_patterns(*inputs);
        shuffle(&mut cues, &mut (seed ^ 0x60F4_7952_20DD_57A1));
        let learned = Learned::new(layers, seed, &arm.name, &[&cues])?;
        let prototypes = cues
            .iter()
            .map(|cue| learned.outputs(cue))
            .collect::<Result<Vec<_>>>()?;
        let distinct = super::unique_symbols(
            prototypes
                .iter()
                .map(|motors| match motors.as_slice() {
                    [id] => Some(*id),
                    _ => None,
                })
                .collect(),
        )
        .iter()
        .flatten()
        .count();
        let mut combinations = Vec::new();
        for i in 0..cues.len() {
            for j in i + 1..cues.len() {
                let [a, b] = cues[i];
                let [c, d] = cues[j];
                let expected = distinct_union(&prototypes[i], &prototypes[j]);
                for (input, uncovered) in [([a, c, b, d], [a, c, b]), ([d, b, c, a], [d, b, c])] {
                    combinations.push(Combination {
                        input,
                        expected,
                        actual: learned.outputs(&input)?,
                        with_uncovered_source: learned.outputs(&uncovered)?,
                    });
                }
            }
        }
        let [a, b] = cues[0];
        let [c, d] = cues[1];
        let env_a = &cues[..1];
        let env_b = &cues[1..2];
        let a_only = Learned::new(layers, seed, &arm.name, &[env_a])?;
        let b_only = Learned::new(layers, seed, &arm.name, &[env_b])?;
        let both = Learned::new(layers, seed, &arm.name, &[env_a, env_b])?;
        let same_probe = [a, c, b, d];
        let only_a = a_only.outputs(&same_probe)?;
        let only_b = b_only.outputs(&same_probe)?;
        let after_both = both.outputs(&same_probe)?;
        let expected_both = distinct_union(
            &both.outputs(env_a[0].as_slice())?,
            &both.outputs(env_b[0].as_slice())?,
        );
        let counts = [
            cues.len(),
            distinct,
            combinations.len(),
            combinations
                .iter()
                .filter(|x| x.expected.is_some_and(|expected| x.actual == expected))
                .count(),
            combinations.iter().filter(|x| x.actual.is_empty()).count(),
            combinations
                .iter()
                .filter(|x| match (x.actual.as_slice(), x.expected) {
                    ([single], Some(expected)) => expected.contains(single),
                    _ => false,
                })
                .count(),
            combinations.len(),
            combinations
                .iter()
                .filter(|x| x.with_uncovered_source.is_empty())
                .count(),
            only_a.len(),
            only_b.len(),
            after_both.len(),
            usize::from(expected_both.is_some_and(|expected| after_both == expected)),
        ];
        let values = counts.into_iter().map(|count| count as f64).chain([
            a_only.memory_mass(a),
            b_only.memory_mass(c),
            after_both.len().abs_diff(only_a.len() + only_b.len()) as f64,
        ]);
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(values)
                .map(|(key, value)| (key.into(), value))
                .collect(),
            details: json!({"training_order":cues,"prototypes":prototypes,"joint_trials":combinations,
                "training_state_fingerprint":crate::fingerprint_debug(&learned.network),
                "matched_history":{"probe":same_probe,"a_only":only_a,"b_only":only_b,
                "ab":after_both,"expected_ab":expected_both,
                "a_only_cross_memory":a_only.memory_mass(c),"b_only_cross_memory":b_only.memory_mass(a)}}),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let all = |arm: &str, test: fn(&Value) -> bool| {
            let mut rows = records
                .iter()
                .filter(|row| row["job"]["intervention"] == arm)
                .peekable();
            rows.peek().is_some() && rows.all(|row| test(&row["metrics"]))
        };
        let ground = !records.is_empty()
            && records.iter().all(|row| {
                let m = &row["metrics"];
                m["distinct_constituents"] == m["trained_classes"]
                    && m["uncovered_silent"] == m["uncovered_target"]
                    && m["a_only_count"].as_f64() == Some(1.0)
                    && m["b_only_count"].as_f64() == Some(1.0)
                    && ["a_memory_mass", "b_memory_mass"]
                        .iter()
                        .all(|key| m[key].as_f64().is_some_and(|v| v >= 0.5))
                    && row["details"]["matched_history"]["a_only_cross_memory"].as_f64()
                        == Some(0.0)
                    && row["details"]["matched_history"]["b_only_cross_memory"].as_f64()
                        == Some(0.0)
            });
        let union = |m: &Value| {
            m["joint_exact"] == m["joint_target"]
                && m["ab_exact"].as_f64() == Some(1.0)
                && m["scalar_sum_error"].as_f64() == Some(0.0)
        };
        let recombined = all("recombined", union) && all("recombined_at_probe", union);
        let controls = all("strict_single", |m| m["joint_silent"] == m["joint_target"])
            && all("processing_only", |m| {
                m["joint_single_component"] == m["joint_target"]
            });
        let paired_state = records
            .iter()
            .filter(|row| row["job"]["intervention"] == "recombined_at_probe")
            .all(|probe| {
                records.iter().any(|base| {
                    base["job"]["intervention"] == "strict_single"
                        && base["job"]["variant"] == probe["job"]["variant"]
                        && base["job"]["seed"] == probe["job"]["seed"]
                        && base["details"]["training_state_fingerprint"]
                            == probe["details"]["training_state_fingerprint"]
                        && base["details"]["prototypes"] == probe["details"]["prototypes"]
                })
            });
        Ok(
            json!({"status":"recruited_native_recombination","passed":replay && ground && recombined && controls && paired_state,
            "replay_checked":replay,"established_constituents":ground,"native_union_and_scalar_sum":recombined,
            "matched_probe_training":paired_state,"single_winner_controls":controls}),
        )
    }
}
