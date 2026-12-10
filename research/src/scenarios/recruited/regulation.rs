//! Paired depression and homeostasis interventions on the native timed network.

use super::{
    FRAME_US, MIXED, PAIR_A, PAIR_B, Probe, ProbeTiming, SETTLE_US, Timing, WINDOW_US, connection,
    fail, network, path_weights, pool_config, probes, select_masks, selective, train, weights,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::{
    config::{HomeostasisConfig, LearningConfig, RuntimeConfig},
    core::{Network, NeuronId, SimTime, SynapseId},
    learning::{LocalHomeostasis, PairStdp},
    runtime::{ObservationEvent, Simulation},
};
use serde_json::{Value, json};
use std::collections::{BTreeMap, BTreeSet};

const GROUPS: [&str; 7] = [
    "paired",
    "no_depression",
    "no_homeostasis",
    "neither",
    "strong_depression",
    "frozen",
    "shuffled",
];
const METRICS: [&str; 9] = [
    "native_recall",
    "challenge_retained",
    "native_retained",
    "mixed_pair_acquired",
    "challenged_depressing_updates",
    "minimum_challenged_weight",
    "depression_budget_respected",
    "intrinsic_updates",
    "structural_updates",
];
const CHALLENGE_REPETITIONS: u64 = 12;
const TRAILING_US: u64 = 550;
const MODERATE_DEPRESSION: f32 = 0.08;
const STRONG_DEPRESSION: f32 = 4.0;

pub struct RegulatedRecruitment;

fn depression(control: &str) -> f32 {
    match control {
        "no_depression" | "neither" => 0.0,
        "strong_depression" => STRONG_DEPRESSION,
        _ => MODERATE_DEPRESSION,
    }
}

fn homeostasis(control: &str) -> HomeostasisConfig {
    HomeostasisConfig {
        enabled: !matches!(control, "no_homeostasis" | "neither"),
        target_rate_hz: 2.5,
        target_input_rate: 0.1,
        intrinsic_adjustment_rate: 0.05,
        structural_adjustment_rate: 0.02,
        min_intrinsic_current: -5.0,
        max_intrinsic_current: 5.0,
        max_structural_drive: 5.0,
        ..Default::default()
    }
}

fn challenge(simulation: &mut Simulation<PairStdp>, start: u64) -> Result<u64> {
    for step in 0..CHALLENGE_REPETITIONS {
        let frame = start + step * FRAME_US;
        for (pair, at) in [(PAIR_A, frame), (PAIR_B, frame + FRAME_US / 2)] {
            for (neuron, time) in [(pair[0], at), (pair[1], at + TRAILING_US)] {
                simulation
                    .schedule_external_input(SimTime(time), NeuronId(neuron), 1.1)
                    .map_err(fail)?;
            }
        }
    }
    let end = start + CHALLENGE_REPETITIONS * FRAME_US;
    simulation.run_until(SimTime(end)).map_err(fail)?;
    Ok(end)
}

fn challenged_paths(network: &Network, probes: &[Probe; 5]) -> Option<[SynapseId; 2]> {
    let edge = |index: usize, sensor: u64| {
        let hidden = probes[index].hidden;
        if !hidden.is_power_of_two() {
            return None;
        }
        let cell = NeuronId(4 + u64::from(hidden.trailing_zeros()));
        connection(network, NeuronId(sensor), cell).map(|synapse| synapse.id())
    };
    Some([edge(0, PAIR_A[1])?, edge(2, PAIR_B[1])?])
}

fn read_path_weights(network: &Network, paths: [SynapseId; 2]) -> Result<[f32; 2]> {
    let read = |id| {
        network
            .synapse(id)
            .map(|synapse| synapse.weight().get())
            .ok_or_else(|| error("missing challenged synapse"))
    };
    Ok([read(paths[0])?, read(paths[1])?])
}

impl Scenario for RegulatedRecruitment {
    type Config = ();

    fn name(&self) -> &'static str {
        "recruited_native_regulation"
    }

    fn default_config(&self) -> Self::Config {}

    fn set_parameter(&self, _: &mut Self::Config, key: &str, _: &Value) -> Result<()> {
        Err(error(format!(
            "fixed regulation experiment does not accept parameter {key}"
        )))
    }

    fn validate(&self, _: &Self::Config) -> Result<()> {
        Ok(())
    }

    fn snapshot(&self, cfg: &Self::Config, seed: u64, arm: &Intervention) -> Value {
        let mut snapshot = super::RecruitedScenario::Temporal.snapshot(cfg, seed, arm);
        let config = homeostasis(&arm.name);
        snapshot["protocol"] = json!("NERVA-Recruited-Regulation/1");
        snapshot["plasticity"] = json!("native_pair_stdp_with_windowed_post_updates");
        snapshot["a_minus"] = json!(depression(&arm.name));
        snapshot["challenge"] = json!({"repetitions_per_pair":CHALLENGE_REPETITIONS,
            "lead_trail_gap_us":TRAILING_US, "placement":"after_disjoint_training_before_mixed_training"});
        snapshot["homeostasis"] = json!({"enabled":config.enabled,"neuron_ids":(4..16).collect::<Vec<_>>(),
            "update_interval_us":config.update_interval_us,"target_rate_hz":config.target_rate_hz,
            "target_input_rate":config.target_input_rate,"intrinsic_adjustment_rate":config.intrinsic_adjustment_rate,
            "structural_adjustment_rate":config.structural_adjustment_rate,
            "intrinsic_current_bounds":[config.min_intrinsic_current,config.max_intrinsic_current],
            "structural_drive_bounds":[config.min_structural_drive,config.max_structural_drive],
            "transition_width":config.transition_width});
        snapshot
    }

    fn interventions(&self) -> Vec<Intervention> {
        GROUPS
            .into_iter()
            .map(|name| Intervention { name: name.into() })
            .collect()
    }

    fn metric_names(&self) -> Vec<&'static str> {
        METRICS.to_vec()
    }

    fn run(&self, _: &Self::Config, seed: u64, arm: &Intervention) -> Result<TrialMetrics> {
        let control = arm.name.as_str();
        if !GROUPS.contains(&control) {
            return Err(error("unknown regulation intervention"));
        }
        let a_minus = depression(control);
        let rule = PairStdp::try_from_config(&LearningConfig {
            a_plus: 1.0,
            a_minus,
            stdp_window_us: 4 * WINDOW_US,
            min_weight: 0.0,
            max_weight: 2.0,
            ..Default::default()
        })
        .map_err(fail)?;
        let pools = pool_config(seed, control);
        let mut simulation =
            Simulation::new(network(seed, true)?, rule, RuntimeConfig::default(), 1.0)
                .map_err(fail)?;
        simulation
            .set_homeostasis_population(Some((4..16).map(NeuronId).collect()))
            .map_err(fail)?;
        simulation = simulation
            .with_recruitment_window(pools.clone(), WINDOW_US)
            .map_err(fail)?
            .with_homeostasis(LocalHomeostasis::new(&homeostasis(control)))
            .map_err(fail)?;
        simulation.set_learning_enabled(control != "frozen");
        let timing = if control == "shuffled" {
            Timing::Separated
        } else {
            Timing::Inside
        };
        let probe_timing = ProbeTiming {
            pools: &pools,
            window_us: WINDOW_US,
            mixed_offset_us: WINDOW_US,
        };
        let mut rng = seed ^ 0xD6E8_FEB8_6659_FD93;
        let initial = probes(simulation.network(), &probe_timing, SETTLE_US)?;
        let end_a = train(&mut simulation, 1, PAIR_A, timing, &mut rng)?;
        let after_a = probes(simulation.network(), &probe_timing, end_a + SETTLE_US)?;
        let end_b = train(&mut simulation, end_a + 1, PAIR_B, timing, &mut rng)?;
        let after_b = probes(simulation.network(), &probe_timing, end_b + SETTLE_US)?;
        let paths = challenged_paths(simulation.network(), &after_b);
        let weights_before = paths
            .map(|ids| read_path_weights(simulation.network(), ids))
            .transpose()?;
        let first_event = simulation.event_log().len();
        let end_challenge = challenge(&mut simulation, end_b + 1)?;
        let after_challenge = probes(
            simulation.network(),
            &probe_timing,
            end_challenge + SETTLE_US,
        )?;
        let weights_after = paths
            .map(|ids| read_path_weights(simulation.network(), ids))
            .transpose()?;
        let depression_events: Vec<_> = simulation.event_log()[first_event..]
            .iter()
            .filter_map(|event| match event {
                ObservationEvent::WeightChanged {
                    time,
                    synapse_id,
                    old_weight,
                    new_weight,
                } if new_weight < old_weight
                    && paths.is_some_and(|ids| ids.contains(synapse_id)) =>
                {
                    Some((time.0, synapse_id.0, old_weight.get(), new_weight.get()))
                }
                _ => None,
            })
            .collect();
        let before_mixed = simulation.network().clone();
        let end_mixed = train(&mut simulation, end_challenge + 1, MIXED, timing, &mut rng)?;
        let after_mixed = probes(simulation.network(), &probe_timing, end_mixed + SETTLE_US)?;
        let mixed_before = path_weights(&before_mixed, MIXED, after_mixed[4]);
        let mixed_after = path_weights(simulation.network(), MIXED, after_mixed[4]);
        let b_mask = select_masks(&after_b, |p| p.output);
        let acquired = selective(b_mask) && !selective(select_masks(&initial, |p| p.output));
        let challenge_retained = acquired && b_mask == select_masks(&after_challenge, |p| p.output);
        let retained = challenge_retained
            && select_masks(&after_a, |p| p.output)[..2] == b_mask[..2]
            && b_mask == select_masks(&after_mixed, |p| p.output);
        let mixed_output = after_mixed[4].output;
        let mixed_acquired = retained
            && mixed_output.is_power_of_two()
            && mixed_output != b_mask[0]
            && mixed_output != b_mask[2]
            && mixed_before == Some([0.; 3])
            && mixed_after.is_some_and(|values| values.into_iter().all(|weight| weight > 0.));
        let quiet_at_probe_boundary =
            [&initial, &after_a, &after_b, &after_challenge, &after_mixed]
                .into_iter()
                .flatten()
                .all(|probe| probe.quiet_at_boundary);
        let budget_respected = weights_before
            .zip(weights_after)
            .is_some_and(|(before, after)| {
                before.into_iter().zip(after).all(|(old, new)| {
                    f64::from(new) + 1e-5
                        >= f64::from(old) - CHALLENGE_REPETITIONS as f64 * f64::from(a_minus)
                })
            });
        let mut intrinsic_updates = 0;
        let mut structural_updates = 0;
        let mut max_abs_intrinsic_current = 0.0_f32;
        let mut regulated_cells = BTreeSet::new();
        for event in simulation.event_log() {
            if let ObservationEvent::HomeostasisChanged {
                neuron_id,
                old_intrinsic_current,
                new_intrinsic_current,
                old_structural_drive,
                new_structural_drive,
                ..
            } = event
            {
                intrinsic_updates += u32::from(old_intrinsic_current != new_intrinsic_current);
                structural_updates += u32::from(old_structural_drive != new_structural_drive);
                max_abs_intrinsic_current =
                    max_abs_intrinsic_current.max(new_intrinsic_current.abs());
                regulated_cells.insert(neuron_id.0);
            }
        }
        let values = [
            f64::from(u8::from(acquired)),
            f64::from(u8::from(challenge_retained)),
            f64::from(u8::from(retained)),
            f64::from(u8::from(mixed_acquired)),
            depression_events.len() as f64,
            weights_after.map_or(0.0, |[a, b]| f64::from(a.min(b))),
            f64::from(u8::from(budget_respected)),
            f64::from(intrinsic_updates),
            f64::from(structural_updates),
        ];
        if !quiet_at_probe_boundary {
            return Err(error("unsettled probe in regulation experiment"));
        }
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(values)
                .map(|(key, value)| (key.into(), value))
                .collect(),
            details: json!({ "before_training":initial, "after_a":after_a, "after_b":after_b,
                "after_challenge":after_challenge,"after_mixed":after_mixed,"weights_before_challenge":weights_before,
                "weights_after_challenge":weights_after,"challenged_synapse_ids":paths.map(|ids| ids.map(|id| id.0)),
                "depression_events":depression_events,"mixed_path_weights_before":mixed_before,"mixed_path_weights_after":mixed_after,
                "max_abs_intrinsic_current":max_abs_intrinsic_current,"regulated_cells":regulated_cells,
                "final_weights":weights(simulation.network()),"training_trace_fingerprint":crate::fingerprint_debug(&simulation.event_log()) }),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let mut groups = BTreeMap::<u64, BTreeMap<&str, &Value>>::new();
        for record in records {
            let seed = record["job"]["seed"]
                .as_u64()
                .ok_or_else(|| error("missing seed"))?;
            let name = record["job"]["intervention"]
                .as_str()
                .ok_or_else(|| error("missing control"))?;
            if groups
                .entry(seed)
                .or_default()
                .insert(name, &record["metrics"])
                .is_some()
            {
                return Err(error("duplicate regulation intervention"));
            }
        }
        let supported = groups
            .values()
            .filter(|g| {
                let keeps = |name| {
                    g.get(name).is_some_and(|metrics| {
                        metrics["mixed_pair_acquired"] == 1.0
                            && metrics["minimum_challenged_weight"]
                                .as_f64()
                                .is_some_and(|weight| weight > 0.0)
                            && metrics["depression_budget_respected"] == 1.0
                    })
                };
                ["paired", "no_depression", "no_homeostasis", "neither"]
                    .into_iter()
                    .all(keeps)
                    && ["frozen", "shuffled"].into_iter().all(|name| {
                        g.get(name)
                            .is_some_and(|metrics| metrics["native_recall"] == 0.0)
                    })
                    && g.get("strong_depression").is_some_and(|metrics| {
                        metrics["native_recall"] == 1.0
                            && metrics["native_retained"] == 0.0
                            && metrics["minimum_challenged_weight"] == 0.0
                    })
                    && ["paired", "no_homeostasis", "strong_depression"]
                        .into_iter()
                        .all(|name| {
                            g.get(name)
                                .and_then(|metrics| {
                                    metrics["challenged_depressing_updates"].as_f64()
                                })
                                .is_some_and(|value| value > 0.0)
                        })
                    && ["no_depression", "neither"].into_iter().all(|name| {
                        g.get(name)
                            .is_some_and(|metrics| metrics["challenged_depressing_updates"] == 0.0)
                    })
                    && ["paired", "no_depression", "strong_depression"]
                        .into_iter()
                        .all(|name| {
                            g.get(name)
                                .and_then(|metrics| metrics["intrinsic_updates"].as_f64())
                                .is_some_and(|value| value > 0.0)
                        })
                    && ["no_homeostasis", "neither"].into_iter().all(|name| {
                        g.get(name).is_some_and(|metrics| {
                            metrics["intrinsic_updates"] == 0.0
                                && metrics["structural_updates"] == 0.0
                        })
                    })
            })
            .count();
        Ok(
            json!({"status":"native_regulation", "passed":replay && !groups.is_empty() && supported == groups.len(),
            "replay_checked":replay,"seeds":groups.len(),"seeds_supported":supported}),
        )
    }
}
