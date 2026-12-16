#![allow(dead_code)]
// The fixed sensor and relay scaffold is shared at source level. Keeping the
// LR-0089 source immutable also keeps its recorded source hashes verifiable.
include!("../relay_transfer/circuit.rs");

use nerva::math::try_distance_attenuation;
use serde::Deserialize;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Config {
    pub offset: usize,
    pub strength: u16,
    pub delay_us: u64,
}

impl Config {
    fn validate(self) -> Result<()> {
        if !matches!(self.offset, 0 | 2 | 4)
            || !matches!(self.strength, 40 | 100 | 180)
            || !matches!(self.delay_us, 180 | 1380)
        {
            return Err("unsupported inhibition configuration".into());
        }
        Ok(())
    }

    fn factor(self) -> f32 {
        f32::from(self.strength) / 100.
    }

    fn target(self, post: NeuronId) -> NeuronId {
        let bank = post.0 as usize / BANK;
        let (x, y, plane) = cell_coords(post.0 as usize % BANK);
        nid(bank * BANK + (y * SIDE + (x ^ self.offset)) * PLANES + plane)
    }
}

#[derive(Debug, PartialEq, Serialize)]
pub struct Inventory {
    cells: usize,
    inhibitory_cells: usize,
    synapses: usize,
    active_synapses: usize,
    inhibitory_synapses: usize,
    drive_hash: u64,
    degree_hash: u64,
    inhibition_hash: u64,
    nominal_inhibition: f64,
    effective_inhibition: f64,
    weight_sum: f64,
}

impl Circuit {
    pub fn inhibition_probe(seed: u64, settings: Config) -> Result<Self> {
        settings.validate()?;
        let initial = Self::new(seed, Layout::Relay, true)?;
        let (mut net, rule, _, _) = initial.sim.into_parts();
        for i in 0..BANK {
            for j in [3, 4] {
                let edge = net
                    .synapse_mut(SynapseId((9 * i + j) as u64))
                    .ok_or("missing relay contact")?;
                edge.set_weight(Weight::new(1.5 * edge.weight().get())?)?;
            }
            for j in [7, 8] {
                let id = SynapseId((9 * i + j) as u64);
                let before = net.synaptic_attenuation(id, DECAY_LENGTH)?;
                let edge = net.remove_synapse(id)?;
                let pre = edge.pre();
                let post = settings.target(edge.post());
                let src = net
                    .neuron(pre)
                    .ok_or("missing inhibitory source")?
                    .position();
                let dst = net
                    .neuron(post)
                    .ok_or("missing inhibitory target")?
                    .position();
                let after = try_distance_attenuation(src.distance_to(dst), DECAY_LENGTH)?;
                let old_scaled = edge.weight().get() * settings.factor();
                let intended = old_scaled * before;
                // Equipment and the per-contact at-arrival amplitude are
                // matched. Contact lengths (and therefore nominal weights)
                // are part of the treatment.
                let magnitude = if settings.offset == 0 {
                    old_scaled
                } else {
                    intended / after
                };
                if (intended - magnitude * after).abs() > 1e-7 {
                    return Err("inhibitory amplitude compensation failed".into());
                }
                net.add_synapse(Synapse::new(
                    id,
                    pre,
                    post,
                    Weight::new(magnitude)?,
                    settings.delay_us,
                    false,
                )?)?;
            }
        }
        let mut sim =
            GraphBuilder::new(net, rule, RuntimeConfig::default(), DECAY_LENGTH).build()?;
        sim.freeze_learning();
        Ok(Self {
            sim,
            background: Vec::new(),
        })
    }

    pub fn from_rest(&self, background: &[usize]) -> Result<Self> {
        if self.sim.current_time() != SimTime::ZERO || self.sim.pending_event_count() != 0 {
            return Err("intervention requires an idle initial state".into());
        }
        Ok(Self {
            sim: self.sim.diagnostic_fork()?,
            background: background.to_vec(),
        })
    }

