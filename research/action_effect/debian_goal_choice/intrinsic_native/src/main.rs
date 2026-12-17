use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime},
    framework::GraphBuilder,
    learning::PairStdp,
    math::Position3D,
    runtime::{ObservationEvent, Simulation},
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::io::{BufRead, Write};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Tissue = Simulation<PairStdp>;
const MOTORS: usize = 16;
const GROUP: usize = 8;
const QUORUM: usize = 6;
const WINDOW_US: u64 = 64_000;
const MIN_LEAD_US: u64 = 390;
const HORIZON: u16 = 128;

#[derive(Clone, Deserialize)]
#[serde(deny_unknown_fields)]
struct MotorGroups {
    a: [usize; GROUP],
    b: [usize; GROUP],
}

impl MotorGroups {
    fn validate(&self) -> Result<()> {
        let mut used = [false; MOTORS];
        for group in [&self.a, &self.b] {
            if group.windows(2).any(|p| p[0] >= p[1]) {
                return Err("sort the motor ports within each group".into());
            }
            for &port in group {
                if port >= MOTORS || used[port] {
                    return Err("the two groups must partition all motor ports".into());
                }
                used[port] = true;
            }
        }
        Ok(())
    }
}

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
enum Request {
    Init {
        seed: u64,
        drive: bool,
        motor_groups: MotorGroups,
    },
    Step {},
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "lowercase")]
enum Action {
    A,
    B,
    Wait,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
enum Reason {
    Quorum,
    Ambiguous,
    Insufficient,
}

#[derive(Serialize)]
struct Quorums {
    a: Option<u64>,
    b: Option<u64>,
}

impl Quorums {
    fn choose(&self) -> (Action, Reason) {
        match (self.a, self.b) {
            (None, None) => (Action::Wait, Reason::Insufficient),
            (Some(a), Some(b)) if a.abs_diff(b) < MIN_LEAD_US => (Action::Wait, Reason::Ambiguous),
            (Some(a), Some(b)) if a > b => (Action::B, Reason::Quorum),
            (Some(_), _) => (Action::A, Reason::Quorum),
            (None, Some(_)) => (Action::B, Reason::Quorum),
        }
    }
}

struct Driver {
    tissue: Tissue,
    groups: MotorGroups,
    opportunity: u16,
}

fn sample(seed: &mut u64) -> f32 {
    *seed = seed.wrapping_add(0x9e3779b97f4a7c15);
    let z = (*seed ^ (*seed >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    let z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    ((z ^ (z >> 31)) >> 40) as f32 / 16_777_216.
}

fn build(mut seed: u64, drive: bool) -> Result<Tissue> {
    let mut net = Network::new();
    for port in 0..MOTORS {
        let threshold = 0.82 + 0.12 * sample(&mut seed);
        let current = 58. + 9. * sample(&mut seed);
        let mut cfg = NeuronConfig {
            resting_potential: 0.,
            reset_potential: 0.,
            threshold,
            membrane_tau_us: 18_000.,
            refractory_period_us: 4_000,
            ..Default::default()
        };
        cfg.intrinsic.threshold_adaptation_gain = 0.26;
        cfg.intrinsic.threshold_adaptation_tau_us = 22_000.;
        cfg.intrinsic.intrinsic_drive = if drive { current } else { 0. };
        net.add_neuron(Neuron::new(
            NeuronId(port as u64),
            Position3D::new(port as f32 / MOTORS as f32, 0., 0.),
            Polarity::Excitatory,
            None,
            cfg,
            SimTime::ZERO,
        )?)?;
    }
    let mut tissue = GraphBuilder::new(
        net,
        PairStdp::try_from_config(&LearningConfig::default())?,
        RuntimeConfig::default(),
        5.,
    )
    .build()?;
    tissue.freeze_learning();
    Ok(tissue)
}

fn quorum(spikes: &[(u64, usize)], group: &[usize; GROUP]) -> Option<u64> {
    let mut seen = [false; MOTORS];
    let mut count = 0;
    for &(t, port) in spikes {
        if group.contains(&port) && !seen[port] {
            seen[port] = true;
            count += 1;
            if count == QUORUM {
                return Some(t);
            }
        }
    }
    None
}

impl Driver {
    fn step(&mut self) -> Result<Value> {
        if self.opportunity == HORIZON {
            return Err("fixed opportunity horizon exhausted".into());
        }
        let start = u64::from(self.opportunity) * WINDOW_US;
        let end = SimTime(start + WINDOW_US);
        self.tissue.run_until(end)?;
        self.tissue.apply_geometry(end, Default::default())?;
        let mut spikes = Vec::new();
        for event in self.tissue.drain_event_log().into_events() {
            match event {
                ObservationEvent::SpikeEmitted(spike) => {
                    let port = spike.neuron_id.0 as usize;
                    if port >= MOTORS || spike.time.0 < start {
                        return Err("unexpected native motor spike".into());
                    }
                    spikes.push((spike.time.0 - start, port));
                }
                ObservationEvent::ExternalInput { .. }
                | ObservationEvent::SynapticArrival { .. } => {
                    return Err("motor driver unexpectedly received an input".into());
                }
                _ => {}
            }
        }
        spikes.sort_unstable();
        let quorums = Quorums {
            a: quorum(&spikes, &self.groups.a),
            b: quorum(&spikes, &self.groups.b),
        };
        let (action, reason) = quorums.choose();
        self.opportunity += 1;
        Ok(json!({
            "op": "step",
            "opportunity": self.opportunity,
            "action": action,
            "reason": reason,
            "quorum_us": quorums,
            "spikes": spikes,
        }))
    }
}

fn request(driver: &mut Option<Driver>, input: Request) -> Result<Value> {
    match input {
        Request::Init {
            seed,
            drive,
            motor_groups,
        } => {
            if driver.is_some() {
                return Err("the motor driver is already initialized".into());
            }
            motor_groups.validate()?;
            let tissue = build(seed, drive)?;
            let cells = tissue.network().neuron_count();
            let contacts = tissue.network().synapse_count();
            *driver = Some(Driver {
                tissue,
                groups: motor_groups,
                opportunity: 0,
            });
            Ok(json!({
                "op": "init", "cells": cells, "contacts": contacts,
                "horizon": HORIZON, "window_us": WINDOW_US,
                "quorum": QUORUM, "min_lead_us": MIN_LEAD_US,
            }))
        }
        Request::Step {} => driver
            .as_mut()
            .ok_or("initialize the motor driver first")?
            .step(),
    }
}

fn main() -> Result<()> {
    let mut driver = None;
    let input = std::io::stdin().lock();
    let mut output = std::io::stdout().lock();
    for line in input.lines() {
        let result = serde_json::from_str(&line?)
            .map_err(Into::into)
            .and_then(|op| request(&mut driver, op));
        let reply =
            result.unwrap_or_else(|error| json!({"op":"error", "message":error.to_string()}));
        serde_json::to_writer(&mut output, &reply)?;
        writeln!(output)?;
        output.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn unique_ports_count_once_and_small_quorum_leads_wait() {
        let group = [0, 1, 2, 3, 4, 5, 6, 7];
        let repeated = (0..20).map(|t| (t, 0)).collect::<Vec<_>>();
        assert_eq!(quorum(&repeated, &group), None);
        let distinct = (0..6).map(|i| (100 + i as u64, i)).collect::<Vec<_>>();
        assert_eq!(quorum(&distinct, &group), Some(105));
        assert_eq!(
            Quorums {
                a: Some(100),
                b: Some(489)
            }
            .choose(),
            (Action::Wait, Reason::Ambiguous)
        );
        assert_eq!(
            Quorums {
                a: Some(100),
                b: Some(490)
            }
            .choose(),
            (Action::A, Reason::Quorum)
        );
        assert_eq!(
            Quorums {
                a: Some(490),
                b: Some(100)
            }
            .choose(),
            (Action::B, Reason::Quorum)
        );
    }

    #[test]
    fn removing_intrinsic_current_removes_autonomous_crossings() -> Result<()> {
        let active = build(93601, true)?;
        let silent = build(93601, false)?;
        assert!(active.next_event_time().is_some());
        assert_eq!(silent.next_event_time(), None);
        Ok(())
    }
}
