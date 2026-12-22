//! Finite-window spike counting with optional first-spike tie breaking.

use crate::{Result, keyboard::Key, signals::MotorPulse};
use std::collections::VecDeque;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum AdRule {
    Count,
    CountThenFirstSpike,
    RandomTie,
}

/// Pure A/D rule for controlled comparisons. Randomness is
/// supplied by the experiment and only used for nonempty ties; silence stays idle.
pub fn decode_ad(
    pulses: &[MotorPulse],
    start_us: u64,
    end_us: u64,
    rule: AdRule,
    draw: u64,
) -> Result<Option<Key>> {
    if start_us > end_us {
        return Err("invalid A/D observation window".into());
    }
    let mut counts = [0usize; 2];
    let mut first = [None; 2];
    for pulse in pulses {
        let index = match Key::from_channel(pulse.channel) {
            Some(Key::A) => 0,
            Some(Key::D) => 1,
            _ => return Err("A/D decoder received another key".into()),
        };
        if pulse.at_us < start_us
            || pulse.at_us > end_us
            || !pulse.amplitude.is_finite()
            || pulse.amplitude <= 0.0
        {
            return Err("invalid A/D motor pulse".into());
        }
        counts[index] += 1;
        first[index] = Some(first[index].map_or(pulse.at_us, |old: u64| old.min(pulse.at_us)));
    }
    if counts[0] > counts[1] {
        return Ok(Some(Key::A));
    }
    if counts[1] > counts[0] {
        return Ok(Some(Key::D));
    }
    if counts[0] == 0 {
        return Ok(None);
    }
    Ok(match rule {
        AdRule::Count => None,
        AdRule::RandomTie => Some(if draw.is_multiple_of(2) {
            Key::A
        } else {
            Key::D
        }),
        AdRule::CountThenFirstSpike => match first[0].cmp(&first[1]) {
            std::cmp::Ordering::Less => Some(Key::A),
            std::cmp::Ordering::Greater => Some(Key::D),
            _ => None,
        },
    })
}

#[derive(Clone, Debug)]
#[cfg_attr(feature = "checkpoint", derive(serde::Serialize, serde::Deserialize))]
pub struct MotorDecoder {
    window_us: u64,
    minimum_spikes: usize,
    events: VecDeque<MotorPulse>,
    last_horizon: Option<u64>,
    timing_ties: bool,
}

const SPIKE_SCORE: i128 = 16;
const ACTION_USE_COST: u8 = 3;
const LOAD_CAP: u8 = 32;

fn advance_load<const N: usize>(load: &mut [u8; N], action: Option<(usize, u8)>) {
    if let Some((index, cost)) = action {
        load[index] = (load[index] + cost).min(LOAD_CAP);
    }
    *load = load.map(|value| value.saturating_sub(1));
}

/// Local use and travel-limit penalties for the four desktop directions.
/// One spike is worth sixteen score units. No position enters the readout.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
#[cfg_attr(feature = "checkpoint", derive(serde::Serialize, serde::Deserialize))]
pub struct DesktopDirectionRegulation {
    load: [u8; 4],
    blocked: Option<Key>,
}

impl DesktopDirectionRegulation {
    pub fn record_limit(&mut self, key: Key, executed: &[Key]) -> Result<()> {
        if direction_index(key).is_none() || !executed.contains(&key) {
            return Err("blocked motion requires an executed desktop direction".into());
        }
        self.blocked = Some(key);
        Ok(())
    }

    pub fn clear_limit(&mut self) {
        self.blocked = None;
    }

    pub fn advance(&mut self, executed: &[Key]) -> Result<()> {
        self.validate(executed)?;
        let action = executed.iter().find_map(|&key| {
            let cost = ACTION_USE_COST + if self.blocked == Some(key) { 6 } else { 0 };
            direction_index(key).map(|index| (index, cost))
        });
        advance_load(&mut self.load, action);
        self.blocked = None;
        Ok(())
    }