    pub fn inventory(&self, settings: Config) -> Result<Inventory> {
        let net = self.sim.network();
        let mut d = Inventory {
            cells: net.neuron_count(),
            inhibitory_cells: net
                .neurons()
                .filter(|n| n.polarity() == Polarity::Inhibitory)
                .count(),
            synapses: net.synapse_count(),
            active_synapses: 0,
            inhibitory_synapses: 0,
            drive_hash: 0xcbf29ce484222325,
            degree_hash: 0xcbf29ce484222325,
            inhibition_hash: 0xcbf29ce484222325,
            nominal_inhibition: 0.,
            effective_inhibition: 0.,
            weight_sum: 0.,
        };
        let mut incoming = [0_u32; CELLS];
        let mut outgoing = [0_u32; CELLS];
        for i in 0..CONTACTS {
            let edge = net
                .synapse(SynapseId(i as u64))
                .ok_or("missing inventory item")?;
            let src = edge.pre().0;
            let dst = edge.post().0;
            let w = edge.weight().get();
            if !edge.is_enabled() || w <= 0. {
                return Err("contact must be active and have a nonzero magnitude".into());
            }
            d.active_synapses += 1;
            incoming[dst as usize] += 1;
            outgoing[src as usize] += 1;
            d.weight_sum += f64::from(w);
            let polarity = net
                .neuron(edge.pre())
                .ok_or("missing inventory source")?
                .polarity();
            let signature = if polarity == Polarity::Inhibitory {
                if i % 9 < 7 || edge.delay_us() != settings.delay_us {
                    return Err("unexpected inhibitory contact".into());
                }
                d.inhibitory_synapses += 1;
                d.nominal_inhibition += f64::from(w);
                d.effective_inhibition +=
                    f64::from(net.synaptic_attenuation(edge.id(), DECAY_LENGTH)? * w);
                &mut d.inhibition_hash
            } else {
                if i % 9 >= 7 {
                    return Err("unexpected excitatory contact".into());
                }
                &mut d.drive_hash
            };
            for v in [i as u64, src, dst, u64::from(w.to_bits()), edge.delay_us()] {
                hash(signature, v);
            }
        }
        for (&input, &output) in incoming.iter().zip(&outgoing) {
            hash(&mut d.degree_hash, u64::from(input));
            hash(&mut d.degree_hash, u64::from(output));
        }
        if d.cells != CELLS
            || d.synapses != CONTACTS
            || d.inhibitory_cells != INHIBITION
            || d.inhibitory_synapses != 2 * BANK
        {
            return Err("unexpected inventory".into());
        }
        Ok(d)
    }

    pub fn witness(&self) -> Result<Vec<serde_json::Value>> {
        let rests = self.from_rest(&[])?;
        let target = (2 * SIDE + 2) * PLANES;
        let weak = [(1100, target), (4700, target)];
        let observe = |p: &[(u64, usize)]| -> Result<_> {
            let r = rests.observe(p, Cut::None)?;
            Ok([1, 2].map(|bank| {
                r.spikes[bank]
                    .iter()
                    .filter_map(|&(t, i)| (i as usize == target).then_some(t))
                    .collect::<Vec<_>>()
            }))
        };
        let alone = observe(&weak)?;
        let mut results = Vec::new();
        for offset in [2, 4] {
            for aligned in [true, false] {
                let (x, y) = if aligned {
                    (2 ^ offset, 2)
                } else {
                    (2, 2 + offset)
                };
                let mut pulses = weak.to_vec();
                for t in (250..=6550).step_by(900) {
                    for dx in 0..2 {
                        for dy in 0..2 {
                            pulses.push((t, ((y + dy) * SIDE + x + dx) * PLANES));
                        }
                    }
                }
                results.push(serde_json::json!({"offset":offset,"aligned":aligned,
                    "parallel":observe(&pulses)?,"alone":alone}));
            }
        }
        Ok(results)
    }
}

#[cfg(test)]
mod lateral_tests {
    use super::*;

    #[test]
    fn bijections_preserve_every_neuron_degree_and_initial_efficacy() -> Result<()> {
        let cfg = Config {
            offset: 0,
            strength: 100,
            delay_us: 180,
        };
        let base = Circuit::inhibition_probe(90001, cfg)?;
        let i = base.inventory(cfg)?;
        for offset in [2, 4] {
            let cfg = Config { offset, ..cfg };
            let arm = Circuit::inhibition_probe(90001, cfg)?;
            let side = arm.inventory(cfg)?;
            assert_eq!(i.degree_hash, side.degree_hash);
            assert_eq!(i.drive_hash, side.drive_hash);
            assert_ne!(i.nominal_inhibition, side.nominal_inhibition);
            for j in 0..CONTACTS {
                let id = SynapseId(j as u64);
                let first = base.sim.network().synapse(id).unwrap();
                let other = arm.sim.network().synapse(id).unwrap();
                if j % 9 < 7 {
                    assert_eq!(first, other);
                } else {
                    assert_eq!(cfg.target(first.post()), other.post());
                    assert_eq!(first.pre(), other.pre());
                    assert_eq!(first.delay_us(), other.delay_us());
                    let dist = |c: &Circuit| {
                        c.sim
                            .network()
                            .synaptic_attenuation(id, DECAY_LENGTH)
                            .unwrap()
                    };
                    assert!(
                        (first.weight().get() * dist(&base) - other.weight().get() * dist(&arm))
                            .abs()
                            <= 1e-7
                    );
                }
            }
        }
        Ok(())
    }

    #[test]
    fn blocking_paths_cannot_change_the_actual_sensor_spikes() -> Result<()> {
        let p = [(250, 0), (3850, 0)];
        let simulate = |offset| -> Result<_> {
            let settings = Config {
                offset,
                strength: 180,
                delay_us: 180,
            };
            Circuit::inhibition_probe(90001, settings)?
                .from_rest(&[0, 6, 12, 18])?
                .observe(&p, Cut::None)
        };
        let own = simulate(0)?;
        let near = simulate(2)?;
        assert_eq!(own.spikes[0], near.spikes[0]);
        assert_eq!(own.arrivals[..3], near.arrivals[..3]);
        assert_eq!(own.magnitude[..3], near.magnitude[..3]);
        Ok(())
    }
}
