//! Learn an inverse actuator mapping from the visible motion of the paddle.
use super::{
    Court, Draw, FRAME, JITTERS, KNOWN_LANES, Motion, ORIGIN, PHYSICAL, PIXELS, Probe, Rollout,
    SEPARATION, SHORT, SIZE, WINDOW, center_pixel, fail, id, link, picture, present, scenes, start,
    train,
};
use crate::{
    Result, error, fingerprint_debug,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, NeuronRole, Polarity, SimTime, SynapseId},
    development::{ConfirmedGrowthConfig, ConfirmedGrowthDomain},
    learning::PairStdp,
    math::Position3D,
    runtime::{ObservationEvent, Simulation},
};
use nerva_qemu::keyboard::Key;
use serde::Serialize;
use serde_json::{Value, json};

mod tracking;
pub use tracking::{
    INTERCEPT_PARAMETERS, PaddleIntercept, PaddleRally, PaddleTracking, RALLY_PARAMETERS,
    TRACKING_PARAMETERS,
};

pub struct PaddleMotor;

pub const MOTOR_PARAMETERS: [&str; 1] = ["exploration_rounds"];
const ARMS: [&str; 6] = [
    "normal",
    "reversed",
    "remapped",
    "late_feedback",
    "no_action_copy",
    "frozen_motor",
];
const METRICS: [&str; 11] = [
    "physical_neurons",
    "formed_motor_contacts",
    "matched_current_pairs",
    "exact_visual_forecasts",
    "early_motor_choices",
    "motor_pulses_before_contact",
    "first_contact_catches",
    "crossed_contact_catches",
    "disconnected_contact_catches",
    "initial_layout_catches",
    "initial_layout_crossed_catches",
];

const FLOW: u64 = PHYSICAL;
const FORECAST_FLOW: u64 = FLOW + 2;
const MOTOR: u64 = FORECAST_FLOW + 2;
const COPY: u64 = MOTOR + 2;
const PADDLE_CENTERS: u64 = COPY + 2;
const PADDLE_ROW: usize = 14;
const FIRST_GATE: u64 = PADDLE_CENTERS + 12;
const CENTER_DELAY: u64 = 20;
const GATE_DELAY: u64 = 60;
const FLOW_DELAY: u64 = 30;
const MOTOR_DELAY: u64 = 10;
const COPY_DELAY: u64 = 10;
const ACTION_AT: u64 = ORIGIN + 10_000;
const ANCHOR_AGE: u64 = 440;
const EFFECT_AT: u64 = ORIGIN + FRAME;
const CONFIRM_AT: u64 =
    EFFECT_AT + CENTER_DELAY + GATE_DELAY + FLOW_DELAY + MOTOR_DELAY + ANCHOR_AGE;
const LATE: u64 = 1_200;
const BURST: u64 = 5;
const VISUAL_ROUNDS: usize = 24;
const KEYS: [Key; 2] = [Key::A, Key::D];

#[derive(Clone, Copy, PartialEq, Eq)]
enum Wiring {
    Normal,
    Reversed,
}

impl Wiring {
    fn other(self) -> Self {
        match self {
            Self::Normal => Self::Reversed,
            Self::Reversed => Self::Normal,
        }
    }

    fn name(self) -> &'static str {
        match self {
            Self::Normal => "normal",
            Self::Reversed => "reversed",
        }
    }

    fn apply(self, motor: Key) -> Key {
        match (self, motor) {
            (Self::Normal, key) => key,
            (Self::Reversed, Key::A) => Key::D,
            (Self::Reversed, Key::D) => Key::A,
            _ => unreachable!("only the two motor cells control the paddle"),
        }
    }
}

fn cell(
    network: &mut Network,
    id: u64,
    role: NeuronRole,
    threshold: f32,
    refractory: u64,
) -> Result<()> {
    cell_with_polarity(
        network,
        id,
        role,
        threshold,
        refractory,
        Polarity::Excitatory,
    )
}

