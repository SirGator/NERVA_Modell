//! Native motoneuron spikes switch a small physical environment.
//! The simulation receives only spikes and physical connection parameters.

use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use serde::Deserialize;
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Tissue = Simulation<PairStdp>;
const CONTEXT: usize = 16;
const MOTORS: usize = 16;
const MOTOR_FIRST: usize = CONTEXT;
const COPY_FIRST: usize = MOTOR_FIRST + MOTORS;
const RELAY_FIRST: usize = COPY_FIRST + MOTORS;
const RELAYS: usize = 128;
const SENSE_FIRST: usize = RELAY_FIRST + RELAYS;
const CELLS: usize = SENSE_FIRST + 32;
const MOTOR_TIME: u64 = 10_000;
const FEEDBACK_DELAY: u64 = 1600;
const FRAME: u64 = 80_000;
const EARLY_COPY: u64 = 400;
const LATE_COPY: u64 = 10_400;
const REPLY_BEGIN: u64 = 11_150;
const REPLY_END: u64 = MOTOR_TIME + FEEDBACK_DELAY;
const CONTEXT_MASS: f32 = 2.4;

#[derive(Clone, Copy, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Arm {
    Normal,
    Frozen,
    Late,
    Swapped,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    arm: Arm,
    contextual: bool,
    flip: bool,
    contexts: [[usize; 8]; 2],
    motors: [[usize; 8]; 2],
    senses: [[usize; 16]; 2],
    exposure: Vec<(usize, usize)>,
    #[serde(default)]
    reserve: bool,
}

struct Draw(u64);

