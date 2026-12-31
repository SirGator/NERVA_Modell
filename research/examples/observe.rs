//! A persistent visual model. Receives pixel frames, executed channels and optional
//! pointer-limit feedback. The host can replay the same sensory history.
//! Optional host-only --load-model PATH and --save-model NEW_PATH restore at startup
//! and save at clean EOF. The next frame still needs the last applied feedback.
use nerva::{
    core::{NeuronId, NeuronRole, Polarity},
    debug::Observer,
    learning::{ThreeFactorConfig, WeightContribution, WeightUpdateMode},
    metrics::RegionWindow,
    runtime::ObservationEvent,
};
use nerva_qemu::{Result, capture::Frame, vision_encoder::Encoding};
use nerva_vm::model::{
    Architecture, HomeostasisScope, KeyboardLayout, Model, ModelConfig, SensorConfig, SensorMode,
    SpikeCoding, Step, WINDOW_US, motor_metaplasticity_config,
};
#[path = "observe/attenuation.rs"]
mod attenuation;
#[path = "observe/contact_lesion.rs"]
mod contact_lesion;
#[path = "observe/open_forks.rs"]
mod open_forks;
#[path = "observe/rate_comparison.rs"]
mod rate_comparison;
#[path = "observe/protocol.rs"]
mod protocol;
use protocol::{Input, Settings, octant};
use serde_json::{Value, json};
use std::collections::BTreeMap;
use std::ffi::OsString;
use std::io::{self, BufRead, Write};
use std::path::{Path, PathBuf};
use std::time::Instant;

const GROUPS: usize = 11;
const BINS: usize = 10;
const BIN_US: u64 = WINDOW_US / BINS as u64;
const CELL_CAP: usize = 2048;
const EVENT_CAP: usize = 32768;
type MotorIntegration = (u64, u64, f32, f32, f32, u64, f32, bool);

/// Populations are physical partitions, never inferred cognitive functions.
/// Region 0 is vision, 1..8 the core octants, 9 motors and 10 action copies.
struct Measurement {
    groups: Vec<u8>,
    inhibitory: Vec<bool>,
    samples: Vec<NeuronId>,
    sampled: Vec<bool>,
    window: RegionWindow,
    events: Vec<(u64, u64)>,
    motor_arrivals: Option<BTreeMap<(u64, u64), (u32, f64)>>,
    motor_integration: Option<Vec<MotorIntegration>>,
}

impl Measurement {
    fn new(model: &Model) -> Result<Self> {
        let n = model.network().neuron_count();
        let start = model.sensor_config().channels();
        let end = start + model.processing_ids().len();
        let mut groups = vec![0; n];
        let mut inhibitory = vec![false; n];
        let mut samples = Vec::new();
        let sensor_cap = start.min(CELL_CAP / 4);
        let sensor_stride = start.div_ceil(sensor_cap);
        let stride = (end - start).div_ceil(CELL_CAP - sensor_cap);
        let mut sampled = vec![false; n];
        for cell in model.network().neurons() {
            let i = cell.id().0 as usize;
            let p = cell.position();
            groups[i] = if i < start {
                0
            } else if i < end {
                octant(p)
            } else if i < end + model.config().keyboard.keys().len() {
                9
            } else {
                10
            };
            inhibitory[i] = cell.polarity() == Polarity::Inhibitory;
            if n <= CELL_CAP
                || i >= end
                || (i < start && i.is_multiple_of(sensor_stride))
                || (i >= start && (i - start).is_multiple_of(stride))
            {
                samples.push(cell.id());
                sampled[i] = true;
            }
        }
        let window = RegionWindow::new(groups.clone(), GROUPS, BINS, BIN_US)?;
        Ok(Self {
            groups,
            inhibitory,
            samples,
            sampled,
            window,
            events: Vec::new(),
            motor_arrivals: None,
            motor_integration: None,
        })
    }

    fn header(&self, model: &Model) -> Value {
        let mut counts = [0usize; GROUPS];
        for &g in &self.groups {
            counts[g as usize] += 1;
        }
        let positions: Vec<_> = self
            .samples
            .iter()
            .map(|&id| {
                let cell = model.network().neuron(id).unwrap();
                let p = cell.position();
                let i = id.0 as usize;
                (i, self.groups[i], p.x, p.y, p.z, self.inhibitory[i])
            })
            .collect();
        let keys: Vec<_> = model
            .config()
            .keyboard
            .keys()
            .iter()
            .map(|k| k.qcode())
            .collect();
        json!({"groups":counts,"cells":positions,"inhibitory":self.inhibitory.iter().filter(|&&b|b).count(),
               "keys":keys,"bin_us":BIN_US, "window_us":WINDOW_US,
               "initial":self.structure(model)})
    }

    fn structure(&self, model: &Model) -> Value {
        let mut totals = vec![(0u64, 0u64, 0.0f64); GROUPS * GROUPS];
        let mut edges = Vec::new();
        let stride = model.network().synapse_count().div_ceil(1800).max(1);
        for (i, s) in model.network().synapses().enumerate() {
            if !s.is_enabled() {
                continue;
            }
            let a = s.pre().0 as usize;
            let b = s.post().0 as usize;
            let k = self.groups[a] as usize * GROUPS + self.groups[b] as usize;
            totals[k].0 += 1;
            totals[k].1 += u64::from(self.inhibitory[a]);
            totals[k].2 += f64::from(s.weight().get());
            if i.is_multiple_of(stride) {
                edges.push((s.id().0, a, b, s.weight().get(), s.delay_us()));
            }
        }
        json!({"edges":edges,"routes":totals, "synapses":model.network().synapse_count()})
    }

    fn begin(&mut self, start: u64) {
        self.window.begin(start);
        self.events.clear();
        if let Some(arrivals) = &mut self.motor_arrivals {
            arrivals.clear();
        }
        if let Some(integration) = &mut self.motor_integration {
            integration.clear();
        }
    }

