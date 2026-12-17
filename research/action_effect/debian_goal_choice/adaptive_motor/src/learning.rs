use crate::brain::Layout;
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
const FLOOR: f32 = 0.02;
const CAP: f32 = 1.10;

#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
pub(crate) enum Scope {
    #[default]
    Base,
    GlobalObserved,
    TileObserved,
    TileUnqualified,
}

impl Scope {
    pub(crate) fn adds_observers(self) -> bool {
        self != Self::Base
    }

    pub(crate) fn observation_source(self, candidate: usize, layout: Layout) -> usize {
        match self {
            Self::TileObserved | Self::TileUnqualified => {
                layout.observe_tile + layout.feature_tile(candidate)
            }
            Self::Base | Self::GlobalObserved => layout.observe,
        }
    }

    fn requires_observation_history(self) -> bool {
        matches!(self, Self::GlobalObserved | Self::TileObserved)
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
struct Contact {
    context: Option<SimTime>,
    open: Option<Observation>,
    seen_effect: bool,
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

    fn accept_copy(&mut self, time: SimTime, require_history: bool) {
        if self.open.is_none()
            && (!require_history || self.seen_effect)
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
        self.seen_effect = true;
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
    scope: Scope,
    layout: Layout,
}

impl Default for LocalFeedback {
    fn default() -> Self {
        Self::new(Scope::Base, Layout::new(2))
    }
}

impl LocalFeedback {
    pub(crate) fn new(scope: Scope, layout: Layout) -> Self {
        Self {
            contacts: vec![Contact::default(); layout.motor_brake - layout.brake],
            scope,
            layout,
        }
    }

    fn subject(&self, edge: &Synapse) -> Option<(usize, Arrival)> {
        let target = usize::try_from(edge.post().0).ok()?;
        let index = target.checked_sub(self.layout.brake)?;
        if index >= self.contacts.len() {
            return None;
        }
        let source = usize::try_from(edge.pre().0).ok()?;
        let feature = self.layout.tonic + index / self.layout.cohorts;
        let kind = if source == feature && edge.is_plastic() {
            Arrival::Context
        } else if source == self.layout.copy + index % self.layout.cohorts {
            Arrival::Copy
        } else if source == self.scope.observation_source(feature, self.layout) {
            Arrival::Effect
        } else {
            return None;
        };
        Some((index, kind))
    }
}

impl PlasticityRule for LocalFeedback {
    fn accepts(&self, edge: &Synapse, polarity: Polarity) -> bool {
        polarity == Polarity::Excitatory && edge.is_enabled() && self.subject(edge).is_some()
    }

    fn on_pre_arrival(&mut self, edge: &mut Synapse, _: &Neuron, time: SimTime) {
        let Some((index, kind)) = self.subject(edge) else {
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
            Arrival::Copy => contact.accept_copy(time, self.scope.requires_observation_history()),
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
            contact.accept_copy(SimTime(65_000), false);
            contact.accept_effect(SimTime(65_000 + lag));
            assert_eq!(contact.accept_context(SimTime(94_100)), Some(expected));
            assert_eq!(contact.accept_context(SimTime(95_000)), None);
        }
    }

    #[test]
    fn expired_context_and_unmatched_copy_do_not_arm() {
        let mut contact = Contact::default();
        contact.accept_copy(SimTime(1), false);
        assert_eq!(contact.accept_context(SimTime(5)), None);
        contact.accept_copy(SimTime(70_006), false);
        assert_eq!(contact.accept_context(SimTime(94_000)), None);
    }

    #[test]
    fn unobserved_field_cannot_infer_absence() {
        let mut contact = Contact::default();
        contact.accept_context(SimTime(100));
        contact.accept_copy(SimTime(65_000), true);
        assert_eq!(contact.accept_context(SimTime(94_100)), None);
        contact.accept_effect(SimTime(100_000));
        contact.accept_copy(SimTime(140_000), true);
        assert_eq!(contact.accept_context(SimTime(188_100)), Some(STEP));
    }
}
