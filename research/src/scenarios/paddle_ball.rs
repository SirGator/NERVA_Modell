//! Closed-loop pixel perception and native A/D outputs. Scores belong to the evaluator.
mod forecast;
mod plasticity;
mod regulation;
mod world;

pub use forecast::{
    INTERCEPT_PARAMETERS, MOTOR_PARAMETERS, PARAMETERS as FORECAST_PARAMETERS, PaddleForecast,
    PaddleIntercept, PaddleMotor, PaddleRally, PaddleTracking, RALLY_PARAMETERS,
    TRACKING_PARAMETERS, run_forecast_tiles,
};
pub use plasticity::PaddleBallPlasticity;
pub use regulation::PaddleBallRegulation;

use crate::{
    ExperimentError, Result, error, fingerprint, fingerprint_debug,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva_qemu::{
    capture::Frame,
    keyboard::Key,
    motor_decoder::{AdRule, decode_ad},
};
use nerva_vm::model::{
    HomeostasisScope, KeyboardLayout, Model, ModelConfig, PlasticitySettings, SensorConfig,
    SensorMode, SpikeCoding, WINDOW_US, audit::learned_parameters_equal,
};
use serde::Serialize;
use serde_json::{Value, json};
use world::{Court, Crossing, Draw, FRAMES_PER_SERVE, SIZE, Serve, covered};

pub const PARAMETERS: [&str; 4] = [
    "processing_neurons",
    "train_serves",
    "test_serves",
    "motor_weight_scale",
];
const ARMS: [&str; 4] = ["active", "frozen", "still", "random"];
const METRICS: [&str; 15] = [
    "train_first_catches",
    "test_first_catches",
    "test_first_misses",
    "test_total_catches",
    "test_actions",
    "test_motor_spikes",
    "test_paddle_changes",
    "test_hits_caused",
    "test_hits_lost",
    "test_first_gains_vs_fixed",
    "test_first_losses_vs_fixed",
    "test_mean_first_motor_spike_us",
    "test_weight_changes",
    "test_action_copy_arrivals",
    "physical_neurons",
];

const TRAIN_STARTS: u64 = 0x4c0c_a01b_ce6d_bb51;
const TEST_STARTS: u64 = 0x2a2a_0eb1_9e72_bb5f;
const RANDOM_ACTIONS: u64 = 0x0dc1_223b_add8_1b47;

pub struct PaddleBall;

#[derive(Clone, Debug)]
pub struct Config {
    processing_neurons: usize,
    train_serves: usize,
    test_serves: usize,
    motor_weight_scale: f32,
}

fn fail(e: impl std::fmt::Display) -> ExperimentError {
    error(e.to_string())
}

fn config(c: &Config, seed: u64) -> ModelConfig {
    ModelConfig {
        seed,
        keyboard: KeyboardLayout::Ad,
        processing_neurons: c.processing_neurons,
        motor_weight_scale: c.motor_weight_scale,
        ..ModelConfig::default()
    }
}

fn sensor() -> SensorConfig {
    SensorConfig {
        mode: SensorMode::Pixels,
        resolution: SIZE,
        coding: SpikeCoding::Deterministic,
        ..SensorConfig::default()
    }
}

#[derive(Default, Serialize)]
struct Motor {
    counts: [usize; 2],
    first_spikes_us: [Option<u64>; 2],
    weight_changes: usize,
    homeostasis_changes: usize,
    action_copy_arrivals: usize,
    formed: usize,
    pruned: usize,
}

#[derive(Serialize)]
struct Tick {
    pixels: String,
    next_pixels: String,
    action: Option<u64>,
    motor: Motor,
    after: Court,
    contact: Option<Crossing>,
    without_action: Option<Crossing>,
}

#[derive(Serialize)]
struct Rally {
    serve: Serve,
    ticks: Vec<Tick>,
}

#[derive(Default)]
struct Totals {
    first_catches: usize,
    first_misses: usize,
    total_catches: usize,
    actions: usize,
    motor_spikes: usize,
    paddle_changes: usize,
    hits_caused: usize,
    hits_lost: usize,
    first_gains: usize,
    first_losses: usize,
    spike_latency_sum: u64,
    timed_actions: usize,
    weight_changes: usize,
    homeostasis_changes: usize,
    action_copy_arrivals: usize,
    topology_changes: usize,
}

impl Totals {
    fn mean_first_spike(&self) -> f64 {
        if self.timed_actions == 0 {
            0.0
        } else {
            self.spike_latency_sum as f64 / self.timed_actions as f64
        }
    }

    fn frozen(&self) -> bool {
        self.weight_changes == 0 && self.homeostasis_changes == 0 && self.topology_changes == 0
    }
}

enum Controller {
    Native(Model),
    Still,
    Random(Draw),
}

impl Controller {
    fn observe(&mut self, frame: &Frame) -> Result<(Option<Key>, Motor)> {
        let model = match self {
            Self::Native(model) => model,
            Self::Still => return Ok((None, Motor::default())),
            Self::Random(draw) => {
                let key = [None, Some(Key::A), Some(Key::D)][(draw.next() % 3) as usize];
                return Ok((key, Motor::default()));
            }
        };
        let step = model.step(frame).map_err(fail)?;
        let key = decode_ad(
            &step.motor_events,
            step.start_us,
            step.end_us,
            AdRule::CountThenFirstSpike,
            0,
        )
        .map_err(fail)?;
        let keys = [Key::A, Key::D];
        let counts = keys.map(|key| step.motor_counts[key.channel() as usize]);
        let first_spikes_us = keys.map(|key| {
            step.motor_events
                .iter()
                .find(|pulse| pulse.channel == key.channel())
                .map(|pulse| pulse.at_us - step.start_us)
        });
        let motor = Motor {
            counts,
            first_spikes_us,
            weight_changes: step.weight_changes,
            homeostasis_changes: step.homeostasis_changes,
            action_copy_arrivals: step.action_copy_arrivals,
            formed: step.formed.len(),
            pruned: step.pruned.len(),
        };
        Ok((key, motor))
    }

    fn record(&mut self, key: Option<Key>) -> Result<()> {
        if let Self::Native(model) = self {
            model.record_executed_keys(key.as_slice()).map_err(fail)?;
        }
        Ok(())
    }
}

fn play(controller: &mut Controller, count: usize, stream: u64) -> Result<(Totals, Vec<Rally>)> {
    let mut draws = Draw(stream);
    let mut totals = Totals::default();
    let mut rallies = Vec::new();
    for _ in 0..count {
        let serve = draws.serve();
        let mut court = Court::new(serve);
        let mut frame = court.observe().map_err(fail)?;
        let mut first_contact = None;
        let mut ticks = Vec::with_capacity(FRAMES_PER_SERVE);
        for _ in 0..FRAMES_PER_SERVE {
            let (action, motor) = controller.observe(&frame)?;
            let previous = court;
            let contact = court.advance(action).map_err(fail)?;
            controller.record(action)?;
            let without_action = if action.is_some() {
                let mut idle = previous;
                idle.advance(None).map_err(fail)?
            } else {
                contact
            };
            let next = court.observe().map_err(fail)?;
            totals.actions += usize::from(action.is_some());
            totals.paddle_changes += usize::from(previous.paddle != court.paddle);
            totals.motor_spikes += motor.counts.iter().sum::<usize>();
            totals.weight_changes += motor.weight_changes;
            totals.homeostasis_changes += motor.homeostasis_changes;
            totals.action_copy_arrivals += motor.action_copy_arrivals;
            totals.topology_changes += motor.formed + motor.pruned;
            let selected_latency = match action {
                Some(Key::A) => motor.first_spikes_us[0],
                Some(Key::D) => motor.first_spikes_us[1],
                _ => None,
            };
            if let Some(latency) = selected_latency {
                totals.spike_latency_sum += latency;
                totals.timed_actions += 1;
            }
            if let Some(contact) = contact {
                let idle =
                    without_action.ok_or_else(|| error("action changed the crossing time"))?;
                if contact.x != idle.x {
                    return Err(error("action changed the incoming crossing position"));
                }
                if first_contact.is_none() {
                    let fixed = covered(serve.paddle, contact.x);
                    totals.first_gains += usize::from(contact.caught && !fixed);
                    totals.first_losses += usize::from(!contact.caught && fixed);
                    first_contact = Some(contact.caught);
                }
                totals.total_catches += usize::from(contact.caught);
                totals.hits_caused += usize::from(contact.caught && !idle.caught);
                totals.hits_lost += usize::from(!contact.caught && idle.caught);
            }
            ticks.push(Tick {
                pixels: fingerprint(frame.rgb()),
                next_pixels: fingerprint(next.rgb()),
                action: action.map(Key::channel),
                motor,
                after: court,
                contact,
                without_action,
            });
            frame = next;
        }
        let caught = first_contact.ok_or_else(|| error("serve never reached the paddle plane"))?;
        totals.first_catches += usize::from(caught);
        totals.first_misses += usize::from(!caught);
        rallies.push(Rally { serve, ticks });
    }
    Ok((totals, rallies))
}

fn starts(rallies: &[Rally]) -> Vec<Serve> {
    rallies.iter().map(|rally| rally.serve).collect()
}

impl Scenario for PaddleBall {
    type Config = Config;

    fn name(&self) -> &'static str {
        "closed_loop_paddle_ball"
    }

    fn default_config(&self) -> Config {
        Config {
            processing_neurons: 256,
            train_serves: 12,
            test_serves: 16,
            motor_weight_scale: 1.0,
        }
    }

    fn set_parameter(&self, c: &mut Config, name: &str, value: &Value) -> Result<()> {
        if name == "motor_weight_scale" {
            c.motor_weight_scale = value
                .as_f64()
                .ok_or_else(|| error("motor_weight_scale requires a number"))?
                as f32;
            return Ok(());
        }
        let n = value
            .as_u64()
            .ok_or_else(|| error("paddle-ball count requires an unsigned integer"))?;
        let n = usize::try_from(n).map_err(fail)?;
        match name {
            "processing_neurons" => c.processing_neurons = n,
            "train_serves" => c.train_serves = n,
            "test_serves" => c.test_serves = n,
            _ => return Err(error(format!("unknown paddle-ball parameter {name}"))),
        }
        Ok(())
    }

    fn validate(&self, c: &Config) -> Result<()> {
        if c.train_serves == 0 || c.test_serves == 0 {
            return Err(error("both paddle-ball phases need at least one serve"));
        }
        config(c, 0).validate().map_err(fail)
    }

    fn snapshot(&self, c: &Config, seed: u64, arm: &Intervention) -> Value {
        json!({
            "protocol": "NERVA-Paddle-Ball/1", "seed": seed, "arm": arm.name,
            "processing_neurons": c.processing_neurons, "train_serves": c.train_serves,
            "test_serves": c.test_serves, "motor_weight_scale": c.motor_weight_scale,
            "frame_size": SIZE, "frame_us": WINDOW_US, "frames_per_serve": FRAMES_PER_SERVE,
            "sensor": "deterministic full raster", "motor": "native A/D count then first spike",
            "feedback": "executed key at next observation", "score": "evaluator only",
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

    fn run(&self, c: &Config, seed: u64, arm: &Intervention) -> Result<TrialMetrics> {
        run_trial(c, seed, &arm.name, None, HomeostasisScope::All)
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let mut paired = !records.is_empty();
        let mut returns = [0; ARMS.len()];
        let mut misses = [0; ARMS.len()];
        let mut moves = 0;
        let mut hits_caused = 0;
        let mut hits_lost = 0;
        let mut first_gains = 0;
        let mut first_losses = 0;
        let mut active_wins = 0;
        let mut active_losses = 0;
        let mut pairs = 0;
        let get = |row: &Value, metric: &str| {
            row["metrics"][metric].as_f64().unwrap_or_default() as usize
        };
        for active in records
            .iter()
            .filter(|row| row["job"]["intervention"] == "active")
        {
            let mut rows = [active; ARMS.len()];
            for (index, arm) in ARMS.iter().enumerate().skip(1) {
                let control = records.iter().find(|row| {
                    row["job"]["seed"] == active["job"]["seed"]
                        && row["job"]["variant"] == active["job"]["variant"]
                        && row["job"]["intervention"] == *arm
                });
                let Some(control) = control else {
                    paired = false;
                    continue;
                };
                rows[index] = control;
                paired &= active["details"]["train_starts"] == control["details"]["train_starts"]
                    && active["details"]["test_starts"] == control["details"]["test_starts"];
            }
            paired &= active["details"]["initial_network"] == rows[1]["details"]["initial_network"]
                && !active["details"]["initial_network"].is_null();
            let still_returns = get(rows[2], "test_first_catches");
            for (index, row) in rows.into_iter().enumerate() {
                let gains = get(row, "test_first_gains_vs_fixed");
                let losses = get(row, "test_first_losses_vs_fixed");
                paired &= get(row, "test_first_catches") + losses == still_returns + gains;
                returns[index] += get(row, "test_first_catches");
                misses[index] += get(row, "test_first_misses");
                if index < 2 {
                    moves += get(row, "test_paddle_changes");
                    hits_caused += get(row, "test_hits_caused");
                    hits_lost += get(row, "test_hits_lost");
                    first_gains += gains;
                    first_losses += losses;
                }
            }
            let left = get(active, "test_first_catches");
            let right = get(rows[1], "test_first_catches");
            active_wins += usize::from(left > right);
            active_losses += usize::from(left < right);
            pairs += 1;
        }
        paired &= pairs > 0 && pairs * ARMS.len() == records.len();
        let causal = moves > 0 && first_gains + first_losses + hits_caused + hits_lost > 0;
        Ok(json!({
            "status": self.name(), "passed": paired && replay && causal,
            "paired": paired, "replay_checked": replay, "native_action_changes_contact": causal,
            "native_paddle_changes": moves, "native_hits_caused": hits_caused, "native_hits_lost": hits_lost,
            "native_first_gains_vs_fixed": first_gains, "native_first_losses_vs_fixed": first_losses,
            "held_out_first_catches": ARMS.into_iter().zip(returns).collect::<std::collections::BTreeMap<_,_>>(),
            "held_out_first_misses": ARMS.into_iter().zip(misses).collect::<std::collections::BTreeMap<_,_>>(),
            "active_seed_wins": active_wins, "active_seed_losses": active_losses, "active_seed_ties": pairs - active_wins - active_losses,
        }))
    }
}

fn run_trial(
    c: &Config,
    seed: u64,
    arm: &str,
    settings: Option<PlasticitySettings>,
    scope: HomeostasisScope,
) -> Result<TrialMetrics> {
    PaddleBall.validate(c)?;
    let mut controller = match (settings, arm) {
        (None, "still") => Controller::Still,
        (None, "random") => Controller::Random(Draw(seed ^ RANDOM_ACTIONS)),
        (Some(_), _) | (None, "active" | "frozen") => {
            let mut config = config(c, seed);
            config.homeostasis_scope = scope;
            Controller::Native(Model::with_sensor(config, sensor()).map_err(fail)?)
        }
        _ => return Err(error("unknown paddle-ball intervention")),
    };
    let (initial_hash, physical_neurons, initial_synapses, frozen) =
        if let Controller::Native(model) = &mut controller {
            let hash = fingerprint_debug(model.network());
            if let Some(settings) = settings {
                model.set_plasticity(settings).map_err(fail)?;
            } else if arm == "frozen" {
                model.freeze().map_err(fail)?;
            }
            let network = model.network();
            (
                Some(hash),
                network.neuron_count(),
                network.synapse_count(),
                (arm == "frozen").then(|| network.clone()),
            )
        } else {
            (None, 0, 0, None)
        };
    let initial_motor = if settings.is_some() {
        plasticity::motor_checkpoint(&controller)?
    } else {
        Value::Null
    };
    let (train, training) = play(&mut controller, c.train_serves, seed ^ TRAIN_STARTS)?;
    let trained_motor = if settings.is_some() {
        plasticity::motor_checkpoint(&controller)?
    } else {
        Value::Null
    };
    let (test, testing) = play(&mut controller, c.test_serves, seed ^ TEST_STARTS)?;
    if let (Controller::Native(model), Some(initial)) = (&controller, frozen) {
        if !train.frozen() || !test.frozen() || !learned_parameters_equal(&initial, model.network())
        {
            return Err(error(
                "frozen paddle-ball control changed its learned parameters",
            ));
        }
    }
    let mut diagnostics = None;
    if let Some(settings) = settings {
        plasticity::verify_switches(settings, &train, &test)?;
        diagnostics = Some(json!({
            "rules": plasticity::rules(settings),
            "initial_motor": initial_motor, "trained_motor": trained_motor,
            "final_motor": plasticity::motor_checkpoint(&controller)?,
            "training_counters": plasticity::counters(&train),
            "test_counters": plasticity::counters(&test),
        }));
    }
    let final_synapses = match &controller {
        Controller::Native(model) => model.network().synapse_count(),
        _ => 0,
    };
    let values = [
        train.first_catches as f64,
        test.first_catches as f64,
        test.first_misses as f64,
        test.total_catches as f64,
        test.actions as f64,
        test.motor_spikes as f64,
        test.paddle_changes as f64,
        test.hits_caused as f64,
        test.hits_lost as f64,
        test.first_gains as f64,
        test.first_losses as f64,
        test.mean_first_spike(),
        test.weight_changes as f64,
        test.action_copy_arrivals as f64,
        physical_neurons as f64,
    ];
    let mut details = json!({
        "initial_network": initial_hash, "initial_synapses": initial_synapses,
        "final_synapses": final_synapses, "train_starts": starts(&training), "test_starts": starts(&testing),
        "training": training, "testing": testing,
    });
    if let Some(diagnostics) = diagnostics {
        details["plasticity"] = diagnostics;
    }
    Ok(TrialMetrics {
        values: METRICS
            .into_iter()
            .zip(values)
            .map(|(key, value)| (key.into(), value))
            .collect(),
        details,
    })
}
