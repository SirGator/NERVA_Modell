//! Native anticipation through class-blind delayed afferents.

use super::{
    ESTABLISHED_ARM, FRAME_US, Layers, Network, ProbeTiming, Probes, REPETITIONS, SETTLE_US,
    ScaledRecruitment, Timing, WINDOW_US, chain_patterns, learned_path, shuffle, start,
    unique_symbols,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::{
    core::{NeuronId, NeuronRole, SimTime, Synapse, SynapseId},
    learning::PairStdp,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use serde::Serialize;
use serde_json::{Value, json};

use super::super::{fail, recruited_cell, run_probe, schedule_pair};

const ARMS: [&str; 4] = ["ordered", "reversed", "shuffled", "frozen_transition"];
const METRICS: [&str; 11] = [
    "cues",
    "grounded_cues",
    "grounding_retained",
    "transition_targets",
    "early_hits",
    "early_false_alarms",
    "early_emissions",
    "blocked_early_emissions",
    "opposite_order_hits",
    "matched_probe_controls",
    "settled",
];
const ANCHOR_DELAY_US: u64 = 50;
const TRANSITION_DELAY_US: u64 = 3_000;
const STIMULUS_INTERVAL_US: u64 = 3_650;
const SEQUENCES: usize = 24;
const ANCHOR_WEIGHT: f32 = 1.2;
const FORECAST_EDGE_BASE: u64 = 1 << 32;

pub struct RecruitedPrediction;

fn forecast_cell(layers: Layers, motor: u64) -> u64 {
    motor + layers.inputs
}

/// All motor outputs have the same possible delayed targets, independently
/// of the sensory cues that later recruit them.
fn install(
    simulation: &mut Simulation<PairStdp>,
    layers: Layers,
    plastic: bool,
) -> Result<Vec<SynapseId>> {
    for motor in layers.motor() {
        simulation
            .add_neuron(recruited_cell(
                forecast_cell(layers, motor),
                NeuronRole::Processing,
            )?)
            .map_err(fail)?;
    }
    let anchor = Weight::new(ANCHOR_WEIGHT).map_err(fail)?;
    let mut ids = Vec::new();
    let mut id = FORECAST_EDGE_BASE;
    for source in layers.motor() {
        simulation
            .add_synapse(
                Synapse::new(
                    SynapseId(id),
                    NeuronId(source),
                    NeuronId(forecast_cell(layers, source)),
                    anchor,
                    ANCHOR_DELAY_US,
                    false,
                )
                .map_err(fail)?,
            )
            .map_err(fail)?;
        id += 1;
        for target in layers.motor() {
            let edge = SynapseId(id);
            simulation
                .add_synapse(
                    Synapse::new(
                        edge,
                        NeuronId(source),
                        NeuronId(forecast_cell(layers, target)),
                        Weight::ZERO,
                        TRANSITION_DELAY_US,
                        plastic,
                    )
                    .map_err(fail)?,
                )
                .map_err(fail)?;
            ids.push(edge);
            id += 1;
        }
    }
    Ok(ids)
}

fn grounded(
    probes: &Probes<'_>,
    network: &Network,
    at: u64,
    cues: &[[u64; 2]],
) -> Result<Vec<Option<u64>>> {
    let responses = probes.mixtures(network, at, cues)?;
    Ok(unique_symbols(
        cues.iter()
            .zip(responses)
            .map(|(&cue, [forward, reverse])| {
                forward
                    .output
                    .filter(|_| forward == reverse && learned_path(network, cue, forward))
            })
            .collect(),
    ))
}

#[derive(Serialize)]
struct Forecast {
    inputs: Vec<(u64, u64)>,
    motors: Vec<(u64, u64)>,
    anchors: Vec<(u64, u64)>,
    early: Vec<(u64, u64)>,
    settled: bool,
}

fn forecast(
    network: &Network,
    timing: &ProbeTiming<'_>,
    layers: Layers,
    at: u64,
    cue: [u64; 2],
) -> Result<Forecast> {
    let probe = run_probe(network, timing, at, &cue)?;
    let mut forecast = Forecast {
        inputs: Vec::new(),
        motors: Vec::new(),
        anchors: Vec::new(),
        early: Vec::new(),
        settled: !probe.has_pending_non_homeostasis_events(),
    };
    for event in probe.event_log() {
        match event {
            ObservationEvent::ExternalInput { time, target, .. } => {
                forecast.inputs.push((time.0 - at, target.0));
            }
            ObservationEvent::SpikeEmitted(spike) => {
                let elapsed = spike.time.0 - at;
                let cell = spike.neuron_id.0;
                if layers.motor().contains(&cell) {
                    forecast.motors.push((elapsed, cell));
                } else if (4 * layers.inputs..5 * layers.inputs).contains(&cell) {
                    if elapsed < TRANSITION_DELAY_US {
                        forecast.anchors.push((elapsed, cell));
                    } else if elapsed < STIMULUS_INTERVAL_US {
                        forecast.early.push((elapsed, cell));
                    }
                }
            }
            _ => {}
        }
    }
    Ok(forecast)
}

fn matched_probe_controls(
    full: &Forecast,
    blocked: &Forecast,
    cue: [u64; 2],
    assigned: Option<u64>,
    layers: Layers,
) -> bool {
    let [(time, motor)] = full.motors.as_slice() else {
        return false;
    };
    let same_cue = matches!(full.inputs.as_slice(), [(0, a), (0, b)]
        if [*a, *b] == cue || [*b, *a] == cue);
    same_cue
        && Some(*motor) == assigned
        && full.anchors == [(*time + ANCHOR_DELAY_US, forecast_cell(layers, *motor))]
        && full
            .early
            .iter()
            .all(|(at, _)| *at == *time + TRANSITION_DELAY_US)
        && full.inputs == blocked.inputs
        && full.motors == blocked.motors
        && full.anchors == blocked.anchors
}

fn score(
    forecasts: &[Forecast],
    sequence: &[usize],
    grounding: &[Option<u64>],
    layers: Layers,
) -> (usize, usize) {
    let mut hits = 0;
    let mut false_alarms = 0;
    for (index, &cue) in sequence.iter().enumerate() {
        let expected = sequence
            .get(index + 1)
            .and_then(|&next| grounding[next])
            .map(|id| forecast_cell(layers, id));
        let observed = &forecasts[cue].early;
        if matches!(observed.as_slice(), [(_, cell)] if Some(*cell) == expected) {
            hits += 1;
        } else if !observed.is_empty() {
            false_alarms += 1;
        }
    }
    (hits, false_alarms)
}

impl Scenario for RecruitedPrediction {
    type Config = u64;

    fn name(&self) -> &'static str {
        "recruited_native_prediction"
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
        snapshot["protocol"] = json!("NERVA-Recruited-Prediction/1");
        snapshot["sizes"] = json!([*inputs, 2 * inputs, *inputs, *inputs]);
        snapshot["initialization"] = json!("empty_associative_graph_uniform_prediction_candidates");
        snapshot["forecast"] = json!({
            "anchor_delay_us": ANCHOR_DELAY_US, "anchor_weight": ANCHOR_WEIGHT,
            "transition_delay_us": TRANSITION_DELAY_US,
            "stimulus_interval_us": STIMULUS_INTERVAL_US, "sequences": SEQUENCES,
            "order": arm.name, "plastic_transition_edges": arm.name != "frozen_transition",
            "grounding": "isolated_full_cues_before_sequence_exposure",
            "frozen_probe": "only_current_cue_with_strict_future_stimulus_deadline",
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
            return Err(error("unknown recruited prediction intervention"));
        }
        let layers = Layers { inputs: *inputs };
        let (pairs, mixtures) = chain_patterns(*inputs);
        let cues = pairs.into_iter().chain(mixtures).collect::<Vec<_>>();
        let (mut simulation, pools, mut development) = start(layers, seed, ESTABLISHED_ARM)?;
        let transition_edges = install(&mut simulation, layers, arm.name != "frozen_transition")?;
        let mut rng = seed ^ 0xD6E8_FEB8_6659_FD93;
        let mut time = 1;
        for repetition in 0..REPETITIONS {
            for &cue in &cues {
                development.present(
                    &mut simulation,
                    time,
                    cue,
                    Timing::Inside,
                    repetition,
                    &mut rng,
                )?;
                simulation.drain_event_log();
                time += FRAME_US;
            }
        }
        let probes = Probes {
            layers,
            timing: ProbeTiming {
                pools: &pools,
                window_us: WINDOW_US,
                mixed_offset_us: 0,
            },
        };
        let grounding = grounded(&probes, simulation.network(), time + SETTLE_US, &cues)?;

        let mut order_rng = seed ^ 0x9762_A85B_53CF_9D49;
        let mut order = (0..cues.len()).collect::<Vec<_>>();
        shuffle(&mut order, &mut order_rng);
        if arm.name == "reversed" {
            order.reverse();
        }
        let mut shown = order.clone();
        let mut training_sequences = Vec::new();
        let mut training_settled = true;
        for _ in 0..SEQUENCES {
            if arm.name == "shuffled" {
                shuffle(&mut shown, &mut order_rng);
            }
            training_sequences.push(shown.clone());
            for &index in &shown {
                schedule_pair(
                    &mut simulation,
                    time,
                    cues[index],
                    Timing::Synchronous,
                    0,
                    &mut rng,
                )?;
                time += STIMULUS_INTERVAL_US;
            }
            time += SETTLE_US;
            development.advance(&mut simulation, SimTime(time))?;
            training_settled &= !simulation.has_pending_non_homeostasis_events();
            simulation.drain_event_log();
        }
        let at = time + SETTLE_US;
        let network = simulation.network();
        let after = grounded(&probes, network, at, &cues)?;
        let mut blocked = network.clone();
        for id in transition_edges {
            blocked
                .synapse_mut(id)
                .ok_or_else(|| error("forecast edge is missing"))?
                .set_enabled(false);
        }
        let mut forecasts = Vec::new();
        let mut blocked_forecasts = Vec::new();
        for &cue in &cues {
            forecasts.push(forecast(network, &probes.timing, layers, at, cue)?);
            blocked_forecasts.push(forecast(&blocked, &probes.timing, layers, at, cue)?);
        }
        let (hits, false_alarms) = score(&forecasts, &order, &grounding, layers);
        let opposite = order.iter().rev().copied().collect::<Vec<_>>();
        let matched = cues
            .iter()
            .enumerate()
            .filter(|&(index, cue)| {
                matched_probe_controls(
                    &forecasts[index],
                    &blocked_forecasts[index],
                    *cue,
                    grounding[index],
                    layers,
                )
            })
            .count();
        let values = [
            cues.len(),
            grounding.iter().flatten().count(),
            super::maintained(&grounding, &after),
            cues.len() - 1,
            hits,
            false_alarms,
            forecasts.iter().map(|probe| probe.early.len()).sum(),
            blocked_forecasts
                .iter()
                .map(|probe| probe.early.len())
                .sum(),
            score(&forecasts, &opposite, &grounding, layers).0,
            matched,
            usize::from(
                training_settled
                    && forecasts
                        .iter()
                        .chain(&blocked_forecasts)
                        .all(|probe| probe.settled),
            ),
        ];
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(values)
                .map(|(key, value)| (key.into(), value as f64))
                .collect(),
            details: json!({"cues": cues, "grounding": grounding, "after": after,
                "training_sequences": training_sequences, "score_order": order,
                "forecasts": forecasts, "blocked_forecasts": blocked_forecasts}),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let all = |arm: &str, predicate: fn(&Value) -> bool| {
            let mut matching = records
                .iter()
                .filter(|row| row["job"]["intervention"] == arm)
                .peekable();
            matching.peek().is_some() && matching.all(|row| predicate(&row["metrics"]))
        };
        let complete = |m: &Value| {
            m["early_hits"] == m["transition_targets"]
                && m["opposite_order_hits"].as_f64() == Some(0.0)
                && m["early_false_alarms"].as_f64() == Some(0.0)
        };
        let ordered = all("ordered", complete) && all("reversed", complete);
        let shuffled = all("shuffled", |m| {
            m["early_hits"].as_f64() < m["transition_targets"].as_f64()
        });
        let frozen = all("frozen_transition", |m| {
            m["early_emissions"].as_f64() == Some(0.0)
        });
        let grounded = !records.is_empty()
            && records.iter().all(|row| {
                let m = &row["metrics"];
                m["grounding_retained"] == m["cues"]
                    && m["grounded_cues"] == m["cues"]
                    && m["matched_probe_controls"] == m["cues"]
                    && m["settled"].as_f64() == Some(1.0)
                    && m["blocked_early_emissions"].as_f64() == Some(0.0)
            });
        Ok(
            json!({"status":"recruited_native_prediction","passed":replay && ordered && shuffled && frozen && grounded,
            "replay_checked":replay,"both_orders_complete":ordered,
            "shuffled_lower":shuffled,"frozen_quiet":frozen,"grounded_and_settled":grounded}),
        )
    }
}
