//! Reciprocal tests between two frozen histories of the same visual model.
//! Evaluate both sides at the end of the completed frame before copying
//! transient variables. No trace, learned parameter or contact is imported.

use super::super::{Model, ModelKind, Result, SimTime};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CellTransfer {
    /// Control for advancing lazily integrated cells to a common time.
    Aligned,
    CoreVoltage,
    Burst,
    Adaptation,
    ThresholdAdaptation,
    /// All short-lived currents (including rebound) and threshold adaptation.
    Intrinsic,
    Core,
    MotorVoltage,
    CoreAndMotor,
}

impl Model {
    fn check_cell_pair(&self, source: &Self) -> Result<()> {
        let c = &self.config;
        if c.kind != ModelKind::Recurrent
            || c.learning
            || c.homeostasis
            || c.development
            || c.neuromodulation
            || c.feedback
            || *c != source.config
            || self.next_start != source.next_start
            || self.next_start == 1
            || self.sensor_config() != source.sensor_config()
            || self.sensory_gain != source.sensory_gain
            || self.processing != source.processing
            || self.motor_neurons != source.motor_neurons
        {
            return Err("cell transfer requires two matched, isolated frozen histories".into());
        }
        if [self, source]
            .into_iter()
            .any(|m| m.simulation.pending_event_count() != 0 || !m.pending_motor.is_empty())
        {
            return Err("cell transfer requires an empty event queue".into());
        }
        // Learning traces can differ between these histories. Every physical
        // contact, weight and short-term configuration must match.
        let (a, b) = (self.network(), source.network());
        if a.neuron_count() != b.neuron_count()
            || a.synapse_count() != b.synapse_count()
            || !a.synapses().zip(b.synapses()).all(|(x, y)| {
                x.id() == y.id()
                    && x.pre() == y.pre()
                    && x.post() == y.post()
                    && x.weight() == y.weight()
                    && x.delay_us() == y.delay_us()
                    && x.short_term_config() == y.short_term_config()
                    && x.is_enabled() == y.is_enabled()
                    && x.is_plastic() == y.is_plastic()
            })
            || !a.neurons().zip(b.neurons()).all(|(x, y)| {
                x.id() == y.id()
                    && x.role() == y.role()
                    && x.position() == y.position()
                    && x.polarity() == y.polarity()
                    && x.params() == y.params()
                    && x.base_threshold() == y.base_threshold()
                    && x.intrinsic_current() == y.intrinsic_current()
                    && x.modulation() == y.modulation()
            })
        {
            return Err("cell transfer requires identical projections and cell parameters".into());
        }
        Ok(())
    }

    /// Return a fork with only the selected short-lived values taken from
    /// homologous cells of the donor. Both parent histories stay untouched.
    /// The caller should always run the Aligned condition for comparison.
    pub fn diagnostic_cell_fork(&self, donor: &Self, part: CellTransfer) -> Result<Self> {
        use CellTransfer::*;
        self.check_cell_pair(donor)?;
        let at = SimTime(self.next_start - 1);
        let mut copy = self.diagnostic_fork()?;
        let currents = self
            .processing
            .iter()
            .chain(&self.motor_neurons)
            .map(|&id| {
                let cell = self.network().neuron(id).ok_or("missing comparison cell")?;
                Ok((id, cell.intrinsic_current()))
            })
            .collect::<Result<Vec<_>>>()?;
        // Closing the window also advances each named cell under its existing
        // drive and refreshes the schedule at the correct time after silence.
        copy.simulation.apply_intrinsic_currents(at, &currents)?;
        for (i, &(id, _)) in currents.iter().enumerate() {
            let from = donor.network().neuron(id).ok_or("missing donor cell")?;
            let mut other = from.clone();
            other.advance_to(at)?;
            let source = other.numerical_state();
            let original = copy.network().neuron(id).unwrap().numerical_state();
            if source.refractory_until > at || original.refractory_until > at {
                return Err("cell transfer requires a pause beyond the refractory period".into());
            }
            let mut state = original;
            if i < self.processing.len() {
                let intrinsic = matches!(part, Intrinsic | Core | CoreAndMotor);
                if matches!(part, CoreVoltage | Core | CoreAndMotor) {
                    state.membrane_potential = source.membrane_potential;
                }
                if intrinsic || part == Burst {
                    state.burst_drive = source.burst_drive;
                }
                if intrinsic || part == Adaptation {
                    state.adaptation_drive = source.adaptation_drive;
                }
                if intrinsic || part == ThresholdAdaptation {
                    state.threshold_adaptation = source.threshold_adaptation;
                }
                if intrinsic {
                    state.rebound_drive = source.rebound_drive;
                }
            } else if matches!(part, MotorVoltage | CoreAndMotor) {
                state.membrane_potential = source.membrane_potential;
            }
            if state != original {
                copy.simulation
                    .update_neuron(id, |cell| cell.apply_numerical_state(state))?;
            }
        }
        Ok(copy)
    }
}
