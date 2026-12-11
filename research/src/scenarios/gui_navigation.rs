//! Paired A/D probes after increasingly long prefixes of the same exploration.
mod effect;

use crate::{
    Result, error, fingerprint_debug,
    scenario::{Intervention, Scenario, TrialMetrics},
};
pub use effect::Effect;
use nerva::core::Network;
use nerva_qemu::{
    capture::Frame,
    keyboard::Key,
    test_world::{EpisodeSpec, MiniWorld, PixelEnvironment},
};
use nerva_vm::model::{
    HomeostasisScope, KeyboardLayout, Model, ModelConfig, WINDOW_US,
    audit::{AuditOptions, learned_parameters_equal},
};
use serde_json::{Value, json};

pub struct GuiNavigation;
pub const PARAMETERS: [&str; 3] = ["processing_neurons", "sensor_resolution", "train_episodes"];
const METRICS: [&str; 8] = [
    "successes",
    "first_correct",
    "first_idle",
    "both_correct",
    "train_actions",
    "train_weight_updates",
    "train_time_us",
    "physical_neurons",
];
const BUDGET: usize = 12;
// Equal distance, same cursor and opposite goals within each pair.
const PROBES: [(u8, u8); 4] = [(3, 2), (2, 1), (4, 1), (3, 1)];

#[derive(Clone)]
pub struct Config {
    processing_neurons: usize,
    sensor_resolution: usize,
    train_episodes: usize,
}

fn fail(e: impl std::fmt::Display) -> crate::ExperimentError {
    error(e.to_string())
}

fn world(start: u8, target: u8, reversed: bool) -> Result<MiniWorld> {
    MiniWorld::new(EpisodeSpec {
        start,
        target,
        reversed,
    })
    .map_err(fail)
}

enum Agent {
    Recurrent(Box<Model>),
    Binding(Box<Effect>),
}

// Keep topology, initial weights, action copies and sensor streams paired.
fn recurrent_config(c: &Config, seed: u64, arm: &str) -> ModelConfig {
    let mut config = ModelConfig {
        seed,
        keyboard: KeyboardLayout::Ad,
        processing_neurons: c.processing_neurons,
        balanced_visual_inputs: arm.starts_with("balanced"),
        distributed_io: arm.starts_with("distributed"),
        development: arm != "no_development",
        learning: arm != "no_weight_learning",
        homeostasis: arm != "no_homeostasis",
        homeostasis_scope: match arm {
            "core_only" | "distributed" | "distributed_frozen" => HomeostasisScope::Core,
            "core_sensor" => HomeostasisScope::CoreSensor,
            "sensor_only" => HomeostasisScope::Sensor,
            _ => HomeostasisScope::All,
        },
        ..ModelConfig::default()
    };
    if arm.ends_with("frozen") {
        config = config.frozen();
    }
    config
}

impl Agent {
    fn new(c: &Config, seed: u64, arm: &str) -> Result<Self> {
        match arm {
            "active" | "frozen" | "balanced" | "balanced_frozen" | "distributed"
            | "distributed_frozen" | "no_homeostasis" | "core_only" | "core_sensor"
            | "sensor_only" | "no_development" | "no_weight_learning" => {
                let model = Model::with_pixel_resolution(
                    recurrent_config(c, seed, arm),
                    c.sensor_resolution,
                )
                .map_err(fail)?;
                Ok(Self::Recurrent(Box::new(model)))
            }
            "binding" | "binding_reversed" | "binding_crossed" | "binding_frozen" => Ok(
                Self::Binding(Box::new(Effect::new(arm == "binding_frozen")?)),
            ),
            _ => Err(error("unknown navigation control")),
        }
    }

    fn network(&self) -> &Network {
        match self {
            Self::Recurrent(model) => model.network(),
            Self::Binding(effect) => effect.sim.network(),
        }
    }

