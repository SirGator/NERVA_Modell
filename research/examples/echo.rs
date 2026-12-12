//! Generic single-port recall in NERVA. No mapping between ports and keys here.
//! Input after configuration consists of two RGB frame paths and an optional
//! efference copy. The first unaccompanied pair starts irreversible frozen testing.
#[path = "echo/retina.rs"]
mod retina;
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, NeuronRole, Polarity, SimTime, Synapse, SynapseId},
    development::{ConfirmedGrowthConfig, ConfirmedGrowthDomain},
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use nerva_qemu::{Result, capture::Frame};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{self, BufRead, Write};
use std::path::PathBuf;

#[derive(Clone, Copy, Debug, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Arm {
    Plastic,
    FixedField,
    Frozen,
    NoCopy,
    Late,
    Block,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Settings {
    ports: usize,
    arm: Arm,
    #[serde(default = "original_depression")]
    depression: f32,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Input {
    before: PathBuf,
    after: PathBuf,
    copy: Option<usize>,
}

struct Circuit {
    sim: Simulation<PairStdp>,
    cfg: Settings,
    testing: bool,
    start: u64,
}

fn original_depression() -> f32 {
    0.04
}

const WINDOW: u64 = 50000;
const COPY: usize = retina::CELLS;
fn id(i: usize) -> NeuronId {
    NeuronId(i as u64)
}

impl Circuit {
    fn new(cfg: Settings) -> Result<Self> {
        if !(2..=256).contains(&cfg.ports) {
            return Err("invalid number of ports".into());
        }
        let motor = COPY + cfg.ports;
        let mut net = Network::new();
        for i in 0..motor + cfg.ports {
            let role = if i < COPY {
                NeuronRole::Sensory
            } else if i < motor {
                NeuronRole::Processing
            } else {
                NeuronRole::Motor
            };
            // Subthreshold analog output, even for an entire saturated volley.
            let p = NeuronConfig {
                resting_potential: 0.,
                reset_potential: 0.,
                threshold: if i >= motor { 2048. } else { 1. },
                membrane_tau_us: 300.,
                refractory_period_us: 1000,
                ..Default::default()
            };
            net.add_neuron(Neuron::new(
                id(i),
                Position3D::ORIGIN,
                Polarity::Excitatory,
                Some(role),
                p,
                SimTime::ZERO,
            )?)?;
        }
        let mut anchors = Vec::new();
        for i in 0..cfg.ports {
            let edge = SynapseId(i as u64);
            anchors.push(edge);
            net.add_synapse(Synapse::new(
                edge,
                id(COPY + i),
                id(motor + i),
                Weight::new(0.1)?,
                10,
                false,
            )?)?;
        }
        let rule = PairStdp::new(&LearningConfig {
            max_weight: 1.,
            a_plus: 0.,
            a_minus: 0.,
            ..Default::default()
        });
        let mut sim = Simulation::new(net, rule, RuntimeConfig::default(), 1024.)?
            .with_confirmed_growth(ConfirmedGrowthConfig {
                delays_us: vec![10],
                window_us: 800,
                candidates_per_delay: COPY,
                potentiation: 0.16,
                depression: cfg.depression,
                domains: vec![ConfirmedGrowthDomain {
                    sources: (0..motor).map(id).collect(),
                    observations: anchors,
                }],
            })?;
        if matches!(cfg.arm, Arm::Frozen) {
            sim.freeze_learning();
        }
        Ok(Self {
            sim,
            cfg,
            testing: false,
            start: 1,
        })
    }

    fn step(&mut self, active: &[usize], copy: Option<usize>) -> Result<Value> {
        if copy.is_some_and(|p| p >= self.cfg.ports || self.testing) {
            return Err("bad port or calibration after testing".into());
        }
        if copy.is_none() && !self.testing {
            self.testing = true;
            self.sim.freeze_learning();
            if matches!(self.cfg.arm, Arm::Block) {
                let ids: Vec<_> = self
                    .sim
                    .network()
                    .synapses()
                    .filter(|s| s.is_plastic())
                    .map(|s| s.id())
                    .collect();
                self.sim.disable_synapses_and_cancel_arrivals(&ids)?;
            }
        }
        let start = self.start;
        let old = self.sim.network().synapse_count();
        for &i in active {
            self.sim
                .schedule_external_input(SimTime(start), id(i), 1.2)?;
        }
        let sample = SimTime(start + 10);
        self.sim.run_until(sample)?;
        let motor = COPY + self.cfg.ports;
        let mut drive = Vec::new();
        for i in 0..self.cfg.ports {
            // Lazy neuron clocks must all be sampled at the same time.
            let mut cell = self.sim.network().neuron(id(motor + i)).unwrap().clone();
            cell.advance_to(sample)?;
            drive.push(cell.membrane_potential());
        }
        let peak = drive.iter().copied().fold(0., f32::max);
        let mut winners = drive
            .iter()
            .enumerate()
            .filter(|&(_, &v)| v == peak && peak > 0.)
            .map(|(i, _)| i);
        let choice = winners.next().filter(|_| winners.next().is_none());

        // The sensory response has already been read. The delayed copy is
        // physical feedback for the earlier action, never a desired response.
        if let Some(p) = copy
            && !matches!(self.cfg.arm, Arm::NoCopy)
        {
            let lag = if matches!(self.cfg.arm, Arm::Late) {
                1200
            } else {
                440
            };
            self.sim
                .schedule_external_input(SimTime(start + lag), id(COPY + p), 1.2)?;
        }
        self.start += WINDOW;
        self.sim.run_until(SimTime(self.start - 1))?;
        let (mut increase, mut decrease, mut movement) = (0, 0, 0.);
        let mut spikes = Vec::new();
        for event in self.sim.drain_event_log().into_events() {
            match event {
                ObservationEvent::WeightChanged {
                    old_weight,
                    new_weight,
                    ..
                } => {
                    let d = new_weight.get() - old_weight.get();
                    if d > 0. {
                        increase += 1
                    } else if d < 0. {
                        decrease += 1
                    }
                    movement += f64::from(d.abs());
                }
                ObservationEvent::SpikeEmitted(s) => spikes.push((s.time.0, s.neuron_id.0)),
                _ => {}
            }
        }
        let net = self.sim.network();
        let mut edges = vec![0; self.cfg.ports];
        for s in net.synapses().filter(|s| s.is_plastic() && s.is_enabled()) {
            edges[s.post().0 as usize - motor] += 1;
        }
        if self.testing && (net.synapse_count() != old || movement != 0.) {
            return Err("frozen test changed the circuit".into());
        }
        Ok(
            json!({"start":start,"end":self.start-1,"active":active,"drive":drive,"choice":choice,
            "neurons":net.neuron_count(),"synapses":net.synapse_count(),"formed":net.synapse_count()-old,
            "removed":0,"increase":increase,"decrease":decrease,"movement":movement,"edges":edges,
            "spikes":spikes}),
        )
    }
}

fn main() -> Result<()> {
    let mut lines = io::stdin().lock().lines();
    let mut circuit = Circuit::new(serde_json::from_str(
        &lines.next().ok_or("missing settings")??,
    )?)?;
    let mut out = io::stdout().lock();
    for line in lines {
        let input: Input = serde_json::from_str(&line?)?;
        let active = retina::encode(
            &Frame::read_ppm(&input.before)?,
            &Frame::read_ppm(&input.after)?,
            !matches!(circuit.cfg.arm, Arm::FixedField),
        )?;
        serde_json::to_writer(&mut out, &circuit.step(&active, input.copy)?)?;
        writeln!(out)?;
        out.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn shifted_changes_and_an_empty_display() -> Result<()> {
        let blank = Frame::new(72, 40, vec![0; 72 * 40 * 3])?;
        let patch = |x: usize| {
            let mut rgb = blank.rgb().to_vec();
            for y in 9..16 {
                for j in x..x + y - 6 {
                    rgb[(72 * y + j) * 3..(72 * y + j + 1) * 3].fill(200);
                }
            }
            Frame::new(72, 40, rgb)
        };
        let a = retina::encode(&blank, &patch(6)?, true)?;
        assert!(!a.is_empty());
        assert_eq!(a, retina::encode(&blank, &patch(39)?, true)?);
        assert!(retina::encode(&blank, &blank, true)?.is_empty());
        assert!(retina::encode(&blank, &Frame::new(8, 8, vec![0; 192])?, true).is_err());
        Ok(())
    }

    #[test]
    fn only_a_time_aligned_plastic_path_recalls_the_exercised_port() -> Result<()> {
        for arm in [
            Arm::Plastic,
            Arm::Block,
            Arm::Frozen,
            Arm::NoCopy,
            Arm::Late,
        ] {
            for target in [0, 2] {
                let mut net = Circuit::new(Settings {
                    ports: 3,
                    arm,
                    depression: original_depression(),
                })?;
                let pattern = [4, 41, 134, 808];
                for _ in 0..6 {
                    net.step(&pattern, Some(target))?;
                }
                let row = net.step(&pattern, None)?;
                assert_eq!(
                    row["choice"],
                    if matches!(arm, Arm::Plastic) {
                        json!(target)
                    } else {
                        Value::Null
                    }
                );
                assert_eq!(row["movement"], 0.);
                assert_eq!(net.step(&[], None)?["choice"], Value::Null);
                assert!(net.step(&pattern, Some(0)).is_err());
            }
        }
        Ok(())
    }

    #[test]
    fn reject_an_extra_field_in_the_input_stream() {
        let input = json!({"before":"a","after":"b","copy":null,"label":2});
        assert!(serde_json::from_value::<Input>(input).is_err());
    }
}
