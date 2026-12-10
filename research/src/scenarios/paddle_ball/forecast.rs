//! Learn an early pixel prediction from real ball frames and measure its motor value.
use super::{
    fail,
    world::{Ball, Court, Crossing, Draw, PIXEL, SIZE, Serve},
};
use crate::{
    Result, error, fingerprint, fingerprint_debug,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, NeuronRole, Polarity, SimTime, Synapse, SynapseId},
    development::{ConfirmedGrowthConfig, ConfirmedGrowthDomain},
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use nerva_qemu::{capture::Frame, keyboard::Key};
use serde::Serialize;
use serde_json::{Value, json};

mod motor;
pub use motor::{
    INTERCEPT_PARAMETERS, MOTOR_PARAMETERS, PaddleIntercept, PaddleMotor, PaddleRally,
    PaddleTracking, RALLY_PARAMETERS, TRACKING_PARAMETERS,
};

pub struct PaddleForecast;

pub const PARAMETERS: [&str; 1] = ["repetitions"];
const ARMS: [&str; 3] = ["learned", "decorrelated_history", "frozen"];
const METRICS: [&str; 12] = [
    "matched_current_pairs",
    "physical_neurons",
    "formed_contacts",
    "exact_forecasts",
    "early_contact_sides",
    "first_contact_catches",
    "still_contact_catches",
    "input_controls_silent",
    "disabled_delay_controls_silent",
    "novel_lane_silent",
    "min_visual_lead_us",
    "min_contact_lead_us",
];

const FRAME: u64 = 50_000;
const ORIGIN: u64 = 1_000;
const EXPECTED: u64 = ORIGIN + 2 * FRAME;
const TRAIN_FRAMES: usize = 7; // rungs from the prior view through the last full frame before impact
const SEPARATION: u64 = 550_000;
const SHORT: u64 = FRAME - 400;
const LONG: u64 = SHORT + FRAME;
const WINDOW: u64 = 800;
const CENTER_DELAY: u64 = 20;
const ANCHOR_DELAY: u64 = 40;
const JITTERS: [i64; 3] = [-55, 0, 55];
const PIXELS: u64 = (SIZE * SIZE) as u64;
const PHYSICAL: u64 = 3 * PIXELS;
const PADDLE: i32 = 7;
const SIDE_SPEED: i32 = 8;
const VERTICAL_SPEED: i32 = 8;
const KNOWN_LANES: [i32; 2] = [6, 8];
const NOVEL_LANE: i32 = 7;

fn id(x: usize, y: usize) -> u64 {
    (y * SIZE + x) as u64
}

fn neural_cell(
    id: u64,
    pixel: u64,
    depth: f32,
    role: NeuronRole,
    threshold: f32,
) -> Result<Neuron> {
    let n = SIZE as u64;
    let x = (pixel % n) as f32 / (SIZE - 1) as f32;
    let y = (pixel / n) as f32 / (SIZE - 1) as f32;
    Neuron::new(
        NeuronId(id),
        Position3D::new(x, y, depth),
        Polarity::Excitatory,
        Some(role),
        NeuronConfig {
            resting_potential: 0.0,
            reset_potential: 0.0,
            threshold,
            membrane_tau_us: 650.0,
            refractory_period_us: 1_000,
            ..Default::default()
        },
        SimTime::ZERO,
    )
    .map_err(fail)
}

fn link(
    network: &mut Network,
    source: u64,
    target: u64,
    weight: f32,
    delay: u64,
) -> Result<SynapseId> {
    let edge = SynapseId(network.synapse_count() as u64);
    network
        .add_synapse(
            Synapse::new(
                edge,
                NeuronId(source),
                NeuronId(target),
                Weight::new(weight).map_err(fail)?,
                delay,
                false,
            )
            .map_err(fail)?,
        )
        .map_err(fail)?;
    Ok(edge)
}

