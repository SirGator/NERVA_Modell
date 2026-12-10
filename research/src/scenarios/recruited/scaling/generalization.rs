//! Held-out timing and partial-cue transfer on a native frozen motor readout.

use super::super::development::start_configured;
use super::cold::{Schedule, readout};
use super::{
    ESTABLISHED_ARM, Layers, Network, ProbeTiming, Probes, SETTLE_US, ScaledRecruitment, Timing,
    WINDOW_US, chain_patterns, run_probe, shuffle,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::runtime::{ObservationEvent, RecruitmentMatch, RecruitmentPool};
use serde::Serialize;
use serde_json::{Value, json};
use std::collections::BTreeSet;

const ARMS: [&str; 5] = [
    "paired",
    "pool_coverage",
    "coverage_at_probe",
    "frozen",
    "separated",
];
const LEARNED_OFFSET_US: u64 = WINDOW_US;
const HELD_OUT_INSIDE_US: [u64; 6] = [0, 37, 73, 123, 173, 199];
const HELD_OUT_OUTSIDE_US: [u64; 3] = [201, 240, 400];
const NOVEL_OFFSET_US: u64 = 73;
const REQUIRED_MARGIN: usize = 2;
const METRICS: [&str; 15] = [
    "trained_classes",
    "grounded_classes",
    "held_out_target",
    "held_out_matches",
    "outside_target",
    "outside_matches",
    "unique_partial_target",
    "unique_partial_matches",
    "ambiguous_partial_target",
    "ambiguous_partial_aliases",
    "novel_pair_target",
    "novel_pair_aliases",
    "novel_pair_any_output",
    "held_out_any_output",
    "training_formed_edges",
];

pub struct RecruitedGeneralization;

fn require_pool_coverage(pools: &mut [RecruitmentPool], layers: Layers) {
    for pool in pools {
        if pool
            .members
            .iter()
            .all(|member| layers.processing().contains(&member.0))
        {
            pool.match_rule = RecruitmentMatch::EstablishedPoolCovered;
        }
    }
}

pub(super) fn motor_outputs(
    network: &Network,
    timing: &ProbeTiming<'_>,
    layers: Layers,
    at: u64,
    cue: &[u64],
) -> Result<Vec<u64>> {
    let evaluation = run_probe(network, timing, at, cue)?;
    if evaluation.has_pending_non_homeostasis_events() {
        return Err(error("generalization probe did not settle"));
    }
    let outputs = evaluation
        .event_log()
        .iter()
        .filter_map(|event| {
            let ObservationEvent::SpikeEmitted(spike) = event else {
                return None;
            };
            layers
                .motor()
                .contains(&spike.neuron_id.0)
                .then_some(spike.neuron_id.0)
        })
        .collect::<BTreeSet<_>>();
    Ok(outputs.into_iter().collect())
}

fn exact_alias(outputs: &[u64], prototypes: &[Option<u64>]) -> bool {
    matches!(outputs, [id] if prototypes.contains(&Some(*id)))
}

fn hamming_to_symbol(outputs: &[u64], symbol: u64) -> usize {
    outputs.len() + 1 - 2 * usize::from(outputs.contains(&symbol))
}

fn margin_match(outputs: &[u64], symbol: Option<u64>, prototypes: &[Option<u64>]) -> bool {
    let Some(symbol) = symbol else { return false };
    if outputs != [symbol] {
        return false;
    }
    let rival_distance = prototypes
        .iter()
        .flatten()
        .copied()
        .filter(|&rival| rival != symbol)
        .map(|rival| hamming_to_symbol(outputs, rival))
        .min();
    rival_distance
        .is_some_and(|distance| hamming_to_symbol(outputs, symbol) + REQUIRED_MARGIN <= distance)
}

#[derive(Serialize)]
struct PairProbe {
    cue: [u64; 2],
    offset_us: u64,
    motors: [Vec<u64>; 2],
}

struct TestContext<'a> {
    network: &'a Network,
    pools: &'a [RecruitmentPool],
    layers: Layers,
    at: u64,
}

