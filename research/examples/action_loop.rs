//! LR-0084. Spontaneous motor spikes, mechanical constraints and sensory return.
//! A trial has no training labels. Only the body or a prerecorded movement
//! supplies external pulses during development. Diagnostic forks are disposable.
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
    runtime::{GeometryUpdate, ObservationEvent, Simulation},
};
use serde::Deserialize;
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Tissue = Simulation<PairStdp>;
type Spike = (u64, u64);
type Tape = Vec<(u64, usize)>;
const N: usize = 192;
const D: usize = 48;
const STEP: u64 = 500;
const EPOCH: u64 = 1_280_000;
const LIMIT: u64 = 4 * EPOCH;
const MOTORS: usize = 4;
const CELLS: usize = 16;
const OUT_START: u64 = N as u64;
const WIDTH: u64 = 16_000;

#[derive(Clone, Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    sensors: [[u64; CELLS]; MOTORS],
    coupling: [usize; MOTORS],
    learning: bool,
    drive: bool,
    adaptation: bool,
    blocked: bool,
    feedback_us: u64,
    axes: Vec<usize>,
    playback: Option<Tape>,
    habituation: bool,
    budget: Option<BudgetSide>,
}

impl Job {
    fn validate(&self) -> Result<()> {
        let mut sensors = self.sensors.into_iter().flatten().collect::<Vec<_>>();
        sensors.sort_unstable();
        sensors.dedup();
        let mut dirs = self.coupling;
        dirs.sort_unstable();
        if sensors.len() != 4 * CELLS
            || sensors.last().is_none_or(|&j| j >= N as u64)
            || dirs != [0, 1, 2, 3]
            || ![2000, 9000].contains(&self.feedback_us)
            || ![4, 16].contains(&self.axes.len())
            || self.axes.iter().any(|&axis| axis > 1)
        {
            return Err("invalid wiring or times".into());
        }
        if let Some(tape) = &self.playback
            && (tape.windows(2).any(|p| p[0].0 >= p[1].0)
                || tape.iter().any(|&(t, v)| t == 0 || t > LIMIT || v >= 4))
        {
            return Err("invalid motion tape".into());
        }
        Ok(())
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
    fn choose(&mut self, except: usize, n: usize) -> Vec<usize> {
        let mut v = (0..N).filter(|&j| j != except).collect::<Vec<_>>();
        for i in 0..n {
            let width = (v.len() - i) as u64;
            let ceiling = u64::MAX - u64::MAX % width;
            let mut r = self.number();
            while r >= ceiling {
                r = self.number();
            }
            v.swap(i, i + (r % width) as usize);
        }
        v.truncate(n);
        v
    }
}

// Neither the mechanical coupling nor the receptive addresses enter graph construction.
fn build(seed: u64, drive: bool, adaptation: bool) -> Result<Tissue> {
    let mut draw = Draw(seed);
    let mut net = Network::new();
    for i in 0..N + MOTORS {
        let p = Position3D::new(draw.unit(), draw.unit(), draw.unit());
        let motor = i >= N;
        let sign = if draw.unit() < 0.20 && !motor {
            Polarity::Inhibitory
        } else {
            Polarity::Excitatory
        };
        let mut cfg = NeuronConfig {
            threshold: 1.,
            reset_potential: 0.,
            resting_potential: 0.,
            membrane_tau_us: if motor { 100000. } else { 4000. },
            refractory_period_us: if motor { 9000 } else { 6000 },
            ..Default::default()
        };
        if motor {
            let current = 17.0 + 10.0 * draw.unit();
            cfg.intrinsic.intrinsic_drive = if drive { current } else { 0. };
        } else if adaptation {
            cfg.intrinsic.threshold_adaptation_gain = 0.22;
            cfg.intrinsic.threshold_adaptation_tau_us = 80_000.;
        }
        net.add_neuron(Neuron::new(
            NeuronId(i as u64),
            p,
            sign,
            None,
            cfg,
            SimTime::ZERO,
        )?)?;
    }
    // Weak recurrent feedback into output cells can change the next movement.
    for post in 0..N + MOTORS {
        for (slot, pre) in draw.choose(post, D).into_iter().enumerate() {
            net.add_synapse(Synapse::new(
                SynapseId((post * D + slot) as u64),
                NeuronId(pre as u64),
                NeuronId(post as u64),
                Weight::new(if post < N { 0.065 } else { 0.013 })?,
                1000,
                post < N,
            )?)?;
        }
    }
    // Motor spikes propagate along ordinary random axon branches, including failed actions.
    for m in 0..MOTORS {
        for (slot, target) in draw.choose(N, CELLS).into_iter().enumerate() {
            net.add_synapse(Synapse::new(
                SynapseId(((N + MOTORS) * D + m * CELLS + slot) as u64),
                NeuronId(OUT_START + m as u64),
                NeuronId(target as u64),
                Weight::new(1.7)?,
                500,
                false,
            )?)?;
        }
    }
    let params = LearningConfig {
        enabled: true,
        a_plus: 0.032,
        a_minus: 0.024,
        tau_plus_us: 3000.,
        tau_minus_us: 3000.,
        stdp_window_us: 1100,
        max_weight: 0.82,
        ..Default::default()
    };
    Ok(GraphBuilder::new(
        net,
        PairStdp::try_from_config(&params)?,
        RuntimeConfig::default(),
        5.,
    )
    .build()?)
}

fn stimulate(s: &mut Tissue, at: u64, cells: &[u64]) -> Result<()> {
    for &j in cells {
        s.schedule_external_input(SimTime(at), NeuronId(j), 1.6)?;
    }
    Ok(())
}

#[derive(Default)]
struct Log {
    spikes: Vec<Spike>,
    arrivals: usize,
    changes: usize,
}
fn advance(s: &mut Tissue, to: u64, log: &mut Log) -> Result<()> {
    s.run_until(SimTime(to))?;
    for ev in s.drain_event_log().into_events() {
        match ev {
            ObservationEvent::SpikeEmitted(e) => log.spikes.push((e.time.0, e.neuron_id.0)),
            ObservationEvent::WeightChanged { .. } => log.changes += 1,
            ObservationEvent::SynapticArrival { .. } => log.arrivals += 1,
            _ => {}
        }
    }
    Ok(())
}

fn fork(s: &Tissue) -> Result<Tissue> {
    let mut copy = s.diagnostic_fork()?;
    copy.set_learning_enabled(false);
    Ok(copy)
}

fn probe(
    s: &Tissue,
    at: u64,
    offset: u64,
    root: Option<usize>,
    cut: Option<usize>,
) -> Result<Value> {
    let mut copy = fork(s)?;
    let t = at + offset;
    let mut log = Log::default();
    advance(&mut copy, t - 1, &mut log)?;
    if let Some(m) = cut {
        let mut update = GeometryUpdate::default();
        for edge in s
            .network()
            .synapses()
            .filter(|e| e.pre().0 == OUT_START + m as u64)
        {
            update.enabled.push((edge.id(), false));
        }
        if update.enabled.len() != CELLS {
            return Err("cut size".into());
        }
        // Previously emitted impulses keep their original amplitudes.
        copy.apply_geometry(SimTime(t - 1), update)?;
    }
    if let Some(m) = root {
        stimulate(&mut copy, t, &[OUT_START + m as u64])?;
    }
    advance(&mut copy, t + 1500, &mut log)?;
    if log.changes != 0 {
        return Err("learning on probe".into());
    }
    let fired = |lag| {
        log.spikes
            .iter()
            .filter_map(|&(us, id)| (us == t + lag).then_some(id))
            .collect::<Vec<_>>()
    };
    Ok(json!({"offset":offset,"root":root,"cut":cut,
        "onset":fired(0),"collateral":fired(500),"later":fired(1500)}))
}

fn checkpoint(s: &Tissue, at: u64) -> Result<Value> {
    let mut reads = vec![];
    for offset in [12_000, 28_000, 44_000] {
        reads.push(probe(s, at, offset, None, None)?);
        for m in 0..MOTORS {
            reads.push(probe(s, at, offset, Some(m), None)?);
            if at == LIMIT {
                reads.push(probe(s, at, offset, Some(m), Some(m))?);
                reads.push(probe(s, at, offset, Some(m), Some((m + 1) % MOTORS))?);
            }
        }
    }
    Ok(json!({"at":at,"reads":reads}))
}

fn challenge(s: &Tissue, ports: &[[u64; CELLS]; 4]) -> Result<Value> {
    let mut replies = vec![];
    for old in 0..MOTORS {
        let mut base = fork(s)?;
        let mut log = Log::default();
        let mut stimuli = vec![];
        for i in 1..=8 {
            let t = WIDTH * i;
            stimulate(&mut base, t, &ports[old])?;
            let start = log.spikes.len();
            advance(&mut base, t, &mut log)?;
            stimuli.push(
                log.spikes[start..]
                    .iter()
                    .filter_map(|&(u, id)| (u == t).then_some(id))
                    .collect::<Vec<_>>(),
            );
        }
        let mut tests = vec![];
        for (dt, channel) in [(WIDTH, old), (WIDTH, (old + 1) % 4), (400_000, old)] {
            let mut test = fork(&base)?;
            let t = 8 * WIDTH + dt;
            stimulate(&mut test, t, &ports[channel])?;
            let mut events = Log::default();
            advance(&mut test, t, &mut events)?;
            if events.changes > 0 || log.changes > 0 {
                return Err("challenge learning".into());
            }
            tests.push(
                events
                    .spikes
                    .iter()
                    .filter_map(|&(u, id)| (u == t).then_some(id))
                    .collect::<Vec<_>>(),
            );
        }
        replies.push(json!({"source":old,"series":stimuli,"tests":tests}));
    }
    Ok(json!(replies))
}

#[derive(Default)]
struct Body {
    xy: [i64; 2],
    free_at: u64,
}
impl Body {
    fn translate(&mut self, direction: usize) -> usize {
        let before = self.xy;
        let axis = direction / 2;
        self.xy[axis] += if direction.is_multiple_of(2) { 1 } else { -1 };
        // The signed sensor is driven by actual displacement, including external motion.
        let dx = self.xy[0] - before[0];
        let dy = self.xy[1] - before[1];
        match (dx, dy) {
            (1, 0) => 0,
            (-1, 0) => 1,
            (0, 1) => 2,
            (0, -1) => 3,
            _ => unreachable!(),
        }
    }
    fn resolve(
        &mut self,
        candidates: &[Spike],
        at: u64,
        axis: usize,
        job: &Job,
    ) -> (&'static str, Option<(u64, usize)>) {
        if candidates.is_empty() {
            return ("wait", None);
        }
        if candidates.len() > 1 {
            return ("conflict", None);
        }
        let (t, root) = candidates[0];
        if job.playback.is_some() {
            return ("detached", None);
        }
        if job.blocked {
            return ("held", None);
        }
        let d = job.coupling[(root - OUT_START) as usize];
        if d / 2 != axis {
            return ("rail", None);
        }
        if at < self.free_at {
            return ("busy", None);
        }
        self.free_at = at + 4000;
        ("move", Some((t, self.translate(d))))
    }
}

fn run(j: &Job) -> Result<Value> {
    j.validate()?;
    let mut sim = build(j.seed, j.drive, j.adaptation)?;
    sim.set_learning_enabled(j.learning);
    let limits = if let Some(side) = j.budget {
        if !j.learning {
            return Err("budget requires active plasticity".into());
        }
        let mut sums = vec![0.0; N + MOTORS];
        for e in sim.network().synapses() {
            let owner = match side {
                BudgetSide::Outgoing => e.pre(),
                BudgetSide::Incoming => e.post(),
            };
            sums[owner.0 as usize] += f64::from(e.weight().get());
        }
        sums.into_iter()
            .enumerate()
            .map(|(i, sum)| {
                (
                    NeuronId(i as u64),
                    ContactBudget {
                        maximum: 3.0 * sum,
                        reserve: Weight::ZERO,
                    },
                )
            })
            .collect::<Vec<_>>()
    } else {
        Vec::new()
    };
    let (mut applications, mut limited, mut edits, mut removed) = (0, 0usize, 0usize, 0.);
    let before = if j.habituation {
        challenge(&sim, &j.sensors)?
    } else {
        Value::Null
    };
    let mut checks = vec![checkpoint(&sim, 0)?];
    let mut body = Body::default();
    let mut tape = Tape::new();
    let incoming = j.playback.as_deref().unwrap_or(&[]);
    let mut cursor = 0;
    let mut decisions = vec![];
    let mut intervals = vec![];
    let mut waits = 0;
    let mut log = Log::default();
    let span = LIMIT / (j.axes.len() as u64);
    for step in 1..=LIMIT / STEP {
        let at = step * STEP;
        let start = log.spikes.len();
        advance(&mut sim, at, &mut log)?;
        let roots = log.spikes[start..]
            .iter()
            .filter(|&&(_, i)| i >= OUT_START)
            .copied()
            .collect::<Vec<_>>();
        let phase = ((at - 1) / span) as usize;
        let (status, mut motion) = body.resolve(&roots, at, j.axes[phase], j);
        if roots.is_empty() {
            waits += 1;
        }
        if cursor < incoming.len() && incoming[cursor].0 <= at {
            let (time, d) = incoming[cursor];
            if time <= at - STEP || motion.is_some() {
                return Err("invalid replay timing".into());
            }
            cursor += 1;
            motion = Some((time, body.translate(d)));
        }
        if let Some((time, dir)) = motion {
            stimulate(&mut sim, time + j.feedback_us, &j.sensors[dir])?;
            tape.push((time, dir));
        }
        if !roots.is_empty() || motion.is_some() {
            decisions
                .push(json!({"at":at,"roots":roots,"status":status,"motion":motion,"xy":body.xy}));
        }
        if let Some(side) = j.budget
            && at.is_multiple_of(WIDTH)
        {
            let report = side.apply(&mut sim, &limits)?;
            applications += 1;
            limited += report.limited;
            edits += report.changed;
            removed += report.removed;
        }
        if at.is_multiple_of(span) {
            intervals.push(
                json!({"until":at,"xy":body.xy,"spikes":log.spikes.len(),"changes":log.changes,
                "arrivals":log.arrivals,"motions":tape.len(),"waits":waits}),
            );
        }
        if at == span || at == 2 * span || at == LIMIT / 2 || at == 3 * LIMIT / 4 || at == LIMIT {
            checks.push(checkpoint(&sim, at)?);
        }
    }
    if cursor != incoming.len() {
        return Err("unplayed movements".into());
    }
    let network = sim.network();
    let src = network.synapses().map(|e| e.pre().0).collect::<Vec<_>>();
    let branches = network
        .synapses()
        .filter(|e| e.pre().0 >= OUT_START)
        .map(|e| (e.pre().0, e.post().0))
        .collect::<Vec<_>>();
    let changed = network
        .synapses()
        .filter(|e| e.id().0 < (N * D) as u64 && e.weight().get() != 0.065)
        .map(|e| (e.id().0, e.weight().get()))
        .collect::<Vec<_>>();
    let neg = network
        .neurons()
        .filter(|n| n.polarity() == Polarity::Inhibitory)
        .map(|n| n.id().0)
        .collect::<Vec<_>>();
    let mut result = json!({"checks":checks,"movements":tape,"decisions":decisions,"intervals":intervals,
          "spikes":log.spikes,"arrivals":log.arrivals,"changes":log.changes,"waits":waits,
          "changed":changed,"sources":src,"branches":branches,"inhibitory":neg,"adaptation_test":before});
    if j.budget.is_some() {
        result["budget"] =
            json!({"applications":applications,"limited":limited,"edits":edits,"removed":removed});
    }
    Ok(result)
}

fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(&job)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn job() -> Job {
        Job {
            seed: 84000,
            coupling: [1, 3, 2, 0],
            sensors: std::array::from_fn(|i| std::array::from_fn(|j| (i * 16 + j) as u64)),
            axes: vec![0, 1, 0, 1],
            habituation: false,
            budget: None,
            adaptation: true,
            drive: true,
            learning: true,
            blocked: false,
            playback: None,
            feedback_us: 2000,
        }
    }
    #[test]
    fn mechanical_resolution_uses_motor_conflict_and_real_motion() {
        let mut b = Body::default();
        let mut j = job();
        let one = (100, 192);
        let another = (120, 193);
        assert_eq!(b.resolve(&[], 500, 0, &j), ("wait", None));
        assert_eq!(b.resolve(&[one, another], 500, 0, &j), ("conflict", None));
        assert_eq!(b.resolve(&[another], 500, 0, &j), ("rail", None));
        assert_eq!(b.resolve(&[one], 500, 0, &j), ("move", Some((100, 1))));
        assert_eq!(b.resolve(&[(600, 195)], 1000, 0, &j), ("busy", None));
        assert_eq!(b.xy, [-1, 0]);
        assert_eq!(
            b.resolve(&[(4250, 195)], 4500, 0, &j),
            ("move", Some((4250, 0)))
        );
        j.playback = Some(vec![]);
        assert_eq!(b.resolve(&[(9700, 195)], 10000, 0, &j), ("detached", None));
        assert_eq!(b.xy, [0, 0]);
        assert_eq!(b.translate(2), 2);
        assert_eq!(b.xy, [0, 1]);
    }

