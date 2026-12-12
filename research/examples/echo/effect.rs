//! E7b. Forecast sensory change before accepting the next observation.
//! The motor circuit supplies its own actions, including inaction. No
//! physical key, demonstration, command, outcome tag or slot in the stream.
use super::*;
use std::ffi::OsString;

const FUTURE: u64 = 8_000;
const CONDUCTION: u64 = 7_500;
const SAMPLE: u64 = CONDUCTION + 10;
const MAGIC: [u8; 8] = *b"NERVA-EF";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Images {
    before: PathBuf,
    after: PathBuf,
}

#[derive(Serialize, Deserialize)]
struct Joint {
    motor: Circuit,
    prior: Option<usize>,
    forecast: Forecast,
}

#[derive(Serialize, Deserialize)]
struct Forecast {
    sim: Simulation<PairStdp>,
    ports: usize,
    hidden: usize,
}

impl Forecast {
    fn new(ports: usize, hidden: usize, mut seed: u64, aligned: bool) -> Result<Self> {
        if !(3..=256).contains(&ports) || hidden > width::CAP {
            return Err("unsupported projection dimensions".into());
        }
        let extra = COPY + ports;
        let output = extra + hidden;
        let mut net = Network::new();
        for i in 0..output + COPY {
            let config = NeuronConfig {
                resting_potential: 0.,
                reset_potential: 0.,
                threshold: if i < output { 1. } else { 65536. },
                membrane_tau_us: 300.,
                refractory_period_us: 1000,
                ..Default::default()
            };
            let role = if i < COPY {
                NeuronRole::Sensory
            } else {
                NeuronRole::Processing
            };
            net.add_neuron(Neuron::new(
                id(i),
                Position3D::ORIGIN,
                Polarity::Excitatory,
                Some(role),
                config,
                SimTime::ZERO,
            )?)?;
        }
        // Identical observations and learning opportunities at all positions.
        let mut anchors = Vec::new();
        for i in 0..COPY {
            let edge = SynapseId(i as u64);
            anchors.push(edge);
            net.add_synapse(Synapse::new(
                edge,
                id(i),
                id(output + i),
                Weight::new(0.1)?,
                10,
                false,
            )?)?;
        }
        for i in 0..hidden {
            for (j, p) in width::triple(&mut seed, ports).into_iter().enumerate() {
                let delay = if aligned && j != 0 {
                    WINDOW - 600 + 10
                } else {
                    10
                };
                net.add_synapse(Synapse::new(
                    SynapseId((COPY + 3 * i + j) as u64),
                    id(COPY + p),
                    id(extra + i),
                    Weight::new(if j == 0 { 0.92 } else { 0.84 })?,
                    delay,
                    false,
                )?)?;
            }
        }
        let rule = PairStdp::new(&LearningConfig {
            max_weight: 1.,
            a_plus: 0.,
            a_minus: 0.,
            ..Default::default()
        });
        let sim = Simulation::new(net, rule, RuntimeConfig::default(), 1024.)?
            .with_confirmed_growth(ConfirmedGrowthConfig {
                delays_us: vec![CONDUCTION],
                window_us: 800,
                candidates_per_delay: output,
                potentiation: 0.16,
                depression: 0.0004,
                domains: vec![ConfirmedGrowthDomain {
                    sources: (0..output).map(id).collect(),
                    observations: anchors,
                }],
            })?;
        Ok(Self { sim, ports, hidden })
    }

    fn freeze(&mut self, cut: bool) -> Result<usize> {
        self.sim.freeze_learning();
        if !cut {
            return Ok(0);
        }
        let extra = COPY + self.ports;
        let ids: Vec<_> = self
            .sim
            .network()
            .synapses()
            .filter(|s| s.is_enabled() && s.is_plastic() && s.pre().0 as usize >= extra)
            .map(|s| s.id())
            .collect();
        self.sim.disable_synapses_and_cancel_arrivals(&ids)?;
        Ok(ids.len())
    }