    fn observe(&mut self, event: &ObservationEvent) {
        self.window.observe(event);
        if let Some(integration) = &mut self.motor_integration
            && let ObservationEvent::NeuronIntegrated {
                time, target, potential_before, potential_after, threshold,
                refractory_until, summed_input, spiked, ..
            } = event
            && self.groups[target.0 as usize] == 9
        {
            integration.push((target.0, time.0, *potential_before, *potential_after,
                              *threshold, refractory_until.0, *summed_input, *spiked));
        }
        if let Some(arrivals) = &mut self.motor_arrivals
            && let ObservationEvent::SynapticArrival {
                time, target, amplitude, ..
            } = event
            && self.groups[target.0 as usize] == 9
        {
            let batch = arrivals.entry((target.0, time.0)).or_default();
            batch.0 += 1;
            batch.1 += f64::from(*amplitude);
        }
        if let ObservationEvent::SpikeEmitted(spike) = event
            && self.events.len() < EVENT_CAP
            && self.sampled[spike.neuron_id.0 as usize]
        {
            self.events.push((spike.time.0, spike.neuron_id.0));
        }
    }

    fn report(&self, model: &Model, step: &Step) -> Result<Value> {
        let w = &self.window;
        if w.rejected != 0 {
            return Err(format!("{} events outside partition", w.rejected).into());
        }
        let regions: Vec<_> = w
            .regions()
            .iter()
            .map(|r| (r.spikes, r.active, r.first_us, r.homeostasis, &r.bins))
            .collect();
        let routes: Vec<_> = w
            .routes()
            .iter()
            .enumerate()
            .filter(|(_, r)| r.arrivals != 0)
            .map(|(i, r)| (i, r.arrivals, r.positive, r.negative))
            .collect();
        let spikes: u64 = w.regions().iter().map(|r| r.spikes).sum();
        let inhibited: u64 = w
            .active()
            .filter(|(id, _)| self.inhibitory[id.0 as usize])
            .map(|(_, n)| n)
            .sum();
        let readings: Vec<_> = self
            .samples
            .iter()
            .map(|&id| {
                let n = model.network().neuron(id).unwrap();
                (
                    n.membrane_potential(),
                    n.threshold(),
                    n.intrinsic_current(),
                    n.structural_drive(),
                    n.spike_count(),
                )
            })
            .collect();
        let structure = (step.end_us / WINDOW_US)
            .is_multiple_of(if self.groups.len() > 10000 { 200 } else { 20 })
            .then(|| self.structure(model));
        let mut report = json!({
            "regions":regions,"traffic":routes,"spikes":spikes,"active":w.active().len(),
            "inhibitory":inhibited, "events":self.events, "omitted": spikes-self.events.len() as u64,
            "state":readings, "structure":structure,
            "synapses":model.network().synapse_count(),
            "growth":step.formed,"pruned":step.pruned,
            "increase":w.stronger, "decrease":w.weaker,"movement":w.movement,
            "homeostasis":w.regions().iter().map(|r|r.homeostasis).sum::<u64>(),
            "copies":step.action_copy_arrivals,"feedback":step.feedback_arrivals,
        });
        if let Some(arrivals) = &self.motor_arrivals {
            let batches: Vec<_> = arrivals
                .iter()
                .map(|(&(cell, time), &(count, sum))| (cell, time, count, sum))
                .collect();
            report["motor_arrival_batches"] = json!(batches);
        }
        if let Some(integration) = &self.motor_integration {
            report["motor_integration"] = json!(integration);
        }
        Ok(report)
    }
}

fn output(value: &Value) -> Result<()> {
    let mut out = io::stdout().lock();
    serde_json::to_writer(&mut out, value)?;
    writeln!(out)?;
    out.flush()?;
    Ok(())
}

#[derive(Default)]
struct Checkpoints {
    load: Option<PathBuf>,
    save: Option<PathBuf>,
    enable_visual_exposure: bool,
    motor_homeostasis_input_rate: Option<f32>,
    motor_homeostasis_current_limit: Option<f32>,
    motor_homeostasis_learning: bool,
    motor_homeostasis_metaplasticity: bool,
    resume_motor_homeostasis: bool,
    motor_arrival_audit: bool,
    motor_integration_audit: bool,
}

#[derive(Clone, Copy)]
struct MotorHomeostasisTrial {
    input_rate: f32,
    current_limit: f32,
    learning: bool,
    metaplasticity: bool,
    resume: bool,
}

impl Checkpoints {
    fn parse(mut args: impl Iterator<Item = OsString>) -> Result<Self> {
        let mut paths = Self::default();
        while let Some(flag) = args.next() {
            let slot = match flag.to_str() {
                Some("--load-model") if paths.load.is_none() => &mut paths.load,
                Some("--save-model") if paths.save.is_none() => &mut paths.save,
                Some("--enable-visual-exposure") if !paths.enable_visual_exposure => {
                    paths.enable_visual_exposure = true;
                    continue;
                }
                Some("--motor-homeostasis-input-rate")
                    if paths.motor_homeostasis_input_rate.is_none() =>
                {
                    let rate: f32 = args
                        .next()
                        .and_then(|value| value.into_string().ok())
                        .ok_or("missing motor homeostasis input rate")?
                        .parse()?;
                    if !rate.is_finite() || rate < 0.0 {
                        return Err(
                            "motor homeostasis input rate must be finite and nonnegative".into(),
                        );
                    }
                    paths.motor_homeostasis_input_rate = Some(rate);
                    continue;
                }
                Some("--motor-homeostasis-current-limit")
                    if paths.motor_homeostasis_current_limit.is_none() =>
                {
                    let limit: f32 = args
                        .next()
                        .and_then(|value| value.into_string().ok())
                        .ok_or("missing motor homeostasis current limit")?
                        .parse()?;
                    if !limit.is_finite() || limit < 0.0 {
                        return Err(
                            "motor homeostasis current limit must be finite and nonnegative".into(),
                        );
                    }
                    paths.motor_homeostasis_current_limit = Some(limit);
                    continue;
                }
                Some("--motor-homeostasis-learning") if !paths.motor_homeostasis_learning => {
                    paths.motor_homeostasis_learning = true;
                    continue;
                }
                Some("--motor-homeostasis-metaplasticity")
                    if !paths.motor_homeostasis_metaplasticity =>
                {
                    paths.motor_homeostasis_metaplasticity = true;
                    continue;
                }
                Some("--resume-motor-homeostasis") if !paths.resume_motor_homeostasis => {
                    paths.resume_motor_homeostasis = true;
                    continue;
                }
                Some("--motor-arrival-audit") if !paths.motor_arrival_audit => {
                    paths.motor_arrival_audit = true;
                    continue;
                }
                Some("--motor-integration-audit") if !paths.motor_integration_audit => {
                    paths.motor_integration_audit = true;
                    continue;
                }
                _ => {
                    return Err("usage: observe [--load-model PATH] [--save-model NEW_PATH] [--enable-visual-exposure] [--motor-arrival-audit] [--motor-integration-audit] [--motor-homeostasis-input-rate RATE [--motor-homeostasis-current-limit LIMIT] [--motor-homeostasis-learning] [--motor-homeostasis-metaplasticity] [--resume-motor-homeostasis]]".into());
                }
            };
            let path = args.next().ok_or("missing checkpoint path")?;
            if path.is_empty()
                || matches!(
                    path.to_str(),
                    Some(
                        "--load-model"
                            | "--save-model"
                            | "--enable-visual-exposure"
                            | "--motor-homeostasis-input-rate"
                            | "--motor-homeostasis-current-limit"
                            | "--motor-homeostasis-learning"
                            | "--motor-homeostasis-metaplasticity"
                            | "--resume-motor-homeostasis"
                            | "--motor-arrival-audit"
                            | "--motor-integration-audit"
                    )
                )
            {
                return Err("missing checkpoint path".into());
            }
            *slot = Some(path.into());
        }
        if let Some(path) = &paths.save
            && path.try_exists()?
        {
            return Err("checkpoint output already exists".into());
        }
        if (paths.motor_homeostasis_learning
            || paths.resume_motor_homeostasis
            || paths.motor_homeostasis_current_limit.is_some())
            && paths.motor_homeostasis_input_rate.is_none()
        {
            return Err("motor homeostasis trial options require an input rate".into());
        }
        if paths.motor_homeostasis_metaplasticity && !paths.motor_homeostasis_learning {
            return Err("motor homeostasis metaplasticity requires ongoing learning".into());
        }
        Ok(paths)
    }