    pub fn validate(&self, executed: &[Key]) -> Result<()> {
        if self.load.iter().any(|&value| value >= LOAD_CAP)
            || executed
                .iter()
                .filter(|&&key| direction_index(key).is_some())
                .count()
                > 1
            || self
                .blocked
                .is_some_and(|key| direction_index(key).is_none() || !executed.contains(&key))
        {
            return Err("invalid desktop direction regulation state".into());
        }
        Ok(())
    }
}

/// Local use penalties for the two mouse buttons and two wheel directions.
/// Only actions reported by the host accumulate load.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
#[cfg_attr(feature = "checkpoint", derive(serde::Serialize, serde::Deserialize))]
pub struct DesktopButtonRegulation {
    load: [u8; 4],
}

impl DesktopButtonRegulation {
    pub fn advance(&mut self, executed: &[Key]) -> Result<()> {
        self.validate(executed)?;
        let action = executed
            .iter()
            .find_map(|&key| button_index(key))
            .map(|index| (index, ACTION_USE_COST));
        advance_load(&mut self.load, action);
        Ok(())
    }

    pub fn validate(&self, executed: &[Key]) -> Result<()> {
        if self.load.iter().any(|&value| value >= LOAD_CAP)
            || executed
                .iter()
                .filter(|&&key| button_index(key).is_some())
                .count()
                > 1
        {
            return Err("invalid desktop button regulation state".into());
        }
        Ok(())
    }
}
impl MotorDecoder {
    pub fn new(window_us: u64, minimum_spikes: usize) -> Result<Self> {
        if window_us == 0 || minimum_spikes == 0 {
            return Err("motor window and spike threshold must be positive".into());
        }
        Ok(Self {
            window_us,
            minimum_spikes,
            events: VecDeque::new(),
            last_horizon: None,
            timing_ties: false,
        })
    }

    /// Resolve nonempty count ties using a unique earliest first pulse.
    /// Exact first-pulse ties still abstain; modifiers keep their own channels.
    pub fn with_timing_ties(mut self, enabled: bool) -> Self {
        self.timing_ties = enabled;
        self
    }

    fn winner(&self, counts: &[usize; Key::COUNT], include: impl Fn(Key) -> bool) -> Option<Key> {
        self.ranked_winner(counts, include, |key| counts[key as usize] as i128)
    }

    fn ranked_winner(
        &self,
        counts: &[usize; Key::COUNT],
        include: impl Fn(Key) -> bool,
        score: impl Fn(Key) -> i128,
    ) -> Option<Key> {
        let has_spikes = |key| include(key) && counts[key as usize] > 0;
        let candidates = || Key::ALL.iter().copied().filter(|&key| has_spikes(key));
        let maximum = candidates().map(&score).max()?;
        let eligible = |key| has_spikes(key) && score(key) == maximum;
        let mut leaders = candidates().filter(|&key| eligible(key));
        let first = leaders.next()?;
        if leaders.next().is_none() {
            return Some(first);
        }
        if !self.timing_ties {
            return None;
        }
        let first = self
            .events
            .iter()
            .filter(|pulse| Key::from_channel(pulse.channel).is_some_and(&eligible))
            .map(|pulse| pulse.at_us)
            .min()?;
        let mut keys = Key::ALL.iter().copied().filter(|&key| {
            eligible(key)
                && self
                    .events
                    .iter()
                    .any(|pulse| pulse.channel == key.channel() && pulse.at_us == first)
        });
        let key = keys.next()?;
        if keys.next().is_some() {
            None
        } else {
            Some(key)
        }
    }

    /// Events must be complete, ordered, and newer than the preceding horizon.
    /// The counting interval is `(until - window, until]`.
    pub fn decode(&mut self, outputs: &[MotorPulse], until_us: u64) -> Result<Option<Key>> {
        let counts = self.count(outputs, until_us)?;
        Ok(self.winner(&counts, |_| true))
    }

