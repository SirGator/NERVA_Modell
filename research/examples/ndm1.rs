//! LR-0086. An optional motor dendrite on the original 256-cell graph.
//! The environment only sees a motor impulse; the organism only receives RGB.
#[path = "ndm0/development.rs"]
mod development;
#[allow(dead_code)]
#[path = "ndm0/lab.rs"]
mod lab;
#[path = "ndm0/senses.rs"]
mod senses;
#[allow(dead_code)]
#[path = "ndm0/stream.rs"]
mod stream;

include!("ndm0/organism.rs");

#[path = "ndm1/experiment.rs"]
mod experiment;
#[path = "ndm1/live.rs"]
mod live;

#[derive(Clone, Copy, PartialEq, Eq, Debug, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
enum Mode {
    Joint,
    Adapt,
    Early,
    Short,
    Frozen,
    Blind,
    Random,
    Base,
}

#[derive(Serialize, Deserialize)]
struct Branch {
    // One trace per afferent, local to this motor cell. No table of task states.
    q: Vec<f32>,
    fatigue: f32,
    residual_trace: f32,
}

#[derive(Default, Debug, Clone, Copy, Serialize, PartialEq)]
struct Response {
    missing: f32,
    novel: f32,
    current: f32,
}

fn sat(x: f32) -> f32 {
    x / (1. + x)
}

impl Branch {
    fn new() -> Self {
        Self {
            q: vec![0.; BODY],
            fatigue: 0.,
            residual_trace: 0.,
        }
    }

    fn respond(&mut self, mode: Mode, copy: bool, input: &[f32; BODY]) -> Response {
        self.fatigue = 0.75 * self.fatigue + f32::from(copy);
        let mut r = Response::default();
        if copy && matches!(mode, Mode::Joint | Mode::Short | Mode::Blind | Mode::Frozen) {
            for (expected, &x) in self.q.iter_mut().zip(input) {
                let residual = x - *expected;
                r.missing += (-residual).max(0.);
                r.novel += residual.max(0.);
                if matches!(mode, Mode::Joint | Mode::Short) {
                    *expected += 0.125 * residual;
                }
            }
        }
        if mode == Mode::Joint {
            self.residual_trace += 0.125 * (sat(r.missing) - self.residual_trace);
        }
        if mode == Mode::Early {
            return r;
        }
        r.current = -1.6 * self.residual_trace - 0.12 * self.fatigue - 0.85 * sat(r.missing)
            + 0.24 * sat(r.novel);
        r
    }
}

struct Agent {
    tissue: Model,
    state: Peripheral,
}

#[derive(Serialize, Deserialize)]
struct Peripheral {
    mode: Mode,
    rng: Draw,
    poles: [Branch; OUTPUTS],
}

impl Agent {
    fn new(seed: u64, family: u64, mode: Mode) -> Result<Self> {
        let arm = match mode {
            Mode::Frozen | Mode::Random => Arm::Frozen,
            _ => Arm::Joint,
        };
        Ok(Self {
            tissue: Model::new(seed, family, arm)?,
            state: Peripheral {
                mode,
                rng: Draw(seed ^ 0x1735bf),
                poles: std::array::from_fn(|_| Branch::new()),
            },
        })
    }

    fn observe(&mut self, frame: Frame) -> Result<(Activity, Response)> {
        let model = &mut self.tissue;
        let mode = self.state.mode;
        if matches!(mode, Mode::Base | Mode::Random) {
            let mut tick = model.observe(frame)?;
            if mode == Mode::Random {
                // External control. The executed sample is copied on the next step.
                tick.action = Some((self.state.rng.number() % OUTPUTS as u64) as usize);
                model.pending = tick.action;
            }
            return Ok((tick, Response::default()));
        }
        let (pulses, pixels) = model.retina.sense(&frame, model.retina.previous.as_ref())?;
        let mut input = [0.; BODY];
        for &(id, value) in &pulses {
            input[id] = value / 1.95;
        }
        let at = model.sim.current_time().0.checked_add(2501).ok_or("time")?;
        let mut response = Response::default();
        for (i, pole) in self.state.poles.iter_mut().enumerate() {
            let copy = model.pending == Some(i);
            let r = pole.respond(mode, copy, &input);
            if copy {
                response = r;
            }
            if r.current != 0. {
                stimulate(&mut model.sim, at, &[(BODY + i, r.current)])?;
            }
        }
        let mut tick = model.integrate(frame, pulses, pixels)?;
        // First motor impulse after local feedback. Simultaneous rivals cancel.
        let mut impulses = tick
            .spikes
            .iter()
            .filter(|&&(t, id)| t > 2501 && (BODY..COPY).contains(&id));
        tick.action = impulses.next().and_then(|&(first, id)| {
            if impulses.next().is_some_and(|&(next, _)| next == first) {
                None
            } else {
                Some(id - BODY)
            }
        });
        model.pending = tick.action;
        Ok((tick, response))
    }
}

fn main() -> Result<()> {
    let args = std::env::args().skip(1).collect::<Vec<_>>();
    if args.is_empty() {
        experiment::run()
    } else {
        live::run(&args)
    }
}
