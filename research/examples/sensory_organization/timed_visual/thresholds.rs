//! Test a settled network with a common additive threshold shift per
//! region. Each condition starts from the same unmodified learned state.

use super::{Brain, CELLS, GATE, NeuronId, Probe, Result, Study, Trace, test_panel};
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Shift {
    gate: f32,
    prediction: f32,
}

#[derive(Serialize)]
pub(super) struct Measurement {
    shift: Shift,
    step: usize,
    levels: Vec<f32>,
    unchanged_contacts: usize,
    tests: Vec<Trace>,
}

pub(super) fn validate(shifts: &[Shift], study: &Study) -> Result<()> {
    if shifts.is_empty()
        || study.probes.is_empty()
        || study.timed_visual.regulator.is_none()
        || study.retrieval.is_some()
        || study.exchange.is_some()
        || shifts
            .iter()
            .any(|s| !s.gate.is_finite() || !s.prediction.is_finite())
    {
        return Err(
            "threshold tests need a regulated network, finite shifts and no weight intervention"
                .into(),
        );
    }
    Ok(())
}

impl Shift {
    pub(super) fn measure(
        self,
        ref_sim: &Brain,
        step: usize,
        probes: &[Probe],
    ) -> Result<Measurement> {
        let mut sim = ref_sim.diagnostic_fork()?;
        sim.freeze_learning();
        let mut levels = Vec::with_capacity(64);
        for (start, delta) in [(GATE, self.gate), (CELLS, self.prediction)] {
            for i in start..start + 32 {
                let id = NeuronId(i as u64);
                let old = ref_sim
                    .network()
                    .neuron(id)
                    .ok_or("missing visual neuron")?
                    .base_threshold();
                let new = old + delta;
                sim.update_neuron(id, |n| n.set_threshold(new))?;
                let value = sim
                    .network()
                    .neuron(id)
                    .ok_or("missing updated neuron")?
                    .base_threshold();
                if value != new {
                    return Err("threshold assignment failed".into());
                }
                levels.push(value);
            }
        }
        let contacts = sim.network().synapse_count();
        if sim.pending_event_count() != 0
            || sim.current_time() != ref_sim.current_time()
            || !sim
                .network()
                .synapses()
                .map(|e| (e.id(), e.weight().get().to_bits()))
                .eq(ref_sim
                    .network()
                    .synapses()
                    .map(|e| (e.id(), e.weight().get().to_bits())))
        {
            return Err("threshold measurement disturbed the learned state".into());
        }
        Ok(Measurement {
            shift: self,
            step,
            levels,
            unchanged_contacts: contacts,
            tests: test_panel(&sim, step, probes)?,
        })
    }
}
