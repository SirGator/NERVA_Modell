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

#[derive(Clone, Copy, Debug, Deserialize, Eq, PartialEq, Serialize)]
#[serde(rename_all = "snake_case")]
pub(crate) enum Policy {
    NegativeOnAbsence,
    ConfirmOnly,
    ThreeState,
}

#[derive(Clone, Copy)]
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

#[derive(Clone, Copy)]
struct Pending {
    at: SimTime,
    teachers: u8,
}

#[derive(Clone, Copy, Debug, Default, Eq, PartialEq, Serialize)]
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

#[derive(Clone)]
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
