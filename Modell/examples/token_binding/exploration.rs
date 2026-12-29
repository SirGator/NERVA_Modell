//! Explore without selecting a motor winner. The previous scheduled
//! experiment uses the same event path with its original exact tie rule.
use super::*;
#[path = "transfer.rs"]
mod transfer;

const MODES: [(&str, Stimulus); 12] = [
    ("dark", Stimulus::Dark),
    ("visual8", Stimulus::Visual(8)),
    ("visual2", Stimulus::Visual(2)),
    ("hidden32", Stimulus::Hidden(32, 0.)),
    ("hidden8", Stimulus::Hidden(8, 0.)),
    ("hidden4", Stimulus::Hidden(4, 0.)),
    ("hidden2", Stimulus::Hidden(2, 0.)),
    ("common1", Stimulus::Hidden(8, 0.1)),
    ("common2", Stimulus::Hidden(8, 0.2)),
    ("common4", Stimulus::Hidden(8, 0.4)),
    ("parallel", Stimulus::Parallel),
    ("directed", Stimulus::Directed),
];

#[derive(Clone, Copy)]
enum Stimulus {
    Dark,
    Visual(u64),
    Hidden(u64, f32),
    Parallel,
    Directed,
}

pub(super) struct Drive<'a> {
    pub(super) seed: u64,
    pub(super) arm: &'a str,
    pub(super) feedback: &'a str,
    stimulus: Stimulus,
    state: u64,
    margin: f32,
    pub(super) length: usize,
}

impl<'a> Drive<'a> {
    pub(super) fn scheduled(seed: u64, arm: &'a str) -> Self {
        Self {
            seed,
            arm,
            feedback: arm,
            stimulus: Stimulus::Directed,
            state: 0,
            margin: 0.,
            length: PROBES,
        }
    }

    fn new(seed: u64, arm: &'a str, stimulus: Stimulus) -> Self {
        Self {
            seed,
            arm,
            feedback: "echo",
            stimulus,
            state: seed ^ 0x7d7e_f002_6fa3_291c,
            margin: 1e-5,
            length: PROBES,
        }
    }

    pub(super) fn winner(&self, values: &[f32]) -> Option<usize> {
        let index = emitted(values)?;
        let other = values
            .iter()
            .enumerate()
            .filter(|(i, _)| *i != index)
            .fold(0f32, |peak, (_, x)| peak.max(*x));
        (values[index] - other > self.margin).then_some(index)
    }

    pub(super) fn present(
        &mut self,
        g: &mut Model,
        p: &TokenPorts,
        blank: &Frame,
        k: usize,
    ) -> Result<(SimTime, String)> {
        let mut pulse = vec![];
        let mut image = None;
        let mut fire = |g: &mut Model, id: NeuronId, amplitude: f32| -> Result<()> {
            for i in 0..9 {
                g.schedule_core_pulse(id, 5100 * i, amplitude)?;
            }
            pulse.push(id.0.to_string());
            Ok(())
        };
        match self.stimulus {
            Stimulus::Dark => (),
            Stimulus::Visual(divisor) => {
                let mut pixels = vec![0; 8 * 8 * 3];
                for (i, pixel) in pixels.chunks_exact_mut(3).enumerate() {
                    if next(&mut self.state) % divisor == 0 {
                        pixel.fill(255);
                        pulse.push(i.to_string());
                    }
                }
                image = Some(Frame::new(8, 8, pixels)?);
            }
            Stimulus::Hidden(divisor, shared) => {
                for row in 0..g.processing_ids().len() {
                    let id = g.processing_ids()[row];
                    if !p.inputs().contains(&id)
                        && !p.outputs().contains(&id)
                        && next(&mut self.state) % divisor == 0
                    {
                        fire(g, id, 1.5)?;
                    }
                }
                if shared > 0. {
                    for &id in p.outputs() {
                        fire(g, id, shared)?;
                    }
                }
            }
            Stimulus::Parallel => {
                for &id in p.outputs() {
                    if next(&mut self.state) % 4 == 0 {
                        fire(g, id, 1.5)?;
                    }
                }
            }
            Stimulus::Directed => {
                let j = CYCLE[k % CYCLE.len()];
                fire(g, p.outputs()[j], 1.5)?;
                pulse[0] = j.to_string();
            }
        }
        let step = g.step_for(image.as_ref().unwrap_or(blank), 50_000)?;
        Ok((SimTime(step.end_us), pulse.join(",")))
    }
}

