//! Forecasts conditioned on two separately observed cues.

use super::super::super::{development::start_configured, run_probe_inputs};
use super::{
    ANCHOR_DELAY_US, ESTABLISHED_ARM, FORECAST_EDGE_BASE, Layers, ProbeTiming, Probes, SEQUENCES,
    SETTLE_US, STIMULUS_INTERVAL_US, TRANSITION_DELAY_US, TrainingClock, WINDOW_US, chain_patterns,
    fail, forecast_cell, grounded, shuffle,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::{
    config::NeuronConfig,
    core::{Network, Neuron, NeuronId, NeuronRole, Polarity, SimTime, Synapse, SynapseId},
    development::{ConfirmedGrowthConfig, ConfirmedGrowthDomain},
    learning::{ArrivalConfirmationConfig, ArrivalConfirmationSite, PairStdp},
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use serde::Serialize;
use serde_json::{Value, json};

mod replacement;
pub use replacement::RecruitedContextReplacement;

const ARMS: [&str; 3] = ["paired_context", "decorrelated", "frozen_candidates"];
const METRICS: [&str; 12] = [
    "grounded_cues",
    "retained_cues",
    "forecast_targets",
    "forecast_hits",
    "forecast_false_alarms",
    "blocked_long_silent",
    "blocked_short_silent",
    "old_only_silent",
    "current_only_silent",
    "misaligned_silent",
    "matched_native_motors",
    "settled",
];
const CONFIRMATION_WINDOW_US: u64 = 800;
const POTENTIATION: f32 = 0.75;
const DEPRESSION: f32 = 0.22;
const OLD_ONSET_US: u64 = 1_000;
const CURRENT_ONSET_US: u64 = OLD_ONSET_US + STIMULUS_INTERVAL_US;
const TARGET_ONSET_US: u64 = CURRENT_ONSET_US + STIMULUS_INTERVAL_US;
const EARLY_WINDOW_US: u64 = 400;
const OLD_PROBE_ONSETS_US: [u64; 3] = [925, OLD_ONSET_US, 1075];
const MOTOR_LATENCY_US: u64 = 500;
const FORECAST_THRESHOLD: f32 = 2.6;
const FORECAST_TAU_US: f32 = 600.0;
const OBSERVATION_WEIGHT: f32 = 3.2;

pub struct RecruitedContextPrediction;

#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize)]
struct Probe {
    inputs: Vec<(u64, u64)>,
    motors: Vec<(u64, u64)>,
    forecasts: Vec<(u64, u64)>,
    settled: bool,
}

impl Probe {
    fn anticipations(&self, layers: Layers) -> impl Iterator<Item = (u64, u64)> + '_ {
        self.forecasts.iter().copied().filter(move |&event| {
            !self
                .motors
                .iter()
                .any(|&(at, motor)| event == (at + ANCHOR_DELAY_US, forecast_cell(layers, motor)))
        })
    }

    fn exact(&self, layers: Layers, expected: Option<u64>) -> bool {
        let mut observed = self.anticipations(layers);
        observed.next().is_some_and(|(at, cell)| {
            Some(cell) == expected
                && (TARGET_ONSET_US - EARLY_WINDOW_US..TARGET_ONSET_US).contains(&at)
                && observed.next().is_none()
        })
    }

    fn motor_anchors(&self, layers: Layers) -> bool {
        self.motors.iter().all(|&(at, motor)| {
            self.forecasts
                .contains(&(at + ANCHOR_DELAY_US, forecast_cell(layers, motor)))
        })
    }
}

fn probe(
    network: &Network,
    timing: &ProbeTiming<'_>,
    layers: Layers,
    at: u64,
    cues: &[(u64, [u64; 2])],
) -> Result<Probe> {
    let inputs = cues
        .iter()
        .flat_map(|&(onset, pair)| pair.map(|source| (onset, source)));
    let simulation = run_probe_inputs(network, timing, at, inputs, SETTLE_US)?;
    let mut result = Probe {
        settled: !simulation.has_pending_non_homeostasis_events(),
        ..Probe::default()
    };
    for event in simulation.event_log() {
        match event {
            ObservationEvent::ExternalInput { time, target, .. } => {
                result.inputs.push((time.0 - at, target.0));
            }
            ObservationEvent::SpikeEmitted(spike)
                if layers.motor().contains(&spike.neuron_id.0) =>
            {
                result.motors.push((spike.time.0 - at, spike.neuron_id.0));
            }
            ObservationEvent::SpikeEmitted(spike)
                if (4 * layers.inputs..5 * layers.inputs).contains(&spike.neuron_id.0) =>
            {
                result
                    .forecasts
                    .push((spike.time.0 - at, spike.neuron_id.0));
            }
            _ => {}
        }
    }
    Ok(result)
}

fn blocked(network: &Network, edges: &[SynapseId]) -> Result<Network> {
    let mut copy = network.clone();
    for &edge in edges {
        copy.synapse_mut(edge)
            .ok_or_else(|| error("missing contextual afferent"))?
            .set_enabled(false);
    }
    Ok(copy)
}

#[derive(Serialize)]
struct Case {
    history: [usize; 3],
    expected_forecast: Option<u64>,
    nominal: [Probe; 3],
    without_long: Probe,
    without_short: Probe,
    old_only: Probe,
    current_only: Probe,
    misaligned: Probe,
}

impl Scenario for RecruitedContextPrediction {
    type Config = u64;

    fn name(&self) -> &'static str {
        "recruited_native_context_prediction"
    }

    fn default_config(&self) -> u64 {
        16
    }

    fn set_parameter(&self, config: &mut u64, key: &str, value: &Value) -> Result<()> {
        super::RecruitedPrediction.set_parameter(config, key, value)
    }

    fn validate(&self, config: &u64) -> Result<()> {
        super::RecruitedPrediction.validate(config)?;
        if *config < 16 {
            return Err(error(
                "context prediction requires eight disjoint cue pairs",
            ));
        }
        Ok(())
    }

    fn snapshot(&self, &inputs: &u64, seed: u64, arm: &Intervention) -> Value {
        json!({
            "protocol": "NERVA-Recruited-Context-Prediction/1", "seed": seed,
            "input_neurons": inputs, "total_neurons": 5 * inputs, "intervention": arm.name,
            "grounding": "eight_seeded_disjoint_pairs",
            "training": "balanced_two_by_two_context_current_cue_with_four_distinct_successors",
            "repetitions": SEQUENCES, "interval_us": STIMULUS_INTERVAL_US,
            "recruitment_window_us": WINDOW_US, "short_delay_us": TRANSITION_DELAY_US,
            "long_delay_us": TRANSITION_DELAY_US + STIMULUS_INTERVAL_US,
            "anchor_delay_us": ANCHOR_DELAY_US, "observation_weight": OBSERVATION_WEIGHT,
            "forecast_threshold": FORECAST_THRESHOLD, "forecast_tau_us": FORECAST_TAU_US,
            "confirmation": {"window_us": CONFIRMATION_WINDOW_US,
                "potentiation": POTENTIATION, "depression": DEPRESSION},
            "probe_old_onsets_us": OLD_PROBE_ONSETS_US, "probe_current_onset_us": CURRENT_ONSET_US,
            "probe_target_onset_us": TARGET_ONSET_US, "probe_early_window_us": EARLY_WINDOW_US,
            "probe": "observes_native_forecast_spikes_without_showing_successor",
        })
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
        self.run_tissue(inputs, seed, arm, false)
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        evaluate_context(self.name(), records, replay)
    }
}

