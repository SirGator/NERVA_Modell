//! LR-0076. Fixed spatial graphs and equal-dose inputs. Scoring and
//! fractional region measurements belong to the external observer.
use nerva::{
    config::{NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::{GraphBuilder, Observe},
    learning::NoPlasticity,
    math::{Position3D, conduction_delay_us},
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use serde::{Deserialize, Serialize};
use std::io;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq)]
enum Geometry {
    V,
    D,
    #[serde(rename = "speed")]
    Speed,
    #[serde(rename = "decay")]
    Decay,
}

#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq)]
#[serde(rename_all = "lowercase")]
enum Birth {
    Flat,
    Left,
    Right,
}

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    n: usize,
    degree: usize,
    seed: u64,
    mixed: bool,
    geometry: Geometry,
    birth: Birth,
}

// SplitMix64. Placement, distant contacts and input permutations have
// independent streams. Rewiring never consumes a placement draw.
struct Draw(u64);
impl Draw {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut x = self.0;
        x = (x ^ (x >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        x = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
        x ^ (x >> 31)
    }

    fn unit(&mut self) -> f32 {
        (self.next() >> 40) as f32 / 16_777_216.
    }

    fn take_prefix<T>(&mut self, values: &mut [T], count: usize) {
        for i in 0..count {
            let width = (values.len() - i) as u64;
            let limit = u64::MAX - u64::MAX % width;
            let mut draw = self.next();
            while draw >= limit {
                draw = self.next();
            }
            values.swap(i, i + (draw % width) as usize);
        }
    }
}

fn place(p: Plan) -> Vec<(Position3D, bool)> {
    let mut rng = Draw(p.seed);
    (0..p.n)
        .map(|i| {
            let u = rng.unit();
            let x = match i % 4 {
                0 => 0.25 * u,
                1 => 0.75 + 0.25 * u,
                _ => {
                    let b = if i < 256 { Birth::Flat } else { p.birth };
                    0.25 + 0.5
                        * match b {
                            Birth::Flat => u,
                            Birth::Left => 1. - (1. - u).sqrt(),
                            Birth::Right => u.sqrt(),
                        }
                }
            };
            (Position3D::new(x, rng.unit(), rng.unit()), rng.unit() < 0.2)
        })
        .collect()
}

#[derive(Serialize)]
struct Graph {
    plan: Plan,
    side: f32,
    decay: f32,
    speed: f32,
    sites: Vec<(Position3D, bool)>,
    // Target-major order. Each target has exactly plan.degree incoming edges.
    contacts: Vec<(usize, f32, u64)>,
}

fn build(p: Plan) -> Result<(Graph, Simulation<NoPlasticity>)> {
    if !matches!(p.n, 256 | 512 | 1024) || !matches!(p.degree, 8 | 16) {
        return Err("unsupported spatial pilot dimensions".into());
    }
    let scale = (p.n as f32 / 256.).cbrt();
    let side = if p.geometry == Geometry::V {
        2.
    } else {
        2. * scale
    };
    let speed = if p.geometry == Geometry::Speed {
        0.001 * scale
    } else {
        0.001
    };
    let decay = if p.geometry == Geometry::Decay {
        5. * scale
    } else {
        5.
    };
    let sites = place(p);
    let physical = |i: usize| {
        let pos = sites[i].0;
        Position3D::new(pos.x * side, pos.y * side, pos.z * side)
    };
    let mut network = Network::new();
    for (i, &(_, inhibit)) in sites.iter().enumerate() {
        let params = NeuronConfig {
            threshold: 1.,
            refractory_period_us: 6000,
            resting_potential: 0.,
            reset_potential: 0.,
            membrane_tau_us: 4000.,
            ..Default::default()
        };
        let polarity = if inhibit {
            Polarity::Inhibitory
        } else {
            Polarity::Excitatory
        };
        network.add_neuron(Neuron::new(
            NeuronId(i as u64),
            physical(i),
            polarity,
            None,
            params,
            SimTime::ZERO,
        )?)?;
    }
    let mut contacts = Vec::with_capacity(p.n * p.degree);
    let far = if p.mixed { p.degree / 4 } else { 0 };
    let mut rng = Draw(p.seed ^ 0x7461_696c);
    for post in 0..p.n {
        let mut candidates: Vec<_> = (0..p.n)
            .filter(|i| *i != post)
            .map(|i| (sites[post].0.distance_to(sites[i].0), i))
            .collect();
        candidates.sort_unstable_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(&b.1)));
        let (near, distant) = candidates.split_at_mut(p.n / 2);
        rng.take_prefix(distant, far);
        for &(_, pre) in near[..p.degree - far].iter().chain(&distant[..far]) {
            let length = physical(pre).distance_to(physical(post));
            let delay = 1000 + conduction_delay_us(length, speed, 1)?;
            network.add_synapse(Synapse::new(
                SynapseId(contacts.len() as u64),
                NeuronId(pre as u64),
                NeuronId(post as u64),
                Weight::new(0.65)?,
                delay,
                false,
            )?)?;
            contacts.push((pre, length, delay));
        }
    }
    let mut sim =
        GraphBuilder::new(network, NoPlasticity, RuntimeConfig::default(), decay).build()?;
    sim.set_learning_enabled(false);
    if sim.network().neuron_count() != p.n || sim.network().synapse_count() != p.n * p.degree {
        return Err("graph census mismatch".into());
    }
    Ok((
        Graph {
            plan: p,
            side,
            speed,
            decay,
            sites,
            contacts,
        },
        sim,
    ))
}