pub(crate) fn run(args: &[String]) -> Result<()> {
    if let [cmd, tail @ ..] = args {
        match cmd.as_str() {
            "gain" => return gain(tail),
            "transfer" => return transfer::run(tail, transfer::Design::Transfer),
            "density" => return transfer::run(tail, transfer::Design::Density),
            "grouping" => return transfer::run(tail, transfer::Design::Grouping),
            "circuit" => return transfer::run(tail, transfer::Design::Circuit),
            _ => (),
        }
    }

    let [s, ports] = args else {
        return Err("expected explore SEED PORTS".into());
    };
    let seed = s.parse::<u64>()?;
    if !(22661..=22680).contains(&seed) {
        return Err("unexpected exploration split".into());
    }
    let mut ids = std::fs::File::create_new(ports)?;
    let (mut g, p) = tissue(seed, trial(CYCLE, 0, seed).visual)?;
    g.enable_visual_exposure()?;
    activate(&mut g, Some(6))?;
    let list = |src: &[NeuronId]| {
        src.iter()
            .map(|j| j.0.to_string())
            .collect::<Vec<_>>()
            .join(",")
    };
    writeln!(ids, "seed\tinputs\toutputs\tcore")?;
    writeln!(
        ids,
        "{seed}\t{}\t{}\t{}",
        list(p.inputs()),
        list(p.outputs()),
        list(g.processing_ids())
    )?;
    let mut events = std::io::BufWriter::new(std::io::stdout().lock());
    let mut choices = std::io::BufWriter::new(std::io::stderr().lock());
    writeln!(
        events,
        "seed\tarm\tindex\tend_us\tpulse\temitted\treturned\ty\tx"
    )?;
    writeln!(
        choices,
        "seed\tarm\ttarget\teligible\tchosen\tscore\tweight"
    )?;
    for (arm, stimulus) in MODES {
        let mut probe = calibrate_ports(
            g.diagnostic_fork()?,
            &p,
            Drive::new(seed, arm, stimulus),
            &mut events,
            &mut choices,
        )?;
        probe
            .state
            .diagnostic_insert_formed_synapses_within(&probe.links, RADIUS)?;
        assert_eq!(probe.state.next_observation_us(), 3_200_001);
    }
    events.flush()?;
    choices.flush()?;
    Ok(())
}

#[test]
fn calibrated_motor_requires_more_than_roundoff() {
    let d = Drive::new(22661, "dark", Stimulus::Dark);
    assert_eq!(d.winner(&[1e-7, 0., 0., 0.]), None);
    assert_eq!(d.winner(&[0., 1., 1.000001, 0.]), None);
    assert_eq!(d.winner(&[0., 1., 1.001, 0.]), Some(2));
    assert_eq!(
        Drive::scheduled(22661, "echo").winner(&[1e-7, 0., 0., 0.]),
        Some(0)
    );
}

