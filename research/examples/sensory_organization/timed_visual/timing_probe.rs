//! Evaluate contact placement only on a settled diagnostic fork. No new
//! connections are made and no contact values are supplied by the caller.
use super::{Brain, Result, Study, SynapseId, learned, onset};
use nerva::primitives::Weight;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub(super) enum Plan {
    Unchanged,
    RotateInput,
    RotateInner,
    RotateBoth,
    MeanInput,
    MeanInner,
    MeanBoth,
    Global,
    ResetInput,
    ResetInner,
}

fn mean(values: &[f32]) -> f32 {
    (values.iter().map(|&x| f64::from(x)).sum::<f64>() / values.len() as f64) as f32
}

impl Plan {
    fn transform(self, values: &mut [f32], seed: u64, bank: usize, initial: f32) {
        use Plan::*;
        match (self, bank) {
            (Unchanged, _)
            | (RotateInput | MeanInput | ResetInput, 1)
            | (RotateInner | MeanInner | ResetInner, 0) => (),
            (RotateInput | RotateInner | RotateBoth, _) => {
                for (i, row) in values
                    .as_chunks_mut::<{ onset::K }>()
                    .0
                    .iter_mut()
                    .enumerate()
                {
                    let period = onset::K - 1;
                    let by = 1 + ((seed % period as u64) as usize + 3 * i + bank) % period;
                    row.rotate_left(by);
                }
            }
            (MeanInput | MeanInner | MeanBoth, _) => {
                for row in values.as_chunks_mut::<{ onset::K }>().0 {
                    let value = mean(row);
                    row.fill(value);
                }
            }
            (Global, _) => values.fill(mean(values)),
            (ResetInput | ResetInner, _) => values.fill(initial),
        }
    }

    pub(super) fn test_copy(
        self,
        study: &Study,
        original: &Brain,
        step: usize,
    ) -> Result<(Brain, Value)> {
        let cfg = study
            .timed_visual
            .clock
            .as_ref()
            .and_then(|c| c.onset.as_ref())
            .filter(|s| s.paired_relay)
            .ok_or("timing probe needs paired inhibitory relays")?;
        if study.probes.is_empty()
            || study.exchange.is_some()
            || study.threshold_probes.is_some()
            || study.retrieval.is_some()
            || original.pending_event_count() != 0
        {
            return Err("timing probe requires a settled network and no other intervention".into());
        }
        let mut sim = original.diagnostic_fork()?;
        let ranges = onset::banks(&sim).ok_or("missing timing contacts")?;
        let mut expected = learned(original)?;
        let mut edits = Vec::new();
        let mut changed = [0usize; 2];
        for (bank, range) in ranges.into_iter().enumerate() {
            let group = &mut expected[3 + bank];
            if group.len() != onset::N * onset::K || range.len() != group.len() {
                return Err("wrong number of timing contacts".into());
            }
            let initial = [cfg.drive, cfg.recurrent][bank];
            self.transform(group, study.seed, bank, initial);
            for (id, &w) in range.zip(group.iter()) {
                let key = SynapseId(id as u64);
                let old = original.network().synapse(key).ok_or("missing contact")?;
                if old.weight().get() != w {
                    changed[bank] += 1;
                    edits.push((key, Weight::new(w)?));
                }
            }
        }
        if !edits.is_empty() {
            sim.set_synapse_weights(&edits)?;
        }
        sim.freeze_learning();
        // Confirm every changed and unchanged weight, including all fixed
        // projections outside the two contiguous terminal contact arrays.
        let mut pending = edits.iter().peekable();
        for edge in original.network().synapses() {
            let value = if pending.peek().is_some_and(|(id, _)| *id == edge.id()) {
                pending.next().unwrap().1.get()
            } else {
                edge.weight().get()
            };
            let actual = sim
                .network()
                .synapse(edge.id())
                .ok_or("missing forked contact")?;
            if value.to_bits() != actual.weight().get().to_bits() {
                return Err("unexpected change outside the selected timing contacts".into());
            }
        }
        if pending.next().is_some()
            || sim.network().synapse_count() != original.network().synapse_count()
            || sim.current_time() != original.current_time()
            || sim.pending_event_count() != 0
            || learned(&sim)? != expected
        {
            return Err("invalid timing probe copy".into());
        }
        Ok((
            sim,
            json!({"plan":self,"step":step,"changed":changed,"weights":&expected[3..]}),
        ))
    }
}