fn start(frozen: bool, tiles: usize) -> Result<Simulation<PairStdp>> {
    let mut network = Network::new();
    let mut domains = Vec::new();
    for tile in 0..tiles {
        let offset = tile as u64 * PHYSICAL;
        for pixel in 0..PIXELS {
            for (layer, depth, role, threshold) in [
                (0, 0.0, NeuronRole::Sensory, 1.0),
                (1, 0.5, NeuronRole::Processing, 4.5),
                (2, 1.0, NeuronRole::Processing, 2.6),
            ] {
                network
                    .add_neuron(neural_cell(
                        offset + layer * PIXELS + pixel,
                        pixel,
                        depth,
                        role,
                        threshold,
                    )?)
                    .map_err(fail)?;
            }
        }
        let mut observations = Vec::new();
        for pixel in 0..PIXELS {
            let x = (pixel % SIZE as u64) as usize;
            let y = (pixel / SIZE as u64) as usize;
            // Each interior center receives the same five-pixel local stencil.
            if (1..SIZE - 1).contains(&x) && (1..SIZE - 1).contains(&y) {
                for source in [
                    id(x, y),
                    id(x - 1, y),
                    id(x + 1, y),
                    id(x, y - 1),
                    id(x, y + 1),
                ] {
                    link(
                        &mut network,
                        offset + source,
                        offset + PIXELS + pixel,
                        1.0,
                        CENTER_DELAY,
                    )?;
                }
            }
            observations.push(link(
                &mut network,
                offset + PIXELS + pixel,
                offset + 2 * PIXELS + pixel,
                3.2,
                ANCHOR_DELAY,
            )?);
        }
        domains.push(ConfirmedGrowthDomain {
            sources: (offset + PIXELS..offset + 2 * PIXELS)
                .map(NeuronId)
                .collect(),
            observations,
        });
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
            delays_us: vec![SHORT, LONG],
            window_us: WINDOW,
            candidates_per_delay: 8,
            potentiation: 0.78,
            depression: 0.18,
            domains,
        })
        .map_err(fail)?;
    if frozen {
        sim.freeze_learning();
    }
    Ok(sim)
}

fn place(lane: i32, direction: i32, subpixel: i32) -> Court {
    Court::new(Serve {
        ball: Ball {
            // Previous image, one frame earlier than the common view on row eight.
            x: (lane - direction) * PIXEL + subpixel,
            y: 7 * PIXEL + subpixel,
            vx: direction * SIDE_SPEED,
            vy: VERTICAL_SPEED,
        },
        paddle: PADDLE,
    })
}

fn scenes(lane: i32, direction: i32, subpixel: i32) -> Result<[Court; TRAIN_FRAMES]> {
    let mut state = place(lane, direction, subpixel);
    let mut states = [state; TRAIN_FRAMES];
    for cell in &mut states[1..] {
        if state.advance(None).map_err(fail)?.is_some() {
            return Err(error(
                "initial trajectory reached the paddle before its last picture",
            ));
        }
        *cell = state;
    }
    Ok(states)
}

fn lit(frame: &Frame) -> Vec<u64> {
    frame
        .rgb()
        .chunks_exact(3)
        .enumerate()
        .filter_map(|(pixel, color)| (color == [255; 3]).then_some(pixel as u64))
        .collect()
}

fn present(sim: &mut Simulation<PairStdp>, at: u64, frame: &Frame, tiles: usize) -> Result<()> {
    let pixels = lit(frame);
    for tile in 0..tiles {
        let offset = tile as u64 * PHYSICAL;
        for &pixel in &pixels {
            sim.schedule_external_input(SimTime(at), NeuronId(offset + pixel), 1.1)
                .map_err(fail)?;
        }
    }
    Ok(())
}

#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize)]
struct Probe {
    inputs: Vec<(u64, u64)>,
    centers: Vec<(u64, u64)>,
    forecasts: Vec<(u64, u64)>,
}

