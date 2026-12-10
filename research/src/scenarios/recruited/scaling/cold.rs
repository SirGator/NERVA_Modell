//! Native acquisition from a mixture of overlapping cues, starting empty.

use super::{
    ESTABLISHED_ARM, FRAME_US, LONG_GAP_US, Layers, MAX_ONSET_JITTER_US, Network, ProbeTiming,
    Probes, RETENTION_GAP_US, Response, SETTLE_US, SIX_AFFERENT_ARM, ScaledRecruitment, Timing,
    WINDOW_US, chain_patterns, degree_limits, learned_path, maintained, next, presentations, start,
    unique_symbols,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::core::SimTime;
use serde::Serialize;
use serde_json::{Value, json};

const ARMS: [&str; 4] = ["established", "fixed_rank", "frozen", "separated"];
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

pub struct ColdRecruitment;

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
        "recruited_native_cold"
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

    fn run(&self, inputs: &Self::Config, seed: u64, arm: &Intervention) -> Result<TrialMetrics> {
        self.validate(inputs)?;
        if !ARMS.contains(&arm.name.as_str()) {
            return Err(error("unknown cold recruitment intervention"));
        }
        let layers = Layers { inputs: *inputs };
        let (pairs, mixtures) = chain_patterns(*inputs);
        let mut patterns: Vec<_> = pairs.into_iter().chain(mixtures).collect();
        let mut order_rng = seed ^ 0xD5B4_8703_67C2_C93D;
        for index in (1..patterns.len()).rev() {
            let swap = (next(&mut order_rng) % (index as u64 + 1)) as usize;
            patterns.swap(index, swap);
        }
        let underlying = underlying_arm(&arm.name);
        let (mut simulation, pools, mut development) = start(layers, seed, underlying)?;
        simulation.set_learning_enabled(arm.name != "frozen");
        let timing = if arm.name == "separated" {
            Timing::Separated
        } else {
            Timing::Inside
        };
        let mut time = 1;
        let mut rng = seed ^ 0xD6E8_FEB8_6659_FD93;
        let mut jitter_rng = seed ^ 0xB5AD_4ECE_DA1C_E2A9;
        for (pair, repetition) in presentations(&patterns, true) {
            let onset = time + next(&mut jitter_rng) % (MAX_ONSET_JITTER_US + 1);
            development.present(&mut simulation, onset, pair, timing, repetition, &mut rng)?;
            simulation.drain_event_log();
            time += FRAME_US;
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
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(values)
                .map(|(key, value)| (key.into(), value as f64))
                .collect(),
            details: json!({"size":layers.counts(),"presentation_order":patterns,
                "after_acquisition":acquired,"after_short_gap":after_short,"after_long_gap":after_long,
                "peak_edge_budget":budget,"topology_fingerprint":development.topology_fingerprint()}),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let group = |arm: &str| {
            records
                .iter()
                .filter(move |r| r["job"]["intervention"] == arm)
                .collect::<Vec<_>>()
        };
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