    fn advance(&mut self, start: u64, active: &[usize], action: Option<usize>) -> Result<Value> {
        if active.iter().any(|&i| i >= COPY) || action.is_some_and(|p| p >= self.ports) {
            return Err("invalid forecast input".into());
        }
        let old = self.sim.network().synapse_count();
        // These observations concern the PREVIOUS action. The newly selected
        // port is copied at the next boundary, before its image pair exists.
        for &i in active {
            self.sim
                .schedule_external_input(SimTime(start + FUTURE), id(i), 1.2)?;
        }
        let next = start + WINDOW;
        if let Some(p) = action {
            self.sim
                .schedule_external_input(SimTime(next), id(COPY + p), 1.2)?;
        }
        let at = SimTime(next + SAMPLE);
        self.sim.run_until(at)?;
        let extra = COPY + self.ports;
        let output = extra + self.hidden;
        let mut drive = Vec::with_capacity(COPY);
        for i in output..output + COPY {
            let mut cell = self.sim.network().neuron(id(i)).unwrap().clone();
            cell.advance_to(at)?;
            drive.push(cell.membrane_potential());
        }
        let mut spikes = Vec::new();
        let mut changes = Vec::new();
        for event in self.sim.drain_event_log().into_events() {
            match event {
                ObservationEvent::SpikeEmitted(s) => spikes.push((s.time.0, s.neuron_id.0)),
                ObservationEvent::WeightChanged {
                    old_weight,
                    new_weight,
                    ..
                } => changes.push(new_weight.get() - old_weight.get()),
                _ => {}
            }
        }
        let net = self.sim.network();
        let formed = net.synapse_count() - old;
        if !self.sim.learning_enabled() && (formed > 0 || !changes.is_empty()) {
            return Err("frozen projection changed".into());
        }
        let mut direct = 0;
        let mut context = 0;
        for s in net.synapses().filter(|s| s.is_enabled() && s.is_plastic()) {
            if (s.pre().0 as usize) < extra {
                direct += 1
            } else {
                context += 1
            }
        }
        Ok(
            json!({"at":at.0,"observed":start+FUTURE,"copy":action,"drive":drive,
                 "spikes":spikes,"formed":formed,"changes":changes,"direct":direct,"context":context,
                 "neurons":net.neuron_count(),"synapses":net.synapse_count()}),
        )
    }
}

impl Joint {
    fn load(path: PathBuf) -> Result<Self> {
        let joint: Self = checkpoint::load(path, MAGIC, 1)?;
        joint.motor.sim.validate_checkpoint()?;
        joint.forecast.sim.validate_checkpoint()?;
        let m = &joint.motor;
        let f = &joint.forecast;
        if !m.testing
            || m.sim.learning_enabled()
            || !f.sim.learning_enabled()
            || f.ports != m.cfg.ports
            || !(3..=256).contains(&f.ports)
            || f.hidden > width::CAP
            || f.sim.network().neuron_count() != 2 * COPY + f.ports + f.hidden
            || joint.prior.is_some_and(|p| p >= f.ports)
            || m.start % WINDOW != 1
            || m.sim.current_time().0 >= m.start
            || f.sim.current_time().0 > m.start + SAMPLE
        {
            return Err("inconsistent prediction checkpoint".into());
        }
        Ok(joint)
    }

    fn step(&mut self, active: &[usize]) -> Result<Value> {
        let start = self.motor.start;
        let row = self.motor.timed(active, self.prior, WINDOW, true)?;
        let action: Option<usize> = serde_json::from_value(row["choice"].clone())?;
        let prediction = self.forecast.advance(start, active, action)?;
        self.prior = action;
        Ok(json!({"motor":row,"forecast":prediction}))
    }
}