impl RecruitedContextPrediction {
    fn run_tissue(
        &self,
        inputs: &u64,
        seed: u64,
        arm: &Intervention,
        grows: bool,
    ) -> Result<TrialMetrics> {
        if !ARMS.contains(&arm.name.as_str()) {
            return Err(error("unknown contextual prediction intervention"));
        }
        let layers = Layers { inputs: *inputs };
        let (cues, mut rng) = shuffled_cues(layers, seed);

        let sites = sites(layers, !grows);
        let plastic = arm.name != "frozen_candidates";
        let (mut simulation, pools, mut development) =
            start_configured(layers, seed, ESTABLISHED_ARM, |rule, _| {
                if grows {
                    return Ok(rule);
                }
                rule.with_arrival_confirmation(ArrivalConfirmationConfig {
                    window_us: CONFIRMATION_WINDOW_US,
                    potentiation: POTENTIATION,
                    depression: DEPRESSION,
                    sites: sites.clone(),
                })
                .map_err(fail)
            })?;
        install(&mut simulation, layers, &sites, (!grows).then_some(plastic))?;
        let initial_candidates = Banks::from_network(simulation.network(), layers).count();
        if grows && plastic {
            simulation = simulation
                .with_confirmed_growth(growth_config(layers, &sites, 8))
                .map_err(fail)?;
        }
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
        let learned = grounded(&probes, simulation.network(), clock.time + SETTLE_US, &cues)?;
        let mut episode_order = [0, 1, 2, 3];
        let mut training = Vec::new();
        let mut training_settled = true;
        for sweep in 0..SEQUENCES {
            shuffle(&mut episode_order, &mut rng);
            for case in episode_order {
                let successor = if arm.name == "decorrelated" {
                    (case + sweep) % 4
                } else {
                    case
                };
                let episode = [case / 2, 2 + case % 2, 4 + successor];
                training.push(episode);
                training_settled &=
                    clock.sequence(&mut simulation, &mut development, &cues, &episode)?;
            }
        }

        let at = clock.time + SETTLE_US;
        let network = simulation.network();
        let banks = Banks::from_network(network, layers);
        let without_long = blocked(network, &banks.long)?;
        let without_short = blocked(network, &banks.short)?;
        let retained = grounded(&probes, network, at, &cues)?;
        let mut cases = Vec::new();
        let mut matched = 0;
        for case in 0..4 {
            let history = [case / 2, 2 + case % 2, 4 + case];
            let [old, current, target] = history;
            let expected = learned[target].map(|id| forecast_cell(layers, id));
            let examine = |network, stimuli: &[(u64, [u64; 2])]| {
                probe(network, &probes.timing, layers, at, stimuli)
            };
            let old_cue = cues[old];
            let current_cue = (CURRENT_ONSET_US, cues[current]);
            let nominal = |onset| examine(network, &[(onset, old_cue), current_cue]);
            let [early, exact, late] = OLD_PROBE_ONSETS_US;
            let standard = [(exact, old_cue), current_cue];
            let row = Case {
                history,
                expected_forecast: expected,
                nominal: [nominal(early)?, nominal(exact)?, nominal(late)?],
                without_long: examine(&without_long, &standard)?,
                without_short: examine(&without_short, &standard)?,
                old_only: examine(network, &standard[..1])?,
                current_only: examine(network, &standard[1..])?,
                misaligned: examine(network, &[(0, old_cue), current_cue])?,
            };
            let known_motors = |onset, has_old: bool, has_current: bool| {
                has_old
                    .then_some((onset + MOTOR_LATENCY_US, learned[old]))
                    .into_iter()
                    .chain(
                        has_current
                            .then_some((CURRENT_ONSET_US + MOTOR_LATENCY_US, learned[current])),
                    )
                    .map(|(time, cell)| cell.map(|id| (time, id)))
                    .collect::<Option<Vec<_>>>()
            };
            let controls = [
                (&row.without_long, exact, true, true),
                (&row.without_short, exact, true, true),
                (&row.old_only, exact, true, false),
                (&row.current_only, exact, false, true),
                (&row.misaligned, 0, true, true),
            ];
            let with_timings = row
                .nominal
                .iter()
                .zip(OLD_PROBE_ONSETS_US)
                .map(|(probe, onset)| (probe, onset, true, true));
            if with_timings
                .chain(controls)
                .all(|(probe, onset, has_old, has_current)| {
                    probe.settled
                        && probe.motor_anchors(layers)
                        && known_motors(onset, has_old, has_current).as_ref() == Some(&probe.motors)
                })
                && row.without_long.inputs == row.nominal[1].inputs
                && row.without_short.inputs == row.nominal[1].inputs
            {
                matched += 1;
            }
            cases.push(row);
        }
        let forecasts = cases.iter().flat_map(|case| {
            case.nominal
                .iter()
                .map(|probe| (probe, case.expected_forecast))
        });
        let silent = |select: fn(&Case) -> &Probe| {
            cases
                .iter()
                .filter(|case| select(case).anticipations(layers).next().is_none())
                .count()
        };
        let counts = [
            learned.iter().flatten().count(),
            super::super::maintained(&learned, &retained),
            cases.len() * OLD_PROBE_ONSETS_US.len(),
            forecasts
                .clone()
                .filter(|(probe, target)| probe.exact(layers, *target))
                .count(),
            forecasts
                .filter(|(probe, target)| {
                    probe.anticipations(layers).next().is_some() && !probe.exact(layers, *target)
                })
                .count(),
            silent(|case| &case.without_long),
            silent(|case| &case.without_short),
            silent(|case| &case.old_only),
            silent(|case| &case.current_only),
            silent(|case| &case.misaligned),
            matched,
            usize::from(training_settled),
        ];
        let mut result = TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(counts)
                .map(|(key, value)| (key.into(), value as f64))
                .collect(),
            details: json!({"cues": cues, "training_episodes": training, "grounded": learned,
                "retained": retained, "cases": cases}),
        };
        if grows {
            result
                .values
                .insert("initial_candidates".into(), initial_candidates as f64);
            result
                .values
                .insert("formed_candidates".into(), banks.count() as f64);
            result.details["formed_candidates"] = json!(
                banks
                    .short
                    .iter()
                    .chain(&banks.long)
                    .filter_map(|&id| network.synapse(id))
                    .map(|edge| json!({"source":edge.pre().0, "target":edge.post().0,
                    "delay_us":edge.delay_us(), "weight":edge.weight().get()}))
                    .collect::<Vec<_>>()
            );
        }
        Ok(result)
    }
}

