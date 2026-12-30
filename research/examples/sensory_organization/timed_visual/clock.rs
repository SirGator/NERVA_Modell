//! Buffer an electrode volley in ordinary leaky cells. Three pairs of
//! excitatory/inhibitory cells react to the same first input volley and
//! send a short pulse on each of the two existing delay lines and at zero.
//! No external event announces a frame or its position.
use super::{EYE, Result, graph, regulator};
use crate::engine::connect;
use nerva::{
    config::NeuronConfig,
    core::{Network, Neuron, NeuronId, Polarity, SimTime},
    math::Position3D,
};
use serde::{Deserialize, Serialize};

pub(super) const RAW: usize = regulator::SIZE;
const HOLD: usize = RAW + EYE;
const START: usize = HOLD + EYE;
pub(super) const SIZE: usize = START + 6;
pub(super) const EXTRA: usize = EYE * (2 + 6 + 6);
pub(super) const OFFSET: u64 = 600;
const REPORT: u64 = 50;
const TRIGGER: u64 = 50;

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Settings {
    pub threshold: f32,
    pub drive: f32,
    pub pulse: f32,
    pub cancel: f32,
    pub integration: f32,
}

impl Settings {
    pub(super) fn valid(&self, paths: [u64; 2]) -> bool {
        (1.0..=128.).contains(&self.threshold)
            && (0.0..1.0).contains(&self.drive)
            && (0.0..1.0).contains(&self.pulse)
            && (0.0..=1.5).contains(&self.cancel)
            && (50.0..=5000.0).contains(&self.integration)
            && paths[0] + 600 <= paths[1]
    }

    pub(super) fn add_cells(&self, net: &mut Network) -> Result<()> {
        for i in RAW..SIZE {
            let (threshold, tau, refractory) = if i >= START {
                (self.threshold, 200., 32000)
            } else if i >= HOLD {
                (1., self.integration, 300)
            } else {
                (1., 200., 300)
            };
            let sign = if i >= START && (i - START) % 2 == 1 {
                Polarity::Inhibitory
            } else {
                Polarity::Excitatory
            };
            net.add_neuron(Neuron::new(
                NeuronId(i as u64),
                Position3D::new(0.45, 0.35, 0.35),
                sign,
                None,
                NeuronConfig {
                    threshold,
                    reset_potential: 0.,
                    resting_potential: 0.,
                    membrane_tau_us: tau,
                    refractory_period_us: refractory,
                    ..Default::default()
                },
                SimTime::ZERO,
            )?)?;
        }
        Ok(())
    }

    pub(super) fn wire(&self, net: &mut Network, paths: [u64; 2]) -> Result<()> {
        let start = net.synapse_count();
        for i in 0..EYE {
            connect(net, RAW + i, HOLD + i, self.drive, 100, false)?;
            connect(net, HOLD + i, i, 1.6, REPORT, false)?;
            for (j, at) in [0, paths[0], paths[1]].into_iter().enumerate() {
                let exc = START + 2 * j;
                let inh = exc + 1;
                // All pairs detect the first volley. Later visual inputs
                // arrive during the refractory period of the same cells.
                connect(net, RAW + i, exc, 1., TRIGGER, false)?;
                connect(net, RAW + i, inh, 1., TRIGGER, false)?;
                let delay = at + OFFSET - REPORT - TRIGGER;
                connect(net, exc, HOLD + i, self.pulse, delay, false)?;
                // A spiking hold cell is refractory. In a silent cell
                // the following pulse removes the common excitation.
                connect(net, inh, HOLD + i, self.cancel, delay + 1, false)?;
            }
        }
        if net.synapse_count() != start + EXTRA || start < graph::CONTACTS {
            return Err("wrong clock budget".into());
        }
        Ok(())
    }
}