pub(super) fn run(
    mut args: impl Iterator<Item = OsString>,
    lines: impl Iterator<Item = io::Result<String>>,
) -> Result<()> {
    let source = args.next().ok_or("missing source")?;
    let path = PathBuf::from(args.next().ok_or("missing state")?);
    let mut model = if source == "new" {
        let hidden = args
            .next()
            .ok_or("missing width")?
            .to_str()
            .ok_or("invalid width")?
            .parse()?;
        let seed = args
            .next()
            .ok_or("missing wiring")?
            .to_str()
            .ok_or("invalid wiring")?
            .parse()?;
        let aligned = match args.next().as_deref().and_then(|v| v.to_str()) {
            Some("aligned") => true,
            Some("short") => false,
            _ => return Err("unknown timing".into()),
        };
        let mut motor = Circuit::load(path)?;
        if motor.testing || !motor.sim.learning_enabled() {
            return Err("expected plastic source state".into());
        }
        motor.freeze_pulses(None)?;
        Joint {
            prior: None,
            forecast: Forecast::new(motor.cfg.ports, hidden, seed, aligned)?,
            motor,
        }
    } else if source == "resume" {
        Joint::load(path)?
    } else {
        return Err("unknown source".into());
    };
    let save = match args.next().as_deref().and_then(|v| v.to_str()) {
        Some("learn") => Some(PathBuf::from(args.next().ok_or("missing output")?)),
        Some(mode @ ("freeze" | "cut")) => {
            model.forecast.freeze(mode == "cut")?;
            None
        }
        _ => return Err("expected learn, freeze or cut".into()),
    };
    if args.next().is_some() || save.as_ref().is_some_and(|p| p.exists()) {
        return Err("extra option or existing checkpoint".into());
    }
    let mut out = io::stdout().lock();
    for line in lines {
        let input: Images = serde_json::from_str(&line?)?;
        let active = retina::encode(
            &Frame::read_ppm(&input.before)?,
            &Frame::read_ppm(&input.after)?,
            true,
        )?;
        let result = model.step(&active)?;
        serde_json::to_writer(&mut out, &result)?;
        writeln!(out)?;
        out.flush()?;
    }
    if let Some(path) = save {
        checkpoint::save(path, MAGIC, 1, &model)?
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn only_observed_effects_drive_future_predictions() -> Result<()> {
        for aligned in [true, false] {
            let mut predictor = Forecast::new(4, 64, 91, aligned)?;
            let mut start = 1;
            let mut next =
                |p: &mut Forecast, sensory: &[usize], port: Option<usize>| -> Result<Value> {
                    let row = p.advance(start, sensory, port)?;
                    assert_eq!(row["at"], start + WINDOW + SAMPLE);
                    start += WINDOW;
                    Ok(row)
                };
            for i in 0..6 {
                // Both histories terminate in the same port.
                for (first, cell) in [(0, 18), (1, 19)] {
                    next(&mut predictor, &[], Some(first))?;
                    let reply = next(&mut predictor, &[], Some(2))?;
                    if i == 0 && first == 0 {
                        assert_eq!(reply["drive"][cell], 0.);
                    }
                    next(&mut predictor, &[cell], None)?;
                }
            }
            predictor.freeze(false)?;
            let mut vectors = vec![];
            for (p, cell) in [(0, 18), (1, 19)] {
                next(&mut predictor, &[], Some(p))?;
                let answer = next(&mut predictor, &[], Some(2))?;
                assert_eq!(answer["formed"], 0);
                assert!(answer["changes"].as_array().unwrap().is_empty());
                let drive: Vec<f32> = serde_json::from_value(answer["drive"].clone())?;
                assert!(drive[cell] > 0.);
                assert_eq!(drive[20], 0.);
                if aligned {
                    assert!(drive[cell] > drive[37 - cell]);
                }
                vectors.push(drive);
                next(&mut predictor, &[cell], None)?;
            }
            assert_eq!(vectors[0] != vectors[1], aligned);
            assert_eq!(predictor.freeze(true)? > 0, aligned);
            for p in [0, 1] {
                next(&mut predictor, &[], Some(p))?;
                let answer = next(&mut predictor, &[], Some(2))?;
                assert_eq!(answer["context"], 0);
                if p == 0 {
                    vectors[0] = serde_json::from_value(answer["drive"].clone())?;
                } else {
                    assert_eq!(answer["drive"], json!(vectors[0]));
                }
                next(&mut predictor, &[], None)?;
            }
        }
        Ok(())
    }

    #[test]
    fn effect_input_cannot_supply_a_copy_or_future_target() {
        for bad in ["copy", "target", "label", "port", "slot", "expected"] {
            let line = format!(r#"{{"before":"a","after":"b","{bad}":3}}"#);
            assert!(serde_json::from_str::<Images>(&line).is_err());
        }
    }
}
