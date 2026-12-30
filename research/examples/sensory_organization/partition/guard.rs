//! Choose motor contacts using their own recent weight changes; never inspect a cue,
//! teacher identity or probe. Control permutations preserve recipient and source sign.

use super::{MOTOR_START, Result};
use crate::layout::{CONTACTS, Draw, MOTOR_IN, OUTPUT};
use serde::Deserialize;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Kind {
    Increased,
    Decreased,
    Changed,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Guard {
    /// Compare to the weight after this many complete experiences.
    pub since: usize,
    kind: Kind,
    #[serde(default)]
    minimum: f32,
    #[serde(default)]
    randomize: bool,
}

impl Guard {
    pub fn valid(&self, after: usize) -> bool {
        self.since < after && (0.0..=1.0).contains(&self.minimum)
    }

    pub fn select(&self, seed: u64, older: &[f32], now: &[f32]) -> Result<Vec<usize>> {
        if older.len() != CONTACTS || now.len() != CONTACTS {
            return Err("missing weight history".into());
        }
        let mut rng = Draw(seed ^ 0x455b_209b);
        let mut selected = Vec::new();
        // motor_inputs() puts the 48 excitatory positions before the 12 inhibitory ones.
        for cell in 0..OUTPUT {
            let first = MOTOR_START + cell * MOTOR_IN;
            let split = first + 4 * MOTOR_IN / 5;
            for slots in [first..split, split..first + MOTOR_IN] {
                let mut ids: Vec<_> = slots
                    .clone()
                    .filter(|&i| {
                        let delta = now[i] - older[i];
                        match self.kind {
                            Kind::Increased => delta > self.minimum,
                            Kind::Decreased => -delta > self.minimum,
                            Kind::Changed => delta.abs() > self.minimum,
                        }
                    })
                    .collect();
                if self.randomize {
                    let mut pool: Vec<_> = slots.collect();
                    rng.shuffle(&mut pool);
                    let n = ids.len();
                    ids.copy_from_slice(&pool[..n]);
                    ids.sort_unstable();
                }
                selected.extend(ids);
            }
        }
        Ok(selected)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn local_change_is_signed_and_quota_is_matched() -> Result<()> {
        let first = vec![0.4; CONTACTS];
        let mut now = first.clone();
        let changed = [
            MOTOR_START,
            MOTOR_START + 3,
            MOTOR_START + 49,
            MOTOR_START + 63,
            CONTACTS - 1,
        ];
        for i in changed {
            now[i] = 0.7;
        }
        now[MOTOR_START + 40] = 0.1;
        now[MOTOR_START - 1] = 0.1;
        let mut g = Guard {
            since: 10,
            kind: Kind::Increased,
            minimum: 0.1,
            randomize: false,
        };
        assert_eq!(g.select(1, &first, &now)?, changed);
        g.randomize = true;
        let random = g.select(1, &first, &now)?;
        let group = |&i: &usize| ((i - MOTOR_START) / 60, (i - MOTOR_START) % 60 >= 48);
        assert_ne!(random, changed);
        assert_eq!(
            random.iter().map(group).collect::<Vec<_>>(),
            changed.iter().map(group).collect::<Vec<_>>()
        );
        g.randomize = false;
        g.kind = Kind::Decreased;
        assert_eq!(g.select(1, &first, &now)?, [MOTOR_START + 40]);
        g.kind = Kind::Changed;
        assert_eq!(g.select(1, &first, &now)?.len(), 6);
        assert!(g.select(1, &[], &now).is_err());
        Ok(())
    }
}
