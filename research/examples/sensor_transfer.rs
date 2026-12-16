//! LR-0087. Compare degree-preserving sensory rewiring under the LR-0086 clock.
//! The fixed-size runner mirrors ndm_scale.rs and has an archived anchor.
#[path = "ndm0/senses.rs"]
mod senses;
#[path = "../sensor_transfer/wiring.rs"]
mod wiring;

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

const N: usize = 16384;
#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "lowercase")]
enum Layout {
    Base,
    Strong,
    Carry,
    Plain,
}
#[derive(Clone, Copy, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    family: u64,
    layout: Layout,
    g: usize,
    shuffled: bool,
    frozen: bool,
}
impl Job {
    fn validate(self) -> Result<()> {
        if !matches!(self.g, 1 | 2 | 4 | 8)
            || (self.layout != Layout::Strong && self.g != 1)
            || (self.shuffled && matches!(self.layout, Layout::Base | Layout::Plain))
        {
            return Err("unsupported layout".into());
        }
        Ok(())
    }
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

    negative: bool,
}
impl Site {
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

struct Circuit {
    sim: Tissue,
    budget: Budget,
    geometry: wiring::Geometry,
    layout_hash: u64,
    recipients: Vec<bool>,
    initial_mass: f64,
    negative_mass: f64,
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

fn build(job: Job) -> Result<Circuit> {
    job.validate()?;
    let mut draw = Draw(job.seed);
    let mut net = Network::new();
    let mut sites = Vec::with_capacity(N);
    for i in 0..N {
        let x = (i % 16) as f32;
        let y = ((i % BLOCK) / 16) as f32 / 15.;
        let z = draw.unit();
        let negative = draw.unit() < 0.20 && internal(i);
        let sign = if negative {
            Polarity::Inhibitory
        } else {
            Polarity::Excitatory
        };

        sites.push(Site { x, y, negative });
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

        let p = Position3D::new(x / 15., y, z);
        net.add_neuron(Neuron::new(
            NeuronId(i as u64),
            p,
            sign,
            None,
            cfg,
            SimTime::ZERO,
        )?)?;
    }

    let mut pool = (0..N - 2 * OUTPUTS).collect::<Vec<_>>();
    let wiring = wiring::wire(job, &sites, &mut draw, &mut pool)?;
    let mut budget = Budget::new(N);
    let mut count = 0;
    let mut layout_hash = 0xcbf29ce484222325;
    let mut initial_mass = 0.;
    let mut negative_mass = 0.;
    let mut add = |pre: usize, post: usize, w: f32, delay: u64, plastic: bool| -> Result<()> {
        let a = sites[pre];
        let b = sites[post];
        net.add_synapse(Synapse::new(
            SynapseId(count as u64),
            NeuronId(pre as u64),
            NeuronId(post as u64),
            Weight::new(w)?,
            delay,
            plastic,
        )?)?;

        count += 1;
        layout_hash = update_hash(layout_hash, ((pre as u64) << 32) | post as u64);
        initial_mass += f64::from(w);
        if a.negative {
            negative_mass += f64::from(w);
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

        Ok(())
    };
    for (post, row) in wiring.rows.iter().enumerate() {
        if (COPY..BLOCK).contains(&post) {
            continue;
        }
        for c in row {
            add(c.pre, post, c.weight, 1000, internal(post))?;
        }
    }
    for i in COPY..BLOCK {
        let choices = draw.sources(&mut pool, None, 16);
        for &post in &choices[..16] {
            add(i, post, 1.7, 500, false)?;
        }
    }

    if net.neuron_count() != N || net.synapse_count() != (N - OUTPUTS) * DEGREE + OUTPUTS * 16 {
        return Err("invalid size".into());
    }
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

    sim.set_learning_enabled(!job.frozen);
    sim.set_dynamics_auditing(true);
    Ok(Circuit {
        sim,
        budget,
        geometry: wiring.audit,
        recipients: wiring.recipients,
        layout_hash,
        initial_mass,
        negative_mass,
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

    abs_charge: f64,
    selected_positive: f64,
    selected_negative: f64,
    max_selected: f32,
    histogram: [usize; 17],
    selected_spikes: usize,
    possible: usize,
    confirmed: usize,
    max_rest: f32,
    min_threshold: Option<f32>,
    refractory: usize,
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

    let mut incoming = vec![0usize; N];
    let mut seen = BTreeSet::new();
    let mut last = 0;
    for event in c.sim.drain_event_log().into_events() {
        match event {
            ObservationEvent::SynapticArrival {
                time,
                target,
                source,
                amplitude,
                ..
            } => {
                t.arrivals += 1;
                t.abs_charge += f64::from(amplitude.abs());
                let id = target.0 as usize;
                if time.0 == at + 3001 && c.recipients[id] && index >= 10 {
                    if source.0 >= 240 {
                        return Err("non-sensory input at probe".into());
                    }
                    incoming[id] += 1;
                    t.max_selected = t.max_selected.max(amplitude.abs());
                    t.selected_positive += f64::from(amplitude.max(0.));
                    t.selected_negative += f64::from(amplitude.min(0.));
                }
            }
            ObservationEvent::NeuronIntegrated {
                time,
                target,
                potential_before,
                threshold,
                refractory_until,
                spiked,
                ..
            } if time.0 == at + 3001 && index >= 10 && c.recipients[target.0 as usize] => {
                let amount = incoming[target.0 as usize];
                if !(1..=16).contains(&amount) {
                    return Err("unexpected convergence".into());
                }
                t.histogram[amount] += 1;
                t.possible += usize::from(amount >= 3);
                t.confirmed += usize::from(amount >= 3 && spiked);
                t.selected_spikes += usize::from(spiked);
                t.max_rest = t.max_rest.max(potential_before);
                t.min_threshold = Some(t.min_threshold.unwrap_or(f32::INFINITY).min(threshold));
                t.refractory += usize::from(time < refractory_until);
            }
            ObservationEvent::SpikeEmitted(e) => {
                let id = e.neuron_id.0 as usize;
                let dt = e.time.0 - at;
                t.spikes.push((dt, id));
                seen.insert(id);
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

    if index >= 10 {
        t.histogram[0] =
            c.recipients.iter().filter(|&&b| b).count() - t.histogram.iter().sum::<usize>();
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
        let t = tick(&mut c, index, pending, &pulses, !job.frozen)?;
        eye.previous = Some(frame.clone());
        pending = t.issued;
        ticks.push(t);
    }
    let live_us = timer.elapsed().as_micros() - build_us;
    let log = ticks.iter().map(|t| &t.spikes).collect::<Vec<_>>();
    let hash = spike_hash(&postcard::to_stdvec(&log)?);
    let mut probes = vec![];
    c.sim.set_learning_enabled(false);

    let scattered = Draw(job.family ^ 0x851244)
        .sample(240, None, OUTPUTS * 16)
        .chunks_exact(16)
        .map(|p| p.to_vec())
        .collect::<Vec<_>>();
    for set in [&ports, &scattered] {
        for skip in [0, 4] {
            for p in set {
                let mut probe = Frame::blank();
                probe.toggle(&p[skip..]);
                let (pulses, _) = eye.sense(&probe, None)?;
                let t = tick(&mut c, 10 + probes.len() as u64, None, &pulses, false)?;
                probes.push(t);
            }
        }
    }
    let assay_us = timer.elapsed().as_micros() - live_us - build_us;
    Ok(json!({
        "times":{"build_us":build_us,"loop_us":live_us,"assay_us":assay_us},

        "data":{"job":job,"n":c.sim.network().neuron_count(),"s":c.sim.network().synapse_count(),
        "layout_hash":c.layout_hash,"geometry":c.geometry,"initial_mass":c.initial_mass,
        "negative_mass":c.negative_mass,"ports":ports,"scattered":scattered,
        "first_second":hash,"ticks":ticks,"probes":probes}
    }))
}
fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &session(job)?)?;
    Ok(())
}

#[test]
fn invalid_design_is_rejected() {
    let mut j = Job {
        seed: 1,
        family: 2,
        g: 1,
        layout: Layout::Carry,
        shuffled: true,
        frozen: false,
    };
    assert!(j.validate().is_ok());
    j.g = 2;
    assert!(j.validate().is_err());
    j.layout = Layout::Strong;
    j.g = 0;
    assert!(j.validate().is_err());
}
