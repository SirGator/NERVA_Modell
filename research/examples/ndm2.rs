//! LR-0087. Local competition for tonic input at each motor pole.
//! The actor receives pixels only. The lab owns all contingencies and scoring.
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

#[path = "ndm2/experiment.rs"]
mod experiment;
#[path = "ndm2/live.rs"]
mod live;

use senses::SIDE;
const CONTACTS: usize = SIDE * SIDE * 3;
const LIMIT: usize = 16;
const MATCH: f32 = 0.85;

#[derive(Clone, Copy, PartialEq, Eq, Debug, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
enum Mode {
    Joint,
    Frozen,
    Random,
    Blind,
    Fast,
    Leak,
    Fixed,
}

impl Mode {
    fn arm(self) -> Arm {
        match self {
            Self::Frozen | Self::Random | Self::Fixed => Arm::Frozen,
            _ => Arm::Joint,
        }
    }

    fn learns(self) -> bool {
        !matches!(self, Self::Frozen | Self::Random)
    }
}

fn norm2(x: &[f32]) -> f32 {
    x.iter().map(|v| v * v).sum()
}

fn normalize(x: &mut [f32]) {
    let magnitude = norm2(x).sqrt();
    if magnitude > 0. {
        for v in x {
            *v /= magnitude;
        }
    }
}

// Tonic receptor fields use all pixels, independent of the phasic contacts.
// No coordinates or thresholds specific to the guest or the raster task.
fn tonic(frame: &Frame) -> Vec<f32> {
    let mut sums = vec![0_u32; CONTACTS];
    let mut counts = [0_u32; SIDE * SIDE];
    for (y, row) in frame.rgb.chunks_exact(3 * frame.width).enumerate() {
        let start = (y * SIDE / frame.height) * SIDE;
        for (x, rgb) in row.chunks_exact(3).enumerate() {
            let bin = start + x * SIDE / frame.width;
            counts[bin] += 1;
            for k in 0..3 {
                sums[3 * bin + k] += u32::from(rgb[k]);
            }
        }
    }
    let mut input = sums
        .iter()
        .enumerate()
        .map(|(i, v)| *v as f32 / counts[i / 3].max(1) as f32)
        .collect::<Vec<_>>();
    normalize(&mut input);
    input
}

#[derive(Serialize, Deserialize)]
struct Field {
    weights: Vec<f32>,
    fast: f32,
    slow: f32,
}

impl Field {
    fn new(input: &[f32]) -> Self {
        Self {
            weights: input.to_vec(),
            fast: 0.,
            slow: 0.,
        }
    }
    fn inhibition(&self, mode: Mode) -> f32 {
        if mode == Mode::Fast {
            self.fast
        } else {
            0.5 * (self.fast + self.slow)
        }
    }
    fn update(&mut self, mode: Mode, input: &[f32], residual: f32) {
        if mode != Mode::Blind {
            for (w, &v) in self.weights.iter_mut().zip(input) {
                *w += 0.125 * (v - *w);
            }
            normalize(&mut self.weights);
        }
        self.fast += 0.5 * (residual - self.fast);
        if mode != Mode::Fast {
            self.slow += 0.125 * (residual - self.slow);
        }
    }
    fn idle(&mut self, mode: Mode) {
        self.fast *= 0.75;
        if mode == Mode::Leak {
            self.slow *= 0.9375;
        }
    }
}

#[derive(Default, Debug, Clone, Copy, Serialize, PartialEq)]
struct Response {
    missing: f32,
    novel: f32,
    current: f32,
}

#[derive(Serialize, Deserialize, Default)]
struct Pole {
    fields: Vec<Field>,
    fatigue: f32,
}

