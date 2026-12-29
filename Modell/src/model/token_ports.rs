//! Optional fixed symbolic channels on the existing recurrent tissue.
//! The caller owns vocabulary order. Its ID lists can be rebound after a
//! checkpoint, so legacy sensory checkpoints keep their original format.
use super::{Model, NeuronId, Result, SimTime, SynapseId, WINDOW_US, Weight, weight_upper_bound};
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
        self.schedule_core_pulse(target, offset_us, drive)
    }

    /// Enqueue an experimental current on one processing cell through the
    /// same scheduler as the fixed symbol ports, without rebinding a port.
    pub fn schedule_core_pulse(
        &mut self,
        target: NeuronId,
        offset_us: u64,
        drive: f32,
    ) -> Result<()> {
        if !self.is_core(target) || !drive.is_finite() || drive <= 0. || offset_us >= WINDOW_US {
            return Err("expected positive drive in the next core window".into());
        }
        let time = self
            .next_start
            .checked_add(offset_us)
            .ok_or("core pulse time overflow")?;
        self.simulation
            .schedule_external_input(SimTime(time), target, drive)?;
        Ok(())
    }

    /// For an experiment on previously formed processing contacts. This is
    /// an explicit intervention that resets only the listed release states.
    /// The simulation validates the whole batch before committing it.
    pub fn diagnostic_contact_release(
        &mut self,
        changes: &[(SynapseId, Option<nerva::core::ShortTermConfig>)],
    ) -> Result<()> {
        if self.config.learning || self.config.development || self.config.homeostasis {
            return Err(
                "contact release intervention requires frozen native learning rules".into(),
            );
        }
        for &(id, _) in changes {
            let edge = self
                .network()
                .synapse(id)
                .ok_or("unknown processing contact")?;
            if !self.is_core(edge.pre()) || !self.is_core(edge.post()) {
                return Err("expected processing contacts".into());
            }
        }
        Ok(self.simulation.set_short_term_profiles(changes)?)
    }

    /// Assign a whole window of weight proposals in one framework transaction.
    /// Only plain processing contacts without accumulated learning carry are
    /// eligible. A travelling arrival keeps its emission-time amplitude.
    pub fn diagnostic_contact_weights(&mut self, weights: &[(SynapseId, Weight)]) -> Result<()> {
        if self.config.learning || self.config.development || self.config.homeostasis {
            return Err("contact update requires frozen native learning rules".into());
        }
        let limit = weight_upper_bound(&self.config);
        for &(id, w) in weights {
            let edge = self
                .network()
                .synapse(id)
                .ok_or("unknown processing contact")?;
            if !self.is_core(edge.pre())
                || !self.is_core(edge.post())
                || edge.learning_weight_residual() != 0.
                || edge.recruitment_support_since().is_some()
                || w.get() > limit
            {
                return Err("expected ordinary core contacts within model bounds".into());
            }
        }
        Ok(self.simulation.set_synapse_weights(weights)?)
    }

    /// Apply intrinsic currents at the completed observation boundary.
    /// Units are potential per simulated second, before membrane integration.
    pub fn diagnostic_output_currents(
        &mut self,
        ports: &TokenPorts,
        currents: &[f32],
    ) -> Result<()> {
        if self.config.learning
            || self.config.development
            || self.config.homeostasis
            || currents.len() != ports.outputs().len()
            || ports.outputs().iter().any(|&id| !self.is_core(id))
        {
            return Err("expected one current per output in a frozen model".into());
        }
        let changes: Vec<_> = ports
            .outputs()
            .iter()
            .copied()
            .zip(currents.iter().copied())
            .collect();
        Ok(self
            .simulation
            .apply_intrinsic_currents(SimTime(self.next_start - 1), &changes)?)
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