fn evaluate_context(name: &str, records: &[Value], replay: bool) -> Result<Value> {
    let all = |arm: &str, check: fn(&Value) -> bool| {
        let mut rows = records
            .iter()
            .filter(|row| row["job"]["intervention"] == arm)
            .peekable();
        rows.peek().is_some() && rows.all(|row| check(&row["metrics"]))
    };
    let ground = !records.is_empty()
        && records.iter().all(|row| {
            let metrics = &row["metrics"];
            metrics["grounded_cues"].as_f64() == Some(8.0)
                && metrics["retained_cues"].as_f64() == Some(8.0)
                && metrics["matched_native_motors"].as_f64() == Some(4.0)
                && metrics["settled"].as_f64() == Some(1.0)
        });
    let selected = all("paired_context", |metrics| {
        metrics["forecast_hits"] == metrics["forecast_targets"]
            && metrics["forecast_false_alarms"].as_f64() == Some(0.0)
            && [
                "blocked_long_silent",
                "blocked_short_silent",
                "old_only_silent",
                "current_only_silent",
                "misaligned_silent",
            ]
            .iter()
            .all(|key| metrics[key].as_f64() == Some(4.0))
    });
    let frozen = all("frozen_candidates", |metrics| {
        metrics["forecast_hits"].as_f64() == Some(0.0)
            && metrics["forecast_false_alarms"].as_f64() == Some(0.0)
    });
    let decorrelated = all("decorrelated", |metrics| {
        metrics["forecast_hits"].as_f64() == Some(0.0)
            && metrics["forecast_false_alarms"].as_f64() == Some(0.0)
    });
    Ok(
        json!({"status": name, "passed": replay && ground && selected && frozen && decorrelated,
            "replay_checked": replay, "grounded_and_matched": ground, "native_context_forecasts": selected,
            "frozen_control": frozen, "decorrelated_control": decorrelated}),
    )
}

