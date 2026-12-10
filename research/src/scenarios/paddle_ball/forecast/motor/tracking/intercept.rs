//! Learn an early landing-region signal from consecutive images and later visual contact.
use super::super::super::{fingerprint, start};
use super::super::{MOTOR_DELAY, Practice, cell_with_polarity};
use super::{
    Ball, Court, Draw, FLOW, FRAME, Family, HORIZON, ORIGIN, PADDLE_CENTERS, PADDLE_ROW, PIXEL,
    PIXELS, SIZE, Sight, Steering, cell, disable_calibration_outputs, explore, fail, id,
    install_feedback, link, motor_circuit, motor_contacts, present, routes, validation_trials,
    wiring_for_seed,
};
use crate::{
    Result, error, fingerprint_debug,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::{
    config::{LearningConfig, RuntimeConfig},
    core::{Network, NeuronId, NeuronRole, Polarity, SimTime, SynapseId},
    development::{ConfirmedGrowthConfig, ConfirmedGrowthDomain},
    learning::PairStdp,
    runtime::Simulation,
};
use serde::Serialize;
use serde_json::{Value, json};

pub struct PaddleIntercept;
pub const INTERCEPT_PARAMETERS: [&str; 1] = ["visual_episodes"];
const ARMS: [&str; 4] = [
    "predictive",
    "no_carry",
    "blocked_forecast",
    "frozen_forecast",
];
const METRICS: [&str; 13] = [
    "physical_neurons",
    "visual_contacts",
    "formed_motor_contacts",
    "first_contact_catches",
    "bounce_catches",
    "fast_catches",
    "unseen_lane_catches",
    "slow_catches",
    "settling_catches",
    "predicted_frames",
    "ambiguous_forecast_frames",
    "carried_frames",
    "first_forecast_lead_frames",
];

const COLUMNS: [u64; 5] = [2, 5, 8, 11, 13];
const HISTORY_FIRST: u64 = 2_048;
const PREDICTION_FIRST: u64 = 16_384;
const SUPPRESS: u64 = PREDICTION_FIRST + COLUMNS.len() as u64;
const REACTIVE_FLOW: u64 = SUPPRESS + 1;
const CARRY_SUPPRESS: u64 = REACTIVE_FLOW + 2;
const CARRY_FIRST: u64 = CARRY_SUPPRESS + 1;
const PREDICTIVE_GATE: u64 = CARRY_FIRST + COLUMNS.len() as u64;
const RETINA_DELAY: u64 = 20;
const LAG_DELAY: u64 = 80;
const LEARNED_DELAY: u64 = 20;
const TARGET_US: u64 = RETINA_DELAY + LAG_DELAY + LEARNED_DELAY;
const TARGET_ANCHOR: u64 = 20;
const WINDOW: u64 = 16 * FRAME + 300;
const GAP: u64 = 18 * FRAME;
const LAST_PREDICTIVE_ROW: usize = 11;
const EXPLORATION_ROUNDS: usize = 16;
const PREDICTIVE_MOTOR_US: u64 = TARGET_US + 60 + 30 + MOTOR_DELAY;
const REACTIVE_MOTOR_US: u64 = 440;
const CARRY_US: u64 = 275;
const CARRY_MOTOR_US: u64 = CARRY_US + 60 + 30 + MOTOR_DELAY;

pub(super) fn forecast_column(neuron: u64) -> Option<u64> {
    let index = neuron.checked_sub(PREDICTION_FIRST)?;
    COLUMNS.get(index as usize).copied()
}

pub(super) fn carried_column(neuron: u64) -> Option<u64> {
    let index = neuron.checked_sub(CARRY_FIRST)?;
    COLUMNS.get(index as usize).copied()
}

pub(super) fn is_motion_neuron(neuron: u64) -> bool {
    (HISTORY_FIRST..PREDICTION_FIRST).contains(&neuron)
}

fn visual_model(frozen: bool) -> Result<Simulation<PairStdp>> {
    let retina = start(false, 1)?;
    let mut network = retina.network().clone();
    let mut sources = Vec::new();
    let mut marker = HISTORY_FIRST;
    for (lag, max_dx, rise) in [(1, 2, 0..=2), (2, 4, 1..=3)] {
        for y in 2..=LAST_PREDICTIVE_ROW {
            for x in 1..SIZE - 1 {
                for dy in rise.clone().filter(|&dy| dy < y) {
                    for dx in -max_dx..=max_dx {
                        let Some(past_x) = x.checked_add_signed(dx) else {
                            continue;
                        };
                        if !(1..SIZE - 1).contains(&past_x) {
                            continue;
                        }
                        cell(&mut network, marker, NeuronRole::Processing, 1.8, 1_000)?;
                        link(
                            &mut network,
                            PIXELS + id(past_x, y - dy),
                            marker,
                            1.1,
                            lag * FRAME + LAG_DELAY,
                        )?;
                        link(&mut network, PIXELS + id(x, y), marker, 1.1, LAG_DELAY)?;
                        sources.push(NeuronId(marker));
                        marker += 1;
                    }
                }
            }
        }
    }

    let mut observations = Vec::new();
    for (index, columns) in [
        (0, 1..=3),
        (1, 4..=6),
        (2, 7..=9),
        (3, 10..=12),
        (4, 13..=14),
    ] {
        // Retinotopic pooling gives the landing regions a fixed receptive field.
        let observation = PREDICTION_FIRST + COLUMNS.len() as u64 + 512 + index;
        cell(
            &mut network,
            observation,
            NeuronRole::Processing,
            1.0,
            1_000,
        )?;
        sources.push(NeuronId(observation));
        let target = PREDICTION_FIRST + index;
        cell(&mut network, target, NeuronRole::Processing, 2.3, 1_000)?;
        for column in columns {
            link(
                &mut network,
                PIXELS + id(column, PADDLE_ROW),
                observation,
                1.2,
                10,
            )?;
        }
        observations.push(link(
            &mut network,
            observation,
            target,
            2.5,
            TARGET_ANCHOR - 10,
        )?);
    }
    let rule = PairStdp::new(&LearningConfig {
        max_weight: 2.0,
        a_plus: 0.0,
        a_minus: 0.0,
        ..Default::default()
    });
    let slots = sources.len();
    let mut model = Simulation::new(network, rule, RuntimeConfig::default(), 1_024.0)
        .map_err(fail)?
        .with_confirmed_growth(ConfirmedGrowthConfig {
            delays_us: vec![LEARNED_DELAY],
            window_us: WINDOW,
            candidates_per_delay: slots,
            potentiation: 0.42,
            depression: 0.23,
            domains: vec![ConfirmedGrowthDomain {
                sources,
                observations,
            }],
        })
        .map_err(fail)?;
    if frozen {
        model.freeze_learning();
    }
    Ok(model)
}

pub(in super::super) fn install_steering(network: &mut Network, first: u64) -> Result<()> {
    for direction in 0..2 {
        cell(
            network,
            REACTIVE_FLOW + direction,
            NeuronRole::Processing,
            1.0,
            1_000,
        )?;
        link(
            network,
            REACTIVE_FLOW + direction,
            FLOW + direction,
            1.2,
            30,
        )?;
    }
    cell_with_polarity(
        network,
        SUPPRESS,
        NeuronRole::Processing,
        1.0,
        1_000,
        Polarity::Inhibitory,
    )?;
    for direction in 0..2 {
        link(network, SUPPRESS, REACTIVE_FLOW + direction, 2.0, 270)?;
    }
    install_feedback(network, first, REACTIVE_FLOW, 300)?;

    // A fresh forecast vetoes the retained signal. In its absence the
    // preceding forecast may drive one further frame and veto reactive steering.
    cell_with_polarity(
        network,
        CARRY_SUPPRESS,
        NeuronRole::Processing,
        1.0,
        1_000,
        Polarity::Inhibitory,
    )?;
    for direction in 0..2 {
        link(network, CARRY_SUPPRESS, REACTIVE_FLOW + direction, 2.0, 115)?;
    }
    for index in 0..COLUMNS.len() as u64 {
        let target = PREDICTION_FIRST + index;
        let carry = CARRY_FIRST + index;
        cell(network, carry, NeuronRole::Processing, 1.0, 1_000)?;
        link(network, target, SUPPRESS, 1.2, 10)?;
        link(network, target, carry, 1.2, FRAME + CARRY_US - TARGET_US)?;
        link(network, SUPPRESS, carry, 2.0, CARRY_US - TARGET_US - 10)?;
        link(network, carry, CARRY_SUPPRESS, 1.2, 10)?;
    }
    let mut gate = PREDICTIVE_GATE;
    for (first, arrival) in [(PREDICTION_FIRST, TARGET_US), (CARRY_FIRST, CARRY_US)] {
        for (index, column) in COLUMNS.into_iter().enumerate() {
            let target = first + index as u64;
            for paddle in 2..SIZE - 2 {
                let error = column as i64 - paddle as i64;
                if error.abs() <= 1 {
                    continue;
                }
                cell(network, gate, NeuronRole::Processing, 1.8, 1_000)?;
                link(network, target, gate, 1.1, 60)?;
                link(
                    network,
                    PADDLE_CENTERS + (paddle - 2) as u64,
                    gate,
                    1.1,
                    arrival + 60 - RETINA_DELAY,
                )?;
                link(network, gate, FLOW + u64::from(error > 0), 1.2, 30)?;
                gate += 1;
            }
        }
    }
    Ok(())
}

#[derive(Serialize)]
struct SeenEpisode {
    initial: Court,
    terminal_digest: String,
    frames: u64,
}

#[derive(Serialize)]
pub(super) struct LearningFrame {
    episodes: usize,
    formed: usize,
    connections: Vec<(u64, u64, f32)>,
}

fn learning_frame(model: &Simulation<PairStdp>, episodes: usize) -> LearningFrame {
    let mut connections = Vec::new();
    let mut formed = 0;
    for edge in model.network().synapses() {
        if edge.is_plastic()
            && let Some(column) = forecast_column(edge.post().0)
        {
            formed += 1;
            if edge.is_enabled() && edge.weight().get() > 0.0 {
                connections.push((edge.pre().0, column, edge.weight().get()));
            }
        }
    }
    LearningFrame {
        episodes,
        formed,
        connections,
    }
}

fn curriculum(
    seed: u64,
    episodes: usize,
    model: &mut Simulation<PairStdp>,
    record_neurons: bool,
) -> Result<(u64, String, Vec<LearningFrame>)> {
    let mut draw = Draw(seed ^ 0x83a5_b2bb_78f3_163f);
    let mut start = 0;
    let mut seen = Vec::with_capacity(episodes);
    let mut growth = Vec::new();
    let checkpoints = [episodes / 8, episodes / 4, episodes / 2, episodes];
    if record_neurons {
        growth.push(learning_frame(model, 0));
    }
    for episode in 1..=episodes {
        let initial = Court {
            paddle: 2 + (draw.next() % 12) as i32,
            ball: Some(Ball {
                x: (1 + (draw.next() % 13) as i32) * PIXEL + (draw.next() % 64) as i32,
                y: (1 + (draw.next() % 7) as i32) * PIXEL + (draw.next() % 64) as i32,
                vx: (draw.next() % 29) as i32 - 14,
                vy: 7 + (draw.next() % 5) as i32,
            }),
        };
        let mut world = initial;
        let mut terminal = None;
        for frame in 0..HORIZON as u64 {
            let at = start + ORIGIN + frame * FRAME;
            present(model, at, &world.observe().map_err(fail)?, 1)?;
            if let Some(contact) = world.advance(None).map_err(fail)? {
                // Capture the ball at the plane before the world drops or reflects it.
                let on_plane = Court {
                    ball: Some(Ball {
                        x: contact.x,
                        y: PADDLE_ROW as i32 * PIXEL,
                        vx: 0,
                        vy: 0,
                    }),
                    ..world
                }
                .observe()
                .map_err(fail)?;
                present(model, at + FRAME, &on_plane, 1)?;
                terminal = Some(SeenEpisode {
                    initial,
                    terminal_digest: fingerprint(on_plane.rgb()),
                    frames: frame + 1,
                });
                start = at + FRAME + GAP;
                break;
            }
        }
        seen.push(
            terminal.ok_or_else(|| error("visual discovery episode never reached the plane"))?,
        );
        model.run_until(SimTime(start - 1)).map_err(fail)?;
        model.drain_event_log();
        if record_neurons && checkpoints.contains(&episode) {
            growth.push(learning_frame(model, episode));
        }
    }
    Ok((
        start,
        fingerprint(&serde_json::to_vec(&seen).map_err(fail)?),
        growth,
    ))
}

fn learned(model: &Simulation<PairStdp>) -> Vec<SynapseId> {
    model
        .network()
        .synapses()
        .filter(|edge| edge.is_plastic() && forecast_column(edge.post().0).is_some())
        .map(|edge| edge.id())
        .collect()
}

pub(super) struct Prepared {
    pub(super) model: Simulation<PairStdp>,
    pub(super) base: u64,
    pub(super) layout: super::Wiring,
    pub(super) initial_network: String,
    pub(super) visual_weights: String,
    pub(super) seen: String,
    pub(super) afferents: Vec<SynapseId>,
    pub(super) anchors: Vec<SynapseId>,
    pub(super) practice: Vec<Practice>,
    pub(super) growth: Vec<LearningFrame>,
}

pub(super) fn prepare(n: usize, seed: u64, frozen: bool, record_neurons: bool) -> Result<Prepared> {
    let mut vision = visual_model(frozen)?;
    let initial_network = fingerprint_debug(vision.network());
    let (training_end, seen, growth) = curriculum(seed, n, &mut vision, record_neurons)?;
    let visual_weights = fingerprint_debug(
        &vision
            .network()
            .synapses()
            .filter(|edge| edge.is_plastic())
            .map(|edge| (edge.pre(), edge.post(), edge.weight(), edge.is_enabled()))
            .collect::<Vec<_>>(),
    );
    let afferents = learned(&vision);
    let anchors = vision
        .network()
        .synapses()
        .filter(|edge| !edge.is_plastic() && forecast_column(edge.post().0).is_some())
        .map(|edge| edge.id())
        .collect();
    let mut model = motor_circuit(vision.network().clone(), false, Steering::Intercept)?;
    let layout = wiring_for_seed(seed);
    let (base, practice) = explore(
        &mut model,
        training_end,
        seed,
        EXPLORATION_ROUNDS,
        layout,
        false,
        true,
    )?;
    model.freeze_learning();
    disable_calibration_outputs(&mut model)?;
    Ok(Prepared {
        model,
        base,
        layout,
        initial_network,
        visual_weights,
        seen,
        afferents,
        anchors,
        practice,
        growth,
    })
}

impl Scenario for PaddleIntercept {
    type Config = usize;

    fn name(&self) -> &'static str {
        "paddle_ball_intercept"
    }
    fn default_config(&self) -> usize {
        4_096
    }

    fn set_parameter(&self, n: &mut usize, key: &str, value: &Value) -> Result<()> {
        if key != "visual_episodes" {
            return Err(error(format!("unknown intercept parameter {key}")));
        }
        let episodes = value
            .as_u64()
            .ok_or_else(|| error("visual_episodes must be an integer"))?;
        *n = usize::try_from(episodes).map_err(fail)?;
        Ok(())
    }

    fn validate(&self, n: &usize) -> Result<()> {
        if !(1..=32_768).contains(n) {
            return Err(error("visual_episodes must be between 1 and 32768"));
        }
        Ok(())
    }

    fn snapshot(&self, n: &usize, seed: u64, arm: &Intervention) -> Value {
        json!({
            "protocol": "NERVA-Paddle-Ball-Intercept/1", "seed": seed, "arm": arm.name,
            "visual_episodes": n, "frame_size": SIZE, "frame_us": FRAME,
            "exploration_rounds": EXPLORATION_ROUNDS, "columns": COLUMNS,
            "last_predictive_row": LAST_PREDICTIVE_ROW,
            "predictive_motor_us": PREDICTIVE_MOTOR_US, "carried_motor_us": CARRY_MOTOR_US,
            "reactive_motor_us": REACTIVE_MOTOR_US,
            "contact_observation": "ordinary raster sampled where ball reaches the paddle plane",
            "visual_history": "one-frame and two-frame retinotopic coincidences",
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

    fn run(&self, n: &usize, seed: u64, arm: &Intervention) -> Result<TrialMetrics> {
        self.validate(n)?;
        if !ARMS.contains(&arm.name.as_str()) {
            return Err(error("unknown intercept arm"));
        }
        let Prepared {
            mut model,
            base,
            layout,
            initial_network,
            visual_weights,
            seen,
            afferents,
            practice,
            ..
        } = prepare(*n, seed, arm.name == "frozen_forecast", false)?;
        if arm.name == "blocked_forecast" {
            model
                .disable_synapses_and_cancel_arrivals(&afferents)
                .map_err(fail)?;
        }
        if arm.name == "no_carry" {
            let retained: Vec<_> = model
                .network()
                .synapses()
                .filter(|edge| {
                    forecast_column(edge.pre().0).is_some()
                        && carried_column(edge.post().0).is_some()
                })
                .map(|edge| edge.id())
                .collect();
            model
                .disable_synapses_and_cancel_arrivals(&retained)
                .map_err(fail)?;
        }
        let mut hits = [0; 5];
        let mut forecast_frames = 0;
        let mut ambiguous_frames = 0;
        let mut carried_frames = 0;
        let trials = validation_trials(&model, base, seed, Sight::Both, layout)?;
        let mut first_lead = 0;
        for trial in &trials {
            hits[trial.family.index()] += usize::from(trial.contact.caught);
            let mut first = None;
            for (index, tick) in trial.ticks.iter().enumerate() {
                carried_frames += usize::from(!tick.carried_spikes.is_empty());
                if !tick.forecast_spikes.is_empty() {
                    first.get_or_insert(index);
                    forecast_frames += 1;
                    ambiguous_frames += usize::from(tick.forecast_spikes.len() > 1);
                }
            }
            if let Some(index) = first {
                first_lead += trial.ticks.len() - index - 1;
            }
        }
        let values = [
            model.network().neuron_count(),
            afferents.len(),
            motor_contacts(&model).len(),
            hits.iter().sum(),
            hits[Family::Bounce.index()],
            hits[Family::Fast.index()],
            hits[Family::UnseenLane.index()],
            hits[Family::Slow.index()],
            hits[Family::Settling.index()],
            forecast_frames,
            ambiguous_frames,
            carried_frames,
            first_lead,
        ];
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(values)
                .map(|(key, value)| (key.into(), value as f64))
                .collect(),
            details: json!({"initial_network": initial_network, "layout": layout.name(), "routes": routes(&model),
                "training_stream": seen, "visual_weights": visual_weights, "practice": practice, "trials": trials}),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let active = records
            .iter()
            .filter(|row| row["job"]["intervention"] == "predictive");
        let mut counts = [0; ARMS.len()];
        let mut bounces = [0; ARMS.len()];
        let mut paired = !records.is_empty();
        let mut controls_silent = true;
        let mut matched = 0;
        for row in active {
            matched += 1;
            for (index, arm) in ARMS.into_iter().enumerate() {
                let Some(other) = records.iter().find(|other| {
                    other["job"]["intervention"] == arm
                        && other["job"]["seed"] == row["job"]["seed"]
                        && other["job"]["variant"] == row["job"]["variant"]
                }) else {
                    paired = false;
                    continue;
                };
                let a = &row["details"];
                let b = &other["details"];
                paired &= [
                    "initial_network",
                    "layout",
                    "training_stream",
                    "routes",
                    "practice",
                ]
                .into_iter()
                .all(|field| a[field] == b[field])
                    && a["trials"]
                        .as_array()
                        .zip(b["trials"].as_array())
                        .is_some_and(|(a, b)| {
                            a.len() == b.len()
                                && a.iter().zip(b).all(|(a, b)| {
                                    a["initial"] == b["initial"]
                                        && a["still_contact"] == b["still_contact"]
                                })
                        });
                let m = &other["metrics"];
                counts[index] += m["first_contact_catches"].as_f64().unwrap_or_default() as usize;
                bounces[index] += m["bounce_catches"].as_f64().unwrap_or_default() as usize;
                if arm != "frozen_forecast" {
                    paired &= a["visual_weights"] == b["visual_weights"];
                } else {
                    controls_silent &= m["visual_contacts"] == 0.0;
                }
                if index >= 2 {
                    controls_silent &= m["predicted_frames"] == 0.0;
                }
                if index > 0 {
                    controls_silent &= m["carried_frames"] == 0.0;
                }
            }
        }
        paired &= matched > 0 && matched * ARMS.len() == records.len();
        Ok(json!({
            "status": self.name(), "passed": paired && replay && controls_silent,
            "paired": paired, "replay_checked": replay, "controls_silent": controls_silent,
            "first_contact_catches": ARMS.into_iter().zip(counts).collect::<std::collections::BTreeMap<_,_>>(),
            "bounce_catches": ARMS.into_iter().zip(bounces).collect::<std::collections::BTreeMap<_,_>>(),
            "improved_bounces": bounces[0] > bounces[2] && bounces[0] > bounces[3],
            "carry_bounces": bounces[0] as i64 - bounces[1] as i64,
        }))
    }
}
