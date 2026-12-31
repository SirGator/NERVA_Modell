//! Spatial recurrent model assembled from NERVA rules; direct wiring remains a control.
//! Diagnostic sensory modes derive features from the current frame only.
//! No task policy, reward or teaching pulse.

use nerva::{
    config::{HomeostasisConfig, LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, NeuronRole, Polarity, SimTime, Synapse, SynapseId},
    development::{
        CandidateSearchConfig, DevelopmentPlan, FormationConfig, PlannedFormation, PruningConfig,
        PruningController, local_candidates_in,
    },
    io::{ChannelId, ReceptorSignal},
    learning::{ExcitatoryCausalUtility, LocalHomeostasis, PairStdp, UtilityDynamicsConfig},
    math::Position3D,
    nerves::{Fiber, FiberDirection, FiberId, Mapping, Routing},
    primitives::Weight,
    roots::{MotorOutput, MotorRoot, RootChannel, RootId, SensoryRoot},
    runtime::{ObservationEvent, Simulation},
};
use nerva_qemu::{
    Result, capture::Frame, keyboard::Key,
    motor_decoder::{DesktopButtonRegulation, DesktopDirectionRegulation, MotorDecoder},
    signals::MotorPulse, vision_encoder::Encoding,
};

pub mod area;
#[cfg(test)]
mod arrival_tape_tests;
pub mod audit;
pub mod checkpoint;
pub mod config;
mod development_audit;
mod development_policy;
#[cfg(test)]
mod formed_intervention_tests;
pub mod hemispheres;
#[cfg(feature = "intrinsic-research")]
pub mod intrinsic;
#[cfg(test)]
mod motor_current_tests;
pub(crate) mod random;
pub mod sensory;
mod spatial;
mod token_ports;
mod topology;
pub use area::{Architecture, AreaField, AreaWeights};
pub use config::{HomeostasisScope, ModelConfig, ModelKind};
pub use development_policy::{
    DevelopmentPolicy, EXPLORATION_WINDOW_US, Exploration, ExploratoryFormation,
};
pub use sensory::{SensorConfig, SensorMode, SpikeCoding};
use sensory::{SensorEncoder, SpikeSource, VisualExposure};

pub const WINDOW_US: u64 = 50_000;

pub type SynapseFormation = (u64, u64, u64);