pub struct RecruitedContextGrowth;

impl Scenario for RecruitedContextGrowth {
    type Config = u64;

    fn name(&self) -> &'static str {
        "recruited_native_context_growth"
    }

    fn default_config(&self) -> u64 {
        RecruitedContextPrediction.default_config()
    }

    fn set_parameter(&self, config: &mut u64, key: &str, value: &Value) -> Result<()> {
        RecruitedContextPrediction.set_parameter(config, key, value)
    }

    fn validate(&self, config: &u64) -> Result<()> {
        if !(16..=256).contains(config) || !config.is_multiple_of(2) {
            return Err(error(
                "context growth requires an even input_neurons between 16 and 256",
            ));
        }
        Ok(())
    }

    fn snapshot(&self, config: &u64, seed: u64, arm: &Intervention) -> Value {
        let mut snapshot = RecruitedContextPrediction.snapshot(config, seed, arm);
        snapshot["protocol"] = json!("NERVA-Recruited-Context-Growth/1");
        snapshot["formation"] = json!({
            "initial_candidates": 0,
            "trigger": "local_observation_afferent_arrival",
            "qualification": "delay_aligned_recent_source_spike_in_same_domain",
            "initial_candidate_weight": 0,
            "candidates_per_delay": 8,
        });
        snapshot
    }

    fn interventions(&self) -> Vec<Intervention> {
        RecruitedContextPrediction.interventions()
    }

    fn metric_names(&self) -> Vec<&'static str> {
        METRICS
            .into_iter()
            .chain(["initial_candidates", "formed_candidates"])
            .collect()
    }

    fn run(&self, inputs: &u64, seed: u64, arm: &Intervention) -> Result<TrialMetrics> {
        self.validate(inputs)?;
        RecruitedContextPrediction.run_tissue(inputs, seed, arm, true)
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let mut decision = evaluate_context(self.name(), records, replay)?;
        let formed = records.iter().all(|row| {
            let metrics = &row["metrics"];
            let contacts = metrics["formed_candidates"].as_f64();
            metrics["initial_candidates"].as_f64() == Some(0.0)
                && if row["job"]["intervention"] == "frozen_candidates" {
                    contacts == Some(0.0)
                } else {
                    contacts.is_some_and(|count| count > 0.0)
                }
        });
        decision["passed"] = json!(decision["passed"].as_bool() == Some(true) && formed);
        decision["local_growth"] = json!(formed);
        Ok(decision)
    }
}