    fn frozen_fork(&self) -> Result<Self> {
        match self {
            Self::Recurrent(model) => {
                let mut probe = model.diagnostic_fork().map_err(fail)?;
                probe.freeze().map_err(fail)?;
                probe.enable_audit(AuditOptions {
                    input_spikes: true,
                    raw_events: false,
                });
                Ok(Self::Recurrent(Box::new(probe)))
            }
            Self::Binding(effect) => Ok(Self::Binding(Box::new(effect.frozen_fork()?))),
        }
    }

    fn explore(&mut self, frame: &Frame, executed: Option<Key>) -> Result<usize> {
        match self {
            Self::Recurrent(model) => {
                let step = model.step(frame).map_err(fail)?;
                model
                    .record_executed_keys(executed.as_slice())
                    .map_err(fail)?;
                Ok(step.weight_changes)
            }
            Self::Binding(effect) => effect.explore(frame, executed),
        }
    }
}

/// Cross the two keys with both goals, so that a key is never a teaching label.
/// Each trial has three executed pulses and one final view of their effect.
fn train(model: &mut Agent, episodes: usize, seed: u64, reversed: bool) -> Result<usize> {
    let mut updates = 0;
    for i in 0..episodes {
        let target = if i % 4 < 2 { 0 } else { 6 };
        let key = if (i as u64 ^ seed) & 1 == 0 {
            Key::A
        } else {
            Key::D
        };
        let mut scene = world(3, target, reversed)?;
        for _ in 0..3 {
            let frame = scene.observe().map_err(fail)?;
            scene.act(Some(key)).map_err(fail)?;
            updates += model.explore(&frame, Some(key))?;
        }
        updates += model.explore(&scene.observe().map_err(fail)?, None)?;
    }
    Ok(updates)
}

struct Probe {
    reached: bool,
    decisions: Vec<Option<Key>>,
    first_window: Value,
}

fn measure(checkpoint: &Agent, start: u8, target: u8, reversed: bool) -> Result<Probe> {
    let mut model = checkpoint.frozen_fork()?;
    let mut scene = world(start, target, reversed)?;
    let mut decisions = Vec::new();
    let mut first_window = Value::Null;
    for i in 0..BUDGET {
        let frame = scene.observe().map_err(fail)?;
        let action = match &mut model {
            Agent::Recurrent(model) => {
                let step = model.step(&frame).map_err(fail)?;
                if i == 0 {
                    // After this window the image depends on the selected key.
                    let audit = model
                        .take_audit()
                        .ok_or_else(|| error("missing navigation audit"))?;
                    first_window = json!({
                        "input_fingerprint":fingerprint_debug(&audit.input_spikes),
                        "generated":step.sensory_spikes,
                        "visual":audit.visual_neuron_spikes,
                        "core":step.core_events.len(),
                        "motor":step.motor_spikes,
                    });
                }
                step.action
            }
            Agent::Binding(effect) => effect.probe(&frame)?,
        };
        scene.act(action).map_err(fail)?;
        if let Agent::Recurrent(model) = &mut model {
            model
                .record_executed_keys(action.as_slice())
                .map_err(fail)?;
        }
        decisions.push(action);
        if scene.assess().reached {
            break;
        }
    }
    if !learned_parameters_equal(checkpoint.network(), model.network()) {
        return Err(error("frozen navigation probe modified learned parameters"));
    }
    Ok(Probe {
        reached: scene.assess().reached,
        decisions,
        first_window,
    })
}

