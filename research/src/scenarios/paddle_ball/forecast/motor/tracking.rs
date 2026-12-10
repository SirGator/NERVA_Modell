//! Receding visual feedback with the same locally acquired actuator mapping.
use super::super::super::world::{Crossing, Return};
use super::super::{Ball, ORIGIN, PIXEL, Picture};
use super::{
    Court, Draw, FIRST_GATE, FLOW, FRAME, PADDLE_CENTERS, PADDLE_ROW, PIXELS, SIZE, Steering,
    Wiring, cell, explore, fail, id, key, link, motor_circuit, motor_contacts, picture, present,
    routes, start,
};
use crate::{
    Result, error, fingerprint_debug,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::{
    core::{Network, NeuronRole, SimTime},
    learning::PairStdp,
    runtime::{ObservationEvent, Simulation},
};
use nerva_qemu::keyboard::Key;
use serde::Serialize;
use serde_json::{Value, json};

mod intercept;
mod rally;
pub(super) use intercept::install_steering as install_intercept_steering;
pub use intercept::{INTERCEPT_PARAMETERS, PaddleIntercept};
pub use rally::{PaddleRally, RALLY_PARAMETERS};

pub struct PaddleTracking;
pub const TRACKING_PARAMETERS: [&str; 1] = ["exploration_rounds"];
const ARMS: [&str; 4] = ["closed_loop", "paddle_blind", "ball_blind", "frozen_motor"];
const METRICS: [&str; 14] = [
    "physical_neurons",
    "formed_motor_contacts",
    "first_contact_catches",
    "trials",
    "early_moves",
    "motor_pulses",
    "reversals_before_contact",
    "stops_before_contact",
    "unseen_lane_catches",
    "bounce_catches",
    "slow_catches",
    "fast_catches",
    "settling_catches",
    "no_action_catches",
];
const DEAD_BAND: isize = 1;
const COLUMN_DELAY: u64 = 20;
const COMPARE_DELAY: u64 = 60;
const HORIZON: usize = 32;

pub(super) fn install_feedback(
    network: &mut Network,
    first: u64,
    direction_cells: u64,
    output_delay: u64,
) -> Result<()> {
    for x in 1..SIZE - 1 {
        let column = first + x as u64;
        cell(network, column, NeuronRole::Processing, 1.0, 1_000)?;
        for y in 1..PADDLE_ROW {
            link(network, PIXELS + id(x, y), column, 1.2, COLUMN_DELAY)?;
        }
    }
    let mut gate = first + SIZE as u64;
    for paddle in 2..SIZE - 2 {
        let paddle_center = PADDLE_CENTERS + (paddle - 2) as u64;
        for ball in 1..SIZE - 1 {
            let error = ball as isize - paddle as isize;
            if error.abs() <= DEAD_BAND {
                continue;
            }
            cell(network, gate, NeuronRole::Processing, 1.8, 1_000)?;
            let side = u64::from(error > 0);
            link(
                network,
                paddle_center,
                gate,
                1.1,
                COLUMN_DELAY + COMPARE_DELAY,
            )?;
            link(network, first + ball as u64, gate, 1.1, COMPARE_DELAY)?;
            link(network, gate, direction_cells + side, 1.2, output_delay)?;
            gate += 1;
        }
    }
    Ok(())
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Sight {
    Both,
    PaddleStale,
    BallStale,
}

impl Sight {
    fn observe(self, actual: Court, first: Court) -> Court {
        match self {
            Self::Both => actual,
            Self::PaddleStale => Court {
                paddle: first.paddle,
                ..actual
            },
            Self::BallStale => Court {
                ball: first.ball,
                ..actual
            },
        }
    }
}

#[derive(Clone, Copy, Serialize)]
#[serde(rename_all = "snake_case")]
enum Family {
    UnseenLane,
    Bounce,
    Slow,
    Fast,
    Settling,
}

impl Family {
    fn index(self) -> usize {
        match self {
            Self::UnseenLane => 0,
            Self::Bounce => 1,
            Self::Slow => 2,
            Self::Fast => 3,
            Self::Settling => 4,
        }
    }

    fn initial(self, subpixel: i32, variation: i32, mirrored: bool) -> Court {
        let (x, y, vx, vy) = match self {
            Self::UnseenLane => (7, 7, 6 + variation, 9 + variation),
            Self::Bounce => (3, 3, -(9 + variation), 7 + variation),
            Self::Slow => (4, 5, -(3 + variation), 10 + variation),
            Self::Fast => (7, 6, 13 + variation, 10 + variation),
            Self::Settling => (4, 3, 0, 8 + variation),
        };
        let x = x * PIXEL + subpixel;
        Court {
            paddle: if mirrored { 8 } else { 7 },
            ball: Some(Ball {
                x: if mirrored { 15 * PIXEL - x } else { x },
                y: y * PIXEL + subpixel,
                vx: if mirrored { -vx } else { vx },
                vy,
            }),
        }
    }
}

#[derive(Serialize)]
struct Tick {
    time_us: u64,
    observed: Picture,
    input_spikes: Vec<(u64, u64)>,
    output_spikes: Vec<(u64, u64)>,
    #[serde(skip_serializing_if = "Vec::is_empty")]
    forecast_spikes: Vec<(u64, u64)>,
    #[serde(skip_serializing_if = "Vec::is_empty")]
    carried_spikes: Vec<(u64, u64)>,
    #[serde(skip_serializing_if = "Vec::is_empty")]
    motion_spikes: Vec<(u64, u64)>,
    action: Option<u64>,
    after: Picture,
    contact: Option<Crossing>,
}

#[derive(Serialize)]
struct Trial {
    family: Family,
    mirrored: bool,
    initial: Picture,
    ticks: Vec<Tick>,
    contact: Crossing,
    still_contact: Crossing,
    reversals: usize,
    stops_before_contact: usize,
}

fn select(events: &[(u64, u64)]) -> Option<Key> {
    let &(_, channel) = events.first()?;
    events
        .iter()
        .all(|&(_, other)| other == channel)
        .then_some(channel)
        .and_then(Key::from_channel)
}

#[derive(Clone, Copy)]
struct Playback {
    layout: Wiring,
    bounce: Return,
    record_neurons: bool,
}

impl Tick {
    fn advance(
        simulation: &mut Simulation<PairStdp>,
        base: u64,
        at: u64,
        observed: Court,
        world: &mut Court,
        playback: Playback,
    ) -> Result<Self> {
        present(simulation, at, &observed.observe().map_err(fail)?, 1)?;
        simulation
            .run_until(SimTime(at + FRAME - 1))
            .map_err(fail)?;
        let mut input_spikes = Vec::new();
        let mut output_spikes = Vec::new();
        let mut forecast_spikes = Vec::new();
        let mut carried_spikes = Vec::new();
        let mut motion_spikes = Vec::new();
        for event in simulation.drain_event_log().into_events() {
            if let ObservationEvent::SpikeEmitted(spike) = event
                && spike.time.0 >= at
            {
                let elapsed = spike.time.0 - at;
                if spike.neuron_id.0 < PIXELS {
                    input_spikes.push((elapsed, spike.neuron_id.0));
                } else if let Some(motor) = key(spike.neuron_id.0) {
                    output_spikes.push((elapsed, motor.channel()));
                } else if let Some(column) = intercept::forecast_column(spike.neuron_id.0) {
                    forecast_spikes.push((elapsed, column));
                } else if let Some(column) = intercept::carried_column(spike.neuron_id.0) {
                    carried_spikes.push((elapsed, column));
                } else if playback.record_neurons && intercept::is_motion_neuron(spike.neuron_id.0)
                {
                    motion_spikes.push((elapsed, spike.neuron_id.0));
                }
            }
        }
        let action = select(&output_spikes).map(|key| playback.layout.apply(key));
        let contact = world
            .advance_with_return(action, playback.bounce)
            .map_err(fail)?;
        Ok(Self {
            time_us: at - base,
            observed: picture(observed)?,
            input_spikes,
            output_spikes,
            forecast_spikes,
            carried_spikes,
            motion_spikes,
            action: action.map(Key::channel),
            after: picture(*world)?,
            contact,
        })
    }
}

fn contact_without_action(mut world: Court) -> Result<Crossing> {
    for _ in 0..HORIZON {
        if let Some(hit) = world.advance(None).map_err(fail)? {
            return Ok(hit);
        }
    }
    Err(error("stationary world did not reach the contact plane"))
}

fn play(
    model: &Simulation<PairStdp>,
    base: u64,
    initial: Court,
    sight: Sight,
    layout: Wiring,
    family: Family,
    mirrored: bool,
) -> Result<Trial> {
    let mut simulation = model.diagnostic_fork().map_err(fail)?;
    let mut actual = initial;
    let mut ticks = Vec::new();
    let mut previous_direction = None;
    let mut previous_action = None;
    let mut reversals = 0;
    let mut stops = 0;
    for index in 0..HORIZON {
        let observed = sight.observe(actual, initial);
        let tick = Tick::advance(
            &mut simulation,
            base,
            base + ORIGIN + index as u64 * FRAME,
            observed,
            &mut actual,
            Playback {
                layout,
                bounce: Return::Mirror,
                record_neurons: false,
            },
        )?;
        let action = tick.action.and_then(Key::from_channel);
        let next_contact = tick.contact;
        if let Some(action) = action {
            reversals += usize::from(previous_direction.is_some_and(|last| last != action));
            previous_direction = Some(action);
        } else if previous_action.is_some() && next_contact.is_none() {
            stops += 1;
        }
        previous_action = action;
        ticks.push(tick);
        if let Some(contact) = next_contact {
            let still_contact = contact_without_action(initial)?;
            if still_contact.x != contact.x {
                return Err(error(
                    "paddle action cannot move the ball before the first contact",
                ));
            }
            return Ok(Trial {
                family,
                mirrored,
                initial: picture(initial)?,
                ticks,
                contact,
                still_contact,
                reversals,
                stops_before_contact: stops,
            });
        }
    }
    Err(error("tracking trial did not reach first contact"))
}

fn wiring_for_seed(seed: u64) -> Wiring {
    if seed % 4 == 1 {
        Wiring::Normal
    } else {
        Wiring::Reversed
    }
}

fn disable_calibration_outputs(model: &mut Simulation<PairStdp>) -> Result<()> {
    // Calibration compares consecutive paddle images. Only the current
    // paddle and ball drive the controller after calibration.
    let feedback_start = FIRST_GATE + 2 * (SIZE as u64 - 5);
    let calibration_outputs: Vec<_> = model
        .network()
        .synapses()
        .filter(|edge| {
            (FIRST_GATE..feedback_start).contains(&edge.pre().0)
                && (FLOW..FLOW + 2).contains(&edge.post().0)
        })
        .map(|edge| edge.id())
        .collect();
    model
        .disable_synapses_and_cancel_arrivals(&calibration_outputs)
        .map_err(fail)?;
    Ok(())
}

fn starting_courts(seed: u64) -> Vec<(Family, bool, Court)> {
    let mut draw = Draw(seed ^ 0xc018_5877_9c43_335f);
    let mut starts = Vec::new();
    for family in [
        Family::UnseenLane,
        Family::Bounce,
        Family::Slow,
        Family::Fast,
        Family::Settling,
    ] {
        for _ in 0..2 {
            let subpixel = 12 + (draw.next() % 39) as i32;
            let variation = (draw.next() % 2) as i32;
            for mirrored in [false, true] {
                starts.push((
                    family,
                    mirrored,
                    family.initial(subpixel, variation, mirrored),
                ));
            }
        }
    }
    starts
}

fn validation_trials(
    model: &Simulation<PairStdp>,
    base: u64,
    seed: u64,
    sight: Sight,
    layout: Wiring,
) -> Result<Vec<Trial>> {
    starting_courts(seed)
        .into_iter()
        .map(|(family, mirrored, initial)| {
            play(model, base, initial, sight, layout, family, mirrored)
        })
        .collect()
}

impl Scenario for PaddleTracking {
    type Config = usize;

    fn name(&self) -> &'static str {
        "paddle_ball_tracking"
    }
    fn default_config(&self) -> usize {
        16
    }

    fn set_parameter(&self, n: &mut usize, key: &str, value: &Value) -> Result<()> {
        super::PaddleMotor.set_parameter(n, key, value)
    }

    fn validate(&self, n: &usize) -> Result<()> {
        super::PaddleMotor.validate(n)
    }

    fn snapshot(&self, n: &usize, seed: u64, arm: &Intervention) -> Value {
        json!({
            "protocol": "NERVA-Paddle-Ball-Tracking/1", "seed": seed, "arm": arm.name,
            "exploration_rounds": n, "frame_size": SIZE, "frame_us": FRAME, "dead_band_pixels": DEAD_BAND,
            "tracking": "native retinotopic comparison of the current paddle and ball",
            "actuator": "locally learned action effects; normal and reversed layouts",
            "directions": "mirrored initial world pairs", "speed_units": "1/64 pixel per physics substep",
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
        let sight = match arm.name.as_str() {
            "closed_loop" | "frozen_motor" => Sight::Both,
            "paddle_blind" => Sight::PaddleStale,
            "ball_blind" => Sight::BallStale,
            _ => return Err(error("unknown tracking arm")),
        };
        let retina = start(false, 1)?;
        let mut model = motor_circuit(
            retina.network().clone(),
            arm.name == "frozen_motor",
            Steering::Tracking,
        )?;
        let initial_network = fingerprint_debug(model.network());
        let layout = wiring_for_seed(seed);
        let (base, practice) = explore(&mut model, 0, seed, *n, layout, false, true)?;
        model.freeze_learning();
        disable_calibration_outputs(&mut model)?;
        let trials = validation_trials(&model, base, seed, sight, layout)?;
        let mut family_hits = [0; 5];
        for trial in &trials {
            family_hits[trial.family.index()] += usize::from(trial.contact.caught);
        }
        let values = [
            model.network().neuron_count(),
            motor_contacts(&model).len(),
            trials.iter().filter(|trial| trial.contact.caught).count(),
            trials.len(),
            trials
                .iter()
                .flat_map(|trial| &trial.ticks)
                .filter(|tick| tick.action.is_some() && tick.contact.is_none())
                .count(),
            trials
                .iter()
                .flat_map(|trial| &trial.ticks)
                .map(|tick| tick.output_spikes.len())
                .sum(),
            trials.iter().map(|trial| trial.reversals).sum(),
            trials.iter().map(|trial| trial.stops_before_contact).sum(),
            family_hits[0],
            family_hits[1],
            family_hits[2],
            family_hits[3],
            family_hits[4],
            trials
                .iter()
                .filter(|trial| trial.still_contact.caught)
                .count(),
        ];
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(values)
                .map(|(key, value)| (key.into(), value as f64))
                .collect(),
            details: json!({"initial_network": initial_network, "layout": layout.name(), "routes": routes(&model),
                "practice": practice, "trials": trials}),
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let mut paired = !records.is_empty();
        let mut frozen = true;
        let mut totals = [0; ARMS.len()];
        let mut stops = 0;
        let mut reversals = 0;
        let mut n = 0;
        let get = |row: &Value, metric: &str| {
            row["metrics"][metric].as_f64().unwrap_or_default() as usize
        };
        for active in records
            .iter()
            .filter(|row| row["job"]["intervention"] == "closed_loop")
        {
            n += 1;
            stops += get(active, "stops_before_contact");
            reversals += get(active, "reversals_before_contact");
            for (index, arm) in ARMS.into_iter().enumerate() {
                let Some(control) = records.iter().find(|row| {
                    row["job"]["intervention"] == arm
                        && row["job"]["seed"] == active["job"]["seed"]
                        && row["job"]["variant"] == active["job"]["variant"]
                }) else {
                    paired = false;
                    continue;
                };
                paired &= active["details"]["initial_network"]
                    == control["details"]["initial_network"]
                    && active["details"]["layout"] == control["details"]["layout"]
                    && active["details"]["trials"]
                        .as_array()
                        .zip(control["details"]["trials"].as_array())
                        .is_some_and(|(a, b)| {
                            a.len() == b.len()
                                && a.iter().zip(b).all(|(a, b)| {
                                    a["initial"] == b["initial"]
                                        && a["still_contact"] == b["still_contact"]
                                })
                        });
                totals[index] += get(control, "first_contact_catches");
                if arm == "frozen_motor" {
                    frozen &= get(control, "motor_pulses") == 0
                        && get(control, "formed_motor_contacts") == 0
                        && get(control, "first_contact_catches")
                            == get(control, "no_action_catches");
                } else {
                    paired &= control["details"]["routes"] == active["details"]["routes"];
                }
            }
        }
        paired &= n > 0 && n * ARMS.len() == records.len();
        Ok(
            json!({"status": self.name(), "passed": paired && replay && frozen,
            "paired": paired, "replay_checked": replay, "frozen_silent": frozen,
            "first_contact_catches": ARMS.into_iter().zip(totals).collect::<std::collections::BTreeMap<_,_>>(),
            "closed_loop_stops": stops, "closed_loop_reversals": reversals}),
        )
    }
}
