//! The live model receives construction settings, full frames, motor copies
//! and optional physical pointer-limit feedback.
use nerva::{learning::PlasticityScale, math::Position3D};
use nerva_qemu::{Result, keyboard::Key};
use nerva_vm::model::{
    Architecture, KeyboardLayout, LearningRule, Model, ModelConfig, SensorConfig, SensorMode,
    hemispheres::Hemispheres,
};
use serde::Deserialize;
use std::path::PathBuf;

// Same local time constant as scenarios/hippocampal/contingency/live_rate.
pub const RATE_TAU_US: f32 = 2_000_000.;

pub fn octant(p: Position3D) -> u8 {
    1 + u8::from(p.x >= 0.) + 2 * u8::from(p.y >= 0.) + 4 * u8::from(p.z >= 0.)
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Settings {
    pub seed: u64,
    pub cells: usize,
    pub resolution: usize,
    pub rgb: bool,
    pub coding: String,
    pub keyboard: String,
    pub plastic: bool,
    pub feedback: bool,
    pub fanout: usize,
    pub architecture: String,
    #[serde(default)]
    pub hemispheres: Option<Hemispheres>,
    #[serde(default)]
    pub fixed_topology: bool,
    #[serde(default)]
    pub pair_stdp: bool,
    /// Existing activity-driven local field, selected only at construction.
    #[serde(default)]
    pub neuromodulation: bool,
    #[serde(default)]
    pub rate_correction: bool,
    #[serde(default)]
    pub motor_plasticity: Option<PlasticityScale>,
    #[serde(default)]
    pub motor_metaplasticity: bool,
    #[serde(default)]
    pub distributed: bool,
    #[serde(default)]
    pub motor_scale: Option<f32>,
    #[serde(default)]
    pub verify: bool,
    #[serde(default)]
    pub split_desktop_motor: bool,
    #[serde(default)]
    pub desktop_direction_regulation: bool,
    #[serde(default)]
    pub desktop_button_regulation: bool,
    #[serde(default)]
    pub visual_exposure: bool,
    #[serde(default)]
    pub blocked_motion_inhibition: Option<f32>,
    #[serde(default)]
    pub bare: bool,
}

impl Settings {
    pub fn build(&self) -> Result<Model> {
        let config = ModelConfig {
            seed: self.seed,
            processing_neurons: self.cells,
            distributed_io: self.distributed,
            motor_weight_scale: self
                .motor_scale
                .unwrap_or(ModelConfig::default().motor_weight_scale),
            core_fanout: self.fanout,
            neuromodulation: self.neuromodulation,
            learning: self.plastic,
            development: self.plastic && !self.fixed_topology,
            homeostasis: self.plastic,
            feedback: self.feedback,
            keyboard: match self.keyboard.as_str() {
                "navigation" => KeyboardLayout::Navigation,
                "full" => KeyboardLayout::Full,
                "ad" => KeyboardLayout::Ad,
                "wasd" => KeyboardLayout::Wasd,
                _ => return Err("unknown keyboard".into()),
            },
            architecture: match self.architecture.as_str() {
                "cortical" => Architecture::Cortical,
                "hippocampal" => Architecture::Hippocampal,
                _ => return Err("unknown architecture".into()),
            },
            ..ModelConfig::default()
        };
        let sensor = SensorConfig {
            resolution: self.resolution,
            mode: if self.rgb {
                SensorMode::Rgb
            } else {
                SensorMode::Pixels
            },
            coding: self.coding.parse()?,
            ..SensorConfig::default()
        };
        if (self.motor_metaplasticity || self.motor_plasticity.is_some())
            && !self.pair_stdp
            && (self.neuromodulation || config.architecture == Architecture::Hippocampal)
        {
            return Err("motor plasticity policies require pair STDP".into());
        }
        let learning = match (self.motor_metaplasticity, self.motor_plasticity) {
            (true, Some(_)) => return Err("select fixed or adaptive motor plasticity".into()),
            (true, None) => LearningRule::PairStdpWithMotorMetaplasticity,
            (false, Some(scale)) => LearningRule::PairStdpWithMotorPlasticity(scale),
            (false, None) if self.pair_stdp => LearningRule::PairStdp,
            (false, None) => LearningRule::Automatic,
        };
        let mut model = match &self.hemispheres {
            Some(layout) => Model::with_hemispheres(config, sensor, learning, layout)?,
            None => Model::with_sensor_and_learning(config, sensor, learning)?,
        };
        if self.desktop_direction_regulation {
            if !self.split_desktop_motor {
                return Err(
                    "desktop direction regulation requires separate desktop motor groups".into(),
                );
            }
            model.enable_desktop_direction_regulation()?;
        }
        if self.desktop_button_regulation {
            model.enable_desktop_button_regulation()?;
        }
        if self.visual_exposure {
            model.enable_visual_exposure()?;
        }
        if self.rate_correction {
            if model
                .diagnostic_learning_rule()
                .three_factor_config()
                .is_some()
            {
                return Err("local pair correction requires pair STDP".into());
            }
            let enabled = model.plasticity();
            model.freeze()?;
            model.diagnostic_pair_rate_correction(Some(RATE_TAU_US))?;
            model.set_plasticity(enabled)?;
        }
        Ok(model)
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Input {
    pub frame: PathBuf,
    pub feedback: Vec<String>,
    #[serde(default)]
    pub blocked_motion: Option<String>,
}

impl Input {
    pub fn apply_feedback(&self, model: &mut Model, inhibition: Option<f32>) -> Result<()> {
        let executed = feedback(&self.feedback)?;
        let regulated = model.desktop_direction_regulation_enabled();
        let blocked = if let Some(code) = &self.blocked_motion {
            if !regulated && inhibition.is_none() {
                return Err("blocked motion input is unavailable in this run".into());
            }
            Some(feedback(std::slice::from_ref(code))?[0])
        } else {
            None
        };
        model.record_executed_keys(&executed)?;
        if let Some(key) = blocked {
            if regulated {
                model.record_desktop_direction_limit(key)?;
            }
            if let Some(strength) = inhibition {
                model.record_blocked_desktop_motion(key, strength)?;
            }
        }
        Ok(())
    }
}

pub fn feedback(codes: &[String]) -> Result<Vec<Key>> {
    codes
        .iter()
        .map(|code| {
            Key::ALL
                .iter()
                .copied()
                .find(|k| k.qcode() == code)
                .ok_or_else(|| "invalid executed key".into())
        })
        .collect()
}
