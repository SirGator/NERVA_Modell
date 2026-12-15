//! LR-0086. Scale NDM-0 static while keeping seven external effectors.
//! One worker, fixed topology, no architectural role for the measured fields.
#[path = "ndm0/senses.rs"]
mod senses;

use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::{
        GraphBuilder,
        budget::{BudgetSide, ContactBudget},
    },
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::BTreeSet;
use std::time::Instant;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Tissue = Simulation<PairStdp>;
const OUTPUTS: usize = 7;
const BODY: usize = 242; // original retina count in senses.rs
const COPY: usize = BODY + OUTPUTS;
const BLOCK: usize = 256;
const STEP: u64 = 100_000;
const DEGREE: usize = 64;
const MAX_N: usize = 65536;

#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "lowercase")]
enum Arm {
    Base,
    Frozen,
    Fixed,
    Fraction,
    Density,
    Low,
    High,
    Split,
    Repeat,
}

#[derive(Clone, Copy, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Job {
    n: usize,
    seed: u64,
    family: u64,
    arm: Arm,
}

fn internal(id: usize) -> bool {
    !(BODY..BLOCK).contains(&id)
}
fn real(index: usize) -> usize {
    if index < BODY {
        index
    } else {
        index + BLOCK - BODY
    }
}

impl Job {
    fn body(&self) -> usize {
        self.n - 2 * OUTPUTS
    }
    fn total(&self) -> usize {
        let b = self.body();
        match self.arm {
            Arm::Fixed => BODY * DEGREE,
            Arm::Fraction => {
                let d = MAX_N - 2 * OUTPUTS - 1;
                (b * (b - 1) * DEGREE + d / 2) / d
            }
            _ => b * DEGREE,
        }
    }
    fn degree(&self, id: usize) -> usize {
        if !internal(id) {
            return DEGREE;
        }
        let j = if id < BODY { id } else { id - 2 * OUTPUTS };
        self.total() * (j + 1) / self.body() - self.total() * j / self.body()
    }
    fn scale(&self) -> f32 {
        if self.arm == Arm::Density {
            (self.n as f32 / BLOCK as f32).cbrt()
        } else {
            1.
        }
    }
    fn layers(&self) -> usize {
        match self.arm {
            Arm::Split => self.n / BLOCK,
            Arm::Repeat => (self.n / BLOCK).min(16),
            _ => 1,
        }
    }
    fn project(&self, input: &[(usize, f32)]) -> Vec<(usize, f32)> {
        let layers = self.layers();
        let denominator = if self.arm == Arm::Split {
            layers as f32
        } else {
            1.
        };
        (0..layers)
            .flat_map(|layer| {
                input
                    .iter()
                    .map(move |&(i, x)| (i + BLOCK * layer, x / denominator))
            })
            .collect()
    }
}

