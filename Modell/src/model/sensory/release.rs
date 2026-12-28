//! Diagnostic release profiles for the projection from the external visual
//! receptors. The framework owns the resources and schedules each release.
use super::super::{Model, Result};
use nerva::core::ShortTermConfig;

impl Model {
    /// Configure only the external receptor-to-core projection on a frozen
    /// branch. Each call initializes the resources of these contacts, so call
    /// once at the intended intervention, never at the start of every frame.
    /// Action copies (also Sensory cells) lie outside the visual channel IDs.
    /// Existing in-flight arrivals keep their original amplitudes.
    pub fn diagnostic_visual_release(&mut self, profile: Option<ShortTermConfig>) -> Result<usize> {
        if self.config.learning || self.config.development || self.config.homeostasis {
            return Err("visual release intervention requires frozen native learning rules".into());
        }
        let count = self.sensor_config().channels() as u64;
        let changes: Vec<_> = self
            .network()
            .synapses()
            .filter(|s| s.pre().0 < count && self.is_core(s.post()))
            .map(|s| (s.id(), profile))
            .collect();
        if changes.is_empty() {
            return Err("no receptor-to-core projection".into());
        }
        self.simulation.set_short_term_profiles(&changes)?;
        Ok(changes.len())
    }
}