#[derive(Default)]
struct TopologyChanges {
    formed: Vec<SynapseFormation>,
    exploratory: Vec<Exploration>,
    pruned: Vec<u64>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
pub enum KeyboardLayout {
    Full,
    Navigation,
    Wasd,
    Ad,
}

impl KeyboardLayout {
    pub fn keys(self) -> &'static [Key] {
        match self {
            Self::Full => Key::ALL,
            Self::Navigation => &[
                Key::Left,
                Key::Right,
                Key::Up,
                Key::Down,
                Key::Enter,
                Key::Escape,
                Key::Backspace,
            ],
            Self::Wasd => &Key::ALL[..5],
            Self::Ad => &[Key::A, Key::D],
        }
    }
    pub fn name(self) -> &'static str {
        match self {
            Self::Full => "de-iso105",
            Self::Navigation => "navigation",
            Self::Wasd => "wasd",
            Self::Ad => "ad",
        }
    }

    pub fn minimum_spikes(self) -> usize {
        match self {
            Self::Navigation => 3,
            _ => 1,
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct PlasticitySettings {
    pub learning: bool,
    pub development: bool,
    pub homeostasis: bool,
}

/// Explicit experimental selection; Automatic preserves the live-model defaults.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum LearningRule {
    Automatic,
    PairStdp,
    /// Scale local pair updates of motor afferents by the sign of the update.
    PairStdpWithMotorPlasticity(nerva::learning::PlasticityScale),
    /// Adapt the learning gains of motor afferents from local pair proposals.
    PairStdpWithMotorMetaplasticity,
    ThreeFactor,
    /// Same three-factor timing with synapse-local f64 publication carry.
    ThreeFactorAccumulated,
    /// Diagnostic: learning signal fixed at +1; all cellular chemistry stays native.
    ThreeFactorConstantPositive,
    /// MLD-02 diagnostic presets; live defaults remain unchanged.
    ThreeFactorGain64,
    ThreeFactorPotentiatingOnly,
    ThreeFactorDepressingOnly,
}

pub fn motor_metaplasticity_config() -> nerva::learning::MetaplasticityConfig {
    use nerva::learning::{MetaplasticityConfig, PlasticityScale};

    MetaplasticityConfig {
        role: NeuronRole::Motor,
        floor: PlasticityScale::new(0.6, 0.125).unwrap(),
        ceiling: PlasticityScale::new(1.0, 0.625).unwrap(),
        regional: PlasticityScale::new(1.0, 0.8).unwrap(),
        adaptation: 1.0 / 256.0,
        reference_step: 0.00012,
        firing_tau_us: 2_000_000.0,
        firing_target_hz: 80.0,
    }
}

fn local_homeostasis_config(enabled: bool) -> HomeostasisConfig {
    HomeostasisConfig {
        enabled,
        update_interval_us: 100_000,
        target_rate_hz: 8.0,
        target_input_rate: 50.0,
        intrinsic_adjustment_rate: 0.5,
        structural_adjustment_rate: 0.002,
        min_intrinsic_current: -10.0,
        max_intrinsic_current: 20.0,
        min_structural_drive: MIN_STRUCTURAL_DRIVE,
        max_structural_drive: MAX_STRUCTURAL_DRIVE,
        transition_width: 1.0,
    }
}

fn motor_homeostasis_rule(
    target_input_rate: f32,
    max_intrinsic_current: f32,
) -> Result<LocalHomeostasis> {
    if !max_intrinsic_current.is_finite() || max_intrinsic_current < 0.0 {
        return Err("motor homeostasis current limit must be finite and nonnegative".into());
    }
    let config = HomeostasisConfig {
        target_input_rate,
        max_intrinsic_current,
        ..local_homeostasis_config(true)
    };
    config.validate()?;
    Ok(LocalHomeostasis::new(&config))
}

#[derive(serde::Serialize, serde::Deserialize)]
pub struct Model {
    simulation: Simulation<PairStdp>,
    sensory_root: SensoryRoot,
    motor_root: MotorRoot,
    mapping: Mapping,
    encoder: SensorEncoder,
    spike_source: SpikeSource,
    sensory_gain: f32,
    #[serde(skip)]
    visual_exposure: Option<VisualExposure>,
    decoder: MotorDecoder,
    #[serde(skip)]
    desktop_direction_regulation: Option<DesktopDirectionRegulation>,
    #[serde(skip)]
    desktop_button_regulation: Option<DesktopButtonRegulation>,
    /// Provenance only. Versioned checkpoints store it separately from the live graph.
    #[serde(skip)]
    initial_hemispheres: Option<hemispheres::Hemispheres>,
    next_start: u64,
    pending_motor: Vec<MotorOutput>,
    config: ModelConfig,
    processing: Vec<NeuronId>,
    action_copies: Vec<NeuronId>,
    executed_keys: Vec<Key>,
    pruning: PruningController,
    formation: FormationConfig,
    core_index: spatial::SpatialIndex,
    area_field: AreaField,
    next_synapse: u64,
    motor_neurons: Vec<NeuronId>,
    next_development_us: u64,
    #[serde(skip)]
    audit: Option<audit::Collector>,
    #[serde(skip)]
    development_audit: Option<development_audit::Collector>,
    development_policy: development_policy::PolicyState,
    dynamics_auditing_requested: bool,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct MotorInputStats {
    pub positive_arrivals: usize,
    pub negative_arrivals: usize,
    pub positive_amplitude: f64,
    pub negative_amplitude: f64,
    /// Nonzero arrivals, matching the positive/negative arrival counters.
    pub arrivals_during_refractory: usize,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Step {
    pub action: Option<Key>,
    pub keys: Vec<Key>,
    pub motor_counts: Vec<usize>,
    pub motor_events: Vec<MotorPulse>,
    pub motor_inputs: Vec<MotorInputStats>,
    pub start_us: u64,
    pub end_us: u64,
    pub sensory_spikes: usize,
    pub motor_spikes: usize,
    pub weight_changes: usize,
    pub core_counts: Vec<usize>,
    pub core_events: Vec<(u64, u64)>,
    pub feedback_arrivals: usize,
    pub action_copy_arrivals: usize,
    pub homeostasis_changes: usize,
    pub formed: Vec<SynapseFormation>,
    /// Decisions for the subset formed by an experimental candidate rule.
    pub exploratory: Vec<Exploration>,
    pub pruned: Vec<u64>,
    pub core_synapses: usize,
}

/// Inclusive bounds of the local structural drive.
///
/// The initial drive, the maintenance rule and the configuration check share
/// these bounds; a changed bound must not be copied into several places.
pub const MIN_STRUCTURAL_DRIVE: f32 = 0.0;
/// Inclusive upper bound of the local structural drive.
pub const MAX_STRUCTURAL_DRIVE: f32 = 3.0;

/// Upper bound of the synaptic weight magnitude of this model.
///
fn motor_pulse(output: &MotorOutput) -> MotorPulse {
    MotorPulse {
        channel: output.channel.0,
        at_us: output.at.0,
        amplitude: output.amplitude,
    }
}

/// The learning rule, the diagnostic interventions and the audit share this
/// single source; a changed bound must not be copied into several places.
pub fn weight_upper_bound(config: &ModelConfig) -> f32 {
    if config.kind == ModelKind::Recurrent {
        2.0
    } else {
        0.2 * (config.keyboard.keys().len() as f32 / 5.0).sqrt()
    }
}

impl Model {
    /// Create an independent exact copy, including scheduler, random streams and diagnostics.
    /// Rejects opaque runtime implementations that do not support exact forks.
    pub fn diagnostic_fork(&self) -> Result<Self> {
        Ok(Self {
            simulation: self.simulation.diagnostic_fork()?,
            sensory_root: self.sensory_root.clone(),
            motor_root: self.motor_root.clone(),
            mapping: self.mapping.clone(),
            encoder: self.encoder.clone(),
            spike_source: self.spike_source.clone(),
            sensory_gain: self.sensory_gain,
            visual_exposure: self.visual_exposure,
            decoder: self.decoder.clone(),
            desktop_direction_regulation: self.desktop_direction_regulation,
            desktop_button_regulation: self.desktop_button_regulation,
            initial_hemispheres: self.initial_hemispheres.clone(),
            next_start: self.next_start,
            pending_motor: self.pending_motor.clone(),
            config: self.config.clone(),
            processing: self.processing.clone(),
            action_copies: self.action_copies.clone(),
            executed_keys: self.executed_keys.clone(),
            pruning: self.pruning.clone(),
            formation: self.formation,
            core_index: self.core_index.clone(),
            area_field: self.area_field,
            next_synapse: self.next_synapse,
            motor_neurons: self.motor_neurons.clone(),
            next_development_us: self.next_development_us,
            audit: self.audit.clone(),
            development_audit: self.development_audit.clone(),
            development_policy: self.development_policy.clone(),
            dynamics_auditing_requested: self.dynamics_auditing_requested,
        })
    }

    pub fn new(seed: u64, mode: Encoding, learning_enabled: bool) -> Result<Self> {
        Self::with_keyboard(seed, mode, learning_enabled, KeyboardLayout::Full)
    }

    pub fn with_keyboard(
        seed: u64,
        mode: Encoding,
        learning_enabled: bool,
        layout: KeyboardLayout,
    ) -> Result<Self> {
        let mut config = ModelConfig {
            seed,
            encoding: mode,
            keyboard: layout,
            ..ModelConfig::default()
        };
        if !learning_enabled {
            config = config.frozen();
        }
        Self::from_config(config)
    }

    pub fn from_config(config: ModelConfig) -> Result<Self> {
        Self::with_pixel_resolution(config, SensorConfig::default().resolution)
    }

    /// Assemble the live pixel encoder at one of its supported resolutions.
    pub fn with_pixel_resolution(config: ModelConfig, resolution: usize) -> Result<Self> {
        let sensor = SensorConfig::pixels(resolution, config.encoding);
        Self::with_sensor(config, sensor)
    }

    /// Assemble the same neural mechanisms with an explicitly selected,
    /// frame-only sensory front end. No world state or labels enter this API.
    pub fn with_sensor(config: ModelConfig, sensor: SensorConfig) -> Result<Self> {
        Self::with_sensor_and_learning(config, sensor, LearningRule::Automatic)
    }

    /// Change only the learning rule used to assemble the simulation. Network
    /// construction, seeded inputs and live-model defaults remain unchanged.
    pub fn with_sensor_and_learning(
        config: ModelConfig,
        sensor: SensorConfig,
        learning_rule: LearningRule,
    ) -> Result<Self> {
        Self::assemble(config, sensor, learning_rule, None)
    }

    fn assemble(
        mut config: ModelConfig,
        sensor: SensorConfig,
        learning_rule: LearningRule,
        layout: Option<&hemispheres::Hemispheres>,
    ) -> Result<Self> {
        config.validate()?;
        sensor.validate()?;
        // Research.GuiNavigation.desktop_iff: only a unique maximum can win.
        if config.keyboard == KeyboardLayout::Navigation {
            config.motor_timing = false;
        }
        config
            .processing_neurons
            .checked_add(sensor.channels())
            .and_then(|n| n.checked_add(config.keyboard.keys().len() * 2 + 2))
            .ok_or("total neuron count exceeds host index range")?;
        let core = u64::try_from(config.processing_neurons)
            .map_err(|_| "processing count exceeds neuron ID range")?;
        core.checked_add(sensor.channels() as u64)
            .and_then(|n| n.checked_add(config.keyboard.keys().len() as u64 * 2 + 2))
            .ok_or("total neuron count exceeds neuron ID range")?;
        config.encoding = if sensor.coding == SpikeCoding::OnOff {
            Encoding::Change
        } else {
            Encoding::Brightness
        };
        if config.kind == ModelKind::Direct {
            config.development = false;
            config.homeostasis = false;
            config.feedback = false;
        }
        let encoder = SensorEncoder::new(sensor)?;
        let count = sensor.channels() as u64;
        let (network, mapping, sensory_root, motor_root, processing, action_copies, next_synapse) =
            if config.kind == ModelKind::Recurrent {
                let topology = topology::build(&config, &sensor, layout)?;
                (
                    topology.network,
                    topology.mapping,
                    topology.sensory_root,
                    topology.motor_root,
                    topology.processing,
                    topology.action_copies,
                    topology.next_synapse,
                )
            } else {
                let (network, mapping, sensory_root, motor_root) = crate::direct::build_direct(
                    config.seed,
                    count,
                    config.keyboard.keys(),
                    config.motor_weight_scale,
                    config.motor_refractory_us,
                )?;
                let cursor = network.synapse_count() as u64;
                (
                    network,
                    mapping,
                    sensory_root,
                    motor_root,
                    Vec::new(),
                    Vec::new(),
                    cursor,
                )
            };
        let motor_neurons: Vec<_> = network
            .neurons()
            .filter(|neuron| neuron.role() == Some(NeuronRole::Motor))
            .map(|neuron| neuron.id())
            .collect();
        let rule = PairStdp::try_from_config(&LearningConfig {
            // Runtime owns the on/off switch, including freeze and resume.
            enabled: true,
            a_plus: 0.0001,
            a_minus: 0.00012,
            tau_plus_us: config.stdp_tau_us,
            tau_minus_us: config.stdp_tau_us,
            max_weight: weight_upper_bound(&config),
            ..LearningConfig::default()
        })
        .map_err(|error| format!("STDP: {error:?}"))?;
        let three_factor = match learning_rule {
            LearningRule::Automatic => {
                config.neuromodulation || config.architecture == Architecture::Hippocampal
            }
            LearningRule::PairStdp
            | LearningRule::PairStdpWithMotorPlasticity(_)
            | LearningRule::PairStdpWithMotorMetaplasticity => false,
            LearningRule::ThreeFactor
            | LearningRule::ThreeFactorAccumulated
            | LearningRule::ThreeFactorConstantPositive
            | LearningRule::ThreeFactorGain64
            | LearningRule::ThreeFactorPotentiatingOnly
            | LearningRule::ThreeFactorDepressingOnly => true,
        };
        let rule = if three_factor {
            rule.with_three_factor(nerva::learning::ThreeFactorConfig::default())?
        } else {
            rule
        };
        let rule = if matches!(
            learning_rule,
            LearningRule::ThreeFactorAccumulated
                | LearningRule::ThreeFactorConstantPositive
                | LearningRule::ThreeFactorGain64
                | LearningRule::ThreeFactorPotentiatingOnly
                | LearningRule::ThreeFactorDepressingOnly
        ) {
            rule.with_weight_update_mode(nerva::learning::WeightUpdateMode::Accumulated)
        } else {
            rule
        };
        let rule = if learning_rule == LearningRule::ThreeFactorConstantPositive {
            rule.with_learning_signal_override(1.)?
        } else {
            rule
        };
        let rule = match learning_rule {
            LearningRule::PairStdpWithMotorPlasticity(scale) => rule.with_contribution_filter(
                nerva::learning::WeightContribution::PostsynapticRole {
                    role: NeuronRole::Motor,
                    scale,
                },
            ),
            LearningRule::PairStdpWithMotorMetaplasticity => {
                rule.with_metaplasticity(motor_metaplasticity_config())?
            }
            LearningRule::ThreeFactorGain64 => rule.with_learning_signal_gain(64.)?,
            LearningRule::ThreeFactorPotentiatingOnly => {
                rule.with_contribution_filter(nerva::learning::WeightContribution::PotentiatingOnly)
            }
            LearningRule::ThreeFactorDepressingOnly => {
                rule.with_contribution_filter(nerva::learning::WeightContribution::DepressingOnly)
            }
            _ => rule,
        };
        let mut builder = nerva::framework::GraphBuilder::new(
            network,
            rule,
            RuntimeConfig::default(),
            config.distance_decay_length(),
        );
        if config.kind == ModelKind::Recurrent {
            builder = builder.with_utility(
                ExcitatoryCausalUtility,
                UtilityDynamicsConfig {
                    eligibility_tau_us: 20_000.0,
                    eta: 0.1,
                    utility_tau_us: 500_000.0,
                },
            );
        }
        if config.neuromodulation {
            builder = builder.with_chemistry(nerva::neuromodulation::ChemicalConfig::default());
        }
        let mut simulation = builder.build()?;
        {
            let homeostasis = local_homeostasis_config(config.homeostasis);
            homeostasis.validate()?;
            if config.homeostasis_scope != HomeostasisScope::All {
                let population = simulation
                    .network()
                    .neuron_ids()
                    .filter(|id| match config.homeostasis_scope {
                        HomeostasisScope::Sensor => id.0 < count,
                        HomeostasisScope::Core => processing.binary_search(id).is_ok(),
                        HomeostasisScope::CoreSensor => {
                            processing.binary_search(id).is_ok() || id.0 < count
                        }
                        HomeostasisScope::Motor => motor_neurons.contains(id),
                        HomeostasisScope::All => true,
                    })
                    .collect();
                simulation.set_homeostasis_population(Some(population))?;
            }
            simulation = simulation.with_homeostasis(LocalHomeostasis::new(&homeostasis))?;
        }
        if config.synaptic_competition {
            simulation = simulation.with_incoming_competition(&processing)?;
            simulation.set_competition_auditing(false);
        }
        simulation.set_learning_enabled(config.learning);
        let formation = FormationConfig {
            growth_threshold: 0.5,
            initial_weight: Weight::new(0.25)?,
            delay_us: 1_000,
            plastic: true,
            drive_consumption: 0.5,
            candidate_search: CandidateSearchConfig {
                radius: 0.25,
                min_candidate_score: 0.01,
                temporal_tau_us: 20_000.0,
                recency_tau_us: 100_000.0,
                ..CandidateSearchConfig::default()
            },
        };
        let pruning = PruningController::new(PruningConfig {
            pruning_threshold: 0.01,
            min_below_duration_us: config.pruning_min_below_us,
            prune_non_plastic: false,
        })?;
        let pruning = if config.distributed_io {
            pruning.requiring_evidence()
        } else {
            pruning
        };
        let core_index = spatial::SpatialIndex::new(processing.iter().map(|&id| {
            (
                id,
                simulation
                    .network()
                    .neuron(id)
                    .expect("processing cell")
                    .position(),
            )
        }));
        Ok(Self {
            simulation,
            sensory_root,
            motor_root,
            mapping,
            encoder,
            spike_source: SpikeSource::new(sensor.coding, config.seed),
            sensory_gain: 1.0,
            visual_exposure: None,
            decoder: MotorDecoder::new(WINDOW_US, config.keyboard.minimum_spikes())?
                .with_timing_ties(config.motor_timing),
            desktop_direction_regulation: None,
            desktop_button_regulation: None,
            initial_hemispheres: layout.cloned(),
            next_start: 1,
            pending_motor: Vec::new(),
            area_field: area::field_for_config(&config),
            config,
            processing,
            action_copies,
            executed_keys: Vec::new(),
            pruning,
            formation,
            core_index,
            next_synapse,
            motor_neurons,
            next_development_us: 100_000,
            audit: None,
            development_audit: None,
            development_policy: development_policy::PolicyState::default(),
            dynamics_auditing_requested: false,
        })
    }

    /// Enable read-only audits without changing model dynamics. Drain after
    /// each step; an undrained record is replaced by the next observation.
    pub fn enable_audit(&mut self, options: audit::AuditOptions) {
        self.audit = Some(audit::Collector::new(
            options,
            self.processing.clone(),
            self.action_copies.clone(),
            self.motor_neurons.clone(),
            self.encoder.config().channels() as u64,
        ));
    }

    /// Opt-in bounded library observations; no model or learning parameter changes.
    pub fn enable_learning_audit(&mut self, max_records: usize) -> Result<()> {
        self.simulation.enable_learning_audit(max_records)?;
        Ok(())
    }
    /// Exact local-rule replay boundaries, independent of cellular modulation.
    pub fn enable_learning_replay_audit(&mut self, max_records: usize) -> Result<()> {
        self.simulation.enable_learning_replay_audit(max_records)?;
        Ok(())
    }
    /// An incomplete diagnostic record is an invalid trial, never negative evidence.
    pub fn take_learning_audit(&mut self) -> Result<nerva::runtime::LearningAuditLog> {
        let log = self.simulation.drain_learning_audit();
        if !log.is_complete() {
            return Err(format!(
                "incomplete learning audit: {} dropped events",
                log.dropped_events
            )
            .into());
        }
        Ok(log)
    }
    pub fn disable_learning_audit(&mut self) -> Result<nerva::runtime::LearningAuditLog> {
        let log = self.simulation.disable_learning_audit();
        if !log.is_complete() {
            return Err(format!(
                "incomplete learning audit: {} dropped events",
                log.dropped_events
            )
            .into());
        }
        Ok(log)
    }

    pub fn take_audit(&mut self) -> Option<audit::InputAudit> {
        self.audit
            .as_mut()
            .and_then(|collector| collector.last.take())
    }

    /// Exact, read-only integration/continuous-evolution events in raw input audits.
    /// Drain after each step; this does not change any neural or learning parameter.
    pub fn set_dynamics_auditing(&mut self, enabled: bool) {
        self.dynamics_auditing_requested = enabled;
        self.simulation.set_dynamics_auditing(enabled);
    }

    /// Fixed sensory rate gain, chosen before any neural observation. It does
    /// not change topology, weights or learning rules.
    pub fn set_sensory_gain(&mut self, gain: f32) -> Result<()> {
        if self.next_start != 1 || !gain.is_finite() || gain <= 0.0 {
            return Err(
                "sensory gain must be finite and positive, before the first observation".into(),
            );
        }
        self.sensory_gain = gain;
        Ok(())
    }

    pub fn next_observation_us(&self) -> u64 {
        self.next_start
    }

    /// Activate bounded receptor adaptation. A restored model can initialize
    /// from its own last observed brightness without a new camera frame.
    pub fn enable_visual_exposure(&mut self) -> Result<()> {
        if self.visual_exposure.is_none() {
            self.visual_exposure = Some(VisualExposure::from_encoder(&self.encoder)?);
        }
        Ok(())
    }

    pub fn visual_exposure_enabled(&self) -> bool {
        self.visual_exposure.is_some()
    }

    /// Equalize camera adaptation and spike generator phase between two
    /// frozen probes. No neural state or in-flight arrival is transferred.
    pub fn diagnostic_copy_camera_from(&mut self, source: &Self) -> Result<()> {
        if self.config.learning
            || self.config.development
            || self.config.homeostasis
            || self.config != source.config
            || self.sensor_config() != source.sensor_config()
            || self.sensory_root != source.sensory_root
            || self.next_start != source.next_start
            || self.visual_exposure_enabled() != source.visual_exposure_enabled()
        {
            return Err("camera transfer requires matching frozen probes at the same time".into());
        }
        self.encoder.clone_from(&source.encoder);
        self.spike_source.clone_from(&source.spike_source);
        self.sensory_gain = source.sensory_gain;
        self.visual_exposure = source.visual_exposure;
        Ok(())
    }

    /// Exact replay comparison for this model's fixed CPU/stateless utility
    /// implementations. Includes queued neural inputs, STDP-owned traces,
    /// sensory generator phase, decoder and execution clocks. Read-only audit
    /// collectors are excluded. Diagnostic string comparisons may conservatively
    /// reject equal hash-map states; replay uses the ordered deterministic generator.
    pub fn same_replay_state(&self, other: &Self) -> bool {
        self.config == other.config
            && self.simulation.same_replay_state(&other.simulation)
            && self.next_start == other.next_start
            && self.sensory_gain == other.sensory_gain
            && self.visual_exposure == other.visual_exposure
            && self.pending_motor == other.pending_motor
            && self.desktop_direction_regulation == other.desktop_direction_regulation
            && self.desktop_button_regulation == other.desktop_button_regulation
            && self.initial_hemispheres == other.initial_hemispheres
            && self.executed_keys == other.executed_keys
            && self.next_synapse == other.next_synapse
            && self.next_development_us == other.next_development_us
            && self.development_policy == other.development_policy
            && self.processing == other.processing
            && self.core_index == other.core_index
            && self.area_field == other.area_field
            && self.action_copies == other.action_copies
            && self.motor_neurons == other.motor_neurons
            && format!(
                "{:?}",
                (
                    &self.encoder,
                    &self.spike_source,
                    &self.decoder,
                    &self.pruning,
                    &self.formation
                )
            ) == format!(
                "{:?}",
                (
                    &other.encoder,
                    &other.spike_source,
                    &other.decoder,
                    &other.pruning,
                    &other.formation
                )
            )
            && self.sensory_root == other.sensory_root
            && self.motor_root == other.motor_root
            && self.mapping == other.mapping
    }

    pub fn sensor_config(&self) -> SensorConfig {
        self.encoder.config()
    }

    pub fn config(&self) -> &ModelConfig {
        &self.config
    }
    pub fn network(&self) -> &Network {
        self.simulation.network()
    }

    /// Construction influences for a processing endpoint, independent of activity.
    pub fn area_weights(&self, id: NeuronId) -> Option<AreaWeights> {
        self.processing.binary_search(&id).ok()?;
        Some(if self.config.architecture == Architecture::Hippocampal {
            self.area_field
                .at(self.network().neuron(id)?.position())
                .ok()?
        } else {
            AreaWeights::CORTICAL
        })
    }

    /// Read-only implementation diagnostics; these counts do not measure memory.
    pub fn hippocampal_summary(&self) -> serde_json::Value {
        let mut influence = [0f64; 4];
        let mut dominant = [0usize; 4];
        let mut sources = [0usize; 3];
        for &id in &self.processing {
            let weights = self.area_weights(id).expect("processing endpoint");
            let index = weights
                .as_array()
                .into_iter()
                .enumerate()
                .max_by(|a, b| a.1.total_cmp(&b.1).then_with(|| b.0.cmp(&a.0)))
                .unwrap()
                .0;
            dominant[index] += 1;
            for (sum, value) in influence.iter_mut().zip(weights.as_array()) {
                *sum += f64::from(value);
            }
            let release = self.network().neuron(id).unwrap().release_profile();
            sources[0] += usize::from(release.dopamine > 0.);
            sources[1] += usize::from(release.acetylcholine > 0.);
            sources[2] += usize::from(release.noradrenaline > 0.);
        }
        serde_json::json!({
            "architecture": self.config.architecture.name(),
            "synthetic_qualitative_profiles": true,
            "area_order": ["cortex", "DG-like", "CA3-like", "CA1-like"],
            "transition_width": self.config.area_transition_width,
            "influence_totals": influence,
            "dominant_influence_counts": dominant,
            "neuromodulation_enabled": self.config.neuromodulation,
            "active_chemical_pulses": self.simulation.chemical_field().map_or(0, |field|field.pulse_count()),
            "modulated_processing_neurons": self.processing.iter().filter(|&&id|self.network().neuron(id).unwrap().modulation()!=nerva::core::ModulationState::default()).count(),
            "release_source_counts": sources,
            "short_term_synapses": self.network().synapses().filter(|edge| edge.short_term_config().is_some()).count(),
            "memory_or_cognition_proven": false
        })
    }

    /// Controlled counterfactual on a frozen experimental instance. No clocks,
    /// topology or queued arrivals are reset; travelling inputs retain their
    /// emission-time amplitudes. This is not a learning rule.
    pub fn diagnostic_synapse_weight(&mut self, id: SynapseId, weight: f32) -> Result<()> {
        if self.config.learning || self.config.development || self.config.homeostasis {
            return Err(
                "weight intervention requires frozen learning, development and homeostasis".into(),
            );
        }
        let weight = nerva::primitives::Weight::new(weight)?;
        let upper = weight_upper_bound(&self.config);
        if weight.get() > upper {
            return Err(format!("diagnostic weight must be within 0..={upper}").into());
        }
        self.simulation.update_synapse(id, |edge| {
            edge.set_weight_preserving_learning_residual(weight)
        })?;
        Ok(())
    }

    /// Native recurrent formation radius, birth weight and propagation delay.
    pub fn diagnostic_formation_geometry(&self) -> (f32, f32, u64) {
        (
            self.formation.candidate_search.radius,
            self.formation.initial_weight.get(),
            self.formation.delay_us,
        )
    }

    /// Insert an ordered batch of rest-state Core connections into a frozen
    /// recurrent checkpoint. This counterfactual consumes no structural drive.
    /// Existing cells, edges, queued arrivals and development state are retained;
    /// any invalid request leaves the entire checkpoint unchanged.
    pub fn diagnostic_insert_formed_synapses(
        &mut self,
        edges: &[(NeuronId, NeuronId, f32)],
    ) -> Result<Vec<SynapseId>> {
        self.diagnostic_insert_formed_synapses_within(edges, self.formation.candidate_search.radius)
    }

    /// Check a single frozen intervention against an explicit candidate radius.
    /// The anatomical search policy of the model and its later insertions is unchanged.
    pub fn diagnostic_insert_formed_synapses_within(
        &mut self,
        edges: &[(NeuronId, NeuronId, f32)],
        radius: f32,
    ) -> Result<Vec<SynapseId>> {
        CandidateSearchConfig {
            radius,
            ..self.formation.candidate_search
        }
        .validate()?;
        if self.config.kind != ModelKind::Recurrent
            || self.config.learning
            || self.config.development
            || self.config.homeostasis
        {
            return Err("formed-synapse insertion requires a fully frozen recurrent model".into());
        }
        if self.config.synaptic_competition {
            return Err("formed-synapse insertion cannot change fixed competition pools".into());
        }
        if edges.is_empty() {
            return Ok(Vec::new());
        }
        let next_synapse = self
            .next_synapse
            .checked_add(u64::try_from(edges.len())?)
            .ok_or("synapse ID overflow")?;
        let mut pairs: std::collections::BTreeSet<_> = self
            .network()
            .synapses()
            .map(|edge| (edge.pre(), edge.post()))
            .collect();
        let mut prepared = Vec::with_capacity(edges.len());
        for (offset, &(pre, post, weight)) in edges.iter().enumerate() {
            if pre == post || !self.is_core(pre) || !self.is_core(post) {
                return Err("formed synapses require distinct Core endpoints".into());
            }
            let source = self.network().neuron(pre).ok_or("unknown Core source")?;
            let target = self.network().neuron(post).ok_or("unknown Core target")?;
            if source.role() != Some(NeuronRole::Processing)
                || target.role() != Some(NeuronRole::Processing)
            {
                return Err("formed synapses require Core endpoints".into());
            }
            if source.position().distance_to(target.position()) > radius {
                return Err("formed synapse exceeds formation radius".into());
            }
            if !pairs.insert((pre, post)) {
                return Err("duplicate formed-synapse endpoint pair".into());
            }
            let upper = weight_upper_bound(&self.config);
            if !weight.is_finite() || !(0.0..=upper).contains(&weight) {
                return Err(
                    format!("formed-synapse weight must be finite and within 0..={upper}").into(),
                );
            }
            let mut edge = Synapse::new(
                SynapseId(self.next_synapse + offset as u64),
                pre,
                post,
                Weight::new(weight)?,
                self.formation.delay_us,
                self.formation.plastic,
            )?;
            if self.config.architecture == Architecture::Hippocampal {
                area::configure_synapse(&mut edge, self.network(), self.area_field)?;
            }
            prepared.push(edge);
        }
        let mut simulation = self.simulation.diagnostic_fork()?;
        let mut ids = Vec::with_capacity(prepared.len());
        for edge in prepared {
            ids.push(edge.id());
            simulation.add_synapse(edge)?;
        }
        self.simulation = simulation;
        self.next_synapse = next_synapse;
        Ok(ids)
    }

    /// Frozen diagnostic branch only. Blocks selected transmissions and queued
    /// arrivals while preserving their weights and all cellular state.
    pub fn diagnostic_block_synapses(&mut self, ids: &[SynapseId]) -> Result<usize> {
        if self.config.learning || self.config.development || self.config.homeostasis {
            return Err("transmission block requires frozen rules".into());
        }
        Ok(self.simulation.disable_synapses_and_cancel_arrivals(ids)?)
    }

    /// Replace native incoming transmissions to one frozen Core cell with an
    /// ordered external arrival tape for the next four observation windows.
    /// Times are absolute and inclusive in `next_start..=next_start+4*WINDOW_US-1`;
    /// equal-time entries retain insertion order. Every finite signed amplitude
    /// accepted by the runtime is supported. Existing external inputs, cellular
    /// state, chemical events and all events outside this target are retained.
    /// Returns sorted newly disabled edge IDs and the cancelled native arrivals.
    /// Any rejected request leaves the entire checkpoint unchanged.
    pub fn diagnostic_replace_core_inputs(
        &mut self,
        target: NeuronId,
        arrivals: &[(u64, f32)],
    ) -> Result<(Vec<SynapseId>, usize)> {
        if self.config.kind != ModelKind::Recurrent
            || self.config.learning
            || self.config.development
            || self.config.homeostasis
        {
            return Err("arrival replacement requires a fully frozen recurrent model".into());
        }
        if self.config.synaptic_competition {
            return Err("arrival replacement cannot change fixed competition pools".into());
        }
        if !self.is_core(target)
            || self
                .network()
                .neuron(target)
                .is_none_or(|cell| cell.role() != Some(NeuronRole::Processing))
        {
            return Err("arrival replacement requires a Core target".into());
        }
        let end = self
            .next_start
            .checked_add(4 * WINDOW_US - 1)
            .ok_or("arrival tape horizon overflow")?;
        let mut previous = self.next_start;
        for &(time, amplitude) in arrivals {
            if time < previous || time > end || !amplitude.is_finite() {
                return Err(
                    "arrival tape must be ordered, finite and within the next four windows".into(),
                );
            }
            previous = time;
        }
        let incoming: Vec<_> = self
            .network()
            .synapses()
            .filter(|edge| edge.post() == target)
            .map(|edge| edge.id())
            .collect();
        let mut disabled: Vec<_> = incoming
            .iter()
            .copied()
            .filter(|&id| self.network().synapse(id).unwrap().is_enabled())
            .collect();
        disabled.sort_unstable();
        let mut simulation = self.simulation.diagnostic_fork()?;
        // Include already disabled edges so no travelling native input escapes.
        let cancelled = simulation.disable_synapses_and_cancel_arrivals(&incoming)?;
        for &(time, amplitude) in arrivals {
            simulation.schedule_external_input(SimTime(time), target, amplitude)?;
        }
        self.simulation = simulation;
        Ok((disabled, cancelled))
    }

    /// Clears inherited signed learning tags on a frozen diagnostic branch.
    /// Returns the number of tags that were nonzero.
    pub fn diagnostic_clear_learning_eligibility(&mut self) -> Result<usize> {
        if self.config.learning || self.config.development || self.config.homeostasis {
            return Err("learning eligibility reset requires frozen rules".into());
        }
        Ok(self.simulation.clear_synaptic_learning_eligibility()?)
    }

    /// Select local rate compensation on an otherwise identical frozen branch.
    /// The existing learned weights, eligibility and nearest-pair state are retained.
    pub fn diagnostic_pair_rate_correction(&mut self, tau_us: Option<f32>) -> Result<()> {
        if self.config.learning || self.config.development || self.config.homeostasis {
            return Err("pair-rate configuration requires frozen rules".into());
        }
        self.simulation.configure_pair_rate_correction(tau_us)?;
        Ok(())
    }

    pub fn processing_ids(&self) -> &[NeuronId] {
        &self.processing
    }

    /// Apply a frozen dynamics probe at the inclusive end of the last image,
    /// even if the last emitted event preceded a long interval of silence.
    /// No new input is generated. Keep event-time probes reproducible via
    /// `diagnostic_core_dynamics` and discard the fork on any error.
    pub fn diagnostic_core_dynamics_at_window_end(
        &mut self,
        threshold_scale: f32,
        tau_scale: f32,
    ) -> Result<()> {
        self.diagnostic_region_dynamics_at_window_end(
            &self.processing.clone(),
            threshold_scale,
            tau_scale,
        )
    }

    /// The same intervention restricted to distinct processing cells.
    pub fn diagnostic_region_dynamics_at_window_end(
        &mut self,
        cells: &[NeuronId],
        threshold_scale: f32,
        tau_scale: f32,
    ) -> Result<()> {
        let mut selected = cells.to_vec();
        selected.sort_unstable();
        if selected.is_empty()
            || selected.iter().any(|&id| !self.is_core(id))
            || selected.windows(2).any(|p| p[0] == p[1])
        {
            return Err("expected distinct core cells".into());
        }
        if threshold_scale == 1. && tau_scale == 1. {
            return self.diagnostic_core_dynamics(threshold_scale, tau_scale);
        }
        let mut branch = self.diagnostic_fork()?;
        branch
            .simulation
            .apply_intrinsic_currents(SimTime(self.next_start - 1), &[])?;
        branch.apply_core_dynamics(Some(&selected), threshold_scale, tau_scale)?;
        *self = branch;
        Ok(())
    }

    /// Frozen causal probe: change Core excitability/integration at the current
    /// runtime boundary (last processed event, possibly before the window end).
    /// Inputs, weights, topology and external queues persist. Intrinsic spike
    /// predictions are refreshed through the native mutation API.
    pub fn diagnostic_core_dynamics(&mut self, threshold_scale: f32, tau_scale: f32) -> Result<()> {
        self.apply_core_dynamics(None, threshold_scale, tau_scale)
    }

    fn apply_core_dynamics(
        &mut self,
        cells: Option<&[NeuronId]>,
        threshold_scale: f32,
        tau_scale: f32,
    ) -> Result<()> {
        if self.config.learning || self.config.development || self.config.homeostasis {
            return Err("core dynamics intervention requires frozen rules".into());
        }
        if !threshold_scale.is_finite()
            || !tau_scale.is_finite()
            || !(0.25..=2.0).contains(&threshold_scale)
            || !(0.5..=2.0).contains(&tau_scale)
        {
            return Err("diagnostic dynamics scales outside supported bounds".into());
        }
        if threshold_scale == 1. && tau_scale == 1. {
            return Ok(());
        }
        let now = self.simulation.current_time();
        let mut changes = Vec::new();
        for &id in cells.unwrap_or(&self.processing) {
            let neuron = self.network().neuron(id).unwrap();
            let threshold = neuron.params().resting_potential
                + threshold_scale * (neuron.base_threshold() - neuron.params().resting_potential);
            let tau = neuron.params().membrane_tau_us * tau_scale;
            let mut check = neuron.clone();
            check.set_membrane_tau_us(now, tau)?;
            check.set_threshold(threshold)?;
            changes.push((id, threshold, tau));
        }
        for (id, threshold, tau) in changes {
            self.simulation.update_neuron(id, |neuron| {
                neuron.set_membrane_tau_us(now, tau)?;
                neuron.set_threshold(threshold)
            })?;
        }
        Ok(())
    }

    /// Frozen diagnostic adjustment of negative motor-cell current toward zero.
    /// No weight, input event, topology or core-cell parameter is changed.
    pub fn diagnostic_recover_motor_current(&mut self, fraction: f32) -> Result<usize> {
        if self.config.learning || self.config.development || self.config.homeostasis {
            return Err("motor current intervention requires frozen rules".into());
        }
        if !(0. ..=1.).contains(&fraction) {
            return Err("motor current recovery must lie in 0..=1".into());
        }
        let mut changes = Vec::new();
        for &id in &self.motor_neurons {
            let current = self
                .network()
                .neuron(id)
                .ok_or("missing motor cell")?
                .intrinsic_current();
            let recovered = current + fraction * (-current).max(0.);
            if recovered != current {
                changes.push((id, recovered));
            }
        }
        if changes.is_empty() {
            return Ok(0);
        }
        let mut simulation = self.simulation.diagnostic_fork()?;
        for &(id, current) in &changes {
            simulation.update_neuron(id, |neuron| neuron.set_intrinsic_current(current))?;
        }
        self.simulation = simulation;
        Ok(changes.len())
    }

    /// Run the existing local maintenance clocks on motor cells of a frozen fork.
    /// The zero current ceiling allows recovery from inhibition without adding tonic drive.
    pub fn diagnostic_motor_homeostasis(&mut self, target_input_rate: f32) -> Result<()> {
        if self.config.kind != ModelKind::Recurrent
            || self.config.learning
            || self.config.development
            || self.config.homeostasis
        {
            return Err("motor homeostasis probe requires a frozen recurrent model".into());
        }
        self.start_motor_homeostasis_trial(target_input_rate, false)
    }

    /// Select motor maintenance at a checkpoint and hold the graph fixed. In
    /// the learning arm, keep the already active synaptic rule and its traces.
    pub fn start_motor_homeostasis_trial(
        &mut self,
        target_input_rate: f32,
        learning: bool,
    ) -> Result<()> {
        self.start_motor_homeostasis_trial_with_limit(target_input_rate, learning, 0.0)
    }

    /// Start a motor maintenance trial with an explicit upper current limit.
    pub fn start_motor_homeostasis_trial_with_limit(
        &mut self,
        target_input_rate: f32,
        learning: bool,
        max_intrinsic_current: f32,
    ) -> Result<()> {
        if self.config.kind != ModelKind::Recurrent || (learning && !self.config.learning) {
            return Err(
                "motor maintenance needs a recurrent model with the requested learning already active"
                    .into(),
            );
        }
        let rule = motor_homeostasis_rule(target_input_rate, max_intrinsic_current)?;
        let mut simulation = self.simulation.diagnostic_fork()?;
        simulation.set_homeostasis_enabled(false)?;
        simulation.set_learning_enabled(learning);
        simulation
            .set_homeostasis_population(Some(self.motor_neurons.iter().copied().collect()))?;
        self.simulation = simulation.with_homeostasis(rule)?;
        self.config.learning = learning;
        self.config.development = false;
        self.config.homeostasis = true;
        self.config.homeostasis_scope = HomeostasisScope::Motor;
        Ok(())
    }

    /// Verify the native rule of a trial checkpoint without restarting its clocks.
    pub fn matches_motor_homeostasis(&self, target_input_rate: f32) -> Result<bool> {
        self.matches_motor_homeostasis_with_limit(target_input_rate, 0.0)
    }

    /// Verify the configured limit and local clocks of a resumed trial.
    pub fn matches_motor_homeostasis_with_limit(
        &self,
        target_input_rate: f32,
        max_intrinsic_current: f32,
    ) -> Result<bool> {
        Ok(self.config.homeostasis_scope == HomeostasisScope::Motor
            && self.simulation.homeostasis_rule()
                == &motor_homeostasis_rule(target_input_rate, max_intrinsic_current)?
            && self.network().neurons().all(|cell| {
                self.simulation.next_homeostasis_update(cell.id()).is_some()
                    == (cell.role() == Some(NeuronRole::Motor))
            }))
    }

    /// Select an existing homeostasis population at a fully frozen checkpoint.
    /// The native controller handles clock cancellation and fresh time anchors.
    pub fn set_checkpoint_homeostasis_scope(&mut self, scope: HomeostasisScope) -> Result<()> {
        if self.config.learning || self.config.development || self.config.homeostasis {
            return Err("homeostasis population selection requires fully frozen rules".into());
        }
        let population = if scope == HomeostasisScope::All {
            None
        } else {
            Some(
                self.network()
                    .neurons()
                    .filter(|n| match scope {
                        HomeostasisScope::Sensor => {
                            n.role() == Some(NeuronRole::Sensory)
                                && !self.action_copies.contains(&n.id())
                        }
                        HomeostasisScope::Core => self.processing.contains(&n.id()),
                        HomeostasisScope::CoreSensor => {
                            self.processing.contains(&n.id())
                                || (n.role() == Some(NeuronRole::Sensory)
                                    && !self.action_copies.contains(&n.id()))
                        }
                        HomeostasisScope::Motor => self.motor_neurons.contains(&n.id()),
                        HomeostasisScope::All => true,
                    })
                    .map(Neuron::id)
                    .collect(),
            )
        };
        self.simulation.set_homeostasis_population(population)?;
        self.config.homeostasis_scope = scope;
        Ok(())
    }

    /// Isolated bench stimulus, never used by autonomous runs or training.
    /// Requires frozen rules and no motor feedback; it cannot serve as a teacher.
    pub fn diagnostic_motor_input(
        &mut self,
        key: Key,
        offset_us: u64,
        amplitude: f32,
    ) -> Result<()> {
        if self.config.learning
            || self.config.development
            || self.config.homeostasis
            || self.config.feedback
        {
            return Err(
                "isolated motor stimulus requires frozen rules and disabled feedback".into(),
            );
        }
        if offset_us >= WINDOW_US - 1 || !amplitude.is_finite() || amplitude <= 0.0 {
            return Err("invalid isolated motor stimulus".into());
        }
        self.schedule_motor_input(key, offset_us, amplitude)
    }

    fn schedule_motor_input(&mut self, key: Key, offset_us: u64, amplitude: f32) -> Result<()> {
        let index = self
            .config
            .keyboard
            .keys()
            .iter()
            .position(|candidate| *candidate == key)
            .ok_or("motor key is outside the configured layout")?;
        self.simulation.schedule_external_input(
            SimTime(
                self.next_start
                    .checked_add(offset_us)
                    .ok_or("stimulus time overflow")?,
            ),
            self.motor_neurons[index],
            amplitude,
        )?;
        Ok(())
    }

    /// Disable STDP, utility updates, homeostasis and graph development on this
    /// running instance. Preserve learned parameters, membrane state, clocks,
    /// random streams, queued arrivals and pending action copies. Idempotent.
    pub fn freeze(&mut self) -> Result<()> {
        self.set_plasticity(PlasticitySettings {
            learning: false,
            development: false,
            homeostasis: false,
        })
    }

    pub fn plasticity(&self) -> PlasticitySettings {
        PlasticitySettings {
            learning: self.config.learning,
            development: self.config.development,
            homeostasis: self.config.homeostasis,
        }
    }

    /// Borrows the installed learning rule for diagnostics.
    /// Clone it to capture the current rule state for offline replay.
    pub fn diagnostic_learning_rule(&self) -> &PairStdp {
        self.simulation.plasticity_rule()
    }

    /// Begin adapting motor learning gains while keeping the active pair rule's history.
    pub fn enable_motor_metaplasticity(&mut self) -> Result<()> {
        if !self.config.learning {
            return Err("motor metaplasticity requires ongoing synaptic learning".into());
        }
        self.simulation
            .enable_pair_metaplasticity(motor_metaplasticity_config())?;
        Ok(())
    }

    /// Capture fixed recurrent competition pools at an explicitly frozen,
    /// developed checkpoint. Cellular homeostasis may then run on the fixed graph.
    pub fn install_checkpoint_competition(&mut self) -> Result<()> {
        if self.config.learning || self.config.development || self.config.homeostasis {
            return Err("competition capture requires fully frozen plasticity".into());
        }
        self.simulation
            .install_checkpoint_competition(&self.processing)?;
        self.config.synaptic_competition = true;
        Ok(())
    }
    pub fn take_competition_events(&mut self) -> Vec<nerva::learning::CompetitionEvent> {
        self.simulation.drain_competition_events()
    }
    pub fn competition_pools(&self) -> &[nerva::learning::CompetitionPool] {
        self.simulation.competition_pools()
    }

    /// Resume existing rules after a frozen evaluation, preserving learned state.
    pub fn set_plasticity(&mut self, settings: PlasticitySettings) -> Result<()> {
        if self.config.kind == ModelKind::Direct && (settings.development || settings.homeostasis) {
            return Err("direct control supports weight learning only".into());
        }
        if self.config.synaptic_competition && settings.development {
            return Err("fixed competition pools require development to remain frozen".into());
        }
        self.simulation
            .set_homeostasis_enabled(settings.homeostasis)?;
        self.simulation.set_learning_enabled(settings.learning);
        self.config.learning = settings.learning;
        self.config.homeostasis = settings.homeostasis;
        self.config.development = settings.development;
        Ok(())
    }

    /// Feedback about the host's successfully applied/held keys, not a teaching
    /// target. It enters dedicated action-copy cells during the next frame.
    pub fn record_executed_keys(&mut self, keys: &[Key]) -> Result<()> {
        if keys
            .iter()
            .any(|key| !self.config.keyboard.keys().contains(key))
        {
            return Err("executed key is outside the configured motor layout".into());
        }
        let mut executed = keys.to_vec();
        executed.sort();
        executed.dedup();
        if let Some(regulation) = &self.desktop_button_regulation {
            regulation.validate(&executed)?;
        }
        self.executed_keys = executed;
        if let Some(regulation) = &mut self.desktop_direction_regulation {
            regulation.clear_limit();
        }
        Ok(())
    }

    pub fn enable_desktop_direction_regulation(&mut self) -> Result<()> {
        if self.config.keyboard != KeyboardLayout::Full {
            return Err("desktop direction regulation requires the full keyboard".into());
        }
        self.desktop_direction_regulation.get_or_insert_default();
        Ok(())
    }

    pub fn desktop_direction_regulation_enabled(&self) -> bool {
        self.desktop_direction_regulation.is_some()
    }

    pub fn enable_desktop_button_regulation(&mut self) -> Result<()> {
        if !self.desktop_direction_regulation_enabled() {
            return Err("desktop button regulation requires separate direction regulation".into());
        }
        let regulation = self.desktop_button_regulation.unwrap_or_default();
        regulation.validate(&self.executed_keys)?;
        self.desktop_button_regulation = Some(regulation);
        Ok(())
    }

    pub fn desktop_button_regulation_enabled(&self) -> bool {
        self.desktop_button_regulation.is_some()
    }

    pub fn record_desktop_direction_limit(&mut self, key: Key) -> Result<()> {
        self.desktop_direction_regulation
            .as_mut()
            .ok_or("desktop direction regulation is disabled")?
            .record_limit(key, &self.executed_keys)
    }

    /// Return a local inhibitory input to the motor neuron whose executed
    /// desktop direction met the physical travel limit. Other channels still
    /// compete through the ordinary spike readout.
    pub fn record_blocked_desktop_motion(&mut self, key: Key, inhibition: f32) -> Result<()> {
        if !matches!(key, Key::Numpad2 | Key::Numpad4 | Key::Numpad6 | Key::Numpad8)
            || !self.executed_keys.contains(&key)
        {
            return Err("blocked motion requires an executed desktop direction".into());
        }
        if !inhibition.is_finite() || inhibition <= 0.0 {
            return Err("blocked motion inhibition must be positive and finite".into());
        }
        // Use the same short proprioceptive feedback delay as Baby-1.
        self.schedule_motor_input(key, 249, -inhibition)
    }

    fn is_core(&self, id: NeuronId) -> bool {
        // Processing IDs form one fixed contiguous range. Development only
        // changes edges. Avoid two binary searches per edge per frame.
        self.processing
            .first()
            .is_some_and(|first| id.0.wrapping_sub(first.0) < self.processing.len() as u64)
    }

    pub fn core_synapse_count(&self) -> usize {
        self.network()
            .synapses()
            .filter(|synapse| self.is_core(synapse.pre()) && self.is_core(synapse.post()))
            .count()
    }

    fn develop(&mut self) -> Result<TopologyChanges> {
        // Scope topology changes to Processing cells. Growth demand, candidate
        // scoring, utility/pruning decisions and atomic commit all come from NERVA.
        self.pruning.observe(&self.simulation)?;
        let mut plan = DevelopmentPlan::default();
        let now = self.simulation.current_time();
        let mut formation_observations = Vec::new();
        let mut exploratory_targets = std::collections::BTreeMap::new();
        for &target in &self.processing {
            let cell = self.network().neuron(target).expect("processing neuron");
            let demand = nerva::development::IncomingGrowthDrive::from_neuron(cell)?.demand;
            let search = demand > self.formation.growth_threshold;
            let observe = self
                .development_audit
                .as_ref()
                .is_some_and(|audit| audit.targets.contains(&target));
            if !search && !observe {
                continue;
            }
            let nearby = self
                .core_index
                .within(cell.position(), self.formation.candidate_search.radius);
            let post = (self.config.architecture == Architecture::Hippocampal).then(|| {
                self.area_field
                    .at(cell.position())
                    .expect("validated position")
            });
            let (eligible, chosen) = if search {
                let mut candidates = local_candidates_in(
                    self.network(),
                    target,
                    now,
                    &self.formation.candidate_search,
                    &nearby,
                )?;
                candidates.retain(|candidate| self.is_core(candidate.source));
                let eligible = candidates.len();
                let chosen = if let Some(post) = post {
                    let score = |candidate: &nerva::development::Candidate| {
                        candidate.score * self.development_affinity(candidate.source, post)
                    };
                    candidates.into_iter().max_by(|a, b| {
                        score(a)
                            .total_cmp(&score(b))
                            .then_with(|| b.source.cmp(&a.source))
                    })
                } else {
                    candidates.into_iter().next()
                };
                (Some(eligible), chosen)
            } else {
                (None, None)
            };
            let native = chosen.map(|candidate| PlannedFormation {
                target,
                source: candidate.source,
                score: candidate.score,
            });
            let planned = native.or_else(|| {
                if !search {
                    return None;
                }
                let choice = self.exploratory_source(cell, &nearby, now)?;
                let formation = PlannedFormation {
                    target,
                    source: choice.source,
                    score: 0.0,
                };
                exploratory_targets.insert(target, (choice, demand));
                Some(formation)
            });
            if observe {
                formation_observations.push(self.observe_formation(
                    cell,
                    demand,
                    &nearby,
                    post,
                    eligible,
                    planned.as_ref().map(|candidate| candidate.source),
                ));
            }
            if let Some(formation) = planned {
                plan.formations.push(formation);
            }
        }
        self.pruning.populate_plan(&mut plan, &self.simulation)?;
        plan.prunings.retain(|pruning| {
            let synapse = self
                .network()
                .synapse(pruning.synapse_id)
                .expect("pruning candidate");
            self.is_core(synapse.pre()) && self.is_core(synapse.post())
        });
        if !self.development_policy.settings.pruning {
            plan.prunings.clear();
        }
        let decision = self.observe_development(formation_observations, &plan)?;
        let created = if plan.is_empty() {
            Vec::new()
        } else {
            plan.commit(
                &mut self.simulation,
                &self.formation,
                SynapseId(self.next_synapse),
            )?
        };
        if self.config.architecture == Architecture::Hippocampal {
            let mut profiles = Vec::new();
            for formed in &created {
                let mut edge = self.network().synapse(formed.synapse_id).unwrap().clone();
                area::configure_synapse(&mut edge, self.network(), self.area_field)?;
                profiles.push((formed.synapse_id, edge.short_term_config()));
            }
            if !profiles.is_empty() {
                self.simulation.set_short_term_profiles(&profiles)?;
            }
        }
        self.pruning.forget_plan(&plan);
        if let Some(last) = created.last() {
            self.next_synapse = last
                .synapse_id
                .0
                .checked_add(1)
                .ok_or("synapse ID overflow")?;
        }
        if let Some(audit) = &mut self.development_audit {
            audit.last = decision;
        }
        let exploratory = created
            .iter()
            .filter_map(|edge| {
                let (choice, demand) = exploratory_targets.get(&edge.target)?;
                self.development_policy.used.insert(edge.target);
                Some(Exploration {
                    edge: edge.synapse_id.0,
                    time_us: now.0,
                    source_last_us: choice.source_last.map(|time| time.0),
                    target_last_us: choice.target_last.map(|time| time.0),
                    recent_candidates: choice.recent_candidates,
                    drive: *demand,
                    recent_source: choice.recent_source,
                    chosen_evidence: choice.chosen_evidence,
                    recent_evidence: choice.recent_evidence,
                    chosen_observed: choice.chosen_observed,
                    chosen_lagged: choice.chosen_lagged,
                    recent_observed: choice.recent_observed,
                    recent_lagged: choice.recent_lagged,
                })
            })
            .collect();
        Ok(TopologyChanges {
            exploratory,
            formed: created
                .into_iter()
                .map(|synapse| (synapse.synapse_id.0, synapse.source.0, synapse.target.0))
                .collect(),
            pruned: plan
                .prunings
                .iter()
                .map(|pruning| pruning.synapse_id.0)
                .collect(),
        })
    }

    pub fn step(&mut self, frame: &Frame) -> Result<Step> {
        self.step_for(frame, WINDOW_US)
    }

    /// Read the last motor window using independent desktop devices.
    /// The caller records the actually applied key and pointer channels.
    pub fn desktop_keys(&self) -> Vec<Key> {
        match self.desktop_direction_regulation {
            Some(regulation) => self
                .decoder
                .desktop_keys_with_regulation(regulation, self.desktop_button_regulation),
            None => self.decoder.desktop_keys(),
        }
    }

    /// A bounded observation interval, retaining all dynamics and pending events.
    /// Motor decoding retains its 50-ms lookback; shorter phases use Core state.
    pub fn step_for(&mut self, frame: &Frame, duration_us: u64) -> Result<Step> {
        self.step_observed(frame, duration_us, |_| {})
    }

    /// Observe the motor pulses due within a prefix of one held 50-ms frame.
    /// The callback runs before the remaining events are processed. Frame
    /// preparation, action feedback, and final decoding occur once.
    pub fn step_with_motor_prefix(
        &mut self,
        frame: &Frame,
        prefix_us: u64,
        mut on_prefix: impl FnMut(&[MotorPulse], u64),
    ) -> Result<Step> {
        if !(1..WINDOW_US).contains(&prefix_us) {
            return Err("motor prefix must be strictly inside the observation window".into());
        }
        self.step_with_readout(
            frame,
            WINDOW_US,
            |_| {},
            |model| {
                let horizon = model.next_start + (prefix_us - 1);
                model.simulation.run_until(SimTime(horizon))?;
                on_prefix(&model.motor_prefix(horizon)?, horizon);
                Ok(())
            },
        )
    }

    /// Observe the running network at strictly increasing offsets inside one
    /// held frame. Each callback sees all events through start + offset - 1,
    /// before later events run. The sensor, feedback and motor decoder still
    /// advance once for the complete frame. Use the returned step for its end.
    pub fn step_with_network_prefixes(
        &mut self,
        frame: &Frame,
        offsets_us: &[u64],
        mut observe: impl FnMut(&Network, SimTime),
    ) -> Result<Step> {
        if offsets_us.iter().any(|t| !(1..WINDOW_US).contains(t))
            || offsets_us.windows(2).any(|p| p[0] >= p[1])
        {
            return Err("expected increasing offsets inside the observation window".into());
        }
        self.step_with_readout(
            frame,
            WINDOW_US,
            |_| {},
            |model| {
                for &offset in offsets_us {
                    let horizon = SimTime(model.next_start + (offset - 1));
                    model.simulation.run_until(horizon)?;
                    observe(model.network(), horizon);
                }
                Ok(())
            },
        )
    }

    fn motor_prefix(&self, horizon: u64) -> Result<Vec<MotorPulse>> {
        let mut outputs = self.pending_motor.clone();
        for event in self.simulation.event_log() {
            if let ObservationEvent::SpikeEmitted(spike) = event {
                for output in Routing::motor(&self.mapping, spike.neuron_id, spike.time)? {
                    outputs.push(MotorOutput {
                        channel: output.channel,
                        at: output.arrives_at,
                        amplitude: output.amplitude,
                    });
                }
            }
        }
        outputs.retain(|output| output.at <= SimTime(horizon));
        outputs.sort_by_key(|output| (output.at, output.channel));
        Ok(outputs.iter().map(motor_pulse).collect())
    }

    /// The listener sees immutable events after the runtime has finished a
    /// complete interval. It has no return value and cannot mutate this model.
    pub fn step_observed(
        &mut self,
        frame: &Frame,
        duration_us: u64,
        observe: impl FnMut(&ObservationEvent),
    ) -> Result<Step> {
        self.step_with_readout(frame, duration_us, observe, |_| Ok(()))
    }

    fn step_with_readout(
        &mut self,
        frame: &Frame,
        duration_us: u64,
        mut observe: impl FnMut(&ObservationEvent),
        run_prefixes: impl FnOnce(&mut Self) -> Result<()>,
    ) -> Result<Step> {
        if duration_us == 0 || duration_us > WINDOW_US {
            return Err("observation interval must be 1..=50000 us".into());
        }
        let end = self
            .next_start
            .checked_add(duration_us - 1)
            .ok_or("simulation time overflow")?;
        let mut direction_regulation = self.desktop_direction_regulation;
        let mut button_regulation = self.desktop_button_regulation;
        if let Some(regulation) = &mut direction_regulation {
            regulation.advance(&self.executed_keys)?;
        }
        if let Some(regulation) = &mut button_regulation {
            regulation.advance(&self.executed_keys)?;
        }
        if self.config.feedback {
            for key in std::mem::take(&mut self.executed_keys) {
                let index = self
                    .config
                    .keyboard
                    .keys()
                    .iter()
                    .position(|candidate| *candidate == key)
                    .expect("validated action");
                self.simulation.schedule_external_input(
                    SimTime(self.next_start),
                    self.action_copies[index],
                    1.5,
                )?;
            }
        }
        let mut rates = self.encoder.encode(frame)?;
        let mut visual_exposure = self.visual_exposure;
        if let Some(exposure) = &mut visual_exposure {
            exposure.apply(&mut rates, self.encoder.config(), duration_us);
        }
        for rate in &mut rates {
            rate.rate_hz *= self.sensory_gain;
        }
        if rates
            .iter()
            .any(|rate| !rate.rate_hz.is_finite() || rate.rate_hz > 1_000_000.0)
        {
            return Err("normalized sensory rate exceeds NERVA's input bounds".into());
        }

        let mut observation = self.audit.as_mut().map(|collector| {
            collector.begin(
                self.next_start,
                end,
                &rates,
                self.simulation.network(),
                weight_upper_bound(&self.config),
            )
        });
        for rate in rates {
            self.spike_source.push(ReceptorSignal {
                channel: ChannelId(rate.channel),
                at: SimTime(self.next_start),
                value: rate.rate_hz,
            })?;
        }
        let mut spikes = Vec::new();
        self.spike_source.advance_until(SimTime(end), &mut spikes)?;
        let sensory_spikes = spikes.len();
        if let (Some(collector), Some(observation)) = (&self.audit, &mut observation) {
            collector.input(observation, &spikes);
        }
        for spike in spikes {
            let input = Routing::sensory(&self.mapping, self.sensory_root.root().id, spike)?
                .ok_or("unmapped visual channel")?;
            self.simulation.schedule_external_input(
                input.arrives_at,
                input.neuron,
                input.amplitude,
            )?;
        }
        let motor_base = self.motor_neurons[0].0;
        let motor_len = self.motor_neurons.len();
        let motor_index = |id: NeuronId| {
            id.0.checked_sub(motor_base)
                .map(|index| index as usize)
                .filter(|&index| index < motor_len)
        };
        let mut refractory: Vec<_> = self
            .motor_neurons
            .iter()
            .map(|id| self.network().neuron(*id).unwrap().refractory_until().0)
            .collect();
        let mut motor_inputs = vec![MotorInputStats::default(); Key::COUNT];
        let collect_evidence = self.lead_evidence_active();
        if collect_evidence {
            self.simulation.set_dynamics_auditing(true);
        }
        let run_result = (|| -> Result<()> {
            run_prefixes(self)?;
            self.simulation.run_until(SimTime(end))?;
            Ok(())
        })();
        if collect_evidence {
            self.simulation
                .set_dynamics_auditing(self.dynamics_auditing_requested);
        }
        run_result?;
        let mut weight_changes = 0;
        let mut core_counts = vec![0; self.processing.len()];
        let mut core_events = Vec::new();
        let mut feedback_arrivals = 0;
        let mut action_copy_arrivals = 0;
        let mut homeostasis_changes = 0;
        for event in self.simulation.drain_event_log().into_events() {
            observe(&event);
            self.observe_lead_evidence(&event);
            if collect_evidence
                && !self.dynamics_auditing_requested
                && matches!(
                    event,
                    ObservationEvent::NeuronIntegrated { .. }
                        | ObservationEvent::NeuronAdvanced { .. }
                )
            {
                continue;
            }
            if let (Some(collector), Some(observation)) = (&mut self.audit, &mut observation) {
                collector.event(observation, &event, self.simulation.network());
            }
            match event {
                ObservationEvent::SpikeEmitted(spike) => {
                    if let Some(index) = motor_index(spike.neuron_id) {
                        refractory[index] = spike.time.0.saturating_add(
                            self.network()
                                .neuron(spike.neuron_id)
                                .unwrap()
                                .params()
                                .refractory_period_us,
                        );
                    }
                    if self.is_core(spike.neuron_id) {
                        let index = (spike.neuron_id.0 - self.processing[0].0) as usize;
                        core_counts[index] += 1;
                        core_events.push((spike.neuron_id.0, spike.time.0));
                    }
                    for output in Routing::motor(&self.mapping, spike.neuron_id, spike.time)? {
                        self.motor_root.observe(MotorOutput {
                            channel: output.channel,
                            at: output.arrives_at,
                            amplitude: output.amplitude,
                        });
                    }
                }
                ObservationEvent::WeightChanged { .. } => weight_changes += 1,
                ObservationEvent::SynapticArrival {
                    source,
                    target,
                    time,
                    amplitude,
                    ..
                } => {
                    if let Some(index) = motor_index(target) {
                        record_motor_input(
                            &mut motor_inputs
                                [self.config.keyboard.keys()[index].channel() as usize],
                            time.0,
                            amplitude,
                            refractory[index],
                        );
                    }
                    if !self.is_core(target) {
                        continue;
                    }
                    if self
                        .network()
                        .neuron(source)
                        .is_some_and(|neuron| neuron.role() == Some(NeuronRole::Motor))
                    {
                        feedback_arrivals += 1;
                    }
                    if self.action_copies.contains(&source) {
                        action_copy_arrivals += 1;
                    }
                }
                ObservationEvent::ExternalInput {
                    target,
                    time,
                    amplitude,
                } => {
                    if let Some(index) = motor_index(target) {
                        record_motor_input(
                            &mut motor_inputs
                                [self.config.keyboard.keys()[index].channel() as usize],
                            time.0,
                            amplitude,
                            refractory[index],
                        );
                    }
                }
                ObservationEvent::HomeostasisChanged { neuron_id, .. }
                    if self.is_core(neuron_id) =>
                {
                    homeostasis_changes += 1;
                }
                _ => {}
            }
        }
        self.pending_motor.extend(self.motor_root.drain_outputs());
        self.pending_motor
            .sort_by_key(|event| (event.at, event.channel));
        let due = self
            .pending_motor
            .partition_point(|event| event.at <= SimTime(end));
        let outputs: Vec<_> = self.pending_motor.drain(..due).collect();
        let pulses: Vec<_> = outputs.iter().map(motor_pulse).collect();
        let mut motor_counts = vec![0; Key::COUNT];
        for pulse in &pulses {
            motor_counts[pulse.channel as usize] += 1;
        }
        let keys = self.decoder.decode_keys(&pulses, end)?;
        let action = keys.iter().copied().find(|key| !key.is_modifier());
        let development_due = end >= self.next_development_us;
        if development_due {
            self.next_development_us = (end / 100_000)
                .checked_add(1)
                .and_then(|t| t.checked_mul(100_000))
                .ok_or("development clock overflow")?;
        }
        let TopologyChanges {
            formed,
            exploratory,
            pruned,
        } = if self.config.development && development_due {
            self.develop()?
        } else {
            if let Some(audit) = &mut self.development_audit {
                audit.last = None;
            }
            TopologyChanges::default()
        };
        if let (Some(collector), Some(mut observation)) = (&mut self.audit, observation) {
            observation.after = audit::NetworkSummary::read(
                self.simulation.network(),
                weight_upper_bound(&self.config),
            );
            observation.formed = formed.len();
            observation.pruned = pruned.len();
            collector.forget_pruned(&pruned);
            collector.finish(observation);
        }
        let start_us = self.next_start;
        self.next_start = end.checked_add(1).ok_or("simulation time overflow")?;
        self.desktop_direction_regulation = direction_regulation;
        self.desktop_button_regulation = button_regulation;
        self.visual_exposure = visual_exposure;
        if direction_regulation.is_some() {
            self.executed_keys.clear();
        }
        Ok(Step {
            action,
            keys,
            motor_counts,
            motor_events: pulses,
            motor_inputs,
            start_us,
            end_us: end,
            sensory_spikes,
            motor_spikes: outputs.len(),
            weight_changes,
            core_counts,
            core_events,
            feedback_arrivals,
            action_copy_arrivals,
            homeostasis_changes,
            formed,
            exploratory,
            pruned,
            core_synapses: self.core_synapse_count(),
        })
    }
}

fn record_motor_input(
    stats: &mut MotorInputStats,
    time: u64,
    amplitude: f32,
    refractory_until: u64,
) {
    if amplitude > 0.0 {
        stats.positive_arrivals += 1;
        stats.positive_amplitude += f64::from(amplitude);
    }
    if amplitude < 0.0 {
        stats.negative_arrivals += 1;
        stats.negative_amplitude += f64::from(amplitude);
    }
    stats.arrivals_during_refractory += usize::from(amplitude != 0.0 && time < refractory_until);
}