fn shuffled_cues(layers: Layers, seed: u64) -> (Vec<[u64; 2]>, u64) {
    let (mut cues, _) = chain_patterns(layers.inputs);
    let mut rng = seed ^ 0xD176_5509_EBA1_C31F;
    shuffle(&mut cues, &mut rng);
    cues.truncate(8);
    (cues, rng)
}

fn growth_config(
    layers: Layers,
    sites: &[ArrivalConfirmationSite],
    candidates_per_delay: usize,
) -> ConfirmedGrowthConfig {
    ConfirmedGrowthConfig {
        delays_us: vec![
            TRANSITION_DELAY_US,
            TRANSITION_DELAY_US + STIMULUS_INTERVAL_US,
        ],
        window_us: CONFIRMATION_WINDOW_US,
        candidates_per_delay,
        potentiation: POTENTIATION,
        depression: DEPRESSION,
        domains: vec![ConfirmedGrowthDomain {
            sources: layers.motor().map(NeuronId).collect(),
            observations: sites.iter().map(|site| site.observation).collect(),
        }],
    }
}

struct Banks {
    short: Vec<SynapseId>,
    long: Vec<SynapseId>,
}

impl Banks {
    fn from_network(network: &Network, layers: Layers) -> Self {
        let mut banks = Self {
            short: Vec::new(),
            long: Vec::new(),
        };
        for edge in network
            .synapses()
            .filter(|edge| (4 * layers.inputs..5 * layers.inputs).contains(&edge.post().0))
        {
            match edge.delay_us() {
                TRANSITION_DELAY_US => banks.short.push(edge.id()),
                delay if delay == TRANSITION_DELAY_US + STIMULUS_INTERVAL_US => {
                    banks.long.push(edge.id())
                }
                _ => {}
            }
        }
        banks
    }

    fn count(&self) -> usize {
        self.short.len() + self.long.len()
    }
}

fn sites(layers: Layers, dense: bool) -> Vec<ArrivalConfirmationSite> {
    let columns = 1 + 2 * layers.inputs;
    (0..layers.inputs)
        .map(|target| {
            let base = FORECAST_EDGE_BASE + target * columns;
            ArrivalConfirmationSite {
                target: NeuronId(4 * layers.inputs + target),
                observation: SynapseId(base),
                candidates: if dense {
                    (base + 1..base + columns).map(SynapseId).collect()
                } else {
                    Vec::new()
                },
            }
        })
        .collect()
}

fn install(
    simulation: &mut Simulation<PairStdp>,
    layers: Layers,
    sites: &[ArrivalConfirmationSite],
    candidate_plasticity: Option<bool>,
) -> Result<()> {
    let anchor = Weight::new(OBSERVATION_WEIGHT).map_err(fail)?;
    for (motor, site) in layers.motor().zip(sites) {
        let cell = Neuron::new(
            site.target,
            Position3D::ORIGIN,
            Polarity::Excitatory,
            Some(NeuronRole::Processing),
            NeuronConfig {
                resting_potential: 0.0,
                reset_potential: 0.0,
                threshold: FORECAST_THRESHOLD,
                membrane_tau_us: FORECAST_TAU_US,
                refractory_period_us: 1_000,
                ..Default::default()
            },
            SimTime::ZERO,
        )
        .map_err(fail)?;
        simulation.add_neuron(cell).map_err(fail)?;
        simulation
            .add_synapse(
                Synapse::new(
                    site.observation,
                    NeuronId(motor),
                    site.target,
                    anchor,
                    ANCHOR_DELAY_US,
                    false,
                )
                .map_err(fail)?,
            )
            .map_err(fail)?;
        if let Some(plastic) = candidate_plasticity {
            let (short_ids, long_ids) = site.candidates.split_at(layers.inputs as usize);
            for (ids, delay) in [
                (short_ids, TRANSITION_DELAY_US),
                (long_ids, TRANSITION_DELAY_US + STIMULUS_INTERVAL_US),
            ] {
                for (source, &id) in layers.motor().zip(ids) {
                    simulation
                        .add_synapse(
                            Synapse::new(
                                id,
                                NeuronId(source),
                                site.target,
                                Weight::ZERO,
                                delay,
                                plastic,
                            )
                            .map_err(fail)?,
                        )
                        .map_err(fail)?;
                }
            }
        }
    }
    Ok(())
}
