use crate::brain::{BRAKE, BRAKE_COUNT, COPY, OBSERVE, TONIC};
use nerva::{
    core::{Neuron, Polarity, SimTime, Synapse},
    learning::PlasticityRule,
    primitives::Weight,
};
use serde::{Deserialize, Serialize};

const MAX_CONTEXT_AGE: u64 = 70_000;
const EARLY_GUARD: u64 = 2_000;
const DEADLINE: u64 = 12_000;
const STEP: f32 = 0.20;
pub(crate) const FLOOR: f32 = 0.02;
pub(crate) const CAP: f32 = 1.10;

#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
struct Contact {
    context: Option<SimTime>,
    open: Option<Observation>,
}

#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
struct Observation {
    copied: SimTime,
    saw_effect: bool,
}

enum Arrival {
    Context,
    Copy,
    Effect,
}

impl Contact {
    fn accept_context(&mut self, time: SimTime) -> Option<f32> {
        self.context = Some(time);
        let open = self.open?;
        if time.duration_since(open.copied)? < DEADLINE {
            return None;
        }
        self.open = None;
        Some(if open.saw_effect { -STEP } else { STEP })
    }

    fn accept_copy(&mut self, time: SimTime) {
        if self.open.is_none()
            && self.context.is_some_and(|earlier| {
                time.duration_since(earlier)
                    .is_some_and(|age| (1..=MAX_CONTEXT_AGE).contains(&age))
            })
        {
            self.open = Some(Observation {
                copied: time,
                saw_effect: false,
            });
        }
    }

    fn accept_effect(&mut self, time: SimTime) {
        if let Some(open) = &mut self.open
            && time
                .duration_since(open.copied)
                .is_some_and(|age| EARLY_GUARD < age && age < DEADLINE)
        {
            open.saw_effect = true;
        }
    }
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub(crate) struct LocalFeedback {
    // Each entry belongs to a postsynaptic brake cell.  A cell sees only
    // arrivals on its own three afferents.  Group votes are never consulted.
    contacts: Vec<Contact>,
}

#[derive(Serialize)]
pub(crate) struct PendingEvidence {
    contexts: usize,
    open: usize,
    saw_effect: usize,
}

impl LocalFeedback {
    pub(crate) fn checkpoint_evidence(
        &self,
        time: SimTime,
        learning: bool,
        copy_enabled: bool,
    ) -> crate::Result<PendingEvidence> {
        if self.contacts.len() != BRAKE_COUNT {
            return Err("checkpoint local-contact count differs from the native rule".into());
        }
        let mut evidence = PendingEvidence {
            contexts: 0,
            open: 0,
            saw_effect: 0,
        };
        for contact in &self.contacts {
            if !learning && *contact != Contact::default()
                || contact.context.is_some_and(|context| context > time)
            {
                return Err("checkpoint has invalid local context evidence".into());
            }
            evidence.contexts += usize::from(contact.context.is_some());
            if let Some(open) = contact.open {
                if !copy_enabled || contact.context.is_none() || open.copied >= time {
                    return Err("checkpoint has invalid pending motor evidence".into());
                }
                evidence.open += 1;
                evidence.saw_effect += usize::from(open.saw_effect);
            }
        }
        Ok(evidence)
    }
}

impl Default for LocalFeedback {
    fn default() -> Self {
        Self {
            contacts: vec![Contact::default(); BRAKE_COUNT],
        }
    }
}

fn subject(edge: &Synapse) -> Option<(usize, Arrival)> {
    let target = usize::try_from(edge.post().0).ok()?;
    let index = target.checked_sub(BRAKE)?;
    if index >= BRAKE_COUNT {
        return None;
    }
    let source = usize::try_from(edge.pre().0).ok()?;
    let kind = if source == TONIC + index / 2 && edge.is_plastic() {
        Arrival::Context
    } else if source == COPY + index % 2 {
        Arrival::Copy
    } else if source == OBSERVE {
        Arrival::Effect
    } else {
        return None;
    };
    Some((index, kind))
}

pub(crate) fn is_adaptive_contact(edge: &Synapse) -> bool {
    matches!(subject(edge), Some((_, Arrival::Context)))
}

impl PlasticityRule for LocalFeedback {
    fn accepts(&self, edge: &Synapse, polarity: Polarity) -> bool {
        polarity == Polarity::Excitatory && edge.is_enabled() && subject(edge).is_some()
    }

    fn on_pre_arrival(&mut self, edge: &mut Synapse, _: &Neuron, time: SimTime) {
        let Some((index, kind)) = subject(edge) else {
            return;
        };
        let contact = &mut self.contacts[index];
        match kind {
            Arrival::Context => {
                if let Some(delta) = contact.accept_context(time) {
                    let updated = (edge.weight().get() + delta).clamp(FLOOR, CAP);
                    edge.set_weight(Weight::new(updated).expect("bounded finite weight"))
                        .expect("a bounded local weight is valid");
                }
            }
            Arrival::Copy => contact.accept_copy(time),
            Arrival::Effect => contact.accept_effect(time),
        }
    }

    fn on_post_spike(&mut self, _: &Neuron, _: &mut [Synapse], _: SimTime) {}

    fn on_learning_disabled(&mut self) {
        self.contacts.fill(Contact::default());
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn context_without_copy_never_learns() {
        let mut contact = Contact::default();
        assert_eq!(contact.accept_context(SimTime(100)), None);
        contact.accept_effect(SimTime(3_000));
        assert_eq!(contact.accept_context(SimTime(94_100)), None);
    }

    #[test]
    fn physical_observation_is_strictly_inside_armed_interval() {
        for (lag, expected) in [
            (2_000, STEP),
            (2_001, -STEP),
            (11_999, -STEP),
            (12_000, STEP),
        ] {
            let mut contact = Contact::default();
            contact.accept_context(SimTime(100));
            contact.accept_copy(SimTime(65_000));
            contact.accept_effect(SimTime(65_000 + lag));
            assert_eq!(contact.accept_context(SimTime(94_100)), Some(expected));
            assert_eq!(contact.accept_context(SimTime(95_000)), None);
        }
    }

    #[test]
    fn expired_context_and_unmatched_copy_do_not_arm() {
        let mut contact = Contact::default();
        contact.accept_copy(SimTime(1));
        assert_eq!(contact.accept_context(SimTime(5)), None);
        contact.accept_copy(SimTime(70_006));
        assert_eq!(contact.accept_context(SimTime(94_000)), None);
    }
}