#[test]
fn a_core_pulse_is_the_same_event_as_a_symbol_and_rejects_bad_values() -> Result<()> {
    let (mut a, p) = tissue(22661, trial(CYCLE, 0, 22661).visual)?;
    let mut b = a.diagnostic_fork()?;
    let id = p.inputs()[0];
    for drive in [0., -1., f32::NAN, f32::INFINITY] {
        assert!(a.schedule_core_pulse(id, 0, drive).is_err());
    }
    assert!(a.schedule_core_pulse(NeuronId(u64::MAX), 0, 1.).is_err());
    assert!(a.schedule_core_pulse(id, 50_000, 1.).is_err());
    a.schedule_core_pulse(id, 5100, 1.5)?;
    b.schedule_token(&p, 0, 5100, 1.5)?;
    assert_eq!(postcard::to_stdvec(&a)?, postcard::to_stdvec(&b)?);
    Ok(())
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub(super) enum Anatomy {
    Original,
    Strong,
    Visual,
}

impl Anatomy {
    fn parse(name: &str) -> Result<Self> {
        match name {
            "original" => Ok(Self::Original),
            "strong" => Ok(Self::Strong),
            "visual" => Ok(Self::Visual),
            _ => Err("unknown motor anatomy".into()),
        }
    }
}

fn describe(g: &Model, p: &TokenPorts, seed: u64, log: &mut impl Write) -> Result<()> {
    let list = |src: &[NeuronId]| {
        src.iter()
            .map(|j| j.0.to_string())
            .collect::<Vec<_>>()
            .join(",")
    };
    let net = g.network();
    let mut support = vec![];
    for &y in p.outputs() {
        for &id in net.incoming_synapse_ids(y) {
            let contact = net.synapse(id).unwrap();
            let x = contact.pre();
            assert!(!p.inputs().contains(&x));
            if p.outputs().contains(&x)
                || !contact.is_enabled()
                || net.neuron(x).unwrap().polarity() != Polarity::Excitatory
            {
                continue;
            }
            let retina = net.incoming_synapse_ids(x).iter().any(|&a| {
                let edge = net.synapse(a).unwrap();
                edge.is_enabled()
                    && net.neuron(edge.pre()).unwrap().role() == Some(NeuronRole::Sensory)
            });
            support.push(format!(
                "{}:{}:{}:{}",
                x.0,
                y.0,
                contact.weight().get(),
                u8::from(retina)
            ));
        }
    }
    writeln!(log, "seed\tinputs\toutputs\tcore\tsupport")?;
    writeln!(
        log,
        "{seed}\t{}\t{}\t{}\t{}",
        list(p.inputs()),
        list(p.outputs()),
        list(g.processing_ids()),
        support.join(",")
    )?;
    Ok(())
}

fn gain(args: &[String]) -> Result<()> {
    let [s, mode, ports, magnitudes] = args else {
        return Err("expected gain SEED MODE PORTS MAGNITUDES".into());
    };
    let seed = s.parse::<u64>()?;
    if !(22681..=22700).contains(&seed) {
        return Err("unexpected scale split".into());
    }
    let mut metadata = std::fs::File::create_new(ports)?;
    let mut strength = std::fs::File::create_new(magnitudes)?;
    let (mut g, p) = layout(seed, trial(CYCLE, 0, seed).visual, Anatomy::parse(mode)?)?;
    g.enable_visual_exposure()?;
    activate(&mut g, Some(6))?;
    describe(&g, &p, seed, &mut metadata)?;
    let mut events = std::io::BufWriter::new(std::io::stdout().lock());
    let mut choices = std::io::BufWriter::new(std::io::stderr().lock());
    writeln!(
        events,
        "seed\tarm\tindex\tend_us\tpulse\temitted\treturned\ty\tx"
    )?;
    writeln!(
        choices,
        "seed\tarm\ttarget\teligible\tchosen\tscore\tweight"
    )?;
    writeln!(strength, "seed\tarm\ttarget\tsource\tnormalized")?;
    for (arm, stimulus) in MODES[1..5].iter().copied() {
        for n in [32, 128] {
            let tag = format!("{arm}-{n}");
            let mut study = Drive::new(seed, &tag, stimulus);
            study.length = n;
            let mut probe =
                calibrate_ports(g.diagnostic_fork()?, &p, study, &mut events, &mut choices)?;
            probe
                .state
                .diagnostic_insert_formed_synapses_within(&probe.normalized, RADIUS)?;
            for (x, y, w) in probe.normalized {
                writeln!(strength, "{seed}\t{tag}\t{}\t{}\t{w}", y.0, x.0)?;
            }
        }
    }
    events.flush()?;
    choices.flush()?;
    Ok(())
}

#[test]
fn anatomical_requirement_preserves_input_identity_and_absence_of_direct_links() -> Result<()> {
    let seed = 22681;
    let v = trial(CYCLE, 0, seed).visual;
    let (_, original) = tissue(seed, v)?;
    for selection in [Anatomy::Strong, Anatomy::Visual] {
        let (g, p) = layout(seed, v, selection)?;
        assert_eq!(p.inputs(), original.inputs());
        for &y in p.outputs() {
            let net = g.network();
            assert!(
                net.incoming_synapse_ids(y)
                    .iter()
                    .all(|&id| !p.inputs().contains(&net.synapse(id).unwrap().pre()))
            );
            assert!(net.incoming_synapse_ids(y).iter().any(|&id| {
                let s = net.synapse(id).unwrap();
                let x = s.pre();
                !p.outputs().contains(&x)
                    && net.neuron(x).unwrap().polarity() == Polarity::Excitatory
                    && s.weight().get() >= 0.25
                    && s.is_enabled()
            }));
        }
    }
    Ok(())
}
