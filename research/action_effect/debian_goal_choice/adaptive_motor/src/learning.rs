use crate::{Result, brain::Layout};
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
const STRONG_DEPRESS: f32 = 0.40;
const RESERVE_CAP: u8 = 3;
const RESERVE_LIFETIME: u64 = 750_000;
const FLOOR: f32 = 0.02;
const CAP: f32 = 1.10;

#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub(crate) enum EffectProtection {
    #[default]
    Standard,
    StrongDepression,
    LocalReserve,
}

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
    reserve: EffectReserve,
}

#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
struct Observation {
    copied: SimTime,
    effect: Option<SimTime>,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
struct EffectReserve {
    last_effect: Option<SimTime>,
    credits: u8,
}

impl EffectReserve {
    fn expire(&mut self, time: SimTime) {
        let age = self
            .last_effect
            .and_then(|effect| time.duration_since(effect));
        if age.is_none_or(|age| age >= RESERVE_LIFETIME) {
            *self = Self::default();
        }
    }

    fn remember(&mut self, effect: SimTime) {
        self.expire(effect);
        self.last_effect = Some(effect);
        self.credits = (self.credits + 1).min(RESERVE_CAP);
    }

    fn spend(&mut self, copied: SimTime) -> bool {
        self.expire(copied);
        let Some(remaining) = self.credits.checked_sub(1) else {
            return false;
        };
        self.credits = remaining;
        true
    }
}

enum Arrival {
    Context,
    Copy,
    Effect,
}

impl Contact {
    fn accept_context(&mut self, time: SimTime, protection: EffectProtection) -> Option<f32> {
        self.context = Some(time);
        let open = self.open?;
        if time.duration_since(open.copied)? < DEADLINE {
            return None;
        }
        self.open = None;
        if let Some(effect) = open.effect {
            return Some(match protection {
                EffectProtection::Standard => -STEP,
                EffectProtection::StrongDepression => -STRONG_DEPRESS,
                EffectProtection::LocalReserve => {
                    self.reserve.remember(effect);
                    -STEP
                }
            });
        }
        if protection == EffectProtection::LocalReserve && self.reserve.spend(open.copied) {
            return None;
        }
        Some(STEP)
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
                effect: None,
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
            open.effect.get_or_insert(time);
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
    protection: EffectProtection,
}

impl Default for LocalFeedback {
    fn default() -> Self {
        Self::new(Scope::Base, Layout::new(2), EffectProtection::Standard)
    }
}

impl LocalFeedback {
    pub(crate) fn new(scope: Scope, layout: Layout, protection: EffectProtection) -> Self {
        Self {
            contacts: vec![Contact::default(); layout.motor_brake - layout.brake],
            scope,
            layout,
            protection,
        }
    }

    pub(crate) fn validate_checkpoint(
        &self,
        time: SimTime,
        learning: bool,
        copy_enabled: bool,
        layout: Layout,
        scope: Scope,
        protection: EffectProtection,
    ) -> Result<()> {
        if self.layout != layout
            || self.scope != scope
            || self.protection != protection
            || self.contacts.len() != layout.motor_brake - layout.brake
        {
            return Err("checkpoint local rule differs from the native template".into());
        }
        for contact in &self.contacts {
            if !learning && *contact != Contact::default()
                || contact.context.is_some_and(|context| context > time)
                || contact.reserve.credits > RESERVE_CAP
                || contact.reserve.credits > 0 && contact.reserve.last_effect.is_none()
                || contact.reserve.last_effect.is_some_and(|last| last > time)
                || protection != EffectProtection::LocalReserve
                    && contact.reserve != EffectReserve::default()
            {
                return Err("checkpoint has invalid local context or reserve evidence".into());
            }
            if let Some(open) = contact.open {
                if !copy_enabled
                    || contact.context.is_none()
                    || open.copied >= time
                    || open.effect.is_some_and(|effect| {
                        effect > time
                            || effect
                                .duration_since(open.copied)
                                .is_none_or(|age| age <= EARLY_GUARD || age >= DEADLINE)
                    })
                {
                    return Err("checkpoint has invalid local motor evidence".into());
                }
            }
        }
        Ok(())
    }