#[derive(Serialize, Debug, PartialEq)]
struct Trial {
    source: u64,
    gap_us: u64,
    reverse: bool,
    inputs: Vec<(u64, u64)>,
    spikes: Vec<(u64, u64)>,
    first_arrival_us: Option<u64>,
    distal_arrivals: usize,
}

fn trial(
    base: &Simulation<NoPlasticity>,
    source: u64,
    gap_us: u64,
    reverse: bool,
) -> Result<Trial> {
    let mut sim = base.diagnostic_fork()?;
    let n = sim.network().neuron_count();
    let mut inputs: Vec<_> = (0..n as u64).step_by(4).collect();
    Draw(source ^ 0x7469_6d65).take_prefix(&mut inputs, n / 8);
    let mut run = Trial {
        source,
        gap_us,
        reverse,
        inputs: Vec::new(),
        spikes: Vec::new(),
        first_arrival_us: None,
        distal_arrivals: 0,
    };
    for (k, id) in inputs.into_iter().enumerate() {
        let time = if (k < n / 8) ^ reverse { 0 } else { gap_us };
        sim.schedule_external_input(SimTime(time), NeuronId(id), 1.6)?;
        run.inputs.push((time, id));
    }
    let observation = sim.advance(SimTime(11_999))?;
    for event in observation.events {
        match event {
            ObservationEvent::SpikeEmitted(s) => run.spikes.push((s.time.0, s.neuron_id.0)),
            ObservationEvent::SynapticArrival { target, time, .. } if target.0 % 4 == 1 => {
                run.first_arrival_us.get_or_insert(time.0);
                run.distal_arrivals += 1;
            }
            _ => (),
        }
    }
    Ok(run)
}

fn main() -> Result<()> {
    let plan = serde_json::from_reader(io::stdin().lock())?;
    let (graph, sim) = build(plan)?;
    let mut trials = Vec::new();
    for source in 7611..=7613 {
        for gap in [600, 750] {
            for reverse in [false, true] {
                trials.push(trial(&sim, source, gap, reverse)?);
            }
        }
    }
    serde_json::to_writer(io::stdout().lock(), &(graph, trials))?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::BTreeSet;

    const PLAN: Plan = Plan {
        n: 512,
        degree: 8,
        seed: 7601,
        mixed: true,
        geometry: Geometry::V,
        birth: Birth::Flat,
    };

    #[test]
    fn scaling_preserves_endpoints_and_corrects_delay() -> Result<()> {
        let (v, _) = build(PLAN)?;
        let (d, _) = build(Plan {
            geometry: Geometry::D,
            ..PLAN
        })?;
        let (c, _) = build(Plan {
            geometry: Geometry::Speed,
            ..PLAN
        })?;
        assert_eq!(v.sites, d.sites);
        assert_eq!(d.sites, c.sites);
        for (i, row) in d.contacts.chunks_exact(PLAN.degree).enumerate() {
            let sources: BTreeSet<_> = row.iter().map(|edge| edge.0).collect();
            assert_eq!(sources.len(), PLAN.degree);
            assert!(!sources.contains(&i));
        }
        for ((orig, expanded), corrected) in v.contacts.iter().zip(&d.contacts).zip(&c.contacts) {
            assert_eq!(orig.0, expanded.0);
            assert_eq!(expanded.0, corrected.0);
            assert!(orig.1 < expanded.1 && orig.2 <= expanded.2);
            assert!(orig.2.abs_diff(corrected.2) <= 1);
        }
        Ok(())
    }

    #[test]
    fn spatial_bias_only_moves_new_middle_sites() {
        let flat = place(PLAN);
        let left = place(Plan {
            birth: Birth::Left,
            ..PLAN
        });
        let right = place(Plan {
            birth: Birth::Right,
            ..PLAN
        });
        for i in 0..PLAN.n {
            if i < 256 || i % 4 < 2 {
                assert_eq!(left[i], flat[i]);
                assert_eq!(right[i], flat[i]);
            }
            assert!(left[i].0.x <= flat[i].0.x && flat[i].0.x <= right[i].0.x);
        }
    }

    #[test]
    fn swapped_pulses_and_replay() -> Result<()> {
        let (_, sim) = build(Plan { n: 256, ..PLAN })?;
        let a = trial(&sim, 7611, 600, false)?;
        let b = trial(&sim, 7611, 600, true)?;
        assert_eq!(a, trial(&sim, 7611, 600, false)?);
        assert_eq!(a.inputs.len(), 64);
        for ((t, id), (u, other)) in a.inputs.iter().zip(b.inputs) {
            assert_eq!((*id, *t + u), (other, 600));
        }
        assert!(a.spikes.iter().all(|&(t, i)| i % 4 == 0 || t > 1000));
        assert!(sim.event_log().is_empty());
        Ok(())
    }
}