    /// One ordinary key plus independently active modifiers. Ordinary-key ties
    /// use the configured rule; silence also releases all modifiers.
    pub fn decode_keys(&mut self, outputs: &[MotorPulse], until_us: u64) -> Result<Vec<Key>> {
        let counts = self.count(outputs, until_us)?;
        let mut keys = modifiers(&counts);
        if let Some(key) = self.winner(&counts, |key| !key.is_modifier()) {
            keys.push(key);
        }
        Ok(keys)
    }

    /// Read the last window as separate keyboard and mouse controls. The desktop
    /// device maps designated keypad channels to mouse events.
    pub fn desktop_keys(&self) -> Vec<Key> {
        let counts = self.retained_counts();
        let mut keys = modifiers(&counts);
        keys.extend(self.winner(&counts, |key| !key.is_modifier() && !desktop_pointer(key)));
        keys.extend(self.winner(&counts, desktop_pointer));
        keys
    }

    /// Directions compete with each other. Clicks and wheel events keep a
    /// separate competition and follow the direction on the physical device.
    pub fn regulated_desktop_keys(&self, regulation: DesktopDirectionRegulation) -> Vec<Key> {
        self.desktop_keys_with_regulation(regulation, None)
    }

    /// Also apply local use penalties within the click and wheel group when enabled.
    pub fn desktop_keys_with_regulation(
        &self,
        direction: DesktopDirectionRegulation,
        buttons: Option<DesktopButtonRegulation>,
    ) -> Vec<Key> {
        let counts = self.retained_counts();
        let mut keys = modifiers(&counts);
        keys.extend(self.winner(&counts, |key| !key.is_modifier() && !desktop_pointer(key)));
        keys.extend(self.ranked_winner(
            &counts,
            |key| direction_index(key).is_some(),
            |key| {
                let penalty = direction_index(key).map_or(0, |index| direction.load[index]);
                SPIKE_SCORE * counts[key as usize] as i128 - i128::from(penalty)
            },
        ));
        keys.extend(self.ranked_winner(
            &counts,
            |key| button_index(key).is_some(),
            |key| {
                let penalty = buttons.and_then(|b| button_index(key).map(|index| b.load[index]));
                SPIKE_SCORE * counts[key as usize] as i128 - i128::from(penalty.unwrap_or(0))
            },
        ));
        keys
    }

    fn count(&mut self, outputs: &[MotorPulse], until_us: u64) -> Result<[usize; Key::COUNT]> {
        let until = until_us;
        if self.last_horizon.is_some_and(|last| until < last) {
            return Err("motor horizon went backwards".into());
        }
        let mut last_event = self.last_horizon;
        for event in outputs {
            if event.channel >= Key::ALL.len() as u64
                || !event.amplitude.is_finite()
                || event.amplitude <= 0.0
                || event.at_us > until
                || self.last_horizon.is_some_and(|last| event.at_us <= last)
                || last_event.is_some_and(|last| event.at_us < last)
            {
                return Err("invalid or out-of-order motor output".into());
            }
            last_event = Some(event.at_us);
        }
        self.events.extend(outputs.iter().copied());
        if let Some(cutoff) = until.checked_sub(self.window_us) {
            while self
                .events
                .front()
                .is_some_and(|event| event.at_us <= cutoff)
            {
                self.events.pop_front();
            }
        }
        self.last_horizon = Some(until);
        Ok(self.retained_counts())
    }

    fn retained_counts(&self) -> [usize; Key::COUNT] {
        let mut counts = [0usize; Key::COUNT];
        for event in &self.events {
            counts[event.channel as usize] += 1;
        }
        for count in &mut counts {
            if *count < self.minimum_spikes {
                *count = 0;
            }
        }
        counts
    }
}

fn modifiers(counts: &[usize; Key::COUNT]) -> Vec<Key> {
    Key::ALL
        .iter()
        .copied()
        .filter(|key| key.is_modifier() && counts[*key as usize] > 0)
        .collect()
}

fn desktop_pointer(key: Key) -> bool {
    direction_index(key).is_some() || button_index(key).is_some()
}