impl TestContext<'_> {
    fn outputs(&self, cue: &[u64], offset: u64) -> Result<Vec<u64>> {
        let timing = ProbeTiming {
            pools: self.pools,
            window_us: WINDOW_US,
            mixed_offset_us: offset,
        };
        motor_outputs(self.network, &timing, self.layers, self.at, cue)
    }

    fn pairs(&self, cues: &[[u64; 2]], offsets: &[u64]) -> Result<Vec<PairProbe>> {
        let mut probes = Vec::new();
        for &offset_us in offsets {
            for &[a, b] in cues {
                probes.push(PairProbe {
                    cue: [a, b],
                    offset_us,
                    motors: [
                        self.outputs(&[a, b], offset_us)?,
                        self.outputs(&[b, a], offset_us)?,
                    ],
                });
            }
        }
        Ok(probes)
    }
}

#[derive(Serialize)]
struct PartialProbe {
    sensor: u64,
    trained_classes: Vec<usize>,
    motors: Vec<u64>,
}

impl Scenario for RecruitedGeneralization {
    type Config = u64;

    fn name(&self) -> &'static str {
        "recruited_native_generalization"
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
        snapshot["protocol"] = json!("NERVA-Recruited-Generalization/1");
        snapshot["plasticity_enabled"] = json!(arm.name != "frozen");
        snapshot["presentation_order"] = json!("reshuffle_all_patterns_each_cycle");
        snapshot
            .as_object_mut()
            .unwrap()
            .remove("revisit_old_pairs_in_mixture_phase");
        if arm.name == "separated" {
            snapshot["training_timing"] = json!([SETTLE_US]);
        }
        snapshot["generalization"] = json!({
            "prototype_offset_us": LEARNED_OFFSET_US, "held_out_inside_us": HELD_OUT_INSIDE_US,
            "held_out_outside_us": HELD_OUT_OUTSIDE_US, "novel_pair_offset_us": NOVEL_OFFSET_US,
            "partial_probes": "each_sensor_with_all_its_trained_parents",
            "novel_pairs": "all_untrained_distinct_sensor_pairs",
            "both_pair_orders": true,
            "required_hamming_margin": REQUIRED_MARGIN,
            "pool_coverage_training": arm.name == "pool_coverage",
            "pool_coverage_probe": matches!(arm.name.as_str(), "pool_coverage" | "coverage_at_probe"),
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
            return Err(error("unknown recruited generalization intervention"));
        }
        let layers = Layers { inputs: *inputs };
        let (pairs, mixtures) = chain_patterns(*inputs);
        let mut trained = pairs.into_iter().chain(mixtures).collect::<Vec<_>>();
        let mut order_rng = seed ^ 0xD5B4_8703_67C2_C93D;
        shuffle(&mut trained, &mut order_rng);
        let (mut simulation, mut pools, mut development) =
            start_configured(layers, seed, ESTABLISHED_ARM, |rule, pools| {
                if arm.name == "pool_coverage" {
                    require_pool_coverage(pools, layers);
                }
                Ok(rule)
            })?;
        simulation.set_learning_enabled(arm.name != "frozen");
        let timing = if arm.name == "separated" {
            Timing::Separated
        } else {
            Timing::Inside
        };
        let mut schedule = Schedule::new(seed, order_rng);
        schedule.present(&mut simulation, &mut development, &trained, timing, true)?;
        if arm.name == "coverage_at_probe" {
            require_pool_coverage(&mut pools, layers);
        }
        let atlas = TestContext {
            network: simulation.network(),
            pools: &pools,
            layers,
            at: schedule.time + SETTLE_US,
        };
        let prototypes = readout(
            &Probes {
                layers,
                timing: ProbeTiming {
                    pools: &pools,
                    window_us: WINDOW_US,
                    mixed_offset_us: LEARNED_OFFSET_US,
                },
            },
            atlas.network,
            atlas.at,
            &trained,
        )?
        .symbols;
        let inside = atlas.pairs(&trained, &HELD_OUT_INSIDE_US)?;
        let outside = atlas.pairs(&trained, &HELD_OUT_OUTSIDE_US)?;
        let training_pairs = trained.iter().copied().collect::<BTreeSet<_>>();
        let novel_cues = layers
            .sensory()
            .flat_map(|a| ((a + 1)..*inputs).map(move |b| [a, b]))
            .filter(|cue| !training_pairs.contains(cue))
            .collect::<Vec<_>>();
        let novel = atlas.pairs(&novel_cues, &[NOVEL_OFFSET_US])?;
        let partial = layers
            .sensory()
            .map(|sensor| {
                Ok(PartialProbe {
                    sensor,
                    trained_classes: trained
                        .iter()
                        .enumerate()
                        .filter(|(_, pair)| pair.contains(&sensor))
                        .map(|(index, _)| index)
                        .collect(),
                    motors: atlas.outputs(&[sensor], 0)?,
                })
            })
            .collect::<Result<Vec<_>>>()?;
        let matched = |measured: &[PairProbe]| {
            measured
                .iter()
                .zip(prototypes.iter().cycle())
                .flat_map(|(probe, &symbol)| {
                    probe.motors.iter().map(move |outputs| (outputs, symbol))
                })
                .filter(|(outputs, symbol)| margin_match(outputs, *symbol, &prototypes))
                .count()
        };
        let unique = partial
            .iter()
            .filter(|probe| probe.trained_classes.len() == 1);
        let ambiguous = partial
            .iter()
            .filter(|probe| probe.trained_classes.len() > 1);
        let values = [
            trained.len(),
            prototypes.iter().flatten().count(),
            2 * inside.len(),
            matched(&inside),
            2 * outside.len(),
            matched(&outside),
            unique.clone().count(),
            unique
                .filter(|probe| {
                    margin_match(
                        &probe.motors,
                        prototypes[probe.trained_classes[0]],
                        &prototypes,
                    )
                })
                .count(),
            ambiguous.clone().count(),
            ambiguous
                .filter(|probe| exact_alias(&probe.motors, &prototypes))
                .count(),
            2 * novel.len(),
            novel
                .iter()
                .flat_map(|probe| &probe.motors)
                .filter(|outputs| exact_alias(outputs, &prototypes))
                .count(),
            novel
                .iter()
                .flat_map(|probe| &probe.motors)
                .filter(|outputs| !outputs.is_empty())
                .count(),
            inside
                .iter()
                .flat_map(|probe| &probe.motors)
                .filter(|outputs| !outputs.is_empty())
                .count(),
            development.topology_counts()[0],
        ];
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(values)
                .map(|(key, value)| (key.into(), value as f64))
                .collect(),
            details: json!({"training_order":trained,"prototypes":prototypes,
                "held_out_inside":inside,"held_out_outside":outside,
                "partial":partial,"novel_pairs":novel,
                "training_state_fingerprint":crate::fingerprint_debug(atlas.network),
                "topology_fingerprint":development.topology_fingerprint()}),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let all = |arm: &str, test: fn(&Value) -> bool| {
            let mut matching = records
                .iter()
                .filter(|row| row["job"]["intervention"] == arm)
                .peekable();
            matching.peek().is_some() && matching.all(|row| test(&row["metrics"]))
        };
        let transfers = |m: &Value| {
            m["grounded_classes"] == m["trained_classes"]
                && m["held_out_matches"] == m["held_out_target"]
                && m["unique_partial_matches"] == m["unique_partial_target"]
        };
        let generalizes = all("paired", transfers)
            && all("pool_coverage", transfers)
            && all("coverage_at_probe", transfers);
        let rejects = |m: &Value| m["novel_pair_any_output"].as_f64() == Some(0.0);
        let selective = all("pool_coverage", rejects) && all("coverage_at_probe", rejects);
        let equal_training = records
            .iter()
            .filter(|record| record["job"]["intervention"] == "coverage_at_probe")
            .all(|record| {
                records.iter().any(|baseline| {
                    baseline["job"]["intervention"] == "paired"
                        && baseline["job"]["seed"] == record["job"]["seed"]
                        && baseline["job"]["variant"] == record["job"]["variant"]
                        && baseline["details"]["training_state_fingerprint"]
                            == record["details"]["training_state_fingerprint"]
                })
            });
        let controls = all("frozen", |m| {
            m["grounded_classes"].as_f64() == Some(0.0)
                && m["held_out_matches"].as_f64() == Some(0.0)
        }) && all("separated", |m| {
            m["held_out_any_output"].as_f64() == Some(0.0)
        });
        Ok(
            json!({"status":"recruited_native_generalization","passed":replay && generalizes && selective && controls && equal_training,
          "replay_checked":replay,"held_out_and_partial_complete":generalizes,
              "covered_novel_pairs_rejected":selective,"controls_without_learned_transfer":controls,
              "probe_control_training_matched":equal_training}),
        )
    }
}
