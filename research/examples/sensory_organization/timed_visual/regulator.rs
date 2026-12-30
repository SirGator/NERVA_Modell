//! A learned prediction of relative activity in the two gate populations.
//! The existing motor primer suppresses direct visual recruitment during
//! practice. Only collaterals from local excitatory gates can then teach.
use super::{CELLS, EYE, GATE, MOTOR, Result, graph};
use crate::engine::connect;
use nerva::{
    config::NeuronConfig,
    core::{Network, Neuron, NeuronId, Polarity, SimTime},
    math::Position3D,
};
use serde::{Deserialize, Serialize};

pub(super) const CONTACTS: usize = graph::CONTACTS + 4096 + 5 * 32;
pub(super) const WEIGHTS: std::ops::Range<usize> = graph::CONTACTS..graph::CONTACTS + 4096;
const DIFFERENCE: usize = CELLS + 32;
const GUARD: usize = DIFFERENCE + 2;
pub(super) const SIZE: usize = GUARD + 1;

/// One extra collateral to each gate from the existing motor-primed
/// inhibitory cell. Its input never identifies the demonstrated output.
#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Practice {
    strength: f32,
    delay: u64,
}

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Settings {
    low: f32,
    high: f32,
    threshold: f32,
    veto: f32,
    primer: f32,
    collateral: f32,
    delay: u64,
    opposite: bool,
    pub(super) learn: bool,
    #[serde(skip_serializing_if = "Option::is_none")]
    practice: Option<Practice>,
}

impl Settings {
    pub(super) fn contacts(&self) -> usize {
        CONTACTS + 32 * usize::from(self.practice.is_some())
    }

    pub(super) fn valid(&self) -> bool {
        (0.01..=1.5).contains(&self.low)
            && (self.low..=1.5).contains(&self.high)
            && (0.1..=8.).contains(&self.threshold)
            && (0.0..=2.0).contains(&self.veto)
            && (0.0..=5.).contains(&self.primer)
            && (0.0..=5.).contains(&self.collateral)
            && (1..=1200).contains(&self.delay)
            && self
                .practice
                .is_none_or(|p| (0.0..=4.0).contains(&p.strength) && (1..=16000).contains(&p.delay))
    }

    pub(super) fn add_cells(&self, net: &mut Network, slow: u8) -> Result<()> {
        for i in CELLS..SIZE {
            let k = i - CELLS;
            let (threshold, tau, inhibitory) = if i == GUARD {
                (2., 200., true)
            } else if i >= DIFFERENCE {
                (self.threshold, 100., true)
            } else {
                (
                    self.low + (self.high - self.low) * (k % 8) as f32 / 7.,
                    4000.,
                    k % 16 >= 8,
                )
            };
            net.add_neuron(Neuron::new(
                NeuronId(i as u64),
                Position3D::new(0.45, 0.35, 0.35),
                if inhibitory {
                    Polarity::Inhibitory
                } else {
                    Polarity::Excitatory
                },
                if i < DIFFERENCE {
                    super::Slow::role(slow, k)
                } else {
                    None
                },
                NeuronConfig {
                    threshold,
                    reset_potential: 0.,
                    resting_potential: 0.,
                    membrane_tau_us: tau,
                    refractory_period_us: 32000,
                    ..Default::default()
                },
                SimTime::ZERO,
            )?)?;
        }
        Ok(())
    }

    pub(super) fn wire(&self, net: &mut Network) -> Result<()> {
        // No contact from any teaching cell to this area. Every image
        // uses the same delay line. Training and test graphs are identical.
        for dst in CELLS..DIFFERENCE {
            for src in 0..EYE {
                connect(net, src, dst, 0.0001, 7300, self.learn)?;
            }
        }
        for i in 0..32 {
            let dst = CELLS + i;
            let group = i / 16;
            let inhibitory = usize::from(i % 16 >= 8);
            // The common motor pulse arrives 2400 us before the visual input.
            connect(net, MOTOR + i, GUARD, 0.1, 2400, false)?;
            connect(net, GUARD, dst, self.primer, 7300, false)?;
            // Each excitatory gate teaches an excitatory/inhibitory pair.
            connect(
                net,
                GATE + 16 * group + i % 8,
                dst,
                self.collateral,
                100,
                false,
            )?;
            connect(net, dst, DIFFERENCE + (group ^ inhibitory), 1., 50, false)?;
            let side = group ^ usize::from(self.opposite);
            connect(
                net,
                DIFFERENCE + side,
                GATE + i,
                self.veto,
                self.delay,
                false,
            )?;
        }
        if let Some(p) = self.practice {
            for i in GATE..GATE + 32 {
                connect(net, GUARD, i, p.strength, p.delay, false)?;
            }
        }
        if net.synapse_count() != self.contacts() {
            return Err("wrong prediction circuit budget".into());
        }
        Ok(())
    }
}
