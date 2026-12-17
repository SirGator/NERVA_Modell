mod graph;

use graph::{
    ADDRESSES, CELLS, COPY, GATES, MIRRORS, MOTORS, OUTPUT, PREDICT, SENSORY, TONIC, Tissue,
};
use nerva::{
    core::{NeuronId, SimTime},
    runtime::ObservationEvent,
};
use serde::{Deserialize, Serialize};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Pulse = (u64, usize);
const FRAME: u64 = 64_000;
const MOTOR_AT: u64 = 22_000;
const BEFORE_FEEDBACK: u64 = 24_999;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Episode {
    tonic: Vec<Pulse>,
    motor: usize,
    effect: Vec<Pulse>,
    onset: u64,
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
    tone: Vec<Pulse>,
    motor: Vec<Pulse>,
    copy: Vec<Pulse>,
    sensory: Vec<Pulse>,
    gates: Vec<Pulse>,
    mirrors: Vec<Pulse>,
    prediction: Vec<Pulse>,
    output: Vec<Pulse>,
    changes: usize,
}

#[derive(Serialize)]
struct Record {
    cells: usize,
    contacts: usize,
    graph: u64,
    reference: Vec<Trace>,
    before: Vec<Trace>,
    after: Vec<Trace>,
    tone_only: Vec<Trace>,
    motor_only: Vec<Trace>,
    cut_copy: Vec<Trace>,
    training: Vec<Trace>,
}

impl Episode {
    fn validate(&self) -> Result<()> {
        let valid = |pulse: &[Pulse]| {
            pulse.len() <= 2 * ADDRESSES
                && pulse.windows(2).all(|pair| pair[0] < pair[1])
                && pulse
                    .iter()
                    .all(|&(at, address)| (1..=3_000).contains(&at) && address < ADDRESSES)
        };
        if self.motor >= MOTORS
            || !valid(&self.tonic)
            || !valid(&self.effect)
            || ![5_000, 25_000, 45_000].contains(&self.onset)
        {
            return Err("invalid signed effect episode".into());
        }
        Ok(())
    }
}

fn inventory(tissue: &Tissue) -> (usize, usize, u64) {
    let net = tissue.network();
    let mut hash = 0xcbf29ce484222325_u64;
    for cell in net.neurons() {
        let point = cell.position();
        for value in [point.x, point.y, point.z] {
            hash = (hash ^ u64::from(value.to_bits())).wrapping_mul(0x100000001b3);
        }
    }
    for edge in net.synapses() {
        for value in [
            edge.pre().0,
            edge.post().0,
            edge.delay_us(),
            u64::from(edge.weight().get().to_bits()),
            u64::from(edge.is_plastic()),
        ] {
            hash = (hash ^ value).wrapping_mul(0x100000001b3);
        }
    }
    (net.neuron_count(), net.synapse_count(), hash)
}

fn frame(
    tissue: &mut Tissue,
    start: u64,
    end: u64,
    tone: &[Pulse],
    motor: Option<usize>,
    sensory: &[Pulse],
    onset: u64,
) -> Result<Trace> {
    for &(relative, address) in tone {
        tissue.schedule_external_input(
            SimTime(start + relative),
            NeuronId((TONIC + address) as u64),
            1.125,
        )?;
    }
    if let Some(port) = motor {
        tissue.schedule_external_input(SimTime(start + MOTOR_AT), NeuronId(port as u64), 1.15)?;
    }
    for &(relative, address) in sensory {
        tissue.schedule_external_input(
            SimTime(start + onset + relative),
            NeuronId((SENSORY + address) as u64),
            1.125,
        )?;
    }
    tissue.run_until(SimTime(start + end))?;
    let mut trace = Trace::default();
    for event in tissue.drain_event_log().into_events() {
        match event {
            ObservationEvent::SpikeEmitted(spike) => {
                let at = spike
                    .time
                    .0
                    .checked_sub(start)
                    .ok_or("earlier queued spike")?;
                let id = spike.neuron_id.0 as usize;
                let (stage, offset) = match id {
                    0..COPY => (&mut trace.motor, 0),
                    COPY..TONIC => (&mut trace.copy, COPY),
                    TONIC..SENSORY => (&mut trace.tone, TONIC),
                    SENSORY..GATES => (&mut trace.sensory, SENSORY),
                    GATES..MIRRORS => (&mut trace.gates, GATES),
                    MIRRORS..PREDICT => (&mut trace.mirrors, MIRRORS),
                    PREDICT..OUTPUT => (&mut trace.prediction, PREDICT),
                    OUTPUT..CELLS => (&mut trace.output, OUTPUT),
                    _ => return Err("untracked spike source".into()),
                };
                stage.push((at, id - offset));
            }
            ObservationEvent::WeightChanged { .. } => trace.changes += 1,
            _ => {}
        }
    }
    Ok(trace)
}

#[derive(Clone, Copy)]
enum Probe {
    Reference,
    Prediction,
    ToneOnly,
    MotorOnly,
    CutCopy,
}

fn probes(base: &Tissue, start: u64, episodes: &[Episode], kind: Probe) -> Result<Vec<Trace>> {
    episodes
        .iter()
        .map(|episode| {
            let mut branch = base.diagnostic_fork()?;
            branch.freeze_learning();
            if matches!(kind, Probe::CutCopy) {
                graph::interrupt_copy(&mut branch)?;
            }
            if matches!(kind, Probe::Reference) {
                return frame(
                    &mut branch,
                    start,
                    FRAME,
                    &[],
                    None,
                    &episode.effect,
                    25_000,
                );
            }
            let tone = if matches!(kind, Probe::MotorOnly) {
                &[][..]
            } else {
                &episode.tonic
            };
            let motor = (!matches!(kind, Probe::ToneOnly)).then_some(episode.motor);
            frame(
                &mut branch,
                start,
                BEFORE_FEEDBACK,
                tone,
                motor,
                &[],
                25_000,
            )
        })
        .collect()
}

fn run(job: Job) -> Result<Record> {
    if job.training.is_empty() || job.training.len() > 128 || job.probes.len() != 4 {
        return Err("expected bounded acquisition and four probe episodes".into());
    }
    for episode in job.training.iter().chain(&job.probes) {
        episode.validate()?;
    }
    let mut tissue = graph::build(job.seed)?;
    let (cells, contacts, graph) = inventory(&tissue);
    let reference = probes(&tissue, 0, &job.probes, Probe::Reference)?;
    let before = probes(&tissue, 0, &job.probes, Probe::Prediction)?;
    tissue.set_learning_enabled(job.learning);
    let training = job
        .training
        .iter()
        .enumerate()
        .map(|(index, episode)| {
            frame(
                &mut tissue,
                FRAME * index as u64,
                FRAME,
                &episode.tonic,
                Some(episode.motor),
                &episode.effect,
                episode.onset,
            )
        })
        .collect::<Result<_>>()?;
    let after_training = FRAME * job.training.len() as u64;
    Ok(Record {
        cells,
        contacts,
        graph,
        reference,
        before,
        training,
        after: probes(&tissue, after_training, &job.probes, Probe::Prediction)?,
        tone_only: probes(&tissue, after_training, &job.probes, Probe::ToneOnly)?,
        motor_only: probes(&tissue, after_training, &job.probes, Probe::MotorOnly)?,
        cut_copy: probes(&tissue, after_training, &job.probes, Probe::CutCopy)?,
    })
}

fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(job)?)?;
    Ok(())
}
