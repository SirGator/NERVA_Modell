//! Multiple sensory responses can independently acquire a connection
//! to the same motor impulse. No view, key identity or count of distinct
//! renderings is assigned to a recruited cell by the experimenter.
use nerva::development::{Burst, CoincidencePool};
use nerva::learning::SuccessorContact;
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

#[derive(Serialize, Deserialize)]
pub struct Effects {
    field: CoincidencePool,
    links: BTreeMap<usize, BTreeMap<usize, SuccessorContact>>,
}

impl Default for Effects {
    fn default() -> Self {
        Self {
            field: CoincidencePool::new(128),
            links: BTreeMap::new(),
        }
    }
}

impl Effects {
    pub fn learn(
        &mut self,
        port: usize,
        sensation: &Burst,
        threshold: f64,
        compete: bool,
        early: bool,
    ) {
        let inhibit = |cell| {
            compete
                && self.links.get(&cell).is_some_and(|links| {
                    links.iter().any(|(&other, c)| {
                        other != port && (c.confirmed() || (early && c.count() > 0))
                    })
                })
        };
        if let Some(cell) = self
            .field
            .onset_inhibited(sensation, threshold, true, inhibit)
        {
            self.links
                .entry(cell)
                .or_default()
                .entry(port)
                .or_default()
                .update(true, true);
        }
    }

    fn unique_port(&self, cell: usize) -> Option<usize> {
        let mut keys = self
            .links
            .get(&cell)?
            .iter()
            .filter(|(_, c)| c.confirmed())
            .map(|(&port, _)| port);
        let first = keys.next()?;
        keys.next().is_none().then_some(first)
    }

    pub fn agreement(&self, port: usize, input: &Burst, compete: bool) -> f64 {
        // During recall there is no delivered motor copy. Competition is
        // purely sensory. The intention is compared only after it resolves.
        if compete
            && self
                .field
                .winner(input, 0.)
                .and_then(|i| self.unique_port(i))
                != Some(port)
        {
            return 0.;
        }
        self.field
            .response(input)
            .into_iter()
            .enumerate()
            .filter_map(|(i, v)| (self.unique_port(i) == Some(port)).then_some(v))
            .fold(0., f64::max)
    }

    pub fn inverse(&self, reversed: &Burst, threshold: f64) -> Option<usize> {
        self.unique_port(self.field.winner(reversed, threshold)?)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn two_views_share_a_port_but_ambiguous_evidence_is_silent() {
        let mut effects = Effects::default();
        let a = Burst::from([(1, 10)]);
        let b = Burst::from([(2, 10)]);
        for input in [&a, &b] {
            effects.learn(7, input, 0.9, false, false);
            assert_eq!(effects.inverse(input, 0.9), None);
            effects.learn(7, input, 0.9, false, false);
        }
        assert_eq!(effects.agreement(7, &a, false), 1.);
        assert_eq!(effects.inverse(&b, 0.9), Some(7));
        for _ in 0..2 {
            effects.learn(8, &a, 0.9, false, false);
        }
        assert_eq!(effects.inverse(&a, 0.9), None);
        assert_eq!(effects.agreement(7, &b, false), 1.);
    }

    #[test]
    fn competition_distinguishes_nearby_effects_but_cannot_resolve_identical_inputs() {
        let mut field = Effects::default();
        let a = Burst::from([(0, 100), (1, 5)]);
        let b = Burst::from([(0, 100), (2, 5)]);
        for (port, burst) in [(7, &a), (8, &b)] {
            for _ in 0..2 {
                field.learn(port, burst, 0.995, true, false);
            }
        }
        assert!(field.agreement(7, &b, false) > 0.995);
        assert!(field.agreement(7, &a, true) > 0.995);
        assert_eq!(field.agreement(7, &b, true), 0.);
        for _ in 0..2 {
            field.learn(9, &a, 0.995, true, false);
        }
        assert_eq!(field.inverse(&a, 0.995), None);
    }

    #[test]
    fn interleaving_distinguishes_early_from_confirmed_inhibition() {
        let a = Burst::from([(0, 100), (1, 5)]);
        let b = Burst::from([(0, 100), (2, 5)]);
        for early in [false, true] {
            let mut field = Effects::default();
            for _ in 0..2 {
                field.learn(7, &a, 0.995, true, early);
                field.learn(8, &b, 0.995, true, early);
            }
            assert_eq!(field.inverse(&b, 0.995), early.then_some(8));
        }
    }
}