impl Scenario for GuiNavigation {
    type Config = Config;
    fn name(&self) -> &'static str {
        "gui_navigation"
    }
    fn default_config(&self) -> Config {
        Config {
            processing_neurons: 256,
            sensor_resolution: 16,
            train_episodes: 0,
        }
    }
    fn set_parameter(&self, c: &mut Config, name: &str, value: &Value) -> Result<()> {
        let n = value
            .as_u64()
            .and_then(|n| usize::try_from(n).ok())
            .ok_or_else(|| error(format!("{name} needs a nonnegative integer")))?;
        match name {
            "processing_neurons" => c.processing_neurons = n,
            "sensor_resolution" => c.sensor_resolution = n,
            "train_episodes" => c.train_episodes = n,
            _ => return Err(error(format!("unknown navigation parameter {name}"))),
        }
        Ok(())
    }
    fn validate(&self, c: &Config) -> Result<()> {
        if !c.train_episodes.is_multiple_of(4)
            || c.train_episodes
                .checked_mul(4 * WINDOW_US as usize)
                .is_none()
        {
            return Err(error(
                "training needs four-episode blocks within the simulation clock",
            ));
        }
        nerva_vm::model::SensorConfig {
            resolution: c.sensor_resolution,
            ..Default::default()
        }
        .validate()
        .map_err(fail)?;
        ModelConfig {
            processing_neurons: c.processing_neurons,
            ..Default::default()
        }
        .validate()
        .map_err(fail)
    }
    fn snapshot(&self, c: &Config, seed: u64, arm: &Intervention) -> Value {
        let circuit = if arm.name.starts_with("binding") {
            json!({"sensor":"two seven-pixel rows","motor":"confirmed motion binding"})
        } else {
            let config = recurrent_config(c, seed, &arm.name);
            json!({"processing_neurons":c.processing_neurons,"sensor_resolution":c.sensor_resolution,
                   "projection":if config.distributed_io {"distributed"} else if config.balanced_visual_inputs {"balanced"} else {"local"},
                   "distance_decay_length":config.distance_decay_length(),
                   "pruning_requires_evidence":config.distributed_io,
                   "learning":config.learning,"development":config.development,
                   "homeostasis":config.homeostasis,"scope":config.homeostasis_scope.name(),
                   "motor":"A/D count then first spike"})
        };
        json!({
            "seed":seed, "arm":arm.name, "circuit":circuit, "train_episodes":c.train_episodes,
            "training":"start 3, goals 0 and 6 crossed with AAA and DDD",
            "probes_start_distance": PROBES, "probe_budget":BUDGET, "window_us":WINDOW_US,
            "world":"MiniWorld", "frozen_probes":true,
        })
    }
    fn interventions(&self) -> Vec<Intervention> {
        [
            "active",
            "frozen",
            "binding",
            "binding_reversed",
            "binding_crossed",
            "binding_frozen",
            "balanced",
            "balanced_frozen",
            "distributed",
            "distributed_frozen",
            "no_homeostasis",
            "core_only",
            "core_sensor",
            "sensor_only",
            "no_development",
            "no_weight_learning",
        ]
        .into_iter()
        .map(|name| Intervention { name: name.into() })
        .collect()
    }
    fn metric_names(&self) -> Vec<&'static str> {
        METRICS.to_vec()
    }
    fn run(&self, c: &Config, seed: u64, arm: &Intervention) -> Result<TrialMetrics> {
        let mut model = Agent::new(c, seed, &arm.name)?;
        let initial_vision = match &model {
            Agent::Recurrent(m) => {
                let first = m.processing_ids()[0].0;
                let mut inputs = vec![0usize; c.processing_neurons];
                for edge in m.network().synapses().filter(|e| e.pre().0 < first) {
                    inputs[(edge.post().0 - first) as usize] += 1;
                }
                json!({"contacts":inputs.iter().sum::<usize>(),
                       "without_direct_input":inputs.iter().filter(|&&n| n == 0).count()})
            }
            Agent::Binding(_) => Value::Null,
        };
        let before = arm
            .name
            .ends_with("frozen")
            .then(|| model.network().clone());
        let reversed = arm.name == "binding_reversed";
        let probe_reversed = reversed || arm.name == "binding_crossed";
        let updates = train(&mut model, c.train_episodes, seed, reversed)?;
        let negative_visual_currents = match &model {
            Agent::Recurrent(m) => Some(
                m.network()
                    .neurons()
                    .filter(|n| {
                        n.id().0 < m.processing_ids()[0].0
                            && n.homeostatic_state().intrinsic_current < 0.0
                    })
                    .count(),
            ),
            Agent::Binding(_) => None,
        };
        if before.is_some_and(|network| !learned_parameters_equal(&network, model.network())) {
            return Err(error("control changed during frozen exposure"));
        }
        let mut probes = Vec::new();
        let (mut successes, mut correct, mut idle, mut both) = (0, 0, 0, 0);
        for (start, distance) in PROBES {
            let mut paired = true;
            for target in [start - distance, start + distance] {
                let Probe {
                    reached,
                    decisions,
                    first_window,
                } = measure(&model, start, target, probe_reversed)?;
                let wanted = if (target < start) ^ probe_reversed {
                    Key::A
                } else {
                    Key::D
                };
                let first = decisions[0];
                successes += usize::from(reached);
                correct += usize::from(first == Some(wanted));
                idle += usize::from(first.is_none());
                paired &= first == Some(wanted);
                probes.push(json!({
                    "start":start, "target":target, "success":reached,
                    "first_window":first_window,
                    "keys":decisions.iter().map(|k| k.map(Key::qcode)).collect::<Vec<_>>(),
                }));
            }
            both += usize::from(paired);
        }
        let values = [
            successes,
            correct,
            idle,
            both,
            c.train_episodes * 3,
            updates,
            c.train_episodes * 4 * WINDOW_US as usize,
            model.network().neuron_count(),
        ];
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(values)
                .map(|(k, v)| (k.into(), v as f64))
                .collect(),
            details: json!({"probes":probes,"parameters_preserved":true,"initial_vision":initial_vision,
                            "negative_visual_currents":negative_visual_currents}),
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn association_tracks_either_layout_and_needs_experience() -> Result<()> {
        let mut c = GuiNavigation.default_config();
        for (arm, episodes, hits, idle) in [
            ("binding", 0, 0, 8),
            ("binding", 4, 8, 0),
            ("binding_reversed", 4, 8, 0),
            ("binding_crossed", 4, 0, 0),
            ("binding_frozen", 4, 0, 8),
        ] {
            c.train_episodes = episodes;
            let result = GuiNavigation.run(&c, 42, &Intervention { name: arm.into() })?;
            assert_eq!(
                result.values["successes"],
                f64::from(hits),
                "{arm} {episodes}"
            );
            assert_eq!(result.values["first_correct"], f64::from(hits));
            assert_eq!(result.values["both_correct"], f64::from(hits / 2));
            assert_eq!(result.values["first_idle"], f64::from(idle));
            assert_eq!(result.values["train_actions"], (3 * episodes) as f64);
        }
        Ok(())
    }

    #[test]
    fn only_balanced_blocks_and_held_out_probes() {
        let mut c = GuiNavigation.default_config();
        c.train_episodes = 3;
        assert!(GuiNavigation.validate(&c).is_err());
        c.train_episodes = 4;
        assert!(GuiNavigation.validate(&c).is_ok());
        for (start, distance) in PROBES {
            assert!(distance > 0 && start > distance && start + distance < 6);
        }
    }

    #[test]
    fn sensor_regulation_is_isolated_under_matched_first_inputs() -> Result<()> {
        let mut c = GuiNavigation.default_config();
        c.train_episodes = 16;
        let run = |arm: &str| GuiNavigation.run(&c, 42, &Intervention { name: arm.into() });
        let core = run("core_only")?;
        let both = run("core_sensor")?;
        assert_eq!(core.details["negative_visual_currents"], 0);
        assert!(both.details["negative_visual_currents"].as_u64().unwrap() > 0);
        assert!(core.values["train_weight_updates"] > 0.0);
        let mut difference = 0i64;
        for i in 0..PROBES.len() * 2 {
            let a = &core.details["probes"][i]["first_window"];
            let b = &both.details["probes"][i]["first_window"];
            assert!(a["generated"].as_u64().unwrap() > 0);
            assert_eq!(a["input_fingerprint"], b["input_fingerprint"]);
            assert_eq!(a["generated"], b["generated"]);
            difference += a["visual"].as_i64().unwrap() - b["visual"].as_i64().unwrap();
        }
        assert!(difference > 0);
        Ok(())
    }
}
