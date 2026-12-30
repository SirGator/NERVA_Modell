//! Choose local learning permissions from pre-training spike times on independent forks.
//! No teaching inputs, motor scores or timing class names enter the selection rule.

use crate::{
    Result,
    engine::{Brain, Stimulus, present},
    layout::{INNER, K, Layout, Row},
};
use serde::Deserialize;

#[derive(Clone, Copy, Debug, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Rule {
    Onset,
    Pair,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Calibration {
    pub rule: Rule,
    pub inputs: Vec<Vec<usize>>,
    pub parts: Vec<usize>,
}

// Twice the median, so half-microsecond medians stay exact.
fn latency(mut firing: Vec<u32>) -> Option<u32> {
    if firing.is_empty() {
        return None;
    }
    firing.sort_unstable();
    Some(firing[(firing.len() - 1) / 2] + firing[firing.len() / 2])
}

fn leading(a: u32, b: u32, scale: u32) -> bool {
    (360 * scale..=960 * scale).contains(&b.saturating_sub(a))
}

fn choose(rule: Rule, s: &[u32], t: &[u32]) -> bool {
    match rule {
        Rule::Onset => latency(s.iter().copied().filter(|&x| x != 0).collect())
            .zip(latency(t.iter().copied().filter(|&x| x != 0).collect()))
            .is_some_and(|(pre, post)| leading(pre, post, 2)),
        Rule::Pair => s
            .iter()
            .zip(t)
            .any(|(&pre, &post)| pre != 0 && post != 0 && leading(pre, post, 1)),
    }
}

pub fn detect(sim: &Brain, rows: &[Row], layout: &Layout, cfg: &Calibration) -> Result<Vec<usize>> {
    if cfg.inputs.is_empty()
        || cfg.inputs.iter().any(|q| q.is_empty())
        || cfg.parts.is_empty()
        || cfg.parts.windows(2).any(|p| p[0] >= p[1])
        || cfg.parts.iter().any(|&p| p >= layout.parts)
        || sim.pending_event_count() != 0
        || rows.len() != INNER
        || layout.labels_only
    {
        return Err("invalid calibration samples or cell groups".into());
    }
    let mut activity = vec![vec![0; cfg.inputs.len()]; INNER];
    for (i, cue) in cfg.inputs.iter().enumerate() {
        let mut probe = sim.diagnostic_fork()?;
        probe.freeze_learning();
        let reply = present(
            &mut probe,
            0,
            Stimulus {
                cue,
                second: &[],
                after: 0,
                frames: &[],
                stagger: 0,
            },
            None,
            layout,
        )?;
        for (cell, time) in reply.trace {
            activity[cell as usize][i] = u32::from(time);
        }
    }
    let mut contacts = Vec::new();
    for (target, row) in rows.iter().enumerate() {
        if cfg.parts.contains(&layout.part(target)) {
            for (slot, &source) in row.iter().enumerate() {
                if layout.part(source) == layout.part(target)
                    && layout.plastic(source, target)
                    && choose(cfg.rule, &activity[source], &activity[target])
                {
                    contacts.push(K * target + slot);
                }
            }
        }
    }
    Ok(contacts)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn no_spike_is_not_zero_latency() {
        assert_eq!(latency(vec![801, 200]), Some(1001));
        assert_eq!(latency(vec![121, 104, 97]), Some(208));
        for mode in [Rule::Onset, Rule::Pair] {
            assert!(!choose(mode, &[0, 0], &[500, 500]));
            assert!(choose(mode, &[101, 0], &[461, 0]));
            assert!(choose(mode, &[101, 0], &[1061, 0]));
            assert!(!choose(mode, &[101, 0], &[1062, 0]));
            assert!(!choose(mode, &[1061, 0], &[101, 0]));
        }
        assert!(choose(Rule::Onset, &[100, 0], &[0, 820]));
        assert!(!choose(Rule::Pair, &[100, 0], &[0, 820]));
    }
}