    fn motor_trial(&self) -> Option<MotorHomeostasisTrial> {
        self.motor_homeostasis_input_rate
            .map(|input_rate| MotorHomeostasisTrial {
                input_rate,
                current_limit: self.motor_homeostasis_current_limit.unwrap_or(0.0),
                learning: self.motor_homeostasis_learning,
                metaplasticity: self.motor_homeostasis_metaplasticity,
                resume: self.resume_motor_homeostasis,
            })
    }
}

/// Compare the effective construction settings without allocating a second network.
/// The observer switches (verify, bare) never enter the neural configuration.
fn check_settings(model: &Model, settings: &Settings) -> Result<()> {
    check_restored_settings(model, settings, None)
}

fn check_restored_settings(
    model: &Model,
    settings: &Settings,
    motor_trial: Option<MotorHomeostasisTrial>,
) -> Result<()> {
    let sensor = SensorConfig {
        resolution: settings.resolution,
        mode: if settings.rgb {
            SensorMode::Rgb
        } else {
            SensorMode::Pixels
        },
        coding: settings.coding.parse()?,
        ..SensorConfig::default()
    };
    let keyboard = match settings.keyboard.as_str() {
        "navigation" => KeyboardLayout::Navigation,
        "full" => KeyboardLayout::Full,
        "ad" => KeyboardLayout::Ad,
        "wasd" => KeyboardLayout::Wasd,
        _ => return Err("unknown keyboard".into()),
    };
    let architecture = match settings.architecture.as_str() {
        "cortical" => Architecture::Cortical,
        "hippocampal" => Architecture::Hippocampal,
        _ => return Err("unknown architecture".into()),
    };
    let defaults = ModelConfig::default();
    let mut expected = ModelConfig {
        seed: settings.seed,
        processing_neurons: settings.cells,
        distributed_io: settings.distributed,
        motor_weight_scale: settings.motor_scale.unwrap_or(defaults.motor_weight_scale),
        core_fanout: settings.fanout,
        neuromodulation: settings.neuromodulation,
        learning: settings.plastic,
        development: settings.plastic && !settings.fixed_topology,
        homeostasis: settings.plastic,
        feedback: settings.feedback,
        keyboard,
        architecture,
        motor_timing: keyboard != KeyboardLayout::Navigation && defaults.motor_timing,
        encoding: if sensor.coding == SpikeCoding::OnOff {
            Encoding::Change
        } else {
            Encoding::Brightness
        },
        ..defaults
    };
    if let Some(trial) = motor_trial {
        expected.learning = trial.learning;
        expected.development = false;
        expected.homeostasis = true;
        expected.homeostasis_scope = HomeostasisScope::Motor;
    }
    let three_factor = ((settings.neuromodulation || architecture == Architecture::Hippocampal)
        && !settings.pair_stdp)
        .then(ThreeFactorConfig::default);
    let contribution = settings.motor_plasticity.map_or(WeightContribution::All, |scale| {
        WeightContribution::PostsynapticRole {
            role: NeuronRole::Motor,
            scale,
        }
    });
    let rule = model.diagnostic_learning_rule();
    let metaplasticity = settings.motor_metaplasticity || motor_trial.is_some_and(|p| p.metaplasticity);
    if model.config() != &expected
        || model.initial_hemispheres() != settings.hemispheres.as_ref()
        || model.sensor_config() != sensor
        || model.desktop_direction_regulation_enabled() != settings.desktop_direction_regulation
        || model.desktop_button_regulation_enabled() != settings.desktop_button_regulation
        || model.visual_exposure_enabled() != settings.visual_exposure
        || rule.three_factor_config() != three_factor
        || rule.contribution_filter() != contribution
        || rule.metaplasticity_config() != metaplasticity.then(motor_metaplasticity_config)
        || rule.rate_correction_tau_us()
            != settings.rate_correction.then_some(protocol::RATE_TAU_US)
        || rule.weight_update_mode() != WeightUpdateMode::DirectF32
    {
        return Err("checkpoint does not match model settings".into());
    }
    Ok(())
}