impl Probe {
    fn anticipations(&self) -> impl Iterator<Item = (u64, u64)> + '_ {
        self.forecasts.iter().copied().filter(|&(at, pixel)| {
            !self
                .centers
                .contains(&(at.saturating_sub(ANCHOR_DELAY), pixel))
                || at < ANCHOR_DELAY
        })
    }

    fn exact(&self, pixel: u64) -> Option<u64> {
        let mut events = self.anticipations();
        let (at, observed) = events.next()?;
        (observed == pixel
            && (EXPECTED - WINDOW..EXPECTED).contains(&at)
            && events.next().is_none())
        .then_some(at)
    }
}

fn probe(
    trained: &Simulation<PairStdp>,
    base: u64,
    prior: Option<(&Frame, i64)>,
    current: Option<&Frame>,
    lesion: &[SynapseId],
) -> Result<Probe> {
    let mut sim = trained.diagnostic_fork().map_err(fail)?;
    if !lesion.is_empty() {
        sim.disable_synapses_and_cancel_arrivals(lesion)
            .map_err(fail)?;
    }
    if let Some((frame, jitter)) = prior {
        present(
            &mut sim,
            base + ORIGIN.saturating_add_signed(jitter),
            frame,
            1,
        )?;
    }
    if let Some(frame) = current {
        present(&mut sim, base + ORIGIN + FRAME, frame, 1)?;
    }
    sim.run_until(SimTime(base + EXPECTED - 1)).map_err(fail)?;
    let mut result = Probe::default();
    for event in sim.event_log() {
        match event {
            ObservationEvent::ExternalInput { time, target, .. } if time.0 >= base => {
                result.inputs.push((time.0 - base, target.0));
            }
            ObservationEvent::SpikeEmitted(spike) if spike.time.0 >= base => {
                let elapsed = spike.time.0 - base;
                let id = spike.neuron_id.0;
                match id / PIXELS {
                    1 => result.centers.push((elapsed, id - PIXELS)),
                    2 => result.forecasts.push((elapsed, id - 2 * PIXELS)),
                    _ => {}
                }
            }
            _ => {}
        }
    }
    Ok(result)
}

fn center_pixel(court: Court) -> u64 {
    let ball = court.ball.expect("ball before first contact");
    id((ball.x / PIXEL) as usize, (ball.y / PIXEL) as usize)
}

#[derive(Serialize)]
struct Picture {
    state: Court,
    fingerprint: String,
}

fn picture(state: Court) -> Result<Picture> {
    Ok(Picture {
        state,
        fingerprint: fingerprint(state.observe().map_err(fail)?.rgb()),
    })
}

#[derive(Serialize)]
struct Motion {
    action: Option<u64>,
    after: Picture,
    contact: Option<Crossing>,
}

#[derive(Serialize)]
struct Rollout {
    frames: Vec<Motion>,
    contact: Crossing,
}

fn rollout(initial: Court, action: Option<Key>) -> Result<Rollout> {
    let mut state = initial;
    let mut frames = Vec::new();
    for index in 0..16 {
        // Act at the first whole frame boundary after the native forecast.
        let action = if index == 0 { None } else { action };
        let contact = state.advance(action).map_err(fail)?;
        frames.push(Motion {
            action: action.map(Key::channel),
            after: picture(state)?,
            contact,
        });
        if let Some(contact) = contact {
            return Ok(Rollout { frames, contact });
        }
    }
    Err(error("ball did not reach the paddle plane"))
}

fn action(anticipation: &Probe) -> Option<Key> {
    let mut currently_visible = anticipation
        .centers
        .iter()
        .filter(|&&(at, _)| at == ORIGIN + FRAME + CENTER_DELAY);
    let &(_, current) = currently_visible.next()?;
    if currently_visible.next().is_some() {
        return None;
    }
    let mut spikes = anticipation.anticipations();
    let (at, predicted) = spikes.next()?;
    let x = predicted % SIZE as u64;
    let current_x = current % SIZE as u64;
    if !(EXPECTED - WINDOW..EXPECTED).contains(&at) || spikes.next().is_some() {
        return None;
    }
    match x.cmp(&current_x) {
        std::cmp::Ordering::Less => Some(Key::A),
        std::cmp::Ordering::Greater => Some(Key::D),
        std::cmp::Ordering::Equal => None,
    }
}

