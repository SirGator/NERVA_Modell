//! Optional fixed symbolic channels on the existing recurrent tissue.
//! The caller owns vocabulary order. Its ID lists can be rebound after a
//! checkpoint, so legacy sensory checkpoints keep their original format.
use super::{Model, NeuronId, Result, SimTime, WINDOW_US};
use nerva::ports::TokenPorts;

impl Model {
    /// Choose core cells once, independently of the current stimulus.
    /// No visual receptor, action copy or keyboard effector is overwritten.
    pub fn bind_token_ports(
        &self,
        inputs: Vec<NeuronId>,
        outputs: Vec<NeuronId>,
    ) -> Result<TokenPorts> {
        if inputs.iter().chain(&outputs).any(|&id| !self.is_core(id)) {
            return Err("token identities must be processing cells".into());
        }
        Ok(TokenPorts::new(self.network(), inputs, outputs)?)
    }

    /// Enqueue one token stimulus relative to the next observation. This
    /// does not advance the simulation. The same scheduler also accepts the
    /// visual and action-copy events, including in shorter subintervals.
    pub fn schedule_token(
        &mut self,
        ports: &TokenPorts,
        token: usize,
        offset_us: u64,
        amplitude: f32,
    ) -> Result<()> {
        let (target, drive) = ports.drive(token, amplitude)?;
        if !self.is_core(target) || drive <= 0. || offset_us >= WINDOW_US {
            return Err("expected positive token drive in the next core window".into());
        }
        let time = self
            .next_start
            .checked_add(offset_us)
            .ok_or("token time overflow")?;
        self.simulation
            .schedule_external_input(SimTime(time), target, drive)?;
        Ok(())
    }

    /// Passive observations of the dedicated output cells in vocabulary
    /// order. No decoding rules, learned external weights or time advance.
    pub fn token_activities(&self, ports: &TokenPorts) -> Result<Vec<f32>> {
        if ports.outputs().iter().any(|&id| !self.is_core(id)) {
            return Err("token outputs must be processing cells".into());
        }
        // The event queue can stop short of the end of a silent window.
        Ok(ports.spike_traces(self.network(), SimTime(self.next_start - 1))?)
    }
}