fn start(
    settings: &Settings,
    load: Option<&Path>,
    enable_visual_exposure: bool,
    motor_trial: Option<MotorHomeostasisTrial>,
) -> Result<(Model, Option<Model>, u64)> {
    if enable_visual_exposure && (load.is_none() || !settings.visual_exposure) {
        return Err(
            "enabling exposure on restore requires a checkpoint and exposure settings".into(),
        );
    }
    if motor_trial.is_some()
        && (load.is_none() || enable_visual_exposure || settings.bare)
    {
        return Err(
            "motor homeostasis needs a measured checkpoint trial with unchanged visual exposure"
                .into(),
        );
    }
    let model = if let Some(path) = load {
        let mut restored = Model::load_checkpoint(path)?;
        if enable_visual_exposure {
            if restored.visual_exposure_enabled() {
                return Err("checkpoint already has visual exposure".into());
            }
            restored.enable_visual_exposure()?;
        }
        match motor_trial {
            Some(profile) if profile.resume => {
                check_restored_settings(&restored, settings, Some(profile))?;
                if !restored.matches_motor_homeostasis_with_limit(
                    profile.input_rate,
                    profile.current_limit,
                )? {
                    return Err(
                        "checkpoint motor homeostasis rule differs from the requested rule".into(),
                    );
                }
            }
            Some(profile) => {
                check_settings(&restored, settings)?;
                restored.start_motor_homeostasis_trial_with_limit(
                    profile.input_rate,
                    profile.learning,
                    profile.current_limit,
                )?;
                if profile.metaplasticity {
                    restored.enable_motor_metaplasticity()?;
                }
            }
            None => check_settings(&restored, settings)?,
        }
        restored
    } else {
        settings.build()?
    };
    let elapsed = model.next_observation_us() - 1;
    if !elapsed.is_multiple_of(WINDOW_US) {
        return Err("checkpoint splits an observation window".into());
    }
    let twin = if !settings.verify {
        None
    } else if load.is_some() {
        Some(model.diagnostic_fork()?)
    } else {
        Some(settings.build()?)
    };
    Ok((model, twin, elapsed / WINDOW_US))
}