impl Draw {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let x = (self.0 ^ (self.0 >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        let y = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
        y ^ (y >> 31)
    }

    fn bounded(&mut self, n: usize) -> usize {
        let w = n as u64;
        let ceiling = u64::MAX - u64::MAX % w;
        loop {
            let r = self.next();
            if r < ceiling {
                return (r % w) as usize;
            }
        }
    }

    fn coord(&mut self) -> f32 {
        (self.next() >> 40) as f32 * (0.25 / 16_777_216.)
    }

    fn six(&mut self, region: usize) -> Vec<usize> {
        let mut candidates = (region..region + 16).collect::<Vec<_>>();
        for i in 0..6 {
            let j = i + self.bounded(candidates.len() - i);
            candidates.swap(i, j);
        }
        candidates.truncate(6);
        candidates
    }
}

fn build(seed: u64, copy: u64) -> Result<Tissue> {
    let mut draw = Draw(seed);
    let mut net = Network::new();
    for i in 0..CELLS {
        net.add_neuron(Neuron::new(
            NeuronId(i as u64),
            Position3D::new(draw.coord(), draw.coord(), draw.coord()),
            Polarity::Excitatory,
            None,
            NeuronConfig {
                threshold: 1.,
                reset_potential: 0.,
                resting_potential: 0.,
                membrane_tau_us: if i < SENSE_FIRST { 500. } else { 3500. },
                refractory_period_us: 6000,
                ..Default::default()
            },
            SimTime::ZERO,
        )?)?;
    }
    let mut edge_id = 0;
    let mut add = |source: usize, target: usize, weight, delay, plastic| -> Result<()> {
        net.add_synapse(Synapse::new(
            SynapseId(edge_id),
            NeuronId(source as u64),
            NeuronId(target as u64),
            Weight::new(weight)?,
            delay,
            plastic,
        )?)?;
        edge_id += 1;
        Ok(())
    };
    for motor in 0..MOTORS {
        add(MOTOR_FIRST + motor, COPY_FIRST + motor, 1.6, copy, false)?;
    }
    for relay in RELAY_FIRST..SENSE_FIRST {
        for source in draw.six(0) {
            add(source, relay, 0.135, 900, false)?;
        }
        for source in draw.six(COPY_FIRST) {
            add(source, relay, 0.135, 400, false)?;
        }
    }
    for sense in SENSE_FIRST..CELLS {
        for relay in RELAY_FIRST..SENSE_FIRST {
            add(relay, sense, CONTEXT_MASS / RELAYS as f32, 350, true)?;
        }
    }
    let config = LearningConfig {
        enabled: true,
        a_plus: 0.018,
        a_minus: 0.022,
        tau_plus_us: 3000.,
        tau_minus_us: 3000.,
        stdp_window_us: 2200,
        max_weight: 1.,
        ..Default::default()
    };
    let sim = GraphBuilder::new(
        net,
        PairStdp::try_from_config(&config)?,
        RuntimeConfig::default(),
        5.,
    )
    .build()?;
    let competing = (RELAY_FIRST..CELLS)
        .map(|i| NeuronId(i as u64))
        .collect::<Vec<_>>();
    Ok(sim.with_incoming_competition(&competing)?)
}

fn set_copy(sim: &mut Tissue, delay: u64) -> Result<()> {
    for id in 0..MOTORS {
        let id = SynapseId(id as u64);
        if sim.has_pending_arrival(id) {
            return Err("motor copy already in flight".into());
        }
        sim.update_synapse(id, |edge| edge.set_delay_us(delay))?;
    }
    Ok(())
}

#[derive(Clone, Debug)]
struct LampWorld {
    lamps: [bool; 2],
    flip: bool,
    contextual: bool,
}

impl LampWorld {
    fn apply(&mut self, context: usize, motor: usize) -> (usize, bool) {
        let lamp = motor ^ usize::from(self.flip) ^ (if self.contextual { context } else { 0 });
        self.lamps[lamp] = !self.lamps[lamp];
        (lamp, self.lamps[lamp])
    }
}

fn group(needle: &[usize], banks: &[[usize; 8]; 2]) -> Result<Option<usize>> {
    if needle.is_empty() {
        return Ok(None);
    }
    let matching = banks
        .iter()
        .position(|g| needle.len() == g.len() && g.iter().all(|i| needle.contains(i)));
    matching
        .map(Some)
        .ok_or_else(|| "ambiguous native motor actuation".into())
}

fn schedule(sim: &mut Tissue, origin: u64, time: u64, ports: &[usize]) -> Result<()> {
    for &i in ports {
        sim.schedule_external_input(SimTime(origin + time), NeuronId(i as u64), 1.6)?;
    }
    Ok(())
}

fn frame(
    sim: &mut Tissue,
    world: &mut LampWorld,
    job: &Job,
    context: Option<usize>,
    motor: Option<usize>,
    feedback: bool,
) -> Result<Value> {
    let origin = sim.current_time().0;
    if let Some(i) = context {
        schedule(sim, origin, MOTOR_TIME - 100, &job.contexts[i])?;
    }
    if let Some(i) = motor {
        schedule(sim, origin, MOTOR_TIME, &job.motors[i])?;
    }
    sim.run_until(SimTime(origin + MOTOR_TIME))?;
    let early = sim.drain_event_log().into_events();
    let command = early
        .into_iter()
        .filter_map(|e| match e {
            ObservationEvent::SpikeEmitted(s)
                if (MOTOR_FIRST as u64..COPY_FIRST as u64).contains(&s.neuron_id.0) =>
            {
                Some(s.neuron_id.0 as usize)
            }
            _ => None,
        })
        .collect::<Vec<_>>();
    let executed = group(&command, &job.motors)?;
    if executed != motor {
        return Err("motor stimulus was not physically executed".into());
    }
    let effect = executed.map(|m| world.apply(context.unwrap_or(0), m));
    if feedback && let Some((lamp, _)) = effect {
        schedule(sim, origin, MOTOR_TIME + FEEDBACK_DELAY, &job.senses[lamp])?;
    }
    sim.run_until(SimTime(origin + FRAME))?;
    let (mut copy, mut relays, mut senses) = (Vec::new(), Vec::new(), Vec::new());
    let mut changes = 0;
    for event in sim.drain_event_log().into_events() {
        match event {
            ObservationEvent::SpikeEmitted(s) => {
                let t = s.time.0 - origin;
                let id = s.neuron_id.0 as usize;
                if (COPY_FIRST..RELAY_FIRST).contains(&id) {
                    copy.push((t, id));
                }
                if (RELAY_FIRST..SENSE_FIRST).contains(&id) {
                    relays.push((t, id));
                }
                if id >= SENSE_FIRST {
                    senses.push((t, id));
                }
            }
            ObservationEvent::WeightChanged { .. } => changes += 1,
            _ => {}
        }
    }
    let response: Vec<_> = job
        .senses
        .iter()
        .map(|g| {
            g.iter()
                .filter(|i| {
                    senses
                        .iter()
                        .any(|&(t, id)| id == **i && (REPLY_BEGIN..REPLY_END).contains(&t))
                })
                .count()
        })
        .collect();
    Ok(json!({
        "executed":executed, "motor_spikes":command.len(), "effect":effect, "feedback":feedback,
        "copies": copy, "relays": relays, "senses":senses, "predicted_counts":response, "changes":changes
    }))
}

fn probe_state(base: &Tissue) -> Result<Tissue> {
    let mut probe = base.diagnostic_fork()?;
    probe.freeze_learning();
    Ok(probe)
}

fn probes(base: &Tissue, history: &LampWorld, job: &Job) -> Result<Value> {
    let count = if job.contextual { 2 } else { 1 };
    let mut rows = Vec::new();
    for context in 0..count {
        for motor in [None, Some(0), Some(1)] {
            let mut probe = probe_state(base)?;
            if matches!(job.arm, Arm::Late) {
                set_copy(&mut probe, EARLY_COPY)?;
            }
            let mut world = history.clone();
            let reply = frame(&mut probe, &mut world, job, Some(context), motor, false)?;
            rows.push(json!({"mode":"normal", "context":context, "motor":motor, "result":reply}));
            if motor.is_some() {
                let mut probe = probe_state(base)?;
                set_copy(&mut probe, LATE_COPY)?;
                let mut world = history.clone();
                let reply = frame(&mut probe, &mut world, job, Some(context), motor, false)?;
                rows.push(
                    json!({"mode":"late_probe", "context":context, "motor":motor, "result":reply}),
                );
            }
        }
    }
    for motor in [None, Some(0), Some(1)] {
        let mut probe = probe_state(base)?;
        if matches!(job.arm, Arm::Late) {
            set_copy(&mut probe, EARLY_COPY)?;
        }
        let mut world = history.clone();
        let reply = frame(&mut probe, &mut world, job, None, motor, false)?;
        rows.push(json!({"mode":"no_context", "context":null, "motor":motor, "result":reply}));
    }
    Ok(json!(rows))
}

fn validate(job: &Job) -> Result<()> {
    let span = |actual: Vec<usize>, min: usize, max: usize| {
        let mut actual = actual;
        actual.sort_unstable();
        actual == (min..max).collect::<Vec<_>>()
    };
    if !span(job.contexts.concat(), 0, CONTEXT)
        || !span(job.motors.concat(), MOTOR_FIRST, COPY_FIRST)
        || !span(job.senses.concat(), SENSE_FIRST, CELLS)
        || job
            .exposure
            .iter()
            .any(|&(c, m)| m > 1 || c > usize::from(job.contextual))
    {
        return Err("invalid physical stimulus and effector group assignments".into());
    }
    Ok(())
}

fn outcomes(sim: &Tissue, world: &LampWorld, job: &Job) -> Result<Value> {
    if !job.reserve {
        return probes(sim, world, job);
    }
    let mut settings = vec![json!({"threshold": "1.00", "probes": probes(sim, world, job)?})];
    for (name, threshold) in [("0.92", 0.92), ("0.84", 0.84)] {
        let mut variant = probe_state(sim)?;
        for id in SENSE_FIRST..CELLS {
            variant.update_neuron(NeuronId(id as u64), |cell| cell.set_threshold(threshold))?;
        }
        settings.push(json!({"threshold": name, "probes": probes(&variant, world, job)?}));
    }
    Ok(json!(settings))
}

fn run(job: Job) -> Result<Value> {
    validate(&job)?;
    let flipped = matches!(job.arm, Arm::Swapped) ^ job.flip;
    let copy_delay = if matches!(job.arm, Arm::Late) {
        LATE_COPY
    } else {
        EARLY_COPY
    };
    let mut sim = build(job.seed, copy_delay)?;
    let cells = sim.network().neurons().count();
    let edges: Vec<_> = sim
        .network()
        .synapses()
        .map(|s| (s.pre().0, s.post().0, s.weight().get(), s.is_plastic()))
        .collect();
    sim.set_learning_enabled(!matches!(job.arm, Arm::Frozen));
    let mut world = LampWorld {
        lamps: [false; 2],
        flip: flipped,
        contextual: job.contextual,
    };
    let before = outcomes(&sim, &world, &job)?;
    let mut learned = Vec::new();
    for &(context, motor) in &job.exposure {
        learned.push(frame(
            &mut sim,
            &mut world,
            &job,
            Some(context),
            Some(motor),
            true,
        )?);
    }
    sim.run_until(SimTime(sim.current_time().0 + 1_000_000))?;
    sim.drain_event_log();
    let after = outcomes(&sim, &world, &job)?;
    Ok(json!({"cells":cells,"edges":edges,"exposure":learned,"before":before,"after":after}))
}

fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(job)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn native_copy_timing_keeps_active_contact_inventory() -> Result<()> {
        let a = build(100, EARLY_COPY)?;
        let b = build(100, LATE_COPY)?;
        assert_eq!(a.network().neurons().count(), 208);
        assert_eq!(a.network().synapses().count(), 5648);
        for (x, y) in a.network().synapses().zip(b.network().synapses()) {
            assert_eq!(
                (x.pre(), x.post(), x.weight(), x.is_plastic()),
                (y.pre(), y.post(), y.weight(), y.is_plastic())
            );
            assert_eq!(
                y.delay_us() - x.delay_us(),
                if x.id().0 < MOTORS as u64 { 10_000 } else { 0 }
            );
        }
        Ok(())
    }

    #[test]
    fn context_reverses_real_lamp_route() {
        let mut world = LampWorld {
            lamps: [false; 2],
            flip: false,
            contextual: true,
        };
        assert_eq!(world.apply(0, 0), (0, true));
        assert_eq!(world.apply(1, 0), (1, true));
        assert_eq!(world.apply(0, 0), (0, false));
    }
}
