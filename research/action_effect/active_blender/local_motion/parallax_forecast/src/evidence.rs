use std::collections::BTreeMap;

use nerva::{
    core::{Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    learning::{PlasticityRule, WeightBounds},
};
use serde::{Deserialize, Serialize};

use crate::Result;

const WINDOW_US: u64 = 20_000;
const UP: f32 = 0.030;
const DOWN: f32 = -0.022;
const CANDIDATE_PHASE_US: u64 = 20_200;

#[derive(Clone, Copy, Debug, Deserialize, Eq, PartialEq, Serialize)]
#[serde(rename_all = "snake_case")]
pub(crate) enum Policy {
    NegativeOnAbsence,
    ConfirmOnly,
    ThreeState,
}

#[derive(Clone, Copy, Deserialize, Eq, PartialEq, Serialize)]
enum Role {
    Candidate,
    Teacher(u8),
}

pub(crate) struct Site {
    pub target: NeuronId,
    /// Matching teacher first, followed by the other signed-offset teachers.
    pub teachers: [SynapseId; 4],
    pub candidates: Vec<SynapseId>,
}

#[derive(Clone, Copy, Deserialize, Serialize)]
struct Pending {
    at: SimTime,
    teachers: u8,
}

#[derive(Clone, Copy, Debug, Default, Deserialize, Eq, PartialEq, Serialize)]
pub(crate) struct Counts {
    confirmed: usize,
    contradicted: usize,
    silent: usize,
    conflicting: usize,
    positive_update: usize,
    negative_update: usize,
    neutral_update: usize,
}

impl Counts {
    pub(crate) fn since(self, before: Self) -> Self {
        Self {
            confirmed: self.confirmed - before.confirmed,
            contradicted: self.contradicted - before.contradicted,
            silent: self.silent - before.silent,
            conflicting: self.conflicting - before.conflicting,
            positive_update: self.positive_update - before.positive_update,
            negative_update: self.negative_update - before.negative_update,
            neutral_update: self.neutral_update - before.neutral_update,
        }
    }
}

#[derive(Clone, Deserialize, Serialize)]
pub(crate) struct Rule {
    policy: Policy,
    bounds: WeightBounds,
    contacts: BTreeMap<SynapseId, (NeuronId, Role)>,
    pending: BTreeMap<NeuronId, BTreeMap<SynapseId, Pending>>,
    counts: Counts,
}

impl Rule {
    pub(crate) fn new(policy: Policy, sites: Vec<Site>) -> Result<Self> {
        let mut contacts = BTreeMap::new();
        let mut pending = BTreeMap::new();
        for site in sites {
            if site.candidates.is_empty() || pending.insert(site.target, BTreeMap::new()).is_some()
            {
                return Err("invalid local evidence site".into());
            }
            let roles = site
                .teachers
                .into_iter()
                .enumerate()
                .map(|(i, id)| (id, Role::Teacher(1u8 << i)))
                .chain(site.candidates.into_iter().map(|id| (id, Role::Candidate)));
            for (id, role) in roles {
                if contacts.insert(id, (site.target, role)).is_some() {
                    return Err("local evidence contact belongs to multiple roles".into());
                }
            }
        }
        Ok(Self {
            policy,
            bounds: WeightBounds::new(0., 1.).expect("fixed forecast weight bounds"),
            contacts,
            pending,
            counts: Counts::default(),
        })
    }

    pub(crate) fn counts(&self) -> Counts {
        self.counts
    }

    pub(crate) fn validate_template(&self, template: &Self) -> Result<()> {
        if self.policy != template.policy
            || self.bounds != template.bounds
            || self.contacts != template.contacts
            || !self.pending.keys().eq(template.pending.keys())
        {
            return Err("checkpoint evidence rule differs from the native configuration".into());
        }
        Ok(())
    }

    pub(crate) fn validate_state(
        &self,
        completed: u64,
        latest: SimTime,
        learning: bool,
    ) -> Result<()> {
        for (&target, pending) in &self.pending {
            for (&contact, observation) in pending {
                if !learning
                    || observation.at.0 % crate::graph::WINDOW_US != CANDIDATE_PHASE_US
                    || observation.at > latest
                    || observation.teachers & !0b1111 != 0
                    || self.contacts.get(&contact) != Some(&(target, Role::Candidate))
                {
                    return Err("invalid checkpoint pending local evidence".into());
                }
            }
        }
        let c = self.counts;
        let total =
            c.confirmed as u128 + c.contradicted as u128 + c.silent as u128 + c.conflicting as u128;
        let updates =
            c.positive_update as u128 + c.negative_update as u128 + c.neutral_update as u128;
        let candidates = self
            .contacts
            .values()
            .filter(|(_, role)| *role == Role::Candidate)
            .count();
        let valid_policy = match self.policy {
            Policy::ThreeState => {
                c.positive_update == c.confirmed && c.negative_update == c.contradicted
            }
            Policy::ConfirmOnly | Policy::NegativeOnAbsence => {
                let expected_zero = if self.policy == Policy::ConfirmOnly {
                    c.negative_update
                } else {
                    c.neutral_update
                };
                (c.confirmed as u128..=c.confirmed as u128 + c.conflicting as u128)
                    .contains(&(c.positive_update as u128))
                    && expected_zero == 0
            }
        };
        if total != updates
            || total > u128::from(completed) * candidates as u128
            || (!learning && total != 0)
            || !valid_policy
        {
            return Err("invalid checkpoint local evidence counters".into());
        }
        Ok(())
    }

    fn completed_delta(&mut self, mask: u8) -> f32 {
        let delta = match (self.policy, mask) {
            (Policy::ThreeState, 1) => UP,
            (Policy::ThreeState, mask) if mask.is_power_of_two() => DOWN,
            (Policy::ThreeState, _) => 0.,
            (_, mask) if mask & 1 != 0 => UP,
            (Policy::NegativeOnAbsence, _) => DOWN,
            (Policy::ConfirmOnly, _) => 0.,
        };
        match mask {
            0 => self.counts.silent += 1,
            1 => self.counts.confirmed += 1,
            mask if mask.is_power_of_two() => self.counts.contradicted += 1,
            _ => self.counts.conflicting += 1,
        }
        if delta > 0. {
            self.counts.positive_update += 1;
        } else if delta < 0. {
            self.counts.negative_update += 1;
        } else {
            self.counts.neutral_update += 1;
        }
        delta
    }
}

impl PlasticityRule for Rule {
    fn accepts(&self, edge: &Synapse, _polarity: Polarity) -> bool {
        edge.is_enabled() && self.contacts.contains_key(&edge.id())
    }

    fn on_pre_arrival(&mut self, edge: &mut Synapse, post: &Neuron, time: SimTime) {
        let Some(&(destination, role)) = self.contacts.get(&edge.id()) else {
            return;
        };
        if destination != post.id() {
            return;
        }
        let local = self
            .pending
            .get_mut(&destination)
            .expect("registered local evidence site");
        match role {
            Role::Teacher(bit) => {
                for request in local.values_mut() {
                    if time
                        .duration_since(request.at)
                        .is_some_and(|age| 0 < age && age < WINDOW_US)
                    {
                        request.teachers |= bit;
                    }
                }
            }
            Role::Candidate if edge.is_plastic() => {
                if local.get(&edge.id()).is_some_and(|past| time < past.at) {
                    return;
                }
                let previous = local.insert(
                    edge.id(),
                    Pending {
                        at: time,
                        teachers: 0,
                    },
                );
                if let Some(previous) = previous
                    && time
                        .duration_since(previous.at)
                        .is_some_and(|age| age >= WINDOW_US)
                {
                    let delta = self.completed_delta(previous.teachers);
                    if delta != 0. {
                        edge.set_weight(self.bounds.apply_delta(edge.weight(), delta))
                            .expect("bounded finite local update");
                    }
                }
            }
            Role::Candidate => {
                local.remove(&edge.id());
            }
        }
    }

    fn on_post_spike(&mut self, _cell: &Neuron, _incoming: &mut [Synapse], _at: SimTime) {}

    fn on_learning_disabled(&mut self) {
        for local in self.pending.values_mut() {
            local.clear();
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::graph::{neuron, wire};
    use nerva::{
        config::RuntimeConfig, core::Network, framework::GraphBuilder, math::Position3D,
        primitives::Weight, runtime::ObservationEvent,
    };

    #[test]
    fn checkpoint_rejects_foreign_or_mistimed_evidence_and_inconsistent_counts() -> Result<()> {
        let target = NeuronId(5);
        let candidate = SynapseId(1);
        let template = Rule::new(
            Policy::ThreeState,
            vec![Site {
                target,
                teachers: [SynapseId(2), SynapseId(3), SynapseId(4), SynapseId(5)],
                candidates: vec![candidate],
            }],
        )?;
        let mut rule = template.clone();
        let observed = Pending {
            at: SimTime(CANDIDATE_PHASE_US),
            teachers: 1,
        };
        rule.pending
            .get_mut(&target)
            .unwrap()
            .insert(candidate, observed);
        let boundary = SimTime(crate::graph::WINDOW_US);
        rule.validate_template(&template)?;
        rule.validate_state(1, boundary, true)?;
        assert!(rule.validate_state(1, boundary, false).is_err());

        let local = rule.pending.get_mut(&target).unwrap();
        local.remove(&candidate);
        local.insert(SynapseId(2), observed);
        assert!(rule.validate_state(1, boundary, true).is_err());

        let local = rule.pending.get_mut(&target).unwrap();
        local.clear();
        for invalid in [
            Pending {
                at: SimTime(CANDIDATE_PHASE_US + 1),
                ..observed
            },
            Pending {
                at: SimTime(boundary.0 + CANDIDATE_PHASE_US),
                ..observed
            },
            Pending {
                teachers: 16,
                ..observed
            },
        ] {
            rule.pending
                .get_mut(&target)
                .unwrap()
                .insert(candidate, invalid);
            assert!(rule.validate_state(1, boundary, true).is_err());
        }
        rule.pending
            .get_mut(&target)
            .unwrap()
            .insert(candidate, observed);
        rule.counts.confirmed = 1;
        assert!(rule.validate_state(1, boundary, true).is_err());
        rule.counts.positive_update = 1;
        rule.validate_state(1, boundary, true)?;
        rule.policy = Policy::ConfirmOnly;
        assert!(rule.validate_template(&template).is_err());
        Ok(())
    }

    fn response(
        policy: Policy,
        input: &[(usize, u64)],
        learning: bool,
    ) -> Result<(Weight, Counts)> {
        let mut network = Network::new();
        for _ in 0..6 {
            neuron(&mut network, Position3D::ORIGIN, 1.)?;
        }
        let candidate = wire(&mut network, 0, 5, 0.1, 100, true)?;
        let teachers = [
            wire(&mut network, 1, 5, 0.02, 100, false)?,
            wire(&mut network, 2, 5, 0., 100, false)?,
            wire(&mut network, 3, 5, 0., 100, false)?,
            wire(&mut network, 4, 5, 0., 100, false)?,
        ];
        let rule = Rule::new(
            policy,
            vec![Site {
                target: NeuronId(5),
                teachers,
                candidates: vec![candidate],
            }],
        )?;
        let mut tissue = GraphBuilder::new(network, rule, RuntimeConfig::default(), 5.).build()?;
        tissue.set_learning_enabled(learning);
        for (port, time) in [(0, 100), (0, 21_000)]
            .into_iter()
            .chain(input.iter().copied())
        {
            tissue.schedule_external_input(SimTime(time), NeuronId(port as u64), 1.2)?;
        }
        tissue.run_until(SimTime(22_000))?;
        let delivered = tissue
            .event_log()
            .iter()
            .filter_map(|event| match event {
                ObservationEvent::SynapticArrival {
                    source,
                    target,
                    time,
                    ..
                } if source.0 > 0 => {
                    assert_eq!(*target, NeuronId(5));
                    Some((source.0 as usize, time.0 - 100))
                }
                _ => None,
            })
            .collect::<Vec<_>>();
        assert_eq!(delivered, input);
        assert!(
            !tissue.event_log().iter().any(
                |e| matches!(e, ObservationEvent::SpikeEmitted(s) if s.neuron_id == NeuronId(5))
            )
        );
        Ok((
            tissue.network().synapse(candidate).unwrap().weight(),
            tissue.plasticity_rule().counts(),
        ))
    }

    #[test]
    fn physically_delivered_contacts_distinguish_silence_contradiction_and_conflict() -> Result<()>
    {
        let same = [(1, 1_000)];
        let opponent = [(2, 1_000)];
        let repeat_opponent = [(2, 1_000), (2, 2_500)];
        let conflict = [(1, 1_000), (2, 1_000)];
        let opposing_conflict = [(2, 1_000), (3, 1_000)];
        let at_deadline = [(2, 20_100)];
        let start = Weight::new(0.1)?;
        let bounds = WeightBounds::new(0., 1.).expect("fixed forecast weight bounds");
        let trial = |policy, input: &[(usize, u64)], delta| -> Result<Counts> {
            let (weight, counts) = response(policy, input, true)?;
            assert_eq!(weight, bounds.apply_delta(start, delta));
            Ok(counts)
        };
        assert_eq!(trial(Policy::ThreeState, &same, UP)?.confirmed, 1);
        assert_eq!(trial(Policy::ThreeState, &opponent, DOWN)?.contradicted, 1);
        assert_eq!(
            trial(Policy::ThreeState, &repeat_opponent, DOWN)?.contradicted,
            1
        );
        assert_eq!(trial(Policy::ThreeState, &[], 0.)?.silent, 1);
        assert_eq!(trial(Policy::ThreeState, &conflict, 0.)?.conflicting, 1);
        assert_eq!(
            trial(Policy::ThreeState, &opposing_conflict, 0.)?.conflicting,
            1
        );
        assert_eq!(trial(Policy::ThreeState, &at_deadline, 0.)?.silent, 1);
        assert_eq!(
            trial(Policy::NegativeOnAbsence, &[], DOWN)?.negative_update,
            1
        );
        assert_eq!(
            trial(Policy::NegativeOnAbsence, &conflict, UP)?.positive_update,
            1
        );
        assert_eq!(trial(Policy::ConfirmOnly, &opponent, 0.)?.neutral_update, 1);
        assert_eq!(
            trial(Policy::ConfirmOnly, &conflict, UP)?.positive_update,
            1
        );
        assert_eq!(
            response(Policy::ThreeState, &opponent, false)?,
            (start, Counts::default())
        );
        Ok(())
    }
}