#[derive(Serialize)]
struct Case {
    lane: i32,
    direction: i32,
    subpixel: i32,
    pictures: Vec<Picture>,
    expected_pixel: u64,
    regular: [Probe; JITTERS.len()],
    prior_only: Probe,
    current_only: Probe,
    without_short: Probe,
    without_long: Probe,
    play: Vec<Rollout>,
    still: Rollout,
}

fn trained_contacts(sim: &Simulation<PairStdp>, delay: u64) -> Vec<SynapseId> {
    sim.network()
        .synapses()
        .filter(|edge| edge.is_plastic() && edge.delay_us() == delay)
        .map(Synapse::id)
        .collect()
}

fn train(
    sim: &mut Simulation<PairStdp>,
    seed: u64,
    repetitions: usize,
    decorrelated: bool,
    tiles: usize,
) -> Result<u64> {
    let mut draw = Draw(seed ^ 0xbc2a_a778_d223_a54c);
    let mut base = 0;
    for round in 0..repetitions {
        let mut cases = [(6, -1), (6, 1), (8, -1), (8, 1)];
        for i in (1..cases.len()).rev() {
            cases.swap(i, (draw.next() % (i + 1) as u64) as usize);
        }
        for (lane, direction) in cases {
            let fraction = 8 + (draw.next() % 9) as i32;
            let states = scenes(lane, direction, fraction)?;
            for (index, state) in states.iter().enumerate() {
                let state = if decorrelated && index == 0 && round % 2 == 0 {
                    place(lane, -direction, fraction)
                } else {
                    *state
                };
                present(
                    sim,
                    base + ORIGIN + index as u64 * FRAME,
                    &state.observe().map_err(fail)?,
                    tiles,
                )?;
            }
            base += SEPARATION;
            sim.run_until(SimTime(base - 1)).map_err(fail)?;
            sim.drain_event_log();
        }
    }
    Ok(base)
}

fn observation_controls(case: &Case) -> usize {
    [&case.prior_only, &case.current_only]
        .into_iter()
        .filter(|probe| probe.anticipations().next().is_none())
        .count()
}

fn delay_controls(case: &Case) -> usize {
    [&case.without_short, &case.without_long]
        .into_iter()
        .filter(|probe| probe.anticipations().next().is_none())
        .count()
}

impl Scenario for PaddleForecast {
    type Config = usize;