impl Pole {
    fn winner(&self, mode: Mode, view: &[f32]) -> Option<usize> {
        if mode == Mode::Blind {
            return (!self.fields.is_empty()).then_some(0);
        }
        let mut best = None;
        let mut peak = MATCH;
        let dark = view.iter().all(|&x| x == 0.);
        for (i, field) in self.fields.iter().enumerate() {
            let score = if dark && field.weights.iter().all(|&w| w == 0.) {
                1.
            } else {
                field.weights.iter().zip(view).map(|(w, x)| w * x).sum()
            };
            if score >= peak {
                best = Some(i);
                peak = score;
            }
        }
        best
    }
    // A copy binds the new phasic input to the *previous* receptive field.
    // No silent step can overwrite a slow trace at an unrelated branch.
    fn feedback(&mut self, mode: Mode, previous: Option<&[f32]>, excitation: f32) -> Response {
        self.fatigue = 0.75 * self.fatigue + f32::from(previous.is_some());
        let target = previous.filter(|_| mode.learns()).and_then(|view| {
            self.winner(mode, view).or_else(|| {
                if self.fields.len() == LIMIT {
                    return None;
                }
                self.fields.push(Field::new(view));
                Some(self.fields.len() - 1)
            })
        });
        let mut r = Response::default();
        for (k, field) in self.fields.iter_mut().enumerate() {
            if Some(k) == target {
                let residual = 1. / (1. + 4. * excitation);
                let delta = residual - field.inhibition(mode);
                r.missing = delta.max(0.);
                r.novel = (-delta).max(0.);
                field.update(mode, previous.unwrap(), residual);
            } else {
                field.idle(mode);
            }
        }
        r
    }
    fn read(&self, mode: Mode, view: &[f32]) -> f32 {
        self.winner(mode, view)
            .map_or(0., |k| self.fields[k].inhibition(mode))
    }
}

#[derive(Serialize, Deserialize)]
struct Peripheral {
    mode: Mode,
    drive: Draw,
    random: Draw,
    poles: [Pole; OUTPUTS],
}

fn valid_input(v: &[f32]) -> bool {
    let n = norm2(v);
    v.len() == CONTACTS
        && v.iter().all(|x| x.is_finite() && *x >= 0.)
        && (n == 0. || (1. - n).abs() < 0.0001)
}

impl Peripheral {
    fn valid(&self, step: u64) -> bool {
        self.poles.iter().all(|p| {
            (0. ..=4.).contains(&p.fatigue)
                && p.fields.len() <= LIMIT
                && (self.mode != Mode::Blind || p.fields.len() <= 1)
                && (self.mode.learns() || p.fields.is_empty())
                && (step > 1 || (p.fields.is_empty() && p.fatigue == 0.))
                && p.fields.iter().all(|f| {
                    valid_input(&f.weights)
                        && (0. ..=1.).contains(&f.fast)
                        && (0. ..=1.).contains(&f.slow)
                        && (self.mode != Mode::Fast || f.slow == 0.)
                })
        })
    }
}

struct Agent {
    tissue: Model,
    state: Peripheral,
}

impl Agent {
    fn new(seed: u64, family: u64, mode: Mode) -> Result<Self> {
        Ok(Self {
            tissue: Model::new(seed, family, mode.arm())?,
            state: Peripheral {
                mode,
                drive: Draw(seed ^ 0x67512),
                random: Draw(seed ^ 0x1735bf),
                poles: std::array::from_fn(|_| Pole::default()),
            },
        })
    }
    fn observe(&mut self, frame: Frame) -> Result<(Activity, Response)> {
        self.integrate(frame, None)
    }
    // The read intervention is private to discarded laboratory forks.
    // The stream protocol has no corresponding command.
    fn integrate(
        &mut self,
        frame: Frame,
        intervention: Option<&[f32]>,
    ) -> Result<(Activity, Response)> {
        let model = &mut self.tissue;
        let mode = self.state.mode;
        let (pulses, pixels) = model.retina.sense(&frame, model.retina.previous.as_ref())?;
        let previous = model.retina.previous.as_ref().map(tonic);
        let view = intervention.map_or_else(|| tonic(&frame), |x| x.to_vec());
        let at = model.sim.current_time().0.checked_add(2501).ok_or("time")?;
        let mut response = Response::default();
        for (i, pole) in self.state.poles.iter_mut().enumerate() {
            let copied = model.pending == Some(i);
            // Interleaved phasic afferents. Each pole lacks one of four sets.
            let drive = pulses
                .iter()
                .filter(|(cell, _)| (cell + i) % 4 != 0)
                .map(|(_, v)| v / 1.95)
                .sum::<f32>();
            let mut r = pole.feedback(mode, previous.as_deref().filter(|_| copied), drive);
            let fluctuation = 0.8 * (self.state.drive.unit() - 0.5);
            let immediate = if copied {
                0.1 * drive / (1. + drive)
            } else {
                0.
            };
            r.current = fluctuation + immediate + 0.15 * r.novel
                - 0.18 * pole.fatigue
                - 2. * pole.read(mode, &view);
            stimulate(&mut model.sim, at, &[(BODY + i, r.current)])?;
            if copied {
                response = r;
            }
        }
        let mut tick = model.integrate(frame, pulses, pixels)?;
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
        if mode == Mode::Random {
            tick.action = Some((self.state.random.number() % OUTPUTS as u64) as usize);
        }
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