fn direction_index(key: Key) -> Option<usize> {
    match key {
        Key::Numpad2 => Some(0),
        Key::Numpad4 => Some(1),
        Key::Numpad6 => Some(2),
        Key::Numpad8 => Some(3),
        _ => None,
    }
}

fn button_index(key: Key) -> Option<usize> {
    match key {
        Key::Numpad1 => Some(0),
        Key::Numpad5 => Some(1),
        Key::Numpad7 => Some(2),
        Key::NumpadDecimal => Some(3),
        _ => None,
    }
}

/// Stable German ISO-105 channels; the original W/A/S/D/Space retain IDs 0–4.
pub fn key_channel(key: Key) -> u64 {
    key.channel()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn regulated_direction_can_alternate_without_suppressing_the_wheel() -> Result<()> {
        let mut decoder = MotorDecoder::new(50, 1)?.with_timing_ties(true);
        let pulses = [
            (1, Key::Numpad2),
            (2, Key::Numpad4),
            (3, Key::Numpad7),
            (4, Key::Numpad2),
            (5, Key::Numpad4),
            (6, Key::Numpad7),
            (7, Key::Numpad2),
            (8, Key::Numpad7),
            (9, Key::Numpad7),
        ]
        .map(|(at_us, key)| MotorPulse {
            at_us,
            channel: key.channel(),
            amplitude: 1.0,
        });
        decoder.decode_keys(&pulses, 10)?;
        assert_eq!(decoder.desktop_keys(), [Key::Numpad7]);
        let mut regulation = DesktopDirectionRegulation::default();
        assert_eq!(
            decoder.regulated_desktop_keys(regulation),
            [Key::Numpad2, Key::Numpad7]
        );
        assert!(
            regulation
                .record_limit(Key::Numpad6, &[Key::Numpad2])
                .is_err()
        );
        for _ in 0..3 {
            regulation.record_limit(Key::Numpad2, &[Key::Numpad2])?;
            regulation.advance(&[Key::Numpad2])?;
        }
        assert_eq!(
            decoder.regulated_desktop_keys(regulation),
            [Key::Numpad4, Key::Numpad7]
        );
        for _ in 0..32 {
            regulation.advance(&[])?;
        }
        assert_eq!(
            decoder.regulated_desktop_keys(regulation),
            [Key::Numpad2, Key::Numpad7]
        );
        Ok(())
    }

    #[test]
    fn repeated_wheel_use_can_release_a_click_without_creating_spikes() -> Result<()> {
        let mut decoder = MotorDecoder::new(50, 1)?.with_timing_ties(true);
        let pulses = [Key::Numpad1, Key::Numpad5, Key::Numpad2, Key::Numpad1]
            .into_iter()
            .enumerate()
            .map(|(i, key)| MotorPulse {
                at_us: i as u64 + 1,
                channel: key.channel(),
                amplitude: 1.0,
            })
            .collect::<Vec<_>>();
        let direction = DesktopDirectionRegulation::default();
        let mut buttons = DesktopButtonRegulation::default();
        decoder.decode_keys(&pulses, 10)?;
        assert_eq!(
            decoder.regulated_desktop_keys(direction),
            [Key::Numpad2, Key::Numpad1]
        );
        for _ in 0..9 {
            buttons.advance(&[Key::Numpad2, Key::Numpad1])?;
        }
        assert_eq!(
            decoder.desktop_keys_with_regulation(direction, Some(buttons)),
            [Key::Numpad2, Key::Numpad5]
        );
        let saved = buttons;
        assert!(buttons.advance(&[Key::Numpad1, Key::Numpad5]).is_err());
        assert_eq!(buttons, saved);
        decoder.decode_keys(&[], 100)?;
        assert!(
            decoder
                .desktop_keys_with_regulation(direction, Some(buttons))
                .is_empty()
        );
        for _ in 0..32 {
            buttons.advance(&[])?;
        }
        assert_eq!(buttons, DesktopButtonRegulation::default());
        Ok(())
    }
}
