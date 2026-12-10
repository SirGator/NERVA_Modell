//! Native acquisition from a mixture of overlapping cues, starting empty.

use super::super::development::Development;
use super::{
    ESTABLISHED_ARM, FRAME_US, LONG_GAP_US, Layers, MAX_ONSET_JITTER_US, Network, ProbeTiming,
    Probes, REPETITIONS, RETENTION_GAP_US, Response, SETTLE_US, SIX_AFFERENT_ARM,
    ScaledRecruitment, Timing, WINDOW_US, chain_patterns, degree_limits, learned_path, maintained,
    mixed_symbols, next, start, unique_symbols,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::{
    core::SimTime,
    learning::{PairStdp, UtilityConsolidationConfig},
    runtime::Simulation,
};
use serde::Serialize;
use serde_json::{Value, json};
use std::collections::BTreeSet;

const ARMS: [&str; 4] = ["established", "fixed_rank", "frozen", "separated"];
const RETENTION_ARMS: [&str; 4] = ["baseline", "uniform_slow", "consolidated", "frozen"];
const LATE_ARMS: [&str; 5] = [
    "baseline",
    "uniform_slow",
    "consolidated",
    "frozen",
    "late_frozen",
];
const WITHHELD: usize = 3;
const LATE_START_US: u64 = 900_000_000;
const LATE_METRICS: [&str; 7] = [
    "late_target_patterns",
    "late_responses_before",
    "late_distinct_before",
    "late_supported_post_gap",
    "late_acquired",
    "old_retained_after_late",
    "old_retained_after_late_gap",
];
const METRICS: [&str; 8] = [
    "target_patterns",
    "learned_patterns",
    "retained_short",
    "retained_long",
    "formed_edges",
    "pruned_silent",
    "pruned_positive",
    "peak_edges",
];

const EXTENDED_GAPS: [(u64, &str); 3] = [
    (360_000_000, "retained_360_s"),
    (600_000_000, "retained_600_s"),
    (LATE_START_US, "retained_900_s"),
];
const CONSOLIDATION: UtilityConsolidationConfig = UtilityConsolidationConfig {
    threshold: 0.35,
    slow_tau_us: 360_000_000.0,
};

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum ColdRecruitment {
    Acquisition,
    Retention,
    LateLearning,
}

impl ColdRecruitment {
    fn arms(self) -> &'static [&'static str] {
        match self {
            Self::Acquisition => &ARMS,
            Self::Retention => &RETENTION_ARMS,
            Self::LateLearning => &LATE_ARMS,
        }
    }

    fn measures_retention(self) -> bool {
        self != Self::Acquisition
    }
}

fn shuffle(patterns: &mut [[u64; 2]], rng: &mut u64) {
    for index in (1..patterns.len()).rev() {
        let swap = (next(rng) % (index as u64 + 1)) as usize;
        patterns.swap(index, swap);
    }
}

fn underlying_arm(arm: &str) -> &str {
    if arm == "fixed_rank" {
        SIX_AFFERENT_ARM
    } else {
        ESTABLISHED_ARM
    }
}

struct Schedule {
    time: u64,
    timing_rng: u64,
    jitter_rng: u64,
    order_rng: u64,
}

impl Schedule {
    fn present(
        &mut self,
        simulation: &mut Simulation<PairStdp>,
        development: &mut Development,
        cues: &[[u64; 2]],
        timing: Timing,
        reshuffle: bool,
    ) -> Result<()> {
        let mut cycle = cues.to_vec();
        for repetition in 0..REPETITIONS {
            if reshuffle && repetition != 0 {
                shuffle(&mut cycle, &mut self.order_rng);
            }
            for &pair in &cycle {
                let onset = self.time + next(&mut self.jitter_rng) % (MAX_ONSET_JITTER_US + 1);
                development.present(
                    simulation,
                    onset,
                    pair,
                    timing,
                    repetition,
                    &mut self.timing_rng,
                )?;
                simulation.drain_event_log();
                self.time += FRAME_US;
            }
        }
        Ok(())
    }
}

