//! Offline causal intervention. A second network experiences the exact
//! same visual history, with independently supplied motor demonstrations.
//! A single settled boundary can copy projections between matching cells.
//! No projection is read from disk or supplied by the experimenter.
use super::{Brain, Files, Result, Study, SynapseId, graph, learned, regulator};
use nerva::primitives::Weight;
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Plan {
    pub effects: Vec<Option<usize>>,
    pub gate: bool,
    pub motor: bool,
    pub prediction: bool,
}

impl Plan {
    pub(super) fn prepare(&self, study: &Study, files: &Files) -> Result<Brain> {
        if self.effects.is_empty()
            || self.effects.len() > study.lessons.len()
            || !(self.gate || self.motor || self.prediction)
            || files.save.is_some()
            || files.load.is_some()
            || study.timed_visual.regulator.is_none()
        {
            return Err("exchange needs two fresh regulated networks and a nonempty prefix".into());
        }
        graph::build(study.seed, &study.timed_visual)
    }

    pub(super) fn apply(&self, recipient: &mut Brain, donor: &Brain) -> Result<Value> {
        if recipient.pending_event_count() != 0 || donor.pending_event_count() != 0 {
            return Err("exchange during a transmission".into());
        }
        let before = learned(recipient)?;
        let source = learned(donor)?;
        let mut edits = Vec::new();
        let mut changed = [0usize; 3];
        let selected = [self.gate, self.motor, self.prediction];
        for (i, group) in [graph::QUESTION, graph::RESPONSE, regulator::WEIGHTS]
            .into_iter()
            .enumerate()
        {
            if selected[i] {
                for (j, id) in group.enumerate() {
                    if before[i][j] != source[i][j] {
                        changed[i] += 1;
                        edits.push((SynapseId(id as u64), Weight::new(source[i][j])?));
                    }
                }
            }
        }
        recipient.set_synapse_weights(&edits)?;
        let actual = learned(recipient)?;
        for (i, weights) in actual.iter().enumerate() {
            let expected = if selected.get(i) == Some(&true) {
                &source[i]
            } else {
                &before[i]
            };
            if weights != expected {
                return Err("unexpected exchange of contact weights".into());
            }
        }
        Ok(
            json!({"step":self.effects.len(),"selected":selected,"changed":changed,
            "before":before,"source":source}),
        )
    }
}