    pub(crate) fn accepts_saved_weight(&self, source: &Synapse, loaded: &Synapse) -> bool {
        if source.is_enabled() && matches!(self.subject(source), Some((_, Arrival::Context))) {
            (FLOOR..=CAP).contains(&loaded.weight().get())
        } else {
            loaded.weight() == source.weight()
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
                if let Some(delta) = contact.accept_context(time, self.protection) {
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
    use nerva::{
        config::NeuronConfig,
        core::{NeuronId, SynapseId},
        math::Position3D,
    };

    use EffectProtection::{LocalReserve, Standard, StrongDepression};

    #[test]
    fn context_without_copy_never_learns() {
        let mut contact = Contact::default();
        assert_eq!(contact.accept_context(SimTime(100), Standard), None);
        contact.accept_effect(SimTime(3_000));
        assert_eq!(contact.accept_context(SimTime(94_100), Standard), None);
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
            contact.accept_context(SimTime(100), Standard);
            contact.accept_copy(SimTime(65_000), false);
            contact.accept_effect(SimTime(65_000 + lag));
            assert_eq!(
                contact.accept_context(SimTime(94_100), Standard),
                Some(expected)
            );
            assert_eq!(contact.accept_context(SimTime(95_000), Standard), None);
        }
    }

    #[test]
    fn expired_context_and_unmatched_copy_do_not_arm() {
        let mut contact = Contact::default();
        contact.accept_copy(SimTime(1), false);
        assert_eq!(contact.accept_context(SimTime(5), Standard), None);
        contact.accept_copy(SimTime(70_006), false);
        assert_eq!(contact.accept_context(SimTime(94_000), Standard), None);
    }

    #[test]
    fn unobserved_field_cannot_infer_absence() {
        let mut contact = Contact::default();
        contact.accept_context(SimTime(100), Standard);
        contact.accept_copy(SimTime(65_000), true);
        assert_eq!(contact.accept_context(SimTime(94_100), Standard), None);
        contact.accept_effect(SimTime(100_000));
        contact.accept_copy(SimTime(140_000), true);
        assert_eq!(
            contact.accept_context(SimTime(188_100), Standard),
            Some(STEP)
        );
    }

    fn experience(
        contact: &mut Contact,
        protection: EffectProtection,
        start: u64,
        delivered: bool,
    ) -> Option<f32> {
        assert_eq!(
            contact.accept_context(SimTime(start + 100), protection),
            None
        );
        contact.accept_copy(SimTime(start + 65_000), false);
        if delivered {
            contact.accept_effect(SimTime(start + 68_500));
            contact.accept_effect(SimTime(start + 68_900));
        }
        assert_eq!(
            contact.accept_context(SimTime(start + 76_999), protection),
            None
        );
        contact.accept_context(SimTime(start + 94_100), protection)
    }

    #[test]
    fn confirmations_and_misses_update_only_their_own_contact() {
        let mut confirmed = Contact::default();
        let mut ineffective = Contact::default();
        for n in 0..5 {
            assert_eq!(
                experience(&mut confirmed, LocalReserve, n * 94_000, true),
                Some(-STEP)
            );
            assert_eq!(
                experience(&mut ineffective, LocalReserve, n * 94_000, false),
                Some(STEP)
            );
        }
        assert_eq!(confirmed.reserve.credits, 3);
        assert_eq!(confirmed.reserve.last_effect, Some(SimTime(444_500)));
        assert_eq!(ineffective.reserve, EffectReserve::default());
        for (offset, expected) in [(5, None), (6, None), (7, None), (8, Some(STEP))] {
            assert_eq!(
                experience(&mut confirmed, LocalReserve, offset * 94_000, false),
                expected
            );
        }
        assert_eq!(
            experience(&mut confirmed, LocalReserve, 9 * 94_000, true),
            Some(-STEP)
        );
        assert_eq!(confirmed.reserve.credits, 1);
        assert_eq!(
            experience(&mut confirmed, LocalReserve, 10 * 94_000, false),
            None
        );
    }

    #[test]
    fn reserve_expires_at_the_exact_age_and_uses_the_copied_time() {
        for (age, expected) in [(749_999, None), (750_000, Some(STEP))] {
            let mut contact = Contact::default();
            experience(&mut contact, LocalReserve, 0, true);
            let next_copy = 68_500 + age;
            assert_eq!(
                experience(&mut contact, LocalReserve, next_copy - 65_000, false),
                expected
            );
        }
        let mut contact = Contact::default();
        experience(&mut contact, LocalReserve, 0, true);
        experience(&mut contact, LocalReserve, 750_000, true);
        assert_eq!(contact.reserve.credits, 1);
        assert_eq!(contact.reserve.last_effect, Some(SimTime(818_500)));
    }

    #[test]
    fn unrelated_early_and_late_effects_cannot_fill_the_reserve() {
        let mut contact = Contact::default();
        contact.accept_effect(SimTime(10));
        contact.accept_context(SimTime(100), LocalReserve);
        contact.accept_copy(SimTime(65_000), false);
        for time in [65_000, 67_000, 77_000, 90_000] {
            contact.accept_effect(SimTime(time));
        }
        assert_eq!(
            contact.accept_context(SimTime(94_100), LocalReserve),
            Some(STEP)
        );
        assert_eq!(contact.reserve, EffectReserve::default());
        assert_eq!(contact.accept_context(SimTime(94_101), LocalReserve), None);
    }

    #[test]
    fn enhanced_depression_has_the_same_miss_step() {
        let mut contact = Contact::default();
        assert_eq!(
            experience(&mut contact, StrongDepression, 0, true),
            Some(-0.40)
        );
        assert_eq!(
            experience(&mut contact, StrongDepression, 94_000, false),
            Some(STEP)
        );
        assert_eq!(contact.reserve, EffectReserve::default());
    }

    #[test]
    fn repeated_native_arrivals_bound_weights_across_reversal() {
        let layout = Layout::new(4);
        let post = NeuronId((layout.brake + 3) as u64);
        let neuron = Neuron::new(
            post,
            Position3D::new(0., 0., 0.),
            Polarity::Excitatory,
            None,
            NeuronConfig::default(),
            SimTime::ZERO,
        )
        .unwrap();
        for protection in [Standard, StrongDepression, LocalReserve] {
            let mut rule = LocalFeedback::new(Scope::Base, layout, protection);
            let edge = |source, weight, plastic| {
                Synapse::new(
                    SynapseId(source as u64),
                    NeuronId(source as u64),
                    post,
                    Weight::new(weight).unwrap(),
                    1,
                    plastic,
                )
                .unwrap()
            };
            let mut context = edge(layout.tonic, 0.04, true);
            let mut copy = edge(layout.copy + 3, 0.0008, false);
            let mut effect = edge(layout.observe, 0.0008, false);
            for block in 0..36 {
                let start = block * 96_000;
                let delivered = (12..24).contains(&block);
                rule.on_pre_arrival(&mut context, &neuron, SimTime(start + 100));
                rule.on_pre_arrival(&mut copy, &neuron, SimTime(start + 65_000));
                if delivered {
                    rule.on_pre_arrival(&mut effect, &neuron, SimTime(start + 68_500));
                }
                rule.on_pre_arrival(&mut context, &neuron, SimTime(start + 94_100));
                let weight = context.weight().get();
                assert!(
                    (FLOOR..=CAP).contains(&weight),
                    "{protection:?} block {block}"
                );
                match block {
                    11 | 35 => assert_eq!(weight, CAP),
                    23 => assert_eq!(weight, FLOOR),
                    _ => {}
                }
            }
            rule.on_learning_disabled();
            assert!(
                rule.contacts
                    .iter()
                    .all(|contact| *contact == Contact::default())
            );
            assert_eq!(context.weight().get(), CAP);
        }
    }
}
