//! Repeated changes of a deterministic successor relation in one live network.

use super::{
    ESTABLISHED_ARM, Forecast, Layers, ProbeTiming, Probes, RecruitedPrediction, SEQUENCES,
    SETTLE_US, TrainingClock, WINDOW_US, chain_patterns, confirmation_sites, fail,
    forecast_and_blocked, grounded, install, matched_probe_controls, score, shuffle,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::learning::ArrivalConfirmationConfig;
use serde::Serialize;
use serde_json::{Value, json};

use super::super::super::development::start_configured;
use super::super::maintained;

const ARMS: [&str; 5] = [
    "local_confirmation",
    "ltp_only",
    "without_depression",
    "frozen_after_switch",
    "no_switch",
];
const METRICS: [&str; 12] = [
    "cues",
    "grounded_cues",
    "minimum_grounding_retained",
    "transition_targets",
    "initial_hits",
    "initial_false_alarms",
    "reverse_hits",
    "reverse_false_alarms",
    "original_hits_after_switch",
    "return_hits",
    "return_false_alarms",
    "settled_and_controls_matched",
];
const WINDOW: u64 = 800;
const POTENTIATION: f32 = 0.4;
const DEPRESSION: f32 = 0.4;
const CHECKPOINTS: [usize; 4] = [1, 4, 8, SEQUENCES];

pub struct RecruitedPredictionAdaptation;

#[derive(Serialize)]
struct Checkpoint {
    phase: usize,
    repetitions: usize,
    original_hits: usize,
    original_false_alarms: usize,
    reverse_hits: usize,
    reverse_false_alarms: usize,
    grounding_retained: usize,
    controls_matched: bool,
    forecasts: Vec<Forecast>,
}

fn confirmation(arm: &str) -> Option<(f32, f32)> {
    if arm == "ltp_only" {
        return None;
    }
    let depression = if arm == "without_depression" {
        0.0
    } else {
        DEPRESSION
    };
    Some((POTENTIATION, depression))
}

impl Scenario for RecruitedPredictionAdaptation {
    type Config = u64;

    fn name(&self) -> &'static str {
        "recruited_native_prediction_adaptation"
    }

    fn default_config(&self) -> u64 {
        RecruitedPrediction.default_config()
    }

    fn set_parameter(&self, config: &mut u64, key: &str, value: &Value) -> Result<()> {
        RecruitedPrediction.set_parameter(config, key, value)
    }

    fn validate(&self, config: &u64) -> Result<()> {
        RecruitedPrediction.validate(config)
    }

    fn snapshot(&self, inputs: &u64, seed: u64, arm: &Intervention) -> Value {
        let mut snapshot = RecruitedPrediction.snapshot(inputs, seed, arm);
        snapshot["protocol"] = json!("NERVA-Recruited-Prediction-Adaptation/1");
        snapshot["forecast"]["phases"] = json!(if arm.name == "no_switch" {
            ["original", "original", "original"]
        } else {
            ["original", "reverse", "original"]
        });
        snapshot["forecast"]["probe_repetitions"] = json!(CHECKPOINTS);
        snapshot["forecast"]["freeze_at_first_switch"] = json!(arm.name == "frozen_after_switch");
        snapshot["forecast"]["arrival_confirmation"] = json!(confirmation(&arm.name).map(
            |(potentiation, depression)| json!({
                "window_us": WINDOW,
                "potentiation": potentiation,
                "depression": depression,
                "commit": "next_arrival_after_window"
            })
        ));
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
            return Err(error("unknown prediction adaptation intervention"));
        }
        let layers = Layers { inputs: *inputs };
        let (pairs, mixtures) = chain_patterns(*inputs);
        let cues = pairs.into_iter().chain(mixtures).collect::<Vec<_>>();
        let sites = confirmation_sites(layers);
        let (mut simulation, pools, mut development) =
            start_configured(layers, seed, ESTABLISHED_ARM, |rule, _| {
                let Some((potentiation, depression)) = confirmation(&arm.name) else {
                    return Ok(rule);
                };
                rule.with_arrival_confirmation(ArrivalConfirmationConfig {
                    window_us: WINDOW,
                    potentiation,
                    depression,
                    sites: sites.clone(),
                })
                .map_err(fail)
            })?;
        let edges = install(&mut simulation, layers, &sites, true)?;
        let mut clock = TrainingClock::new(seed);
        clock.ground(&mut simulation, &mut development, &cues)?;
        let probes = Probes {
            layers,
            timing: ProbeTiming {
                pools: &pools,
                window_us: WINDOW_US,
                mixed_offset_us: 0,
            },
        };
        let grounding = grounded(&probes, simulation.network(), clock.time + SETTLE_US, &cues)?;
        let mut original = (0..cues.len()).collect::<Vec<_>>();
        shuffle(&mut original, &mut (seed ^ 0x9762_A85B_53CF_9D49));
        let reversed = original.iter().rev().copied().collect::<Vec<_>>();
        let middle = if arm.name == "no_switch" {
            &original
        } else {
            &reversed
        };
        let mut checkpoints = Vec::new();
        let mut settled = true;
        for (index, order) in [&original, middle, &original].into_iter().enumerate() {
            if index == 1 && arm.name == "frozen_after_switch" {
                for &edge in &edges {
                    simulation
                        .update_synapse(edge, |synapse| {
                            synapse.set_plastic(false);
                            Ok(())
                        })
                        .map_err(fail)?;
                }
            }
            for repetition in 1..=SEQUENCES {
                settled &= clock.sequence(&mut simulation, &mut development, &cues, order)?;
                if !CHECKPOINTS.contains(&repetition) {
                    continue;
                }
                let network = simulation.network();
                let at = clock.time + SETTLE_US;
                let after = grounded(&probes, network, at, &cues)?;
                let (forecasts, blocked) =
                    forecast_and_blocked(network, &probes.timing, layers, at, &cues, &edges)?;
                let controls_matched = cues.iter().enumerate().all(|(cue, &stimuli)| {
                    forecasts[cue].settled
                        && blocked[cue].settled
                        && blocked[cue].early.is_empty()
                        && matched_probe_controls(
                            &forecasts[cue],
                            &blocked[cue],
                            stimuli,
                            grounding[cue],
                            layers,
                        )
                });
                let (original_hits, original_false_alarms) =
                    score(&forecasts, &original, &grounding, layers);
                let (reverse_hits, reverse_false_alarms) =
                    score(&forecasts, &reversed, &grounding, layers);
                checkpoints.push(Checkpoint {
                    phase: index + 1,
                    repetitions: repetition,
                    original_hits,
                    original_false_alarms,
                    reverse_hits,
                    reverse_false_alarms,
                    grounding_retained: maintained(&grounding, &after),
                    controls_matched,
                    forecasts,
                });
            }
        }
        let endings = checkpoints
            .iter()
            .filter(|checkpoint| checkpoint.repetitions == SEQUENCES)
            .collect::<Vec<_>>();
        let &[first, middle, last] = endings.as_slice() else {
            return Err(error("missing adaptation phase measurement"));
        };
        let minimum_grounding = checkpoints
            .iter()
            .map(|checkpoint| checkpoint.grounding_retained)
            .min()
            .unwrap_or(0);
        let values = [
            cues.len(),
            grounding.iter().flatten().count(),
            minimum_grounding,
            cues.len() - 1,
            first.original_hits,
            first.original_false_alarms,
            middle.reverse_hits,
            middle.reverse_false_alarms,
            middle.original_hits,
            last.original_hits,
            last.original_false_alarms,
            usize::from(settled && checkpoints.iter().all(|c| c.controls_matched)),
        ];
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(values)
                .map(|(key, value)| (key.into(), value as f64))
                .collect(),
            details: json!({"cues": cues, "grounding": grounding, "original_order": original,
                "reverse_order": reversed, "checkpoints": checkpoints}),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let all = |arm: &str, goal: fn(&Value) -> bool| {
            let mut matching = records
                .iter()
                .filter(|row| row["job"]["intervention"] == arm)
                .peekable();
            matching.peek().is_some() && matching.all(|row| goal(&row["metrics"]))
        };
        let initial_ok = !records.is_empty()
            && records.iter().all(|record| {
                let m = &record["metrics"];
                m["grounded_cues"] == m["cues"]
                    && m["minimum_grounding_retained"] == m["cues"]
                    && m["initial_hits"] == m["transition_targets"]
                    && m["initial_false_alarms"].as_f64() == Some(0.0)
                    && m["settled_and_controls_matched"].as_f64() == Some(1.0)
            });
        let adapted = all("local_confirmation", |m| {
            m["reverse_hits"] == m["transition_targets"]
                && m["reverse_false_alarms"].as_f64() == Some(0.0)
                && m["return_hits"] == m["transition_targets"]
                && m["return_false_alarms"].as_f64() == Some(0.0)
        });
        let persist = |m: &Value| {
            m["reverse_hits"].as_f64() < m["transition_targets"].as_f64()
                && m["reverse_false_alarms"]
                    .as_f64()
                    .is_some_and(|count| count > 0.0)
        };
        let weaker = all("ltp_only", persist) && all("without_depression", persist);
        let stable = |m: &Value| {
            m["original_hits_after_switch"] == m["transition_targets"]
                && m["reverse_hits"].as_f64() == Some(0.0)
                && m["return_false_alarms"].as_f64() == Some(0.0)
        };
        let controls = all("frozen_after_switch", stable) && all("no_switch", stable);
        Ok(json!({"status":"recruited_native_prediction_adaptation",
            "passed":replay && initial_ok && adapted && weaker && controls,
            "replay_checked":replay,"initially_selective_and_grounded":initial_ok,
            "both_switches_acquired":adapted,"without_depression_weaker":weaker,"stable_controls":controls}))
    }
}