fn main() -> Result<()> {
    if std::env::args_os().nth(1).is_some_and(|arg| arg == "--rate-comparison") {
        return rate_comparison::run();
    }
    if std::env::args_os().nth(1).is_some_and(|arg| arg == "--attenuation") {
        return attenuation::run();
    }
    if std::env::args_os().nth(1).is_some_and(|arg| arg == "--contact-lesion") {
        return contact_lesion::run();
    }
    if std::env::args_os().nth(1).is_some_and(|arg| arg == "--open-forks") {
        return open_forks::run();
    }
    let paths = Checkpoints::parse(std::env::args_os().skip(1))?;
    let mut lines = io::stdin().lock().lines();
    let config: Settings = serde_json::from_str(&lines.next().ok_or("missing settings")??)?;
    if config.split_desktop_motor && config.keyboard != "full" {
        return Err("split desktop motor output requires the full keyboard".into());
    }
    if config.desktop_direction_regulation && !config.split_desktop_motor {
        return Err("desktop direction regulation requires separate desktop motor groups".into());
    }
    if config.desktop_button_regulation && !config.desktop_direction_regulation {
        return Err("desktop button regulation requires separate direction regulation".into());
    }
    if config.blocked_motion_inhibition.is_some_and(|strength| {
        !config.split_desktop_motor || !strength.is_finite() || strength <= 0.0
    }) {
        return Err("blocked motion requires split desktop motor and positive finite inhibition".into());
    }
    let (mut model, mut baseline, offset) = start(
        &config,
        paths.load.as_deref(),
        paths.enable_visual_exposure,
        paths.motor_trial(),
    )?;
    if config.bare && (paths.motor_arrival_audit || paths.motor_integration_audit) {
        return Err("motor auditing requires measured execution".into());
    }
    if paths.motor_integration_audit {
        model.set_dynamics_auditing(true);
    }
    let mut measurement = if config.bare {
        None
    } else {
        let mut measurements = Measurement::new(&model)?;
        if paths.motor_arrival_audit {
            measurements.motor_arrivals = Some(BTreeMap::new());
        }
        if paths.motor_integration_audit {
            measurements.motor_integration = Some(Vec::new());
        }
        Some(measurements)
    };
    let mut header = measurement
        .as_ref()
        .map(|m| m.header(&model))
        .unwrap_or(json!({}));
    if paths.load.is_some() && measurement.is_some() {
        header["offset"] = json!(offset);
        header["structure_at"] = json!(offset);
    }
    if measurement.is_some()
        && let Some(revision) = option_env!("NERVA_OBSERVER_FRAMEWORK")
    {
        header["framework_revision"] = json!(revision);
    }
    if measurement.is_some()
        && let Some(recipe) = model.initial_hemispheres()
    {
        let parts = recipe.members(model.processing_ids(), model.config().seed)?;
        header["hemispheres"] = json!({"recipe":recipe,"parts":parts});
    }
    if let Some(profile) = paths.motor_trial() {
        header["motor_homeostasis_input_rate"] = json!(profile.input_rate);
        if profile.current_limit != 0.0 {
            header["motor_homeostasis_current_limit"] = json!(profile.current_limit);
        }
        header["motor_homeostasis_learning"] = json!(profile.learning);
        if profile.metaplasticity {
            header["motor_homeostasis_metaplasticity"] = json!(true);
        }
    }
    output(&header)?;
    for (i, line) in lines.enumerate() {
        let record: Input = serde_json::from_str(&line?)?;
        let frame = Frame::read_ppm(&record.frame)?;
        let now = Instant::now();
        record.apply_feedback(&mut model, config.blocked_motion_inhibition)?;
        let step = if let Some(m) = &mut measurement {
            m.begin(model.next_observation_us());
            model.step_observed(&frame, WINDOW_US, |e| m.observe(e))?
        } else {
            model.step(&frame)?
        };
        let elapsed_us = now.elapsed().as_micros();
        let desktop_keys;
        let selected = if config.split_desktop_motor {
            desktop_keys = model.desktop_keys();
            &desktop_keys
        } else {
            &step.keys
        };
        let keys: Vec<_> = selected.iter().map(|k| k.qcode()).collect();
        let motor: Vec<_> = model
            .config()
            .keyboard
            .keys()
            .iter()
            .map(|k| step.motor_counts[k.channel() as usize])
            .collect();
        let mut row = if let Some(m) = &measurement {
            m.report(&model, &step)?
        } else {
            json!({})
        };
        if measurement.is_some() && config.neuromodulation {
            row["chemical"] = model.hippocampal_summary();
        }
        row["model_us"] = json!(elapsed_us);
        row["keys"] = json!(keys);
        row["motor"] = json!(motor);
        row["start"] = json!(step.start_us);
        row["end"] = json!(step.end_us);
        if let Some(original) = &mut baseline {
            record.apply_feedback(original, config.blocked_motion_inhibition)?;
            let other = original.step(&frame)?;
            if step.keys != other.keys
                || (config.split_desktop_motor && selected != &original.desktop_keys())
                || !model.same_replay_state(original)
            {
                return Err(format!("observation changed the model at step {i}").into());
            }
            row["identical"] = json!(true);
        }
        output(&row)?;
    }
    if let Some(path) = paths.save {
        model.save_checkpoint(path)?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use nerva_qemu::keyboard::Key;

    fn settings() -> Value {
        json!({"seed":51,"cells":32,"resolution":8,"rgb":false,"coding":"poisson",
               "keyboard":"ad","plastic":true,"feedback":true,"fanout":4,
               "architecture":"cortical","distributed":true,"motor_scale":0.1,"verify":true})
    }

    #[test]
    fn field_is_a_construction_setting_and_diagnostics_are_passive() -> Result<()> {
        let mut input = settings();
        input["neuromodulation"] = json!(true);
        let mut params: Settings = serde_json::from_value(input)?;
        let automatic = params.build()?;
        check_settings(&automatic, &params)?;
        assert!(
            automatic
                .diagnostic_learning_rule()
                .three_factor_config()
                .is_some()
        );
        params.architecture = "hippocampal".into();
        params.pair_stdp = true;
        params.rate_correction = true;
        let mut active = params.build()?;
        check_settings(&active, &params)?;
        let mut plain = params.build()?;
        params.neuromodulation = false;
        assert!(check_settings(&active, &params).is_err());
        let off = params.build()?;
        let initial = Measurement::new(&active)?.header(&active);
        assert_eq!(initial, Measurement::new(&off)?.header(&off));
        let frame = Frame::new(8, 8, [210, 170, 80].repeat(64))?;
        for _ in 0..3 {
            active.record_executed_keys(&[])?;
            plain.record_executed_keys(&[])?;
            active.step(&frame)?;
            plain.step(&frame)?;
            let summary = active.hippocampal_summary();
            assert_eq!(summary["neuromodulation_enabled"], true);
            assert!(active.same_replay_state(&plain));
        }
        let illegal = json!({"frame":"frame.ppm","feedback":[],"neuromodulation":true});
        assert!(serde_json::from_value::<Input>(illegal).is_err());
        Ok(())
    }

    #[test]
    fn paths_are_optional_and_unambiguous() -> Result<()> {
        let parse = |args: &[&str]| Checkpoints::parse(args.iter().map(OsString::from));
        let empty = parse(&[])?;
        assert!(empty.load.is_none() && empty.save.is_none());
        let paths = parse(&["--save-model", "new state", "--load-model", "old state"])?;
        assert_eq!(paths.save.as_deref(), Some(Path::new("new state")));
        assert_eq!(paths.load.as_deref(), Some(Path::new("old state")));
        assert!(parse(&["--unknown"]).is_err());
        assert!(parse(&["--save-model"]).is_err());
        assert_eq!(
            parse(&["--load-model", "--source.nvm"])?.load.as_deref(),
            Some(Path::new("--source.nvm")),
        );
        assert_eq!(
            parse(&["--motor-homeostasis-input-rate", "35"])?.motor_homeostasis_input_rate,
            Some(35.0),
        );
        for invalid in ["NaN", "inf", "-1"] {
            assert!(parse(&["--motor-homeostasis-input-rate", invalid]).is_err());
        }
        assert!(parse(&["--load-model", "--save-model"]).is_err());
        assert!(parse(&["--load-model", "x", "--load-model", "y"]).is_err());
        Ok(())
    }

    #[test]
    fn restore_checks_effective_settings_and_learning_rule() -> Result<()> {
        let params: Settings = serde_json::from_value(settings())?;
        let model = params.build()?;
        check_settings(&model, &params)?;
        for (field, value) in [
            ("seed", json!(1)),
            ("cells", json!(64)),
            ("resolution", json!(16)),
            ("rgb", json!(true)),
            ("coding", json!("deterministic")),
            ("keyboard", json!("wasd")),
            ("plastic", json!(false)),
            ("feedback", json!(false)),
            ("fanout", json!(8)),
            ("architecture", json!("hippocampal")),
            ("fixed_topology", json!(true)),
            (
                "hemispheres",
                json!({"sizes":[16,16],"bridges":0,"tissue":"Mixed"}),
            ),
            ("distributed", json!(false)),
            ("motor_scale", json!(1.0)),
            ("rate_correction", json!(true)),
            ("neuromodulation", json!(true)),
        ] {
            let mut input = settings();
            input[field] = value;
            assert!(
                check_settings(&model, &serde_json::from_value(input)?).is_err(),
                "{field}"
            );
        }
        let mut alternative = params;
        alternative.keyboard = "navigation".into();
        alternative.architecture = "hippocampal".into();
        alternative.coding = "on_off".into();
        let hippocampus = alternative.build()?;
        check_settings(&hippocampus, &alternative)?;
        alternative.pair_stdp = true;
        assert!(check_settings(&hippocampus, &alternative).is_err());
        check_settings(&alternative.build()?, &alternative)?;
        Ok(())
    }

    #[test]
    fn partition_recipe_survives_development_and_cannot_be_substituted() -> Result<()> {
        let mut input = settings();
        input["cells"] = json!(256);
        input["hemispheres"] = json!({"sizes":[64,64,64,64],"bridges":1,"tissue":{"Layers":4}});
        let mut params: Settings = serde_json::from_value(input)?;
        let mut model = params.build()?;
        check_settings(&model, &params)?;
        let frame = Frame::new(8, 8, [120, 115, 128].repeat(64))?;
        let mut grown = 0;
        for _ in 0..10 {
            grown += model.step(&frame)?.formed.len();
        }
        assert!(grown > 0);
        let file = std::env::temp_dir().join(format!("observe-layout-{}.nvm", std::process::id()));
        model.save_checkpoint(&file)?;
        let (mut resumed, _, offset) = start(&params, Some(&file), false, None)?;
        assert_eq!(offset, 10);
        assert!(model.same_replay_state(&resumed));
        assert_eq!(model.step(&frame)?, resumed.step(&frame)?);
        params.fixed_topology = true;
        assert!(start(&params, Some(&file), false, None).is_err());
        let mut fixed = params.build()?;
        assert!(fixed.config().learning && fixed.config().homeostasis);
        assert!(!fixed.config().development);
        for _ in 0..10 {
            let step = fixed.step(&frame)?;
            assert!(step.formed.is_empty() && step.pruned.is_empty());
        }
        params.fixed_topology = false;
        params.hemispheres.as_mut().unwrap().bridges = 0;
        assert!(start(&params, Some(&file), false, None).is_err());
        params.hemispheres = None;
        assert!(start(&params, Some(&file), false, None).is_err());
        std::fs::remove_file(file)?;
        Ok(())
    }

    #[test]
    fn corrected_checkpoint_preserves_local_estimates_and_rejects_plain_restart() -> Result<()> {
        let mut params: Settings = serde_json::from_value(settings())?;
        params.rate_correction = true;
        let mut original = params.build()?;
        let frame = Frame::new(8, 8, [120, 115, 128].repeat(64))?;
        for _ in 0..7 {
            original.step(&frame)?;
        }
        let path = std::env::temp_dir().join(format!("nerva-rate-{}.state", std::process::id()));
        original.save_checkpoint(&path)?;
        let (mut restored, _, _) = start(&params, Some(&path), false, None)?;
        params.rate_correction = false;
        let incompatible = start(&params, Some(&path), false, None);
        std::fs::remove_file(path)?;
        assert!(incompatible.is_err());
        original.step(&frame)?;
        restored.step(&frame)?;
        assert!(original.same_replay_state(&restored));
        Ok(())
    }

    #[test]
    fn restored_twin_and_structure_keep_absolute_window_number() -> Result<()> {
        let params: Settings = serde_json::from_value(settings())?;
        let mut original = params.build()?;
        let frame = Frame::new(8, 8, [16, 8, 128].repeat(64))?;
        for _ in 0..19 {
            original.record_executed_keys(&[Key::D])?;
            original.step(&frame)?;
        }
        let path = std::env::temp_dir().join(format!("nerva-obs-{}.state", std::process::id()));
        original.save_checkpoint(&path)?;
        let (mut restored, twin, offset) = start(&params, Some(&path), false, None)?;
        std::fs::remove_file(&path)?;
        let mut twin = twin.unwrap();
        assert_eq!(offset, 19);
        assert!(original.same_replay_state(&restored));
        assert!(original.same_replay_state(&twin));
        for model in [&mut original, &mut twin, &mut restored] {
            model.record_executed_keys(&[Key::A])?;
        }
        let mut measures = Measurement::new(&restored)?;
        measures.begin(restored.next_observation_us());
        let step = restored.step_observed(&frame, WINDOW_US, |e| measures.observe(e))?;
        let report = measures.report(&restored, &step)?;
        assert_eq!(report["structure"], measures.structure(&restored));
        original.step(&frame)?;
        twin.step(&frame)?;
        assert!(original.same_replay_state(&restored));
        assert!(original.same_replay_state(&twin));
        original.step_for(&frame, 1)?;
        original.save_checkpoint(&path)?;
        assert!(start(&params, Some(&path), false, None).is_err());
        std::fs::remove_file(path)?;
        Ok(())
    }

    #[test]
    fn motor_maintenance_trial_freezes_weights_and_preserves_checkpoint_timing() -> Result<()> {
        let params: Settings = serde_json::from_value(settings())?;
        let mut original = params.build()?;
        let frame = Frame::new(8, 8, [16, 8, 128].repeat(64))?;
        original.step(&frame)?;
        let path =
            std::env::temp_dir().join(format!("nerva-motor-trial-{}.nvm", std::process::id()));
        original.save_checkpoint(&path)?;
        let profile = MotorHomeostasisTrial {
            input_rate: 35.0,
            current_limit: 0.0,
            learning: false,
            metaplasticity: false,
            resume: false,
        };
        let restored = start(&params, Some(&path), false, Some(profile));
        std::fs::remove_file(path)?;
        let (mut model, twin, offset) = restored?;
        assert_eq!(offset, 1);
        assert!(model.same_replay_state(&twin.unwrap()));
        assert!(model.plasticity().homeostasis);
        assert!(!model.plasticity().learning);
        assert!(!model.plasticity().development);
        assert_eq!(model.step(&frame)?.weight_changes, 0);
        assert!(start(&params, None, false, Some(profile)).is_err());
        Ok(())
    }

    #[test]
    fn motor_maintenance_learning_keeps_traces_and_resumes_identically() -> Result<()> {
        let mut params: Settings = serde_json::from_value(settings())?;
        params.rate_correction = true;
        let mut original = params.build()?;
        let frame = Frame::new(8, 8, [85, 100, 145].repeat(64))?;
        for _ in 0..5 {
            original.step(&frame)?;
        }
        let path =
            std::env::temp_dir().join(format!("nerva-motor-learning-{}.nvm", std::process::id()));
        original.save_checkpoint(&path)?;
        let mut profile = MotorHomeostasisTrial {
            input_rate: 35.0,
            current_limit: 0.5,
            learning: true,
            metaplasticity: true,
            resume: false,
        };
        let restored = start(&params, Some(&path), false, Some(profile));
        std::fs::remove_file(&path)?;
        let (mut model, _, offset) = restored?;
        assert_eq!(offset, 5);
        assert_eq!(
            model
                .diagnostic_learning_rule()
                .clone()
                .with_contribution_filter(WeightContribution::All),
            *original.diagnostic_learning_rule(),
        );
        assert_eq!(
            model.diagnostic_learning_rule().metaplasticity_config(),
            Some(motor_metaplasticity_config()),
        );
        let unchanged = model.diagnostic_fork()?;
        assert!(model.enable_motor_metaplasticity().is_err());
        assert!(model.same_replay_state(&unchanged));
        assert!(model.plasticity().learning);
        assert!(!model.plasticity().development);
        for _ in 0..5 {
            let step = model.step(&frame)?;
            assert!(step.formed.is_empty() && step.pruned.is_empty());
        }
        model.save_checkpoint(&path)?;
        profile.resume = true;
        let restored = start(&params, Some(&path), false, Some(profile));
        let incompatible = MotorHomeostasisTrial {
            input_rate: 50.0,
            ..profile
        };
        let wrong_rule = start(&params, Some(&path), false, Some(incompatible));
        let wrong_limit = MotorHomeostasisTrial {
            current_limit: 0.0,
            ..profile
        };
        assert!(start(&params, Some(&path), false, Some(wrong_limit)).is_err());
        std::fs::remove_file(path)?;
        assert!(wrong_rule.is_err());
        let (mut restored, twin, offset) = restored?;
        assert_eq!(offset, 10);
        assert!(model.same_replay_state(&restored));
        assert!(model.same_replay_state(&twin.unwrap()));
        model.step(&frame)?;
        restored.step(&frame)?;
        assert!(model.same_replay_state(&restored));
        Ok(())
    }

    #[test]
    fn blocked_motion_sends_a_single_local_inhibitory_pulse() -> Result<()> {
        use nerva::core::NeuronRole;

        let mut settings: Settings = serde_json::from_value(settings())?;
        settings.keyboard = "full".into();
        settings.cells = 256;
        let mut model = settings.build()?;
        assert!(model.record_blocked_desktop_motion(Key::Numpad2, 0.5).is_err());
        model.record_executed_keys(&[Key::Numpad2, Key::A])?;
        assert!(model.record_blocked_desktop_motion(Key::A, 0.5).is_err());
        assert!(model.record_blocked_desktop_motion(Key::Numpad2, f32::NAN).is_err());
        let motor = model.network().neurons()
            .filter(|cell| cell.role() == Some(NeuronRole::Motor))
            .nth(Key::Numpad2.channel() as usize)
            .unwrap()
            .id();
        let expected = model.next_observation_us() + 249;
        model.record_blocked_desktop_motion(Key::Numpad2, 0.5)?;
        let frame = Frame::new(8, 8, [16, 8, 128].repeat(64))?;
        let mut events = Vec::new();
        model.step_observed(&frame, WINDOW_US, |event| {
            if let ObservationEvent::ExternalInput { target, time, amplitude } = event
                && *amplitude == -0.5
            {
                events.push((*target, time.0));
            }
        })?;
        assert_eq!(events, [(motor, expected)]);
        Ok(())
    }

    #[test]
    fn direction_regulation_and_pending_feedback_survive_a_native_checkpoint() -> Result<()> {
        let mut config: Settings = serde_json::from_value(settings())?;
        config.keyboard = "full".into();
        config.cells = 256;
        config.split_desktop_motor = true;
        config.desktop_direction_regulation = true;
        let mut model = config.build()?;
        let frame = Frame::new(8, 8, [16, 8, 128].repeat(64))?;
        let input = Input {
            frame: PathBuf::new(),
            feedback: vec!["kp_2".into(), "kp_7".into()],
            blocked_motion: Some("kp_2".into()),
        };
        input.apply_feedback(&mut model, None)?;
        model.step(&frame)?;
        input.apply_feedback(&mut model, None)?;
        let path = std::env::temp_dir().join(format!("nerva-direction-{}.nvm", std::process::id()));
        model.save_checkpoint(&path)?;
        let result = Model::load_checkpoint(&path);
        std::fs::remove_file(path)?;
        let mut restored = result?;
        check_settings(&restored, &config)?;
        assert!(model.same_replay_state(&restored));
        model.step(&frame)?;
        restored.step(&frame)?;
        assert_eq!(model.desktop_keys(), restored.desktop_keys());
        assert!(model.same_replay_state(&restored));
        config.desktop_direction_regulation = false;
        assert!(check_settings(&restored, &config).is_err());
        Ok(())
    }

    #[test]
    fn button_load_and_pending_action_survive_a_native_checkpoint_with_exposure() -> Result<()> {
        let mut config: Settings = serde_json::from_value(settings())?;
        config.keyboard = "full".into();
        config.cells = 256;
        config.split_desktop_motor = true;
        config.desktop_direction_regulation = true;
        config.desktop_button_regulation = true;
        config.visual_exposure = true;
        let mut model = config.build()?;
        let frame = Frame::new(8, 8, [16, 8, 128].repeat(64))?;
        let input = Input {
            frame: PathBuf::new(),
            feedback: vec!["kp_2".into(), "kp_1".into()],
            blocked_motion: Some("kp_2".into()),
        };
        for _ in 0..9 {
            input.apply_feedback(&mut model, None)?;
            model.step(&frame)?;
        }
        input.apply_feedback(&mut model, None)?;
        let path = std::env::temp_dir().join(format!("nerva-buttons-{}.nvm", std::process::id()));
        model.save_checkpoint(&path)?;
        let result = Model::load_checkpoint(&path);
        std::fs::remove_file(path)?;
        let mut restored = result?;
        check_settings(&restored, &config)?;
        assert!(model.same_replay_state(&restored));
        assert!(
            restored
                .record_executed_keys(&[Key::Numpad1, Key::Numpad5])
                .is_err()
        );
        assert!(model.same_replay_state(&restored));
        model.step(&frame)?;
        restored.step(&frame)?;
        assert_eq!(model.desktop_keys(), restored.desktop_keys());
        assert!(model.same_replay_state(&restored));
        config.desktop_button_regulation = false;
        assert!(check_settings(&restored, &config).is_err());
        Ok(())
    }

    #[test]
    fn motor_plasticity_is_preserved_in_native_checkpoints() -> Result<()> {
        use nerva::learning::PlasticityScale;

        let mut config: Settings = serde_json::from_value(settings())?;
        config.motor_plasticity = Some(PlasticityScale::new(1.0, 0.1)?);
        let mut model = config.build()?;
        let frame = Frame::new(8, 8, [16, 8, 128].repeat(64))?;
        model.step(&frame)?;
        let path = std::env::temp_dir().join(format!("nerva-motor-plasticity-{}.nvm", std::process::id()));
        model.save_checkpoint(&path)?;
        let result = Model::load_checkpoint(&path);
        std::fs::remove_file(path)?;
        let restored = result?;
        check_settings(&restored, &config)?;
        assert!(model.same_replay_state(&restored));
        config.motor_plasticity = None;
        assert!(check_settings(&restored, &config).is_err());
        Ok(())
    }

    #[test]
    fn native_restart_preserves_learned_motor_gains() -> Result<()> {
        let mut config: Settings = serde_json::from_value(settings())?;
        config.motor_metaplasticity = true;
        config.cells = 64;
        let mut model = config.build()?;
        let frame = Frame::new(8, 8, vec![255; 192])?;
        for _ in 0..32 {
            model.step(&frame)?;
        }
        let mut changed = 0;
        let start = nerva::core::SimTime(model.next_observation_us());
        for edge in model.network().synapses() {
            let post = model.network().neuron(edge.post()).unwrap();
            if let Some(factors) =
                model
                    .diagnostic_learning_rule()
                    .metaplasticity_factors(edge.id(), post, start)
                && factors.synapse != motor_metaplasticity_config().ceiling
            {
                changed += 1;
            }
        }
        assert!(changed > 0);
        let path = std::env::temp_dir().join(format!(
            "nerva-adaptive-plasticity-{}.nvm",
            std::process::id()
        ));
        model.save_checkpoint(&path)?;
        let result = Model::load_checkpoint(&path);
        std::fs::remove_file(path)?;
        let mut restored = result?;
        check_settings(&restored, &config)?;
        assert!(model.same_replay_state(&restored));
        let a = model.step(&frame)?;
        let b = restored.step(&frame)?;
        assert_eq!(a.motor_counts, b.motor_counts);
        assert!(model.same_replay_state(&restored));
        config.motor_metaplasticity = false;
        assert!(check_settings(&restored, &config).is_err());
        Ok(())
    }

    #[test]
    fn restored_exposure_uses_the_previous_frame_and_keeps_motor_feedback() -> Result<()> {
        let mut settings: Settings = serde_json::from_value(settings())?;
        settings.keyboard = "full".into();
        settings.cells = 256;
        settings.split_desktop_motor = true;
        settings.desktop_direction_regulation = true;
        let mut original = settings.build()?;
        let bright = Frame::new(8, 8, vec![230; 192])?;
        let dark = Frame::new(8, 8, vec![115; 192])?;
        original.step(&bright)?;
        let feedback = Input {
            frame: PathBuf::new(),
            feedback: vec!["kp_2".into()],
            blocked_motion: Some("kp_2".into()),
        };
        feedback.apply_feedback(&mut original, None)?;

        let root = std::env::temp_dir();
        let old_path = root.join(format!("nerva-exposure-source-{}.nvm", std::process::id()));
        original.save_checkpoint(&old_path)?;
        settings.visual_exposure = true;
        let wrong_mode = start(&settings, Some(&old_path), false, None);
        let result = start(&settings, Some(&old_path), true, None);
        std::fs::remove_file(old_path)?;
        assert!(wrong_mode.is_err());
        let (mut exposed, twin, offset) = result?;
        assert_eq!(offset, 1);
        assert!(exposed.same_replay_state(&twin.unwrap()));
        assert!(exposed.step(&dark)?.sensory_spikes > original.step(&dark)?.sensory_spikes);

        feedback.apply_feedback(&mut exposed, None)?;
        let new_path = root.join(format!("nerva-exposure-{}.nvm", std::process::id()));
        exposed.save_checkpoint(&new_path)?;
        let add_twice = start(&settings, Some(&new_path), true, None);
        let result = start(&settings, Some(&new_path), false, None);
        std::fs::remove_file(new_path)?;
        assert!(add_twice.is_err());
        let (mut restored, _, offset) = result?;
        assert_eq!(offset, 2);
        assert!(exposed.same_replay_state(&restored));
        exposed.step(&dark)?;
        restored.step(&dark)?;
        assert!(exposed.same_replay_state(&restored));
        Ok(())
    }

    #[test]
    fn passive_diagnostics_and_journal_restart_match_the_full_model() -> Result<()> {
        for seed in [42, 43] {
            let params = Settings {
                seed,
                cells: 64,
                resolution: 8,
                rgb: true,
                coding: "poisson".into(),
                keyboard: "navigation".into(),
                plastic: true,
                feedback: true,
                fanout: 4,
                architecture: "cortical".into(),
                hemispheres: None,
                fixed_topology: false,
                pair_stdp: false,
                rate_correction: false,
                motor_plasticity: None,
                motor_metaplasticity: false,
                neuromodulation: false,
                distributed: false,
                motor_scale: None,
                verify: false,
                split_desktop_motor: false,
                desktop_direction_regulation: false,
                desktop_button_regulation: false,
                visual_exposure: false,
                blocked_motion_inhibition: None,
                bare: false,
            };
            let mut plain = params.build()?;
            let mut observed = params.build()?;
            let mut measures = Measurement::new(&observed)?;
            let mut history = Vec::new();
            for i in 1..=16 {
                let frame = Frame::new(8, 8, [50, i * 14, 230].repeat(64))?;
                let keys = if i % 3 == 0 { vec![Key::Up] } else { vec![] };
                plain.record_executed_keys(&keys)?;
                observed.record_executed_keys(&keys)?;
                let a = plain.step(&frame)?;
                measures.begin(observed.next_observation_us());
                let b = observed.step_observed(&frame, WINDOW_US, |e| measures.observe(e))?;
                let report = measures.report(&observed, &b)?;
                assert_eq!(report["spikes"], measures.events.len());
                assert_eq!(a.keys, b.keys);
                assert!(plain.same_replay_state(&observed));
                history.push((frame, keys));
                if i == 8 {
                    let mut restarted = params.build()?;
                    for (f, feedback) in &history {
                        restarted.record_executed_keys(feedback)?;
                        restarted.step(f)?;
                    }
                    assert!(observed.same_replay_state(&restarted));
                    observed = restarted;
                }
            }
        }
        Ok(())
    }
}
