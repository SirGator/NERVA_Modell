//! Native acquisition from a mixture of overlapping cues, starting empty.

use super::{
    ESTABLISHED_ARM, FRAME_US, LONG_GAP_US, Layers, MAX_ONSET_JITTER_US, Network, ProbeTiming,
    Probes, REPETITIONS, RETENTION_GAP_US, Response, SETTLE_US, SIX_AFFERENT_ARM,
    ScaledRecruitment, Timing, WINDOW_US, chain_patterns, degree_limits, learned_path, maintained,
    next, start, unique_symbols,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::{core::SimTime, learning::UtilityConsolidationConfig};
use serde::Serialize;
use serde_json::{Value, json};

const ARMS: [&str; 4] = ["established", "fixed_rank", "frozen", "separated"];
const RETENTION_ARMS: [&str; 4] = ["baseline", "uniform_slow", "consolidated", "frozen"];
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
    (900_000_000, "retained_900_s"),
];
const CONSOLIDATION: UtilityConsolidationConfig = UtilityConsolidationConfig {
    threshold: 0.35,
    slow_tau_us: 360_000_000.0,
};

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum ColdRecruitment {
    Acquisition,
    Retention,
}

impl ColdRecruitment {
    fn arms(self) -> &'static [&'static str] {
        if self == Self::Retention {
            &RETENTION_ARMS
        } else {
            &ARMS
        }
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
        }
    }

    fn default_config(&self) -> Self::Config {
        ScaledRecruitment.default_config()
    }

    fn set_parameter(&self, config: &mut Self::Config, key: &str, value: &Value) -> Result<()> {
        ScaledRecruitment.set_parameter(config, key, value)
    }

    fn validate(&self, config: &Self::Config) -> Result<()> {
        ScaledRecruitment.validate(config)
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
        if *self == Self::Retention {
            snapshot["protocol"] = json!("NERVA-Recruited-Retention/1");
            snapshot["presentation_order"] = json!("reshuffle_all_patterns_each_cycle");
            snapshot["retention_horizons_us"] = json!(EXTENDED_GAPS.map(|(gap, _)| gap));
            if arm.name == "uniform_slow" {
                snapshot["development"]["utility_tau_us"] = json!(CONSOLIDATION.slow_tau_us);
            } else if matches!(arm.name.as_str(), "consolidated" | "frozen") {
                snapshot["consolidation"] = json!({
                    "gate": CONSOLIDATION.threshold, "slow_tau_us": CONSOLIDATION.slow_tau_us,
                });
            }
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
        if *self == Self::Retention {
            metrics.extend(EXTENDED_GAPS.map(|(_, metric)| metric));
            metrics.push("consolidated_edges");
            metrics.push("edges_after_900_s");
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
        let underlying = underlying_arm(&arm.name);
        let (mut simulation, pools, mut development) = start(layers, seed, underlying)?;
        if *self == Self::Retention {
            if arm.name == "uniform_slow" {
                let mut dynamics = *simulation.utility_dynamics();
                dynamics.utility_tau_us = CONSOLIDATION.slow_tau_us;
                simulation = simulation
                    .with_utility_dynamics(dynamics)
                    .map_err(super::super::fail)?;
            } else if matches!(arm.name.as_str(), "consolidated" | "frozen") {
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
        let mut time = 1;
        let mut rng = seed ^ 0xD6E8_FEB8_6659_FD93;
        let mut jitter_rng = seed ^ 0xB5AD_4ECE_DA1C_E2A9;
        let mut cycle = patterns.clone();
        for repetition in 0..REPETITIONS {
            if *self == Self::Retention && repetition != 0 {
                shuffle(&mut cycle, &mut order_rng);
            }
            for &pair in &cycle {
                let onset = time + next(&mut jitter_rng) % (MAX_ONSET_JITTER_US + 1);
                development.present(&mut simulation, onset, pair, timing, repetition, &mut rng)?;
                simulation.drain_event_log();
                time += FRAME_US;
            }
        }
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
        if *self == Self::Retention {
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
                    maintained(&acquired.symbols, &observed.symbols),
                    observed,
                ));
                last = end;
            }
        }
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
            patterns.len(),
            acquired.symbols.iter().flatten().count(),
            maintained(&acquired.symbols, &after_short.symbols),
            maintained(&acquired.symbols, &after_long.symbols),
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
        if *self == Self::Retention {
            result
                .values
                .insert("consolidated_edges".into(), consolidated as f64);
            result.values.insert(
                "edges_after_900_s".into(),
                simulation.network().synapse_count() as f64,
            );
            for (metric, count, observed) in extended {
                result.values.insert(metric.into(), count as f64);
                result.details[metric] = json!(observed);
            }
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
        if *self == Self::Retention {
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