    fn name(&self) -> &'static str {
        "paddle_ball_forecast"
    }
    fn default_config(&self) -> usize {
        24
    }

    fn set_parameter(&self, repetitions: &mut usize, key: &str, value: &Value) -> Result<()> {
        if key != "repetitions" {
            return Err(error(format!("unknown forecast parameter {key}")));
        }
        *repetitions = usize::try_from(
            value
                .as_u64()
                .ok_or_else(|| error("forecast repetitions must be an integer"))?,
        )
        .map_err(fail)?;
        Ok(())
    }

    fn validate(&self, repetitions: &usize) -> Result<()> {
        if *repetitions < 2 || !repetitions.is_multiple_of(2) {
            return Err(error(
                "paired and decorrelated training require an even, positive repetition count",
            ));
        }
        Ok(())
    }

    fn snapshot(&self, repetitions: &usize, seed: u64, arm: &Intervention) -> Value {
        json!({
            "protocol": "NERVA-Paddle-Ball-Forecast/1", "seed": seed, "arm": arm.name,
            "physical_neurons": PHYSICAL, "frame_size": SIZE, "frame_us": FRAME,
            "first_input_us": ORIGIN,
            "center_delay_us": CENTER_DELAY, "anchor_delay_us": ANCHOR_DELAY,
            "short_delay_us": SHORT, "long_delay_us": LONG, "confirmation_window_us": WINDOW,
            "repetitions": repetitions, "test_jitter_us": JITTERS,
            "visible_observations": "binary full raster with local retinotopic conjunctions",
            "distance_decay_length": 1024.0,
            "policy": "fixed left or right from the sign of native forecast displacement",
            "target_input": "ordinary future raster during training only",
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

    fn run(&self, repetitions: &usize, seed: u64, arm: &Intervention) -> Result<TrialMetrics> {
        self.validate(repetitions)?;
        if !ARMS.contains(&arm.name.as_str()) {
            return Err(error("unknown forecast arm"));
        }
        let mut sim = start(arm.name == "frozen", 1)?;
        let initial_network = fingerprint_debug(sim.network());
        let edges_before = sim.network().synapse_count();
        let base = train(
            &mut sim,
            seed,
            *repetitions,
            arm.name == "decorrelated_history",
            1,
        )?;
        sim.freeze_learning();
        let short = trained_contacts(&sim, SHORT);
        let long = trained_contacts(&sim, LONG);
        let mut draw = Draw(seed ^ 0xad44_1b03_af79_6e2d);
        let mut cases = Vec::new();
        let mut matched = 0;
        for lane in KNOWN_LANES {
            let fraction = 32 + (draw.next() % 25) as i32;
            let start = cases.len();
            for direction in [-1, 1] {
                let states = scenes(lane, direction, fraction)?;
                let prior = states[0].observe().map_err(fail)?;
                let current = states[1].observe().map_err(fail)?;
                let pictures = states
                    .into_iter()
                    .map(picture)
                    .collect::<Result<Vec<_>>>()?;
                let expected_pixel = center_pixel(states[2]);
                let regular = JITTERS
                    .map(|jitter| probe(&sim, base, Some((&prior, jitter)), Some(&current), &[]));
                let [a, b, c] = regular;
                let regular = [a?, b?, c?];
                let prior_only = probe(&sim, base, Some((&prior, 0)), None, &[])?;
                let current_only = probe(&sim, base, None, Some(&current), &[])?;
                let without_short = probe(&sim, base, Some((&prior, 0)), Some(&current), &short)?;
                let without_long = probe(&sim, base, Some((&prior, 0)), Some(&current), &long)?;
                let play = regular
                    .iter()
                    .map(|result| rollout(states[1], action(result)))
                    .collect::<Result<_>>()?;
                cases.push(Case {
                    lane,
                    direction,
                    subpixel: fraction,
                    pictures,
                    expected_pixel,
                    regular,
                    prior_only,
                    current_only,
                    without_short,
                    without_long,
                    play,
                    still: rollout(states[1], None)?,
                });
            }
            let a = &cases[start];
            let b = &cases[start + 1];
            let same_current = a.pictures[1].state.observe().map_err(fail)?
                == b.pictures[1].state.observe().map_err(fail)?;
            let different_history = a.pictures[0].state.observe().map_err(fail)?
                != b.pictures[0].state.observe().map_err(fail)?;
            if same_current
                && different_history
                && a.expected_pixel != b.expected_pixel
                && a.still.contact.x < PADDLE * PIXEL
                && b.still.contact.x > PADDLE * PIXEL
            {
                matched += 1;
            }
        }
        let mut novel = Vec::new();
        for direction in [-1, 1] {
            let states = scenes(NOVEL_LANE, direction, 48)?;
            let prior = states[0].observe().map_err(fail)?;
            let current = states[1].observe().map_err(fail)?;
            novel.push(probe(&sim, base, Some((&prior, 0)), Some(&current), &[])?);
        }
        let mut hits = 0;
        let mut directions = 0;
        let mut visual_lead = None::<u64>;
        let mut contact_lead = None::<u64>;
        for case in &cases {
            for observation in &case.regular {
                let chosen = action(observation);
                directions += usize::from(
                    chosen
                        == Some(if case.still.contact.x < PADDLE * PIXEL {
                            Key::A
                        } else {
                            Key::D
                        }),
                );
                if let Some(at) = observation.exact(case.expected_pixel) {
                    hits += 1;
                    let lead = EXPECTED - at;
                    visual_lead = Some(visual_lead.map_or(lead, |previous| previous.min(lead)));
                    // The preceding observation is one frame before this probe's first rollout step.
                    // Substeps place the collision within the last rollout window.
                    let frame_windows_to_contact = case.still.frames.len() as u64;
                    let conservative = ORIGIN + FRAME * frame_windows_to_contact - at;
                    contact_lead = Some(
                        contact_lead.map_or(conservative, |previous| previous.min(conservative)),
                    );
                }
            }
        }
        let values = [
            matched,
            PHYSICAL as usize,
            sim.network().synapse_count() - edges_before,
            hits,
            directions,
            cases
                .iter()
                .flat_map(|case| &case.play)
                .filter(|play| play.contact.caught)
                .count(),
            cases
                .iter()
                .filter(|case| case.still.contact.caught)
                .count()
                * JITTERS.len(),
            cases.iter().map(observation_controls).sum(),
            cases.iter().map(delay_controls).sum(),
            novel
                .iter()
                .filter(|probe| probe.anticipations().next().is_none())
                .count(),
            visual_lead.unwrap_or_default() as usize,
            contact_lead.unwrap_or_default() as usize,
        ];
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(values)
                .map(|(key, value)| (key.into(), value as f64))
                .collect(),
            details: json!({"initial_network": initial_network, "cases": cases, "novel": novel,
                "long_edges": long.iter().map(|id| id.0).collect::<Vec<_>>(),
                "short_edges": short.iter().map(|id| id.0).collect::<Vec<_>>()}),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let mut learned = 0;
        let mut paired = !records.is_empty();
        let mut learned_exact = true;
        let mut frozen_silent = true;
        let mut decorrelated_ambiguous = true;
        for row in records
            .iter()
            .filter(|row| row["job"]["intervention"] == "learned")
        {
            learned += 1;
            let m = &row["metrics"];
            learned_exact &= m["matched_current_pairs"].as_f64() == Some(2.0)
                && m["exact_forecasts"].as_f64() == Some(12.0)
                && m["early_contact_sides"].as_f64() == Some(12.0)
                && m["first_contact_catches"].as_f64() == Some(12.0)
                && m["still_contact_catches"].as_f64() == Some(0.0)
                && m["input_controls_silent"].as_f64() == Some(8.0)
                && m["disabled_delay_controls_silent"].as_f64() == Some(8.0)
                && m["novel_lane_silent"].as_f64() == Some(2.0)
                && m["formed_contacts"].as_f64().unwrap_or_default() > 0.0;
            for arm in ["decorrelated_history", "frozen"] {
                let Some(control) = records.iter().find(|other| {
                    other["job"]["intervention"] == arm
                        && other["job"]["seed"] == row["job"]["seed"]
                        && other["job"]["variant"] == row["job"]["variant"]
                }) else {
                    paired = false;
                    continue;
                };
                paired &= row["details"]["initial_network"]
                    == control["details"]["initial_network"]
                    && row["details"]["cases"]
                        .as_array()
                        .zip(control["details"]["cases"].as_array())
                        .is_some_and(|(a, b)| {
                            a.len() == b.len()
                                && a.iter().zip(b).all(|(a, b)| {
                                    a["pictures"] == b["pictures"]
                                        && a["expected_pixel"] == b["expected_pixel"]
                                })
                        });
                if arm == "frozen" {
                    frozen_silent &= control["metrics"]["exact_forecasts"].as_f64() == Some(0.0)
                        && control["metrics"]["formed_contacts"].as_f64() == Some(0.0)
                        && control["metrics"]["first_contact_catches"].as_f64() == Some(0.0);
                } else {
                    decorrelated_ambiguous &= control["metrics"]["exact_forecasts"]
                        .as_f64()
                        .is_some_and(|n| n <= 6.0);
                }
            }
        }
        paired &= learned != 0 && 3 * learned == records.len();
        Ok(
            json!({"status": self.name(), "passed": replay && paired && learned_exact && frozen_silent && decorrelated_ambiguous,
            "replay_checked": replay, "paired": paired, "learned_exact": learned_exact,
            "decorrelated_at_most_half": decorrelated_ambiguous, "frozen_silent": frozen_silent}),
        )
    }
}

/// All tiles share one CPU simulation clock while learning from the same
/// raster stream. The growth domains keep pixel histories local to each tile.
pub fn run_forecast_tiles(tiles: usize, seed: u64, repetitions: usize) -> Result<Value> {
    PaddleForecast.validate(&repetitions)?;
    let physical = tiles
        .checked_mul(PHYSICAL as usize)
        .filter(|&n| n != 0)
        .ok_or_else(|| error("invalid paddle forecast tile count"))?;
    let mut sim = start(false, tiles)?;
    let initial_edges = sim.network().synapse_count();
    let mut base = train(&mut sim, seed, repetitions, false, tiles)?;
    sim.freeze_learning();
    let mut exact = 0;
    let mut correctly_directed = 0;
    let mut catches = 0;
    let mut probes = 0;
    let mut draw = Draw(seed ^ 0xad44_1b03_af79_6e2d);
    for lane in KNOWN_LANES {
        let fraction = 32 + (draw.next() % 25) as i32;
        for direction in [-1, 1] {
            let states = scenes(lane, direction, fraction)?;
            let previous = states[0].observe().map_err(fail)?;
            let current = states[1].observe().map_err(fail)?;
            let next_pixel = center_pixel(states[2]);
            let required = if direction < 0 { Key::A } else { Key::D };
            let outcomes = [None, Some(Key::A), Some(Key::D)]
                .map(|action| rollout(states[1], action).map(|play| play.contact.caught));
            let [idle, left, right] = outcomes;
            let outcomes = [idle?, left?, right?];
            for jitter in JITTERS {
                present(
                    &mut sim,
                    base + ORIGIN.saturating_add_signed(jitter),
                    &previous,
                    tiles,
                )?;
                present(&mut sim, base + ORIGIN + FRAME, &current, tiles)?;
                sim.run_until(SimTime(base + EXPECTED - 1)).map_err(fail)?;
                let mut responses = vec![Probe::default(); tiles];
                for event in sim.drain_event_log().into_events() {
                    let ObservationEvent::SpikeEmitted(spike) = event else {
                        continue;
                    };
                    let at = spike.time.0 - base;
                    let tile = (spike.neuron_id.0 / PHYSICAL) as usize;
                    let local = spike.neuron_id.0 % PHYSICAL;
                    match local / PIXELS {
                        1 => responses[tile].centers.push((at, local - PIXELS)),
                        2 => responses[tile].forecasts.push((at, local - 2 * PIXELS)),
                        _ => {}
                    }
                }
                for response in responses {
                    exact += usize::from(response.exact(next_pixel).is_some());
                    let chosen = action(&response);
                    correctly_directed += usize::from(chosen == Some(required));
                    let index = match chosen {
                        Some(Key::A) => 1,
                        Some(Key::D) => 2,
                        _ => 0,
                    };
                    catches += usize::from(outcomes[index]);
                    probes += 1;
                }
                base += SEPARATION;
                sim.run_until(SimTime(base - 1)).map_err(fail)?;
                sim.drain_event_log();
            }
        }
    }
    Ok(json!({
        "tiles": tiles, "physical_neurons": physical, "seed": seed, "repetitions": repetitions,
        "native_simulations": 1, "initial_synapses": initial_edges,
        "formed_contacts": sim.network().synapse_count() - initial_edges,
        "pixel_histories": probes, "exact_forecasts": exact,
        "correct_contact_sides": correctly_directed, "first_contact_catches": catches,
        "disjoint_growth_domains": true, "passed": probes == exact && probes == correctly_directed && probes == catches,
    }))
}
