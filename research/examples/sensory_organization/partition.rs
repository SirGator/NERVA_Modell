//! Isolate recurrent and motor contributions to interference after one common checkpoint.

use crate::{
    Job, Result,
    engine::{Brain, changes, weights},
    intervention::observations,
    layout::{AFFERENTS, CONTACTS, INNER, K},
};
use nerva::{core::SynapseId, primitives::Weight};
use serde::Deserialize;
use serde_json::{Value, json};

const RECURRENT_END: usize = K * INNER;
const MOTOR_START: usize = (K + AFFERENTS) * INNER;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Learning {
    Both,
    Inner,
    Motor,
    Neither,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Plan {
    /// Freeze contacts only after this many complete lessons.
    pub after: usize,
    pub learning: Learning,
    /// Optional probes with old and current weight groups combined.
    pub compare: Vec<usize>,
}

pub struct Checkpoint {
    stored: Vec<f32>,
}

impl Plan {
    pub fn validate(&self, job: &Job) -> Result<()> {
        if self.after == 0
            || self.after >= job.lessons.len()
            || !job.at.contains(&self.after)
            || self.compare.windows(2).any(|s| s[0] >= s[1])
            || self
                .compare
                .iter()
                .any(|&s| s <= self.after || !job.at.contains(&s))
            || job.settings.eye_plastic
            || job.development.is_some()
            || job.intervention.is_some()
        {
            return Err("unavailable checkpoint or conflicting weight intervention".into());
        }
        Ok(())
    }

    fn frozen(&self, i: usize) -> bool {
        if i < RECURRENT_END {
            matches!(self.learning, Learning::Motor | Learning::Neither)
        } else if i >= MOTOR_START {
            matches!(self.learning, Learning::Inner | Learning::Neither)
        } else {
            true
        }
    }

    pub fn start(&self, sim: &mut Brain) -> Result<Checkpoint> {
        if sim.pending_event_count() != 0 {
            return Err("ongoing transmission at split".into());
        }
        let mut ids = Vec::new();
        for i in 0..CONTACTS {
            if self.frozen(i) && !(RECURRENT_END..MOTOR_START).contains(&i) {
                ids.push(SynapseId(i as u64));
            }
        }
        let stored = weights(sim);
        if !ids.is_empty() {
            sim.set_synapses_plastic(&ids, false)?;
        }
        if weights(sim) != stored {
            return Err("changed weights at split".into());
        }
        Ok(Checkpoint { stored })
    }
}

impl Checkpoint {
    pub fn measure(
        &self,
        sim: &Brain,
        step: usize,
        job: &Job,
        plan: &Plan,
        record: &mut Value,
    ) -> Result<()> {
        let current = weights(sim);
        if sim.pending_event_count() != 0
            || current
                .iter()
                .enumerate()
                .any(|(i, &w)| plan.frozen(i) && w != self.stored[i])
        {
            return Err("frozen weights changed or late event after split".into());
        }
        record["since_split"] = json!(changes(&self.stored, sim));
        if !plan.compare.contains(&step) {
            return Ok(());
        }
        let mut fork = sim.diagnostic_fork()?;
        fork.freeze_learning();
        // Physical eye contacts have the same weight in both histories. All probes
        // use the current electrical state, including the complete restoration.
        for (tag, old_inner, old_motor) in [
            ("old_inner", true, false),
            ("old_motor", false, true),
            ("old_both", true, true),
            ("release", false, false),
        ] {
            let desired: Vec<_> = current
                .iter()
                .enumerate()
                .map(|(i, &w)| {
                    if (old_inner && i < RECURRENT_END) || (old_motor && i >= MOTOR_START) {
                        self.stored[i]
                    } else {
                        w
                    }
                })
                .collect();
            let updates = weights(&fork)
                .iter()
                .zip(&desired)
                .enumerate()
                .filter(|(_, (x, y))| x != y)
                .map(|(i, (_, &y))| Ok((SynapseId(i as u64), Weight::new(y)?)))
                .collect::<Result<Vec<_>>>()?;
            fork.set_synapse_weights(&updates)?;
            if weights(&fork) != desired {
                return Err("incomplete restoration".into());
            }
            let replies = json!(observations(&fork, step, job)?);
            if tag == "release" && replies != record["responses"] {
                return Err("probe copies affected the final response".into());
            }
            record["cross"][tag] = replies;
        }
        Ok(())
    }
}