#[derive(Serialize)]
struct Readout {
    responses: Vec<[Response; 2]>,
    symbols: Vec<Option<u64>>,
}

fn readout(
    probes: &Probes<'_>,
    network: &Network,
    at: u64,
    patterns: &[[u64; 2]],
) -> Result<Readout> {
    let responses = probes.mixtures(network, at, patterns)?;
    let symbols = unique_symbols(
        patterns
            .iter()
            .zip(&responses)
            .map(|(&cue, &[forward, reverse])| {
                forward
                    .output
                    .filter(|_| forward == reverse && learned_path(network, cue, forward))
            })
            .collect(),
    );
    Ok(Readout { responses, symbols })
}

impl Scenario for ColdRecruitment {
    type Config = u64;

    fn name(&self) -> &'static str {
        match self {
            Self::Acquisition => "recruited_native_cold",
            Self::Retention => "recruited_native_retention",
            Self::LateLearning => "recruited_native_late_learning",
        }
    }

    fn default_config(&self) -> Self::Config {
        if *self == Self::LateLearning {
            32
        } else {
            ScaledRecruitment.default_config()
        }
    }

    fn set_parameter(&self, config: &mut Self::Config, key: &str, value: &Value) -> Result<()> {
        ScaledRecruitment.set_parameter(config, key, value)
    }

    fn validate(&self, config: &Self::Config) -> Result<()> {
        ScaledRecruitment.validate(config)?;
        if *self == Self::LateLearning && *config < 6 {
            return Err(error(
                "late learning requires at least one initial cue and three withheld cues",
            ));
        }
        Ok(())
    }

    fn snapshot(&self, inputs: &Self::Config, seed: u64, arm: &Intervention) -> Value {
        let underlying = Intervention {
            name: underlying_arm(&arm.name).into(),
        };
        let mut snapshot = ScaledRecruitment.snapshot(inputs, seed, &underlying);
        snapshot["protocol"] = json!("NERVA-Recruited-Cold/1");
        snapshot["presentation_order"] = json!("repeat_one_seeded_permutation_of_all_patterns");
        snapshot
            .as_object_mut()
            .unwrap()
            .remove("revisit_old_pairs_in_mixture_phase");
        if arm.name == "separated" {
            snapshot["training_timing"] = json!([SETTLE_US]);
        }
        snapshot["plasticity_enabled"] = json!(arm.name != "frozen");
        if self.measures_retention() {
            snapshot["protocol"] = json!("NERVA-Recruited-Retention/1");
            snapshot["presentation_order"] = json!("reshuffle_all_patterns_each_cycle");
            snapshot["retention_horizons_us"] = json!(EXTENDED_GAPS.map(|(gap, _)| gap));
            if arm.name == "uniform_slow" {
                snapshot["development"]["utility_tau_us"] = json!(CONSOLIDATION.slow_tau_us);
            } else if matches!(arm.name.as_str(), "consolidated" | "frozen" | "late_frozen") {
                snapshot["consolidation"] = json!({
                    "gate": CONSOLIDATION.threshold, "slow_tau_us": CONSOLIDATION.slow_tau_us,
                });
            }
        }
        if *self == Self::LateLearning {
            snapshot["protocol"] = json!("NERVA-Recruited-Late-Learning/1");
            snapshot["presentation_order"] =
                json!("withhold_last_three_of_seeded_order_then_reshuffle_each_phase");
            snapshot["late_phase"] = json!({
                "withheld_cues": WITHHELD,
                "starts_after_quiet_us": LATE_START_US,
                "post_training_gap_us": RETENTION_GAP_US,
                "plasticity_enabled": !matches!(arm.name.as_str(), "frozen" | "late_frozen"),
            });
        }
        snapshot
    }

    fn interventions(&self) -> Vec<Intervention> {
        self.arms()
            .iter()
            .copied()
            .map(|name| Intervention { name: name.into() })
            .collect()
    }

    fn metric_names(&self) -> Vec<&'static str> {
        let mut metrics = METRICS.to_vec();
        if self.measures_retention() {
            metrics.extend(EXTENDED_GAPS.map(|(_, metric)| metric));
            metrics.push("consolidated_edges");
            metrics.push("edges_after_900_s");
        }
        if *self == Self::LateLearning {
            metrics.extend(LATE_METRICS);
        }
        metrics
    }

    fn run(&self, inputs: &Self::Config, seed: u64, arm: &Intervention) -> Result<TrialMetrics> {
        self.validate(inputs)?;
        if !self.arms().contains(&arm.name.as_str()) {
            return Err(error("unknown cold recruitment intervention"));
        }
        let layers = Layers { inputs: *inputs };
        let (pairs, mixtures) = chain_patterns(*inputs);
        let mut patterns: Vec<_> = pairs.into_iter().chain(mixtures).collect();
        let mut order_rng = seed ^ 0xD5B4_8703_67C2_C93D;
        shuffle(&mut patterns, &mut order_rng);
        let initial_count = if *self == Self::LateLearning {
            patterns.len() - WITHHELD
        } else {
            patterns.len()
        };
        let (initial, withheld) = patterns.split_at(initial_count);
        let underlying = underlying_arm(&arm.name);
        let (mut simulation, pools, mut development) = start(layers, seed, underlying)?;
        if self.measures_retention() {
            if arm.name == "uniform_slow" {
                let mut dynamics = *simulation.utility_dynamics();
                dynamics.utility_tau_us = CONSOLIDATION.slow_tau_us;
                simulation = simulation
                    .with_utility_dynamics(dynamics)
                    .map_err(super::super::fail)?;
            } else if matches!(arm.name.as_str(), "consolidated" | "frozen" | "late_frozen") {
                simulation = simulation
                    .with_utility_consolidation(CONSOLIDATION)
                    .map_err(super::super::fail)?;
            }
        }
        simulation.set_learning_enabled(arm.name != "frozen");
        let timing = if arm.name == "separated" {
            Timing::Separated
        } else {
            Timing::Inside
        };
        let mut schedule = Schedule {
            time: 1,
            timing_rng: seed ^ 0xD6E8_FEB8_6659_FD93,
            jitter_rng: seed ^ 0xB5AD_4ECE_DA1C_E2A9,
            order_rng,
        };
        schedule.present(
            &mut simulation,
            &mut development,
            initial,
            timing,
            self.measures_retention(),
        )?;
        let time = schedule.time;
        let probes = Probes {
            layers,
            timing: ProbeTiming {
                pools: &pools,
                window_us: WINDOW_US,
                mixed_offset_us: WINDOW_US,
            },
        };
        let acquired = readout(&probes, simulation.network(), time + SETTLE_US, &patterns)?;
        let base_tau = simulation.utility_dynamics().utility_tau_us;
        let consolidated = simulation
            .network()
            .synapses()
            .filter(|edge| edge.utility_time_constant(base_tau) > base_tau)
            .count();
        let short = time + RETENTION_GAP_US;
        development.advance(&mut simulation, SimTime(short))?;
        simulation.drain_event_log();
        let after_short = readout(&probes, simulation.network(), short + SETTLE_US, &patterns)?;
        let long = time + LONG_GAP_US;
        for boundary in (short..long).step_by(2_000_000).skip(1).chain([long]) {
            development.advance(&mut simulation, SimTime(boundary))?;
            simulation.drain_event_log();
        }
        let after_long = readout(&probes, simulation.network(), long + SETTLE_US, &patterns)?;
        let mut extended = Vec::new();
        if self.measures_retention() {
            let mut last = long;
            for (gap, metric) in EXTENDED_GAPS {
                let end = time + gap;
                for boundary in (last..end).step_by(2_000_000).skip(1).chain([end]) {
                    development.advance(&mut simulation, SimTime(boundary))?;
                    simulation.drain_event_log();
                }
                let observed = readout(&probes, simulation.network(), end + SETTLE_US, &patterns)?;
                extended.push((
                    metric,
                    maintained(
                        &acquired.symbols[..initial_count],
                        &observed.symbols[..initial_count],
                    ),
                    observed,
                ));
                last = end;
            }
        }
        let edges_after_900_s = simulation.network().synapse_count();
        let late = if *self == Self::LateLearning {
            let before = simulation.network().clone();
            let (_, _, before_late) = extended
                .last()
                .ok_or_else(|| error("missing readout at the end of the quiet phase"))?;
            let first_symbols: BTreeSet<_> = acquired.symbols[..initial_count]
                .iter()
                .flatten()
                .copied()
                .collect();
            if arm.name == "late_frozen" {
                simulation.freeze_learning();
            }
            schedule.time = time + LATE_START_US;
            schedule.present(
                &mut simulation,
                &mut development,
                withheld,
                Timing::Inside,
                true,
            )?;
            let after = readout(
                &probes,
                simulation.network(),
                schedule.time + SETTLE_US,
                &patterns,
            )?;
            let new_symbols = mixed_symbols(
                &before,
                simulation.network(),
                withheld,
                &after.responses[initial_count..],
                &first_symbols,
            )
            .into_iter()
            .zip(&after.symbols[initial_count..])
            .map(|(new, confirmed)| new.filter(|id| Some(*id) == *confirmed))
            .collect::<Vec<_>>();
            let end = schedule.time + RETENTION_GAP_US;
            development.advance(&mut simulation, SimTime(end))?;
            simulation.drain_event_log();
            let after_gap = readout(&probes, simulation.network(), end + SETTLE_US, &patterns)?;
            let first = &acquired.symbols[..initial_count];
            let values = [
                WITHHELD,
                before_late.responses[initial_count..]
                    .iter()
                    .filter(|pair| pair.iter().any(|response| response.output.is_some()))
                    .count(),
                before_late.symbols[initial_count..]
                    .iter()
                    .flatten()
                    .filter(|symbol| !first_symbols.contains(symbol))
                    .count(),
                maintained(
                    &after.symbols[initial_count..],
                    &after_gap.symbols[initial_count..],
                ),
                maintained(&new_symbols, &after_gap.symbols[initial_count..]),
                maintained(first, &after.symbols[..initial_count]),
                maintained(first, &after_gap.symbols[..initial_count]),
            ];
            Some((
                values,
                json!({
                    "withheld": withheld,
                    "acquired_on_distinct_paths": new_symbols,
                    "after_late_training": after,
                    "after_late_gap": after_gap,
                }),
            ))
        } else {
            None
        };
        let [formed, silent, positive, peak] = development.topology_counts();
        let [_, hidden_count, motor_count] = layers.counts();
        let [hidden_cap, motor_cap] = degree_limits(underlying);
        let budget = hidden_count as usize * hidden_cap + motor_count as usize * motor_cap;
        if peak > budget || formed != silent + positive + simulation.network().synapse_count() {
            return Err(error(
                "cold recruitment topology ledger or degree budget violated",
            ));
        }
        let values = [
            initial_count,
            acquired.symbols[..initial_count].iter().flatten().count(),
            maintained(
                &acquired.symbols[..initial_count],
                &after_short.symbols[..initial_count],
            ),
            maintained(
                &acquired.symbols[..initial_count],
                &after_long.symbols[..initial_count],
            ),
            formed,
            silent,
            positive,
            peak,
        ];
        let mut result = TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(values)
                .map(|(key, value)| (key.into(), value as f64))
                .collect(),
            details: json!({"size":layers.counts(),"presentation_order":patterns,
                "after_acquisition":acquired,"after_short_gap":after_short,"after_long_gap":after_long,
                "peak_edge_budget":budget,"topology_fingerprint":development.topology_fingerprint()}),
        };
        if self.measures_retention() {
            result
                .values
                .insert("consolidated_edges".into(), consolidated as f64);
            result
                .values
                .insert("edges_after_900_s".into(), edges_after_900_s as f64);
            for (metric, count, observed) in extended {
                result.values.insert(metric.into(), count as f64);
                result.details[metric] = json!(observed);
            }
        }
        if let Some((values, details)) = late {
            result.values.extend(
                LATE_METRICS
                    .into_iter()
                    .zip(values)
                    .map(|(key, value)| (key.into(), value as f64)),
            );
            result.details["late_learning"] = details;
        }
        Ok(result)
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let group = |arm: &str| {
            records
                .iter()
                .filter(move |r| r["job"]["intervention"] == arm)
                .collect::<Vec<_>>()
        };
        if self.measures_retention() {
            let candidate = group("consolidated");
            let frozen = group("frozen");
            let complete = !candidate.is_empty()
                && candidate.iter().all(|row| {
                    let m = &row["metrics"];
                    m["retained_900_s"] == m["target_patterns"]
                        && m["consolidated_edges"]
                            .as_f64()
                            .is_some_and(|count| count > 0.0)
                });
            let quiet = !frozen.is_empty()
                && frozen.iter().all(|row| {
                    let m = &row["metrics"];
                    m["learned_patterns"].as_f64() == Some(0.0)
                        && m["consolidated_edges"].as_f64() == Some(0.0)
                        && m["edges_after_900_s"].as_f64() == Some(0.0)
                });
            if *self == Self::LateLearning {
                let late_frozen = group("late_frozen");
                let acquired_and_retained = candidate.iter().all(|row| {
                    let m = &row["metrics"];
                    m["late_distinct_before"].as_f64() == Some(0.0)
                        && m["late_acquired"] == m["late_target_patterns"]
                        && m["old_retained_after_late"] == m["target_patterns"]
                        && m["old_retained_after_late_gap"] == m["target_patterns"]
                });
                let late_freeze_blocks = !late_frozen.is_empty()
                    && late_frozen.iter().all(|row| {
                        let m = &row["metrics"];
                        m["late_acquired"].as_f64() == Some(0.0)
                            && m["late_distinct_before"].as_f64() == Some(0.0)
                            && m["retained_900_s"] == m["target_patterns"]
                            && m["old_retained_after_late_gap"] == m["target_patterns"]
                    });
                let fully_frozen_quiet = quiet
                    && frozen
                        .iter()
                        .all(|row| row["metrics"]["late_acquired"].as_f64() == Some(0.0));
                return Ok(json!({
                    "status":"native_late_learning",
                    "passed":replay && complete && acquired_and_retained && late_freeze_blocks && fully_frozen_quiet,
                    "replay_checked":replay,"retention_complete":complete,
                    "acquired_and_retained":acquired_and_retained,
                    "late_freeze_blocks":late_freeze_blocks,"frozen_quiet":fully_frozen_quiet,
                }));
            }
            return Ok(json!({
                "status":"native_consolidation","passed":replay && complete && quiet,
                "replay_checked":replay,"retention_complete":complete,"frozen_quiet":quiet,
            }));
        }
        let full = |arm: &str| {
            let rows = group(arm);
            !rows.is_empty()
                && rows.iter().all(|r| {
                    let m = &r["metrics"];
                    ["learned_patterns", "retained_short", "retained_long"]
                        .iter()
                        .all(|&key| m[key] == m["target_patterns"])
                })
        };
        let controls_quiet = ["frozen", "separated"].iter().all(|&arm| {
            let rows = group(arm);
            !rows.is_empty()
                && rows.iter().all(|r| {
                    let m = &r["metrics"];
                    m["learned_patterns"].as_f64() == Some(0.0)
                        && (arm != "separated" || m["formed_edges"].as_f64() == Some(0.0))
                })
        });
        Ok(
            json!({"status":"native_cold_recruitment","passed":replay && full("established") && controls_quiet,
            "replay_checked":replay,"established_complete":full("established"),
            "fixed_rank_complete":full("fixed_rank"),"controls_quiet":controls_quiet}),
        )
    }
}
