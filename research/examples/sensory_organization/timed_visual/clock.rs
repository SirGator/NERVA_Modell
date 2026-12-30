//! Buffer an electrode volley in ordinary leaky cells. Three pairs of
//! excitatory/inhibitory cells react to the same first input volley and
//! send a short pulse on each of the two existing delay lines and at zero.
//! No external event announces a frame or its position.
use super::{EYE, Result, graph, onset, regulator};
use crate::engine::connect;
use nerva::{
    config::NeuronConfig,
    core::{Network, Neuron, NeuronId, Polarity, SimTime},
    math::Position3D,
};
use serde::{Deserialize, Serialize};

pub(super) const RAW: usize = regulator::SIZE;
const HOLD: usize = RAW + EYE;
pub(super) const START: usize = HOLD + EYE;
pub(super) const SIZE: usize = START + 6;
pub(super) const COPY_SIZE: usize = SIZE + EYE;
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
    #[serde(skip_serializing_if = "Option::is_none")]
    pub trigger_tau: Option<f32>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub hold_refractory: Option<u64>,
    /// Conduction time to the short-lived visual store. A later input
    /// keeps adjacent images apart when the clock waits for more evidence.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub hold_delay: Option<u64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub onset: Option<onset::Settings>,
    /// Matched inhibitory relay per electrode as a smaller control for
    /// collective timing. The relay has no connection to the teacher.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub inhibitory_copy: Option<onset::Suppression>,
}

impl Settings {
    pub(super) fn size(&self) -> usize {
        if let Some(s) = &self.onset {
            s.size()
        } else if self.inhibitory_copy.is_some() {
            COPY_SIZE
        } else {
            SIZE
        }
    }

    pub(super) fn contacts(&self) -> usize {
        EXTRA
            + self.onset.as_ref().map_or(0, onset::Settings::contacts)
            + self.inhibitory_copy.map_or(0, |_| EYE * 7)
    }

    pub(super) fn valid(&self, paths: [u64; 2]) -> bool {
        let maximum = if self.onset.is_some() { onset::N } else { EYE };
        (1.0..=maximum as f32).contains(&self.threshold)
            && self.onset.as_ref().is_none_or(|s| s.valid())
            && self
                .inhibitory_copy
                .is_none_or(|c| c.valid() && self.onset.is_none())
            && self
                .trigger_tau
                .is_none_or(|v| (50.0..=5000.0).contains(&v))
            && self.hold_refractory.is_none_or(|v| (2..=1200).contains(&v))
            && self
                .hold_delay
                .is_none_or(|v| (1..=TRIGGER + 500).contains(&v))
            && (0.0..1.0).contains(&self.drive)
            && (0.0..1.0).contains(&self.pulse)
            && (0.0..=1.5).contains(&self.cancel)
            && (50.0..=5000.0).contains(&self.integration)
            && paths[0] + 600 <= paths[1]
    }

    pub(super) fn add_cells(&self, net: &mut Network) -> Result<()> {
        for i in RAW..SIZE {
            let (threshold, tau, refractory) = if i >= START {
                (self.threshold, self.trigger_tau.unwrap_or(200.), 32000)
            } else if i >= HOLD {
                (1., self.integration, self.hold_refractory.unwrap_or(300))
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
        if let Some(s) = &self.onset {
            s.add_cells(net)?;
        }
        if self.inhibitory_copy.is_some() {
            for i in SIZE..COPY_SIZE {
                let source = net
                    .neuron(NeuronId((RAW + i - SIZE) as u64))
                    .ok_or("missing clock input")?;
                let relay = Neuron::new(
                    NeuronId(i as u64),
                    source.position(),
                    Polarity::Inhibitory,
                    None,
                    *source.params(),
                    SimTime::ZERO,
                )?;
                net.add_neuron(relay)?;
            }
        }
        Ok(())
    }

    pub(super) fn follow(
        &self,
        net: &mut Network,
        paths: [u64; 2],
        eye: usize,
        raw: usize,
    ) -> Result<()> {
        let hold = raw + EYE;
        for i in 0..EYE {
            connect(
                net,
                raw + i,
                hold + i,
                self.drive,
                self.hold_delay.unwrap_or(100),
                false,
            )?;
            connect(net, hold + i, eye + i, 1.6, REPORT, false)?;
            for (j, at) in [0, paths[0], paths[1]].into_iter().enumerate() {
                let exc = START + 2 * j;
                let inh = exc + 1;
                // All pairs detect the first volley. Later visual inputs
                // arrive during the refractory period of the same cells.
                if raw == RAW && self.onset.as_ref().is_none_or(|s| s.suppression.is_some()) {
                    connect(net, RAW + i, exc, 1., TRIGGER, false)?;
                    connect(net, RAW + i, inh, 1., TRIGGER, false)?;
                }
                let delay = at + OFFSET - REPORT - TRIGGER;
                connect(net, exc, hold + i, self.pulse, delay, false)?;
                // A spiking hold cell is refractory. In a silent cell
                // the following pulse removes the common excitation.
                connect(net, inh, hold + i, self.cancel, delay + 1, false)?;
            }
        }
        Ok(())
    }

    pub(super) fn wire(&self, net: &mut Network, paths: [u64; 2], seed: u64) -> Result<()> {
        let start = net.synapse_count();
        self.follow(net, paths, 0, RAW)?;
        if let Some(s) = &self.onset {
            s.wire(net, seed)?;
        }
        if let Some(c) = self.inhibitory_copy {
            for i in 0..EYE {
                connect(net, RAW + i, SIZE + i, 1.25, 20, false)?;
                for dst in START..SIZE {
                    connect(net, SIZE + i, dst, c.strength, c.delay, false)?;
                }
            }
        }
        if net.synapse_count() != start + self.contacts() || start < graph::CONTACTS {
            return Err("wrong clock budget".into());
        }
        Ok(())
    }
}
