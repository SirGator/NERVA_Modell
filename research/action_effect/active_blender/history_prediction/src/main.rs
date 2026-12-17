mod graph;

use graph::{
    ADDRESSES, CELLS, COPY, EFFECT, GATES, LATCH, MIRRORS, MOTOR, Native, OUTPUT, PORTS, PREDICT,
    PRIOR, PRIOR_COPY, PRIOR_MOTOR, TONIC, TONIC_POOL, Tissue,
};
use nerva::{
    core::{NeuronId, SimTime},
    runtime::ObservationEvent,
};
use serde::{Deserialize, Serialize};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Pulse = (u64, usize);
const FRAME_US: u64 = 64_000;
const BEFORE_FEEDBACK: u64 = 24_999;

#[derive(Clone, Deserialize)]
#[serde(deny_unknown_fields)]
struct Episode {
    tonic: Vec<Pulse>,
    prior: Vec<Pulse>,
    prior_motor: usize,
    motor: usize,
    effect: Vec<Pulse>,
    onset: u64,
}

impl Episode {
    fn validate(&self) -> Result<()> {
        let valid = |pulses: &[Pulse]| {
            pulses.len() <= 2 * ADDRESSES
                && pulses.windows(2).all(|p| p[0] < p[1])
                && pulses
                    .iter()
                    .all(|&(at, address)| (1..=3_000).contains(&at) && address < ADDRESSES)
        };
        if !valid(&self.tonic)
            || !valid(&self.prior)
            || !valid(&self.effect)
            || self.motor >= PORTS
            || self.prior_motor >= PORTS
            || ![5_000, 25_000, 45_000].contains(&self.onset)
        {
            return Err("invalid signed history episode".into());
        }
        Ok(())
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    learning: bool,
    training: Vec<Episode>,
    probes: Vec<Episode>,
}

#[derive(Serialize, Default)]
struct Trace {
    prior_motor: Vec<Pulse>,
    prior_copy: Vec<Pulse>,
    prior_sensory: Vec<Pulse>,
    latched: Vec<Pulse>,
    tone: Vec<Pulse>,
    tone_pool: Vec<u64>,
    motor: Vec<Pulse>,
    copy: Vec<Pulse>,
    gates: Vec<Pulse>,
    mirrors: Vec<Pulse>,
    sensory: Vec<Pulse>,
    prediction: Vec<Pulse>,
    output: Vec<Pulse>,
    changes: usize,
}

#[derive(Clone, Copy)]
enum Mode {
    Acquisition,
    Reference,
    Predict,
    CutHistory,
    MissingHistory,
    NoPriorCopy,
    NoTone,
    CutCurrentCopy,
}

fn transmit(tissue: &mut Tissue, start: u64, base: usize, pulses: &[Pulse]) -> Result<()> {
    for &(relative, address) in pulses {
        tissue.schedule_external_input(
            SimTime(start + relative),
            NeuronId((base + address) as u64),
            1.125,
        )?;
    }
    Ok(())
}

fn frame(tissue: &mut Tissue, start: u64, episode: &Episode, mode: Mode) -> Result<Trace> {
    if !matches!(mode, Mode::Reference) {
        if !matches!(mode, Mode::NoPriorCopy) {
            tissue.schedule_external_input(
                SimTime(start + 2_000),
                NeuronId((PRIOR_MOTOR + episode.prior_motor) as u64),
                1.15,
            )?;
        }
        if !matches!(mode, Mode::MissingHistory) {
            transmit(tissue, start + 5_000, PRIOR, &episode.prior)?;
        }
        if !matches!(mode, Mode::NoTone) {
            transmit(tissue, start + 10_000, TONIC, &episode.tonic)?;
        }
        tissue.schedule_external_input(
            SimTime(start + 22_000),
            NeuronId((MOTOR + episode.motor) as u64),
            1.15,
        )?;
    }
    let duration = match mode {
        Mode::Acquisition => {
            transmit(tissue, start + episode.onset, EFFECT, &episode.effect)?;
            FRAME_US
        }
        Mode::Reference => {
            transmit(tissue, start + 25_000, EFFECT, &episode.effect)?;
            FRAME_US
        }
        _ => BEFORE_FEEDBACK,
    };
    tissue.run_until(SimTime(start + duration))?;
    read(tissue, start)
}

fn read(tissue: &mut Tissue, start: u64) -> Result<Trace> {
    let mut trace = Trace::default();
    for event in tissue.drain_event_log().into_events() {
        match event {
            ObservationEvent::WeightChanged { .. } => trace.changes += 1,
            ObservationEvent::SpikeEmitted(spike) => {
                let time = spike
                    .time
                    .0
                    .checked_sub(start)
                    .ok_or("earlier queued spike")?;
                let cell = spike.neuron_id.0 as usize;
                let (stage, offset) = match cell {
                    MOTOR..PRIOR_MOTOR => (&mut trace.motor, MOTOR),
                    PRIOR_MOTOR..PRIOR_COPY => (&mut trace.prior_motor, PRIOR_MOTOR),
                    PRIOR_COPY..COPY => (&mut trace.prior_copy, PRIOR_COPY),
                    COPY..TONIC => (&mut trace.copy, COPY),
                    TONIC..TONIC_POOL => (&mut trace.tone, TONIC),
                    TONIC_POOL => {
                        trace.tone_pool.push(time);
                        continue;
                    }
                    PRIOR..LATCH => (&mut trace.prior_sensory, PRIOR),
                    LATCH..EFFECT => (&mut trace.latched, LATCH),
                    EFFECT..GATES => (&mut trace.sensory, EFFECT),
                    GATES..MIRRORS => (&mut trace.gates, GATES),
                    MIRRORS..PREDICT => (&mut trace.mirrors, MIRRORS),
                    PREDICT..OUTPUT => (&mut trace.prediction, PREDICT),
                    OUTPUT..CELLS => (&mut trace.output, OUTPUT),
                    _ => return Err("untracked spike source".into()),
                };
                stage.push((time, cell - offset));
            }
            _ => {}
        }
    }
    Ok(trace)
}

#[derive(Serialize)]
struct Record {
    cells: usize,
    contacts: usize,
    graph: u64,
    reference: Vec<Trace>,
    before: Vec<Trace>,
    acquisition: Vec<Trace>,
    after: Vec<Trace>,
    cut_history: Vec<Trace>,
    missing_history: Vec<Trace>,
    no_prior_copy: Vec<Trace>,
    no_tone: Vec<Trace>,
    cut_current_copy: Vec<Trace>,
}

fn probes(base: &Native, start: u64, episodes: &[Episode], mode: Mode) -> Result<Vec<Trace>> {
    episodes
        .iter()
        .map(|episode| {
            let mut branch = base.tissue.diagnostic_fork()?;
            branch.freeze_learning();
            match mode {
                Mode::CutHistory => {
                    branch.disable_synapses_and_cancel_arrivals(&base.cut_history)?;
                }
                Mode::CutCurrentCopy => {
                    branch.disable_synapses_and_cancel_arrivals(&base.cut_current_copy)?;
                }
                _ => {}
            }
            frame(&mut branch, start, episode, mode)
        })
        .collect()
}

fn run(job: Job) -> Result<Record> {
    if job.training.is_empty() || job.training.len() > 128 || job.probes.len() != 12 {
        return Err("expected bounded acquisition and twelve native probes".into());
    }
    for episode in job.training.iter().chain(&job.probes) {
        episode.validate()?;
    }
    let mut native = Native::build(job.seed)?;
    let (cells, contacts, graph) = native.inventory();
    let controls = &job.probes[..4];
    let reference = probes(&native, 0, &job.probes, Mode::Reference)?;
    let before = probes(&native, 0, controls, Mode::Predict)?;
    native.tissue.set_learning_enabled(job.learning);
    let acquisition = job
        .training
        .iter()
        .enumerate()
        .map(|(index, episode)| {
            frame(
                &mut native.tissue,
                index as u64 * FRAME_US,
                episode,
                Mode::Acquisition,
            )
        })
        .collect::<Result<_>>()?;
    let end = job.training.len() as u64 * FRAME_US;
    Ok(Record {
        cells,
        contacts,
        graph,
        reference,
        before,
        acquisition,
        after: probes(&native, end, &job.probes, Mode::Predict)?,
        cut_history: probes(&native, end, controls, Mode::CutHistory)?,
        missing_history: probes(&native, end, controls, Mode::MissingHistory)?,
        no_prior_copy: probes(&native, end, controls, Mode::NoPriorCopy)?,
        no_tone: probes(&native, end, controls, Mode::NoTone)?,
        cut_current_copy: probes(&native, end, controls, Mode::CutCurrentCopy)?,
    })
}

fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(job)?)?;
    Ok(())
}