    #[test]
    fn malformed_wiring_or_motion_fails() {
        let mut j = job();
        assert!(j.validate().is_ok());
        j.sensors[0][0] = j.sensors[2][1];
        assert!(j.validate().is_err());
        let mut j = job();
        j.playback = Some(vec![(850, 0), (850, 0)]);
        assert!(j.validate().is_err());
        let mut j = job();
        j.coupling = [0, 1, 2, 2];
        assert!(j.validate().is_err());
    }

    #[test]
    fn motor_probe_and_its_cut_are_disposable() -> Result<()> {
        let mut s = build(84000, false, true)?;
        let mut log = Log::default();
        let intact = probe(&s, 0, 12_000, Some(0), None)?;
        let cut = probe(&s, 0, 12_000, Some(0), Some(0))?;
        let sham = probe(&s, 0, 12_000, Some(0), Some(1))?;
        assert_eq!(intact["onset"], json!([192]));
        assert_eq!(intact["collateral"].as_array().unwrap().len(), CELLS);
        assert_eq!(sham["collateral"], intact["collateral"]);
        assert_eq!(cut["onset"], intact["onset"]);
        assert_eq!(cut["collateral"], json!([]));
        advance(&mut s, 20_000, &mut log)?;
        assert!(log.spikes.is_empty());
        assert_eq!(log.changes, 0);
        Ok(())
    }
}