fn cell_with_polarity(
    network: &mut Network,
    id: u64,
    role: NeuronRole,
    threshold: f32,
    refractory: u64,
    polarity: Polarity,
) -> Result<()> {
    network
        .add_neuron(
            Neuron::new(
                NeuronId(id),
                Position3D::ORIGIN,
                polarity,
                Some(role),
                NeuronConfig {
                    resting_potential: 0.0,
                    reset_potential: 0.0,
                    threshold,
                    membrane_tau_us: 300.0,
                    refractory_period_us: refractory,
                    ..Default::default()
                },
                SimTime::ZERO,
            )
            .map_err(fail)?,
        )
        .map_err(fail)
}

fn visual_weights(network: &Network) -> String {
    fingerprint_debug(
        &network
            .synapses()
            .filter(|edge| edge.pre().0 < PHYSICAL && edge.post().0 < PHYSICAL)
            .map(|edge| {
                (
                    edge.id(),
                    edge.pre(),
                    edge.post(),
                    edge.weight(),
                    edge.is_enabled(),
                )
            })
            .collect::<Vec<_>>(),
    )
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Steering {
    ForecastBurst,
    Tracking,
    Intercept,
}

fn add_motor_circuit(network: Network, frozen: bool) -> Result<Simulation<PairStdp>> {
    motor_circuit(network, frozen, Steering::ForecastBurst)
}

fn motor_circuit(
    mut network: Network,
    frozen: bool,
    steering: Steering,
) -> Result<Simulation<PairStdp>> {
    let use_forecast = steering == Steering::ForecastBurst;
    for edge in network.synapses_mut() {
        edge.set_plastic(false);
    }
    let mut anchors = Vec::new();
    for index in 0..2 {
        cell(
            &mut network,
            FLOW + index,
            NeuronRole::Processing,
            1.0,
            1_000,
        )?;
        if use_forecast {
            cell(
                &mut network,
                FORECAST_FLOW + index,
                NeuronRole::Processing,
                1.0,
                1_000,
            )?;
        }
        cell(&mut network, MOTOR + index, NeuronRole::Motor, 1.0, 45_000)?;
        cell(
            &mut network,
            COPY + index,
            NeuronRole::Processing,
            1.0,
            1_000,
        )?;
        anchors.push(link(
            &mut network,
            COPY + index,
            MOTOR + index,
            0.1,
            CONFIRM_AT - ACTION_AT - COPY_DELAY,
        )?);
        if use_forecast {
            for repeat in 0..BURST {
                link(
                    &mut network,
                    FORECAST_FLOW + index,
                    FLOW + index,
                    1.2,
                    FLOW_DELAY + repeat * FRAME,
                )?;
            }
        }
    }
    for x in 2..SIZE - 2 {
        let center = PADDLE_CENTERS + (x - 2) as u64;
        cell(&mut network, center, NeuronRole::Processing, 4.5, 1_000)?;
        for pixel in x - 2..=x + 2 {
            link(
                &mut network,
                id(pixel, PADDLE_ROW),
                center,
                1.0,
                CENTER_DELAY,
            )?;
        }
    }
    let mut gate = FIRST_GATE;
    for (direction, shift) in [(0, -1), (1, 1)] {
        for x in 2..SIZE - 2 {
            let neighbor = x as isize + shift;
            if (2..SIZE as isize - 2).contains(&neighbor) {
                cell(&mut network, gate, NeuronRole::Processing, 1.8, 1_000)?;
                link(
                    &mut network,
                    PADDLE_CENTERS + (x - 2) as u64,
                    gate,
                    1.1,
                    FRAME + GATE_DELAY,
                )?;
                link(
                    &mut network,
                    PADDLE_CENTERS + (neighbor - 2) as u64,
                    gate,
                    1.1,
                    GATE_DELAY,
                )?;
                link(&mut network, gate, FLOW + direction, 1.2, FLOW_DELAY)?;
                gate += 1;
            }
        }
        if use_forecast {
            // Identical retinotopic comparison across the whole interior field.
            // The two outputs encode displacement, independently of the A/D ports.
            for y in 1..SIZE - 2 {
                for x in 1..SIZE - 1 {
                    let neighbor = x as isize + shift;
                    if !(1..SIZE as isize - 1).contains(&neighbor) {
                        continue;
                    }
                    cell(&mut network, gate, NeuronRole::Processing, 1.8, 1_000)?;
                    link(
                        &mut network,
                        PIXELS + id(x, y),
                        gate,
                        1.1,
                        SHORT + GATE_DELAY,
                    )?;
                    link(
                        &mut network,
                        2 * PIXELS + id(neighbor as usize, y + 1),
                        gate,
                        1.1,
                        GATE_DELAY,
                    )?;
                    link(
                        &mut network,
                        gate,
                        FORECAST_FLOW + direction,
                        1.2,
                        FLOW_DELAY,
                    )?;
                    gate += 1;
                }
            }
        }
    }

    match steering {
        Steering::ForecastBurst => {}
        Steering::Tracking => tracking::install_feedback(&mut network, gate, FLOW, FLOW_DELAY)?,
        Steering::Intercept => tracking::install_intercept_steering(&mut network, gate)?,
    }

    let rule = PairStdp::new(&LearningConfig {
        max_weight: 2.0,
        a_plus: 0.0,
        a_minus: 0.0,
        ..Default::default()
    });
    let mut sim = Simulation::new(network, rule, RuntimeConfig::default(), 1_024.0)
        .map_err(fail)?
        .with_confirmed_growth(ConfirmedGrowthConfig {
            delays_us: vec![MOTOR_DELAY],
            window_us: WINDOW,
            candidates_per_delay: 2,
            potentiation: 0.78,
            depression: 0.18,
            domains: vec![ConfirmedGrowthDomain {
                sources: vec![
                    NeuronId(FLOW),
                    NeuronId(FLOW + 1),
                    NeuronId(COPY),
                    NeuronId(COPY + 1),
                ],
                observations: anchors,
            }],
        })
        .map_err(fail)?;
    if frozen {
        sim.freeze_learning();
    }
    Ok(sim)
}

fn key(id: u64) -> Option<Key> {
    id.checked_sub(MOTOR)
        .and_then(|index| KEYS.get(index as usize))
        .copied()
}

#[derive(Serialize)]
struct Practice {
    before: super::Picture,
    after: super::Picture,
    executed: u64,
    physical: u64,
    exploration_spike_us: u64,
    before_frame_us: u64,
    effect_frame_us: u64,
    copy_arrivals: Vec<(u64, u64)>,
    flow_spikes: Vec<(u64, u64)>,
}

fn explore(
    sim: &mut Simulation<PairStdp>,
    start: u64,
    seed: u64,
    rounds: usize,
    layout: Wiring,
    late: bool,
    copy_execution: bool,
) -> Result<(u64, Vec<Practice>)> {
    let mut draw = Draw(seed ^ 0x94b6_bf3a_2d72_a0d5);
    let mut trials = Vec::new();
    let mut base = start;
    for _ in 0..rounds {
        let order = if draw.next() & 1 == 0 { [0, 1] } else { [1, 0] };
        for index in order {
            let mut court = Court {
                paddle: 4 + (draw.next() % 8) as i32,
                ball: None,
            };
            let before = picture(court)?;
            // Shift the complete image pair to preserve its 50 ms displacement cue.
            let shift = if late { LATE } else { 0 };
            let before_frame_us = ORIGIN + shift;
            present(
                sim,
                base + before_frame_us,
                &court.observe().map_err(fail)?,
                1,
            )?;
            // Balanced, unconditioned exploration excites one physical motor cell.
            sim.schedule_external_input(SimTime(base + ACTION_AT), NeuronId(MOTOR + index), 1.2)
                .map_err(fail)?;
            sim.run_until(SimTime(base + ACTION_AT)).map_err(fail)?;
            let [(at, executed)] = sim
                .event_log()
                .iter()
                .filter_map(|event| match event {
                    ObservationEvent::SpikeEmitted(spike) => {
                        key(spike.neuron_id.0).map(|key| (spike.time.0, key))
                    }
                    _ => None,
                })
                .collect::<Vec<_>>()[..]
            else {
                return Err(error("exploration did not yield one native motor spike"));
            };
            let physical = layout.apply(executed);
            court.advance(Some(physical)).map_err(fail)?;
            // The host acknowledges only the motor event it applied to the world.
            // A later native spike may occur while the next image is processed.
            if copy_execution {
                let executed_port = KEYS
                    .iter()
                    .position(|&port| port == executed)
                    .expect("recorded physical motor port");
                sim.schedule_external_input(
                    SimTime(at + COPY_DELAY),
                    NeuronId(COPY + executed_port as u64),
                    1.2,
                )
                .map_err(fail)?;
            }
            let effect_frame_us = EFFECT_AT + shift;
            present(
                sim,
                base + effect_frame_us,
                &court.observe().map_err(fail)?,
                1,
            )?;
            sim.run_until(SimTime(base + SEPARATION - 1))
                .map_err(fail)?;
            let mut copy_arrivals = Vec::new();
            let mut flow_spikes = Vec::new();
            for event in sim.drain_event_log().into_events() {
                match event {
                    ObservationEvent::SpikeEmitted(spike)
                        if (FLOW..FLOW + 2).contains(&spike.neuron_id.0) =>
                    {
                        flow_spikes.push((spike.time.0 - base, spike.neuron_id.0 - FLOW));
                    }
                    ObservationEvent::SynapticArrival {
                        source,
                        target,
                        time,
                        ..
                    } if (COPY..COPY + 2).contains(&source.0) && key(target.0).is_some() => {
                        copy_arrivals.push((time.0 - base, target.0 - MOTOR));
                    }
                    _ => {}
                }
            }
            trials.push(Practice {
                before,
                after: picture(court)?,
                executed: executed.channel(),
                physical: physical.channel(),
                exploration_spike_us: at - base,
                before_frame_us,
                effect_frame_us,
                copy_arrivals,
                flow_spikes,
            });
            base += SEPARATION;
        }
    }
    Ok((base, trials))
}

#[derive(Serialize)]
struct MotorProbe {
    vision: Probe,
    direction_spikes: Vec<(u64, u64)>,
    motor_spikes: Vec<(u64, u64)>,
}

fn read_native(
    model: &Simulation<PairStdp>,
    base: u64,
    states: &[Court; super::TRAIN_FRAMES],
    jitter: i64,
    blocked: &[SynapseId],
) -> Result<MotorProbe> {
    let mut sim = model.diagnostic_fork().map_err(fail)?;
    sim.freeze_learning();
    if !blocked.is_empty() {
        sim.disable_synapses_and_cancel_arrivals(blocked)
            .map_err(fail)?;
    }
    present(
        &mut sim,
        base + ORIGIN.saturating_add_signed(jitter),
        &states[0].observe().map_err(fail)?,
        1,
    )?;
    present(
        &mut sim,
        base + ORIGIN + FRAME,
        &states[1].observe().map_err(fail)?,
        1,
    )?;
    sim.run_until(SimTime(base + ORIGIN + FRAME * (BURST + 1) - 1))
        .map_err(fail)?;
    let mut report = MotorProbe {
        vision: Probe::default(),
        direction_spikes: Vec::new(),
        motor_spikes: Vec::new(),
    };
    for event in sim.event_log() {
        match event {
            ObservationEvent::ExternalInput { time, target, .. } if time.0 >= base => {
                report.vision.inputs.push((time.0 - base, target.0));
            }
            ObservationEvent::SpikeEmitted(spike) if spike.time.0 >= base => {
                let elapsed = spike.time.0 - base;
                let id = spike.neuron_id.0;
                match id {
                    id if (PIXELS..2 * PIXELS).contains(&id) => {
                        report.vision.centers.push((elapsed, id - PIXELS))
                    }
                    id if (2 * PIXELS..PHYSICAL).contains(&id) => {
                        report.vision.forecasts.push((elapsed, id - 2 * PIXELS))
                    }
                    id if (FLOW..FLOW + 2).contains(&id) => {
                        report.direction_spikes.push((elapsed, id - FLOW))
                    }
                    id if key(id).is_some() => report
                        .motor_spikes
                        .push((elapsed, key(id).unwrap().channel())),
                    _ => {}
                }
            }
            _ => {}
        }
    }
    Ok(report)
}

fn port_at(probe: &MotorProbe, step: u64) -> Option<Key> {
    if step == 0 {
        return None;
    }
    let end = ORIGIN + (step + 1) * FRAME;
    let mut events = probe
        .motor_spikes
        .iter()
        .filter(|&&(at, _)| (end - FRAME..end).contains(&at));
    let &(_, channel) = events.next()?;
    if events.any(|&(_, other)| other != channel) {
        return None;
    }
    Key::from_channel(channel)
}

fn play(initial: Court, probe: &MotorProbe, layout: Wiring) -> Result<Rollout> {
    let mut court = initial;
    let mut frames = Vec::new();
    for step in 0..16 {
        let action = port_at(probe, step).map(|key| layout.apply(key));
        let contact = court.advance(action).map_err(fail)?;
        frames.push(Motion {
            action: action.map(Key::channel),
            after: picture(court)?,
            contact,
        });
        if let Some(contact) = contact {
            return Ok(Rollout { frames, contact });
        }
    }
    Err(error("motor probe did not reach the contact plane"))
}

#[derive(Serialize)]
struct Case {
    lane: i32,
    direction: i32,
    pictures: Vec<super::Picture>,
    expected_pixel: u64,
    native: Vec<MotorProbe>,
    play: Vec<Rollout>,
    crossed: Vec<Rollout>,
    disconnected: MotorProbe,
    disconnected_play: Rollout,
}

fn cases(model: &Simulation<PairStdp>, base: u64, seed: u64, layout: Wiring) -> Result<Vec<Case>> {
    let blocked = motor_contacts(model);
    let mut draw = Draw(seed ^ 0xad44_1b03_af79_6e2d);
    let mut result = Vec::new();
    for lane in KNOWN_LANES {
        let fraction = 32 + (draw.next() % 25) as i32;
        for direction in [-1, 1] {
            let states = scenes(lane, direction, fraction)?;
            let native = JITTERS
                .into_iter()
                .map(|jitter| read_native(model, base, &states, jitter, &[]))
                .collect::<Result<Vec<_>>>()?;
            let active = native
                .iter()
                .map(|probe| play(states[1], probe, layout))
                .collect::<Result<_>>()?;
            let crossed = native
                .iter()
                .map(|probe| play(states[1], probe, layout.other()))
                .collect::<Result<_>>()?;
            let disconnected = read_native(model, base, &states, 0, &blocked)?;
            let disconnected_play = play(states[1], &disconnected, layout)?;
            result.push(Case {
                lane,
                direction,
                pictures: states.into_iter().map(picture).collect::<Result<_>>()?,
                expected_pixel: center_pixel(states[2]),
                native,
                play: active,
                crossed,
                disconnected,
                disconnected_play,
            });
        }
    }
    Ok(result)
}

fn motor_contacts(model: &Simulation<PairStdp>) -> Vec<SynapseId> {
    model
        .network()
        .synapses()
        .filter(|edge| edge.is_plastic() && (MOTOR..MOTOR + 2).contains(&edge.post().0))
        .map(|edge| edge.id())
        .collect()
}

fn routes(model: &Simulation<PairStdp>) -> Vec<(u64, u64, f32)> {
    model
        .network()
        .synapses()
        .filter(|edge| edge.is_plastic() && (MOTOR..MOTOR + 2).contains(&edge.post().0))
        .map(|edge| {
            (
                edge.pre().0 - FLOW,
                edge.post().0 - MOTOR,
                edge.weight().get(),
            )
        })
        .collect()
}

fn catches(cases: &[Case], crossed: bool) -> usize {
    cases
        .iter()
        .flat_map(|case| if crossed { &case.crossed } else { &case.play })
        .filter(|rollout| rollout.contact.caught)
        .count()
}

impl Scenario for PaddleMotor {
    type Config = usize;

    fn name(&self) -> &'static str {
        "paddle_ball_motor"
    }
    fn default_config(&self) -> usize {
        16
    }

    fn set_parameter(&self, rounds: &mut usize, key: &str, value: &Value) -> Result<()> {
        if key != "exploration_rounds" {
            return Err(error(format!("unknown paddle motor parameter {key}")));
        }
        *rounds = usize::try_from(
            value
                .as_u64()
                .ok_or_else(|| error("motor exploration count must be an integer"))?,
        )
        .map_err(fail)?;
        Ok(())
    }

    fn validate(&self, rounds: &usize) -> Result<()> {
        if *rounds == 0 {
            return Err(error(
                "motor exploration needs at least one pair of actions",
            ));
        }
        Ok(())
    }

    fn snapshot(&self, rounds: &usize, seed: u64, arm: &Intervention) -> Value {
        json!({
            "protocol": "NERVA-Paddle-Ball-Motor/1", "seed": seed, "arm": arm.name,
            "frame_size": super::SIZE, "frame_us": FRAME, "first_input_us": ORIGIN,
            "anchor_delay_us": super::ANCHOR_DELAY,
            "motor_refractory_us": 45_000, "native_burst_frames": BURST,
            "motor_confirmation_window_us": WINDOW, "executed_copy_lead_us": ANCHOR_AGE,
            "execution_feedback": "efference copy of the motor pulse applied to the world",
            "exploration_rounds": rounds, "random_motor_order": true, "visual_rounds": VISUAL_ROUNDS,
            "sensor": "binary full raster with local retinotopic receptive fields",
            "transfer": "native predicted displacement through the learned inverse actuator map",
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

    fn run(&self, rounds: &usize, seed: u64, arm: &Intervention) -> Result<TrialMetrics> {
        self.validate(rounds)?;
        if !ARMS.contains(&arm.name.as_str()) {
            return Err(error("unknown paddle motor arm"));
        }
        let mut visual = start(false, 1)?;
        let base = train(&mut visual, seed, VISUAL_ROUNDS, false, 1)?;
        let mut sim = add_motor_circuit(visual.network().clone(), arm.name == "frozen_motor")?;
        let initial_network = fingerprint_debug(sim.network());
        let initial_visual = visual_weights(sim.network());
        let first = if arm.name == "reversed" {
            Wiring::Reversed
        } else {
            Wiring::Normal
        };
        let (mut base, first_practice) = explore(
            &mut sim,
            base,
            seed,
            *rounds,
            first,
            arm.name == "late_feedback",
            arm.name != "no_action_copy",
        )?;
        let first_routes = routes(&sim);
        let mut second_practice = None;
        let mut first_cases = None;
        let mut final_layout = first;
        if arm.name == "remapped" {
            first_cases = Some(cases(&sim, base, seed, first)?);
            final_layout = first.other();
            let (next, repetitions) = explore(
                &mut sim,
                base,
                seed ^ 0x8634,
                *rounds,
                final_layout,
                false,
                true,
            )?;
            base = next;
            second_practice = Some(repetitions);
        }
        sim.freeze_learning();
        if initial_visual != visual_weights(sim.network()) {
            return Err(error("motor exploration modified visual pathways"));
        }
        let final_cases = cases(&sim, base, seed, final_layout)?;
        let matched = final_cases
            .chunks_exact(2)
            .filter(|pair| {
                pair[0].pictures[1].fingerprint == pair[1].pictures[1].fingerprint
                    && pair[0].expected_pixel != pair[1].expected_pixel
            })
            .count();
        let visual = final_cases
            .iter()
            .map(|case| {
                case.native
                    .iter()
                    .filter(|probe| probe.vision.exact(case.expected_pixel).is_some())
                    .count()
            })
            .sum();
        let choices = final_cases
            .iter()
            .map(|case| {
                case.native
                    .iter()
                    .filter(|probe| {
                        port_at(probe, 1).is_some_and(|key| {
                            final_layout.apply(key)
                                == if case.direction < 0 { Key::A } else { Key::D }
                        })
                    })
                    .count()
            })
            .sum();
        let pulses = final_cases
            .iter()
            .flat_map(|case| &case.native)
            .map(|probe| probe.motor_spikes.len())
            .sum();
        let disconnected = final_cases
            .iter()
            .filter(|case| case.disconnected_play.contact.caught)
            .count();
        let values = [
            sim.network().neuron_count(),
            motor_contacts(&sim).len(),
            matched,
            visual,
            choices,
            pulses,
            catches(&final_cases, false),
            catches(&final_cases, true),
            disconnected,
            first_cases
                .as_ref()
                .map_or(0, |cases| catches(cases, false)),
            first_cases.as_ref().map_or(0, |cases| catches(cases, true)),
        ];
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(values)
                .map(|(key, value)| (key.into(), value as f64))
                .collect(),
            details: json!({"initial_network": initial_network, "visual_weights": initial_visual,
                "first_layout": first.name(), "final_layout": final_layout.name(),
                "first_routes": first_routes, "final_routes": routes(&sim),
                "practice": first_practice, "practice_after_remap": second_practice,
                "cases_before_remap": first_cases, "cases": final_cases}),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let mut paired = !records.is_empty();
        let mut checks = [true; ARMS.len()];
        let mut seeds = 0;
        for normal in records
            .iter()
            .filter(|r| r["job"]["intervention"] == "normal")
        {
            seeds += 1;
            for (index, arm) in ARMS.into_iter().enumerate() {
                let Some(row) = records.iter().find(|r| {
                    r["job"]["intervention"] == arm
                        && r["job"]["seed"] == normal["job"]["seed"]
                        && r["job"]["variant"] == normal["job"]["variant"]
                }) else {
                    paired = false;
                    continue;
                };
                paired &= row["details"]["initial_network"] == normal["details"]["initial_network"]
                    && row["details"]["visual_weights"] == normal["details"]["visual_weights"];
                let m = &row["metrics"];
                let common = m["matched_current_pairs"].as_f64() == Some(2.0)
                    && m["exact_visual_forecasts"].as_f64() == Some(12.0)
                    && m["crossed_contact_catches"].as_f64() == Some(0.0)
                    && m["disconnected_contact_catches"].as_f64() == Some(0.0);
                let active = matches!(arm, "normal" | "reversed" | "remapped");
                checks[index] &= common
                    && if active {
                        m["first_contact_catches"].as_f64() == Some(12.0)
                            && m["early_motor_choices"].as_f64() == Some(12.0)
                            && m["motor_pulses_before_contact"].as_f64() == Some(60.0)
                            && if arm == "remapped" {
                                m["initial_layout_catches"].as_f64() == Some(12.0)
                                    && m["initial_layout_crossed_catches"].as_f64() == Some(0.0)
                            } else {
                                true
                            }
                    } else {
                        m["first_contact_catches"].as_f64() == Some(0.0)
                            && m["formed_motor_contacts"].as_f64() == Some(0.0)
                            && m["motor_pulses_before_contact"].as_f64() == Some(0.0)
                    };
            }
        }
        paired &= seeds > 0 && seeds * ARMS.len() == records.len();
        Ok(
            json!({"status": self.name(), "passed": paired && replay && checks.into_iter().all(|pass| pass),
            "paired": paired, "replay_checked": replay,
            "intervention_checks": ARMS.into_iter().zip(checks).collect::<std::collections::BTreeMap<_,_>>()}),
        )
    }
}
