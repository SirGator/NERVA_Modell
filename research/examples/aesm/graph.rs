//! Seeded, target-major graph generation. No reference to the stimulus schedule.
use super::*;
use nerva::config::NeuronConfig;
use nerva::core::{Neuron, Polarity, Synapse, SynapseId};
use nerva::math::Position3D;
use nerva::primitives::Weight;

const DEGREE: usize = 8;
pub(super) const FAR: f32 = 1.4;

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
    fn select<T>(&mut self, values: &mut [T], count: usize) {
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

pub(super) fn build(n: usize, seed: u64, mixed: bool) -> Result<Network> {
    if !matches!(n, 128 | 256 | 512) {
        return Err("unsupported cell count".into());
    }
    let mut positions = Draw(seed);
    let mut net = Network::new();
    let mut sites = Vec::with_capacity(n);
    for j in 0..n {
        let p = Position3D::new(
            positions.unit() * 2.,
            positions.unit() * 2.,
            positions.unit() * 2.,
        );
        let sign = if positions.unit() < 0.2 {
            Polarity::Inhibitory
        } else {
            Polarity::Excitatory
        };
        let cfg = NeuronConfig {
            threshold: 1.,
            reset_potential: 0.,
            resting_potential: 0.,
            membrane_tau_us: 4000.,
            refractory_period_us: 6000,
            activity_trace_tau_us: 12000.,
            ..Default::default()
        };
        net.add_neuron(Neuron::new(
            NeuronId(j as u64),
            p,
            sign,
            None,
            cfg,
            SimTime::ZERO,
        )?)?;
        sites.push(p);
    }
    let mut near = Draw(seed ^ 0x6e656172);
    let mut far = Draw(seed ^ 0x666172);
    let mut delay = Draw(seed ^ 0x64656c6179);
    for post in 0..n {
        let mut choices = (0..n)
            .filter(|&j| j != post)
            .map(|j| (sites[j].distance_to(sites[post]), j))
            .collect::<Vec<_>>();
        choices.sort_unstable_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(&b.1)));
        near.select(&mut choices[..16], DEGREE);
        if mixed {
            let mut distant = choices[16..]
                .iter()
                .copied()
                .filter(|x| x.0 >= FAR)
                .collect::<Vec<_>>();
            if distant.len() < 2 {
                return Err("insufficient distant contacts".into());
            }
            far.select(&mut distant, 2);
            choices[6..8].copy_from_slice(&distant[..2]);
        }
        let mut possible = [1000u64, 1500, 2000, 2500, 3000, 3500];
        for (slot, &(_, j)) in choices[..DEGREE].iter().enumerate() {
            delay.select(&mut possible, 1);
            net.add_synapse(Synapse::new(
                SynapseId((post * DEGREE + slot) as u64),
                NeuronId(j as u64),
                NeuronId(post as u64),
                Weight::new(0.48)?,
                possible[0],
                true,
            )?)?;
        }
    }
    Ok(net)
}

pub(super) fn distance(net: &Network, source: NeuronId, target: NeuronId) -> f32 {
    net.neuron(source)
        .unwrap()
        .position()
        .distance_to(net.neuron(target).unwrap().position())
}

pub(super) fn snapshot(net: &Network) -> Value {
    let sites = net
        .neurons()
        .map(|n| {
            let p = n.position();
            (
                n.id().0,
                p.x,
                p.y,
                p.z,
                n.polarity() == Polarity::Inhibitory,
            )
        })
        .collect::<Vec<_>>();
    let contacts = net
        .synapses()
        .filter(|s| s.is_enabled())
        .map(|s| {
            (
                s.id().0,
                s.pre().0,
                s.post().0,
                s.weight().get(),
                s.delay_us(),
                distance(net, s.pre(), s.post()),
            )
        })
        .collect::<Vec<_>>();
    json!({"sites":sites,"contacts":contacts})
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::BTreeSet;
    #[test]
    fn only_two_slots_change_and_clocks_match() -> Result<()> {
        for n in [128, 256, 512] {
            let a = build(n, 1601, false)?;
            let b = build(n, 1601, true)?;
            assert_eq!(a.synapse_count(), n * DEGREE);
            let mut unique = BTreeSet::new();
            for s in a.synapses() {
                let t = b.synapse(s.id()).unwrap();
                assert_eq!(s.delay_us(), t.delay_us());
                assert_eq!(s.post(), t.post());
                assert_ne!(t.pre(), t.post());
                assert!(unique.insert((t.pre(), t.post())));
                if s.id().0 % 8 < 6 {
                    assert_eq!(s.pre(), t.pre());
                } else {
                    assert!(distance(&b, t.pre(), t.post()) >= FAR);
                    assert_ne!(s.pre(), t.pre());
                }
            }
        }
        Ok(())
    }
}