struct Draw(u64);
impl Draw {
    fn number(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let x = (self.0 ^ (self.0 >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        let y = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
        y ^ (y >> 31)
    }
    fn unit(&mut self) -> f32 {
        (self.number() >> 40) as f32 / 16777216.
    }
    // Reference retinal masks use the small original shuffle.
    fn sample(&mut self, n: usize, except: Option<usize>, count: usize) -> Vec<usize> {
        let mut v = (0..n).filter(|i| Some(*i) != except).collect::<Vec<_>>();
        for j in 0..count {
            let at = j + (self.number() % (v.len() - j) as u64) as usize;
            v.swap(j, at);
        }
        v.truncate(count);
        v
    }

    // Same partial Fisher-Yates draw on a compact source interval. Undo only
    // the touched swaps. Prefixes therefore agree for different degree limits.
    fn sources(
        &mut self,
        pool: &mut [usize],
        post: Option<usize>,
        count: usize,
    ) -> [usize; DEGREE] {
        let except = post
            .filter(|i| internal(*i))
            .map(|i| if i < BODY { i } else { i - 2 * OUTPUTS });
        let len = pool.len() - usize::from(except.is_some());
        let mut chosen = [0; DEGREE];
        let mut swaps = [0; DEGREE];
        for i in 0..count {
            swaps[i] = i + (self.number() % (len - i) as u64) as usize;
            pool.swap(i, swaps[i]);
            let x = pool[i];
            chosen[i] = real(x + usize::from(except.is_some_and(|j| x >= j)));
        }
        for i in (0..count).rev() {
            pool.swap(i, swaps[i]);
        }
        chosen
    }
}

#[derive(Clone, Copy)]
struct Site {
    x: f32,
    y: f32,
    z: f32,
    negative: bool,
}
impl Site {
    fn memberships(self) -> [f64; 3] {
        let y = f64::from(self.y);
        [(1. - y).powi(2), 2. * y * (1. - y), y.powi(2)]
    }
    fn planar(self, b: Self) -> f32 {
        let dx = self.x - b.x;
        let dy = 15. * self.y - 15. * b.y;
        (dx * dx + dy * dy).sqrt()
    }
}

fn update_hash(mut h: u64, v: u64) -> u64 {
    for b in v.to_le_bytes() {
        h = (h ^ (b as u64)).wrapping_mul(0x100000001b3);
    }
    h
}
fn spike_hash(bytes: &[u8]) -> u64 {
    bytes.iter().fold(0xcbf29ce484222325, |h, &v| {
        (h ^ u64::from(v)).wrapping_mul(0x100000001b3)
    })
}

#[derive(Serialize, Default)]
struct Anatomy {
    n: usize,
    s: usize,
    interior: usize,
    negative: usize,
    min_in: usize,
    max_in: usize,
    zero_in: usize,
    zero_out: usize,
    local: usize,
    mean_length: f64,
    weight_sum: f64,
    negative_sum: f64,
    mass: [f64; 3],
    contacts: [[f64; 3]; 3],
    layout_hash: u64,
}

struct Budget {
    out: Vec<f64>,
    inn: Vec<f64>,
    dirty_out: BTreeSet<usize>,
    dirty_in: BTreeSet<usize>,
}
impl Budget {
    fn new(n: usize) -> Self {
        Self {
            out: vec![0.; n],
            inn: vec![0.; n],
            dirty_out: BTreeSet::new(),
            dirty_in: BTreeSet::new(),
        }
    }
    fn register(&mut self, sim: &Tissue, id: SynapseId) -> Result<()> {
        let edge = sim.network().synapse(id).ok_or("lost contact")?;
        self.dirty_out.insert(edge.pre().0 as usize);
        self.dirty_in.insert(edge.post().0 as usize);
        Ok(())
    }
    // A cap can only become violated following an increase. STDP is the sole
    // source of increases and both projections are non-increasing per contact.
    fn project(&mut self, sim: &mut Tissue) -> Result<usize> {
        let mut limited = 0;
        for (side, dirty, maximum) in [
            (BudgetSide::Outgoing, &mut self.dirty_out, &self.out),
            (BudgetSide::Incoming, &mut self.dirty_in, &self.inn),
        ] {
            let bounds = dirty
                .iter()
                .map(|&i| {
                    (
                        NeuronId(i as u64),
                        ContactBudget {
                            maximum: maximum[i],
                            reserve: Weight::ZERO,
                        },
                    )
                })
                .collect::<Vec<_>>();
            limited += side.apply(sim, &bounds)?.limited;
            dirty.clear();
        }
        Ok(limited)
    }
}

struct Circuit {
    sites: Vec<Site>,
    sim: Tissue,
    budget: Budget,
    anatomy: Anatomy,
}

fn build(job: Job) -> Result<Circuit> {
    if ![256, 1024, 4096, 16384, 65536].contains(&job.n) {
        return Err("unsupported size".into());
    }
    let mut draw = Draw(job.seed);
    let mut net = Network::new();
    let mut sites = Vec::with_capacity(job.n);
    let scale = job.scale();
    let mut anatomy = Anatomy {
        min_in: usize::MAX,
        layout_hash: 0xcbf29ce484222325,
        ..Default::default()
    };
    for i in 0..job.n {
        let x = (i % 16) as f32;
        let y = ((i % BLOCK) / 16) as f32 / 15.;
        let y = match job.arm {
            Arm::Low if i >= BLOCK => y * y,
            Arm::High if i >= BLOCK => 1. - (1. - y).powi(2),
            _ => y,
        };
        let z = draw.unit();
        let negative = draw.unit() < 0.20 && internal(i);
        let sign = if negative {
            Polarity::Inhibitory
        } else {
            Polarity::Excitatory
        };
        let site = Site { x, y, z, negative };
        for (a, b) in anatomy.mass.iter_mut().zip(site.memberships()) {
            *a += b;
        }
        anatomy.negative += usize::from(negative);
        sites.push(site);
        let motor = (BODY..COPY).contains(&i);
        let mut cfg = NeuronConfig {
            threshold: 1.,
            reset_potential: 0.,
            resting_potential: 0.,
            membrane_tau_us: if motor { 100000. } else { 3500. + 4500. * y },
            refractory_period_us: if motor { 9000 } else { 6000 },
            ..Default::default()
        };
        if motor {
            cfg.intrinsic.intrinsic_drive = 16. + 7. * draw.unit();
            cfg.intrinsic.threshold_adaptation_gain = 0.09;
            cfg.intrinsic.threshold_adaptation_tau_us = 160000.;
        } else if internal(i) {
            cfg.intrinsic.threshold_adaptation_gain = 0.20 + 0.10 * (1. - y);
            cfg.intrinsic.threshold_adaptation_tau_us = 80000.;
        }
        let p = Position3D::new(x / 15. * scale, y * scale, z * scale);
        net.add_neuron(Neuron::new(
            NeuronId(i as u64),
            p,
            sign,
            None,
            cfg,
            SimTime::ZERO,
        )?)?;
    }
    let mut budget = Budget::new(job.n);
    let mut add = |pre: usize, post: usize, w: f32, delay: u64, plastic: bool| -> Result<()> {
        let a = sites[pre];
        let b = sites[post];
        net.add_synapse(Synapse::new(
            SynapseId(anatomy.s as u64),
            NeuronId(pre as u64),
            NeuronId(post as u64),
            Weight::new(w)?,
            delay,
            plastic,
        )?)?;
        anatomy.s += 1;
        anatomy.layout_hash = update_hash(anatomy.layout_hash, ((pre as u64) << 32) | post as u64);
        anatomy.weight_sum += f64::from(w);
        if a.negative {
            anatomy.negative_sum += f64::from(w);
        }
        let d = a.planar(b);
        anatomy.mean_length += f64::from(scale * ((d / 15.).powi(2) + (a.z - b.z).powi(2)).sqrt());
        if plastic {
            anatomy.interior += 1;
            anatomy.local += usize::from(d <= 2.5);
        }
        if internal(pre) {
            budget.out[pre] += f64::from(w)
                * if plastic {
                    1.5 + 0.30 * f64::from(a.y)
                } else {
                    1.
                };
        }
        if internal(post) {
            budget.inn[post] += f64::from(w)
                * if plastic {
                    1.10 + 0.30 * f64::from(b.y)
                } else {
                    1.
                };
        }
        for (row, source) in anatomy.contacts.iter_mut().zip(a.memberships()) {
            for (slot, target) in row.iter_mut().zip(b.memberships()) {
                *slot += source * target;
            }
        }
        Ok(())
    };
    let mut pool = (0..job.body()).collect::<Vec<_>>();
    for post in (0..job.n).filter(|i| !(COPY..BLOCK).contains(i)) {
        let choices = draw.sources(&mut pool, Some(post), DEGREE);
        for &pre in &choices[..job.degree(post)] {
            let d = sites[pre].planar(sites[post]);
            let w = if internal(post) {
                0.024 + 0.37 / (1. + (d / 2.5).powi(4))
            } else {
                0.016
            };
            add(pre, post, w, 1000, internal(post))?;
        }
    }
    for i in COPY..BLOCK {
        let choices = draw.sources(&mut pool, None, 16);
        for &post in &choices[..16] {
            add(i, post, 1.7, 500, false)?;
        }
    }
    anatomy.n = net.neuron_count();
    for i in (0..job.n).filter(|i| internal(*i)) {
        let id = NeuronId(i as u64);
        let degree = net.incoming_synapse_ids(id).len();
        anatomy.min_in = anatomy.min_in.min(degree);
        anatomy.max_in = anatomy.max_in.max(degree);
        anatomy.zero_in += usize::from(degree == 0);
        anatomy.zero_out += usize::from(net.outgoing_synapse_ids(id).is_empty());
    }
    if anatomy.s != net.synapse_count() || anatomy.interior != job.total() || anatomy.n != job.n {
        return Err("unrealized graph".into());
    }
    anatomy.mean_length /= anatomy.s as f64;
    let params = LearningConfig {
        enabled: true,
        a_plus: 0.016,
        a_minus: 0.024,
        tau_plus_us: 3000.,
        tau_minus_us: 3000.,
        stdp_window_us: 750,
        max_weight: 0.44,
        ..Default::default()
    };
    let mut sim = GraphBuilder::new(
        net,
        PairStdp::try_from_config(&params)?,
        RuntimeConfig::default(),
        5.,
    )
    .build()?;
    sim.set_learning_enabled(job.arm != Arm::Frozen);
    Ok(Circuit {
        sites,
        sim,
        budget,
        anatomy,
    })
}

#[derive(Default, Serialize)]
struct Tick {
    issued: Option<usize>,
    charge: f64,
    pulses: usize,
    spikes: Vec<(u64, usize)>,
    active: usize,
    arrivals: usize,
    changes: usize,
    limited: usize,
    spike_mass: [f64; 3],
    primary: Vec<usize>,
    secondary: Vec<usize>,
    prior: Vec<usize>,
}
fn tick(
    c: &mut Circuit,
    index: u64,
    pending: Option<usize>,
    input: &[(usize, f32)],
    learn: bool,
) -> Result<Tick> {
    let at = index * STEP;
    let mut t = Tick::default();
    if let Some(i) = pending {
        c.sim
            .schedule_external_input(SimTime(at + 1), NeuronId((COPY + i) as u64), 1.6)?;
    }
    for &(id, w) in input {
        t.charge += f64::from(w);
        t.pulses += 1;
        c.sim
            .schedule_external_input(SimTime(at + 2001), NeuronId(id as u64), w)?;
    }
    // All sampling times are absolute. No checkpoint and no empty graph
    // transaction at an idle tail is needed for this fixed-topology loop.
    c.sim.run_until(SimTime(at + STEP))?;
    let mut seen = BTreeSet::new();
    let mut last = 0;
    for event in c.sim.drain_event_log().into_events() {
        match event {
            ObservationEvent::SynapticArrival { .. } => t.arrivals += 1,
            ObservationEvent::SpikeEmitted(e) => {
                let id = e.neuron_id.0 as usize;
                let dt = e.time.0 - at;
                t.spikes.push((dt, id));
                seen.insert(id);
                for (sum, portion) in t.spike_mass.iter_mut().zip(c.sites[id].memberships()) {
                    *sum += portion;
                }
                if (BODY..COPY).contains(&id) {
                    t.issued = if last == dt { None } else { Some(id - BODY) };
                    last = dt;
                }
                if internal(id) {
                    match dt {
                        1501 => t.prior.push(id),
                        2001 => t.primary.push(id),
                        3001 => t.secondary.push(id),
                        _ => {}
                    }
                }
            }
            ObservationEvent::WeightChanged { synapse_id, .. } => {
                if !learn {
                    return Err("weight change in frozen phase".into());
                }
                c.budget.register(&c.sim, synapse_id)?;
                t.changes += 1;
            }
            _ => {}
        }
    }
    t.active = seen.len();
    if learn && (index + 1).is_multiple_of(2) {
        t.limited = c.budget.project(&mut c.sim)?;
    }
    Ok(t)
}

fn session(job: Job) -> Result<Value> {
    use senses::{Frame, Retina};
    let timer = Instant::now();
    let mut c = build(job)?;
    let build_us = timer.elapsed().as_micros();
    let ports = senses::ports(job.family);
    let mut eye = Retina::new(job.family);
    eye.validate()?;
    let mut frame = Frame::blank();
    let mut pending: Option<usize> = None;
    let mut ticks = vec![];
    for index in 0..10 {
        if let Some(i) = pending {
            frame.toggle(&ports[i]);
        }
        let (pulses, _) = eye.sense(&frame, eye.previous.as_ref())?;
        let t = tick(
            &mut c,
            index,
            pending,
            &job.project(&pulses),
            job.arm != Arm::Frozen,
        )?;
        eye.previous = Some(frame.clone());
        pending = t.issued;
        ticks.push(t);
    }
    let live_us = timer.elapsed().as_micros() - build_us;
    let log = ticks.iter().map(|t| &t.spikes).collect::<Vec<_>>();
    let hash = spike_hash(&postcard::to_stdvec(&log)?);
    let mut probes = vec![];
    c.sim.set_learning_enabled(false);
    for skip in [0, 4] {
        for p in &ports {
            let mut probe = Frame::blank();
            probe.toggle(&p[skip..]);
            let (pulses, _) = eye.sense(&probe, None)?;
            let t = tick(
                &mut c,
                10 + probes.len() as u64,
                None,
                &job.project(&pulses),
                false,
            )?;
            probes.push(t);
        }
    }
    let assay_us = timer.elapsed().as_micros() - live_us - build_us;
    Ok(json!({
        "times":{"build_us":build_us,"loop_us":live_us,"assay_us":assay_us},
        "data":{"job":job,"anatomy":c.anatomy,"ports":ports,"scale":job.scale(),
            "layers":job.layers(),"first_second":hash,"ticks":ticks,"probes":probes}
    }))
}

fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &session(job)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn exact_subsets_without_quadratic_storage() {
        for n in [256, 1024] {
            let mut a = Draw(99);
            let mut b = Draw(99);
            let mut pool = (0..n - 2 * OUTPUTS).collect::<Vec<_>>();
            for target in [None, Some(0), Some(230), Some(244), Some(n - 1)] {
                let got = a.sources(&mut pool, target, 64);
                let idx = target
                    .filter(|x| internal(*x))
                    .map(|x| if x < BODY { x } else { x - 2 * OUTPUTS });
                let want = b
                    .sample(n - 2 * OUTPUTS, idx, 64)
                    .into_iter()
                    .map(real)
                    .collect::<Vec<_>>();
                assert_eq!(got.as_slice(), want.as_slice());
                assert!(pool.iter().copied().eq(0..pool.len()));
            }
        }
    }
    #[test]
    fn cells_and_doses() {
        for n in [256, 1024, 4096, 16384, 65536] {
            let mut job = Job {
                n,
                seed: 1,
                family: 1,
                arm: Arm::Split,
            };
            let p = job.project(&[(0, 1.25), (241, 0.5)]);
            assert_eq!(p.iter().map(|(_, x)| *x).sum::<f32>(), 1.75);
            assert!(p.iter().all(|(i, _)| internal(*i) && *i < n));
            for arm in [Arm::Base, Arm::Fraction, Arm::Fixed] {
                job.arm = arm;
                assert_eq!(
                    (0..n)
                        .filter(|i| internal(*i))
                        .map(|i| job.degree(i))
                        .sum::<usize>(),
                    job.total()
                );
            }
        }
    }
}
