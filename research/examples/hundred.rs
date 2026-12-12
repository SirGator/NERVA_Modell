//! H100. Compact connected ring. All cell updates use NERVA's native LIF kernel.
//! Only screen paths and physical feedback are accepted after construction.
use nerva::{
    config::NeuronConfig,
    core::{
        Neuron, NeuronDynamicsParams, NeuronDynamicsState, NeuronId, Polarity, SimTime, Synapse,
    },
    io::{ChannelId, ReceptorSignal},
    math::Position3D,
    transduction::{PoissonSensoryTransducer, SensoryTransducer},
};
use nerva_qemu::{
    Result,
    capture::Frame,
    keyboard::Key,
    motor_decoder::{AdRule, decode_ad},
    signals::MotorPulse,
    vision_encoder::{Encoding, VisionEncoder},
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::io::{self, BufRead, Write};
use std::path::PathBuf;
use std::thread;
use std::time::Instant;

#[path = "hundred/checkpoint.rs"]
mod checkpoint;
#[path = "hundred/plastic.rs"]
mod plastic;
use plastic::Plastic;

const DT: u64 = 10_000;
const V: usize = 256;
const AREAS: usize = 8;
const OUT: usize = 64;
const COPY: usize = 128;

fn neuron(id: usize) -> Result<Neuron> {
    Ok(Neuron::new(
        NeuronId(id as u64),
        Position3D::ORIGIN,
        Polarity::Excitatory,
        None,
        NeuronConfig {
            resting_potential: 0.,
            reset_potential: 0.,
            threshold: 1.,
            membrane_tau_us: 20_000.,
            refractory_period_us: if id < V { 1_000 } else { 5_000 },
            activity_trace_tau_us: 50_000.,
            intrinsic: Default::default(),
        },
        SimTime::ZERO,
    )?)
}

#[derive(Clone, Copy, Debug, PartialEq)]
struct Cell {
    voltage: f32,
    activity: f32,
    input: f32,
    updated: u32,
    last: u32,
    count: u32,
    plastic: Plastic,
}

fn mix(mut x: u64) -> u64 {
    x = (x ^ (x >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    x = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
    x ^ (x >> 31)
}

fn code(i: usize, seed: u64) -> u64 {
    mix((i as u64).wrapping_add(seed.wrapping_mul(0x9e3779b97f4a7c15)))
}

impl Cell {
    fn new(i: usize, seed: u64) -> Self {
        let v = mix(code(i, seed) ^ 0xd6e8feb86659fd93);
        let weights =
            std::array::from_fn(|j| 0.08 + ((v >> (16 * j)) & 65535) as f32 * (0.32 / 65536.));
        Cell {
            voltage: 0.,
            activity: 0.,
            input: 0.,
            updated: 0,
            last: 0,
            count: 0,
            plastic: Plastic::new(weights),
        }
    }
    fn integrate(&mut self, model: &Kernel, tick: u32, pos: f64, neg: f64) -> bool {
        // With zero intrinsic current and no autonomous spikes the original
        // dynamics are lazy too. An empty timestamp cannot cross threshold.
        if pos == 0. && neg == 0. {
            return false;
        }
        let last = u64::from(self.last) * DT;
        let mut s = NeuronDynamicsState {
            membrane_potential: self.voltage,
            last_update: SimTime(u64::from(self.updated) * DT),
            refractory_until: SimTime(if self.last == 0 {
                0
            } else {
                last + model.params.refractory_period_us
            }),
            last_spike_time: last,
            last_spike_valid: u32::from(self.last != 0),
            spike_count: u64::from(self.count),
            activity_trace: self.activity,
            input_trace: self.input,
            ..model.blank
        };
        let fired = s
            .integrate_input_with_components(
                &model.params,
                SimTime(u64::from(tick) * DT),
                (pos - neg) as f32,
                (pos + neg) as f32,
                neg as f32,
            )
            .expect("bounded local inputs");
        self.voltage = s.membrane_potential;
        self.activity = s.activity_trace;
        self.input = s.input_trace;
        self.updated = tick;
        self.count = s.spike_count as u32;
        if fired {
            self.last = tick;
        }
        fired
    }
}

struct Kernel {
    params: NeuronDynamicsParams,
    blank: NeuronDynamicsState,
}
impl Kernel {
    fn new() -> Result<Self> {
        let c = neuron(V)?;
        Ok(Self {
            params: c.numerical_params(),
            blank: c.numerical_state(),
        })
    }
}

#[derive(Serialize, Deserialize)]
struct Head {
    n: usize,
    seed: u64,
    tick: u32,
    poisson: PoissonSensoryTransducer,
    sensory: Vec<Neuron>,
    motor: Vec<Neuron>,
    copies: Vec<Neuron>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Input {
    frame: PathBuf,
    feedback: Vec<String>,
}

#[derive(Default)]
struct Metrics {
    spikes: u64,
    ever: u64,
    visual: u64,
    updates: u64,
    traffic: [u64; AREAS],
    up: u64,
    down: u64,
    movement: f64,
    signature: u64,
}

fn sources(i: usize, n: usize) -> [usize; 4] {
    let long = n / AREAS + 17;
    [
        if i == 0 { n - 1 } else { i - 1 },
        if i + 1 == n { 0 } else { i + 1 },
        if i < long { i + n - long } else { i - long },
        if i + long >= n {
            i + long - n
        } else {
            i + long
        },
    ]
}

struct Batch<'a> {
    model: &'a Kernel,
    tick: u32,
    seed: u64,
    previous: &'a [u8],
    vision: &'a [u8; V],
    copy: [bool; 2],
}

fn integrate_region(offset: usize, cells: &mut [Cell], fired: &mut [u8], b: &Batch) -> Metrics {
    let mut m = Metrics::default();
    let n = b.previous.len();
    let width = n / AREAS;
    for (j, (cell, flag)) in cells.iter_mut().zip(fired).enumerate() {
        let i = offset + j;
        let id = code(i, b.seed);
        let visual = b.vision[id as u8 as usize];
        let gain = 0.65 + ((id >> 8) & 65535) as f32 * (0.7 / 65536.);
        let mut pos = f64::from(visual) * f64::from(gain);
        let mut neg = 0.;
        let mut pre = [false; 4];
        m.visual += u64::from(visual);
        if j < 2 * COPY / AREAS && b.copy[j % 2] {
            pos += f64::from(0.9f32);
        }
        for (k, src) in sources(i, n).into_iter().enumerate() {
            if b.previous[src] != 0 {
                m.traffic[src / width] += 1;
                let weight = f64::from(cell.plastic.weights[k]);
                if src % 5 == 0 {
                    neg += weight;
                } else {
                    pos += weight;
                    pre[k] = true;
                }
            }
        }
        let spike = cell.integrate(b.model, b.tick, pos, neg);
        m.updates += u64::from(cell.updated == b.tick);
        *flag = u8::from(spike);
        m.spikes += u64::from(spike);
        m.ever += u64::from(cell.count > 0);
        let (up, down, change) = cell.plastic.step(pre, spike);
        m.up += u64::from(up);
        m.down += u64::from(down);
        m.movement += change;
        m.signature = m.signature.rotate_left(7)
            ^ ((cell.voltage.to_bits() as u64) << 32)
            ^ u64::from(cell.count)
            ^ u64::from(cell.plastic.weights[0].to_bits());
    }
    m
}

// Eight nonoverlapping sources per motor in each region. Only excitatory
// sources are sampled. Both outputs have the same number of connections.
fn motor_sources(n: usize, key: usize) -> impl Iterator<Item = usize> {
    (0..OUT).map(move |j| {
        let base = (2 * j + 1) * (n / (2 * OUT));
        base - base % 5 + 1 + key
    })
}

struct Network {
    h: Head,
    kernel: Kernel,
    cells: Vec<Cell>,
    previous: Vec<u8>,
    next: Vec<u8>,
}

impl Network {
    fn start(n: usize, seed: u64, load: Option<PathBuf>) -> Result<Self> {
        if !(4096..=100_000_000).contains(&n) || !n.is_multiple_of(AREAS) {
            return Err("invalid size".into());
        }
        let (h, cells) = if let Some(path) = load {
            checkpoint::load(&path, n, seed)?
        } else {
            let h = Head {
                n,
                seed,
                tick: 0,
                poisson: PoissonSensoryTransducer::new(seed),
                sensory: (0..V).map(neuron).collect::<Result<_>>()?,
                motor: (V + n..V + n + 2).map(neuron).collect::<Result<_>>()?,
                copies: (V + n + 2..V + n + 4).map(neuron).collect::<Result<_>>()?,
            };
            let mut cells = Vec::new();
            cells.try_reserve_exact(n)?;
            cells.extend((0..n).map(|i| Cell::new(i, seed)));
            (h, cells)
        };
        if h.sensory.len() != V || h.motor.len() != 2 || h.copies.len() != 2 || cells.len() != n {
            return Err("invalid checkpoint populations".into());
        }
        let previous = cells
            .iter()
            .map(|s| u8::from(h.tick != 0 && s.last == h.tick))
            .collect();
        Ok(Self {
            h,
            kernel: Kernel::new()?,
            cells,
            previous,
            next: vec![0; n],
        })
    }

    fn step(&mut self, input: Input) -> Result<Value> {
        let n = self.h.n;
        if self.h.tick > u32::MAX - 4 {
            return Err("timestamp range exhausted".into());
        }
        let start = u64::from(self.h.tick) * DT + 1;
        let frame = Frame::read_ppm(&input.frame)?;
        if (frame.width(), frame.height()) != (1280, 800) {
            return Err("wrong screen size".into());
        }
        for v in VisionEncoder::new(16, 16, 120., Encoding::Brightness)?.encode(&frame)? {
            self.h.poisson.push(ReceptorSignal {
                channel: ChannelId(v.channel),
                at: SimTime(start),
                value: v.rate_hz,
            })?;
        }
        let copy = match input.feedback.as_slice() {
            [] => None,
            [key] if key == "a" => Some(0),
            [key] if key == "d" => Some(1),
            _ => return Err("invalid feedback".into()),
        };
        let mut bins = Vec::new();
        let mut pulses = Vec::new();
        let mut motor = [0u32; 2];
        for sub in 0..4 {
            let time = Instant::now();
            self.h.tick += 1;
            let tick = self.h.tick;
            let at = SimTime(u64::from(tick) * DT);
            let mut incoming = Vec::new();
            self.h.poisson.advance_until(at, &mut incoming)?;
            let mut vision = [0u8; V];
            for v in &incoming {
                let idx = v.channel.0 as usize;
                if self.h.sensory[idx]
                    .integrate_input(v.at, v.amplitude)?
                    .is_some()
                {
                    vision[idx] += 1;
                }
            }
            let mut copied = [false; 2];
            if let Some(key) = copy
                && sub == 0
            {
                copied[key] = self.h.copies[key].integrate_input(at, 1.05)?.is_some();
            }
            let batch = Batch {
                model: &self.kernel,
                tick,
                seed: self.h.seed,
                previous: &self.previous,
                vision: &vision,
                copy: copied,
            };
            let width = n / AREAS;
            let regions = thread::scope(|scope| {
                let jobs: Vec<_> = self
                    .cells
                    .chunks_mut(width)
                    .zip(self.next.chunks_mut(width))
                    .enumerate()
                    .map(|(r, (cells, out))| {
                        let b = &batch;
                        scope.spawn(move || integrate_region(r * width, cells, out, b))
                    })
                    .collect();
                jobs.into_iter()
                    .map(|j| j.join().expect("region failed"))
                    .collect::<Vec<_>>()
            });
            std::mem::swap(&mut self.previous, &mut self.next);
            let mut traffic = [0u64; 64];
            for (dst, m) in regions.iter().enumerate() {
                for (src, &count) in m.traffic.iter().enumerate() {
                    traffic[src * AREAS + dst] = count;
                }
            }
            let mut hits = [0u32; 2];
            let mut arrivals = [0u32; 2];
            for (i, key) in [Key::A, Key::D].into_iter().enumerate() {
                arrivals[i] = motor_sources(n, i)
                    .map(|k| u32::from(self.previous[k]))
                    .sum();
                if arrivals[i] > 0
                    && self.h.motor[i]
                        .integrate_input(at, arrivals[i] as f32 * 0.075)?
                        .is_some()
                {
                    hits[i] = 1;
                    motor[i] += 1;
                    pulses.push(MotorPulse {
                        channel: key.channel(),
                        at_us: at.0,
                        amplitude: 1.,
                    });
                }
            }
            bins.push(json!({"core":regions.iter().map(|r|r.spikes).collect::<Vec<_>>(),
                "traffic":traffic.as_slice(),"visual":vision.iter().map(|&x|u64::from(x)).sum::<u64>(),
                "visual_arrivals":regions.iter().map(|r|r.visual).sum::<u64>(),
                "integrated":regions.iter().map(|r|r.updates).sum::<u64>(),
                "ever":regions.iter().map(|r|r.ever).sum::<u64>(),
                "copy":copied,"motor":hits,"motor_arrivals":arrivals,
                "increase":regions.iter().map(|r|r.up).sum::<u64>(),
                "decrease":regions.iter().map(|r|r.down).sum::<u64>(),
                "movement":regions.iter().map(|r|r.movement).sum::<f64>(),
                "signature":regions.iter().map(|r|format!("{:016x}",r.signature)).collect::<Vec<_>>(),
                "us":time.elapsed().as_micros()}));
        }
        let end = u64::from(self.h.tick) * DT;
        let chosen = decode_ad(&pulses, start, end, AdRule::CountThenFirstSpike, 0)?;
        Ok(
            json!({"start":start,"end":end,"motor":motor,"neurons":n+V+4,
            "synapses":n*5+2*(COPY+OUT),"bins":bins,
            "keys":chosen.map(|k|k.qcode()).into_iter().collect::<Vec<_>>()}),
        )
    }
}

fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    if args == ["--sizes"] {
        println!(
            "{}",
            json!({"cell":size_of::<Cell>(),"plastic":size_of::<Plastic>(),
            "neuron":size_of::<Neuron>(),"synapse":size_of::<Synapse>(),
            "numerical":size_of::<NeuronDynamicsState>(),"pending":2})
        );
        return Ok(());
    }
    if args.len() != 4 {
        return Err("expected SIZE SEED LOAD|- SAVE|-".into());
    }
    let n = args[0].parse()?;
    let seed = args[1].parse()?;
    let mut net = Network::start(n, seed, (args[2] != "-").then(|| PathBuf::from(&args[2])))?;
    println!("{}", json!({"n":n,"tick":net.h.tick,"seed":seed}));
    io::stdout().flush()?;
    for line in io::stdin().lock().lines() {
        let row = net.step(serde_json::from_str(&line?)?)?;
        println!("{row}");
        io::stdout().flush()?;
    }
    if args[3] != "-" {
        checkpoint::save(std::path::Path::new(&args[3]), &net.h, &net.cells)?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    #[test]
    fn exact_checkpoint_continuation_and_corruption() -> Result<()> {
        let dir = std::env::temp_dir().join(format!("nerva-100-{}", std::process::id()));
        fs::create_dir(&dir)?;
        let ppm = dir.join("a.ppm");
        let save = dir.join("state");
        let mut pixels = b"P6\n1280 800\n255\n".to_vec();
        pixels.extend((0..1280 * 800 * 3).map(|i| (i % 245) as u8));
        fs::write(&ppm, pixels)?;
        let input = |key: &str| Input {
            frame: ppm.clone(),
            feedback: vec![key.to_owned()],
        };
        let mut a = Network::start(4096, 71, None)?;
        a.step(input("d"))?;
        checkpoint::save(&save, &a.h, &a.cells)?;
        assert!(checkpoint::save(&save, &a.h, &a.cells).is_err());
        assert!(Network::start(4096, 73, Some(save.clone())).is_err());
        let mut b = Network::start(4096, 71, Some(save.clone()))?;
        for key in ["a", "d", "a"] {
            assert_eq!(a.cells, b.cells);
            assert_eq!(a.previous, b.previous);
            assert_eq!(serde_json::to_value(&a.h)?, serde_json::to_value(&b.h)?);
            let mut left = a.step(input(key))?;
            let mut right = b.step(input(key))?;
            for i in 0..4 {
                left["bins"][i]["us"] = Value::Null;
                right["bins"][i]["us"] = Value::Null;
            }
            assert_eq!(left, right);
        }
        let mut bytes = fs::read(&save)?;
        let ix = bytes.len() - 65;
        bytes[ix] ^= 1;
        fs::write(&save, &bytes)?;
        assert!(checkpoint::load(&save, 4096, 71).is_err());
        fs::remove_dir_all(dir)?;
        Ok(())
    }

    #[test]
    fn boundary_contacts_and_distinct_motor_pools() {
        for n in [
            100_000,
            1_000_000,
            5_000_000,
            10_000_000,
            25_000_000,
            50_000_000,
            100_000_000,
        ] {
            let ids: std::collections::BTreeSet<_> =
                (0..2).flat_map(|k| motor_sources(n, k)).collect();
            assert_eq!(ids.len(), 128);
            assert!(ids.iter().all(|i| *i < n && i % 5 != 0));
            for chunk in 0..8 {
                let base = chunk * (n / 8);
                for i in [base, base + 1, base + 16, base + 17, base + n / 8 - 1] {
                    let a = sources(i, n);
                    assert!(!a.contains(&i));
                    assert_eq!(
                        a.into_iter()
                            .collect::<std::collections::BTreeSet<_>>()
                            .len(),
                        4
                    );
                    for src in a {
                        assert!(src < n && sources(src, n).contains(&i));
                    }
                }
            }
        }
    }
}

#[cfg(test)]
#[path = "hundred/reference.rs"]
mod reference;
