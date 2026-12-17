mod graph;

use graph::{
    ADDRESSES, AFTER_LATCH, BEFORE_LATCH, CHANNELS, Feature, HEIGHT, Mode, Native, OFFSETS, PAIRED,
    Pulse, WIDTH,
};
use nerva::runtime::ObservationEvent;
use serde::{Deserialize, Serialize};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    mode: Mode,
    pairs: Vec<Pair>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Pair {
    before: Vec<Pulse>,
    after: Vec<Pulse>,
}

impl Pair {
    fn validate(&self) -> Result<()> {
        for pulses in [&self.before, &self.after] {
            if pulses.len() > 2 * ADDRESSES
                || pulses.windows(2).any(|p| p[0] >= p[1])
                || pulses
                    .iter()
                    .any(|&(time, address)| !(1..=3_000).contains(&time) || address >= ADDRESSES)
            {
                return Err(
                    "expected unique ordered signed receptor packets in (0, 3000] µs".into(),
                );
            }
        }
        Ok(())
    }
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize)]
struct Directional {
    time_us: u64,
    x: usize,
    y: usize,
    channel: usize,
    dx: i32,
}

impl Directional {
    fn new(time_us: u64, f: Feature) -> Self {
        Self {
            time_us,
            x: f.x,
            y: f.y,
            channel: f.channel,
            dx: f.dx,
        }
    }
}

#[derive(Default, Serialize)]
struct Trial {
    before: Vec<Pulse>,
    after: Vec<Pulse>,
    paired: Vec<Directional>,
    evidence: Vec<Directional>,
}

fn read(native: &Native, pair: &Pair) -> Result<Trial> {
    let mut branch = native.trial(&pair.before, &pair.after)?;
    let mut trial = Trial::default();
    for event in branch.drain_event_log().into_events() {
        let ObservationEvent::SpikeEmitted(spike) = event else {
            continue;
        };
        let cell = spike.neuron_id.0 as usize;
        let time = spike.time.0;
        if (BEFORE_LATCH..AFTER_LATCH).contains(&cell) {
            trial.before.push((time, cell - BEFORE_LATCH));
        } else if (AFTER_LATCH..PAIRED).contains(&cell) {
            trial.after.push((time, cell - AFTER_LATCH));
        } else if (PAIRED..native.veto).contains(&cell) {
            trial
                .paired
                .push(Directional::new(time, native.features[cell - PAIRED]));
        } else if cell >= native.evidence {
            trial.evidence.push(Directional::new(
                time,
                native.features[cell - native.evidence],
            ));
        }
    }
    Ok(trial)
}

#[derive(Serialize)]
struct Record {
    mode: Mode,
    cells: usize,
    contacts: usize,
    width: usize,
    height: usize,
    channels: usize,
    offsets: [usize; 2],
    trials: Vec<Trial>,
}

fn run(job: Job) -> Result<Record> {
    if job.pairs.is_empty() || job.pairs.len() > 512 {
        return Err("expected one to 512 ordered capture pairs".into());
    }
    for pair in &job.pairs {
        pair.validate()?;
    }
    let native = Native::build(job.mode)?;
    let network = native.tissue.network();
    let trials = job
        .pairs
        .iter()
        .map(|pair| read(&native, pair))
        .collect::<Result<_>>()?;
    Ok(Record {
        mode: job.mode,
        cells: network.neuron_count(),
        contacts: network.synapse_count(),
        width: WIDTH,
        height: HEIGHT,
        channels: CHANNELS,
        offsets: OFFSETS,
        trials,
    })
}

fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(job)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn receptor(x: usize) -> usize {
        (WIDTH * 8 + x) * CHANNELS + 2
    }

    fn translated(x: usize) -> Pair {
        Pair {
            before: vec![(125, receptor(x))],
            after: vec![(2_888, receptor(x + 2))],
        }
    }

    #[test]
    fn native_motion_code_moves_with_the_input_and_reverses_with_time() -> Result<()> {
        let native = Native::build(Mode::Intact)?;
        for x in [2, 17] {
            let legitimate = translated(x);
            let forward = read(&native, &legitimate)?;
            let reverse = read(
                &native,
                &Pair {
                    before: legitimate.after,
                    after: legitimate.before,
                },
            )?;
            assert_eq!(
                forward.evidence,
                vec![Directional {
                    time_us: 12_500,
                    x,
                    y: 8,
                    channel: 2,
                    dx: 2
                }]
            );
            assert_eq!(
                reverse.evidence,
                vec![Directional {
                    time_us: 12_500,
                    x: x + 2,
                    y: 8,
                    channel: 2,
                    dx: -2
                }]
            );
        }
        Ok(())
    }

    #[test]
    fn unchanged_texture_has_native_pairs_but_no_direction() -> Result<()> {
        let native = Native::build(Mode::Intact)?;
        let pulses = vec![(100, receptor(5)), (1_500, receptor(6))];
        let signal = read(
            &native,
            &Pair {
                before: pulses.clone(),
                after: pulses,
            },
        )?;
        assert_eq!(signal.paired.len(), 2);
        assert!(signal.evidence.is_empty());
        Ok(())
    }

    #[test]
    fn cuts_and_temporal_mismatch_keep_latches_and_abort_pairing() -> Result<()> {
        let pair = translated(10);
        let reference = Native::build(Mode::Intact)?;
        for mode in [Mode::CutBefore, Mode::CutAfter, Mode::DelayedAfter] {
            let cut = Native::build(mode)?;
            assert_eq!(
                reference.tissue.network().synapse_count(),
                cut.tissue.network().synapse_count()
            );
            assert_eq!(
                reference.tissue.network().neuron_count(),
                cut.tissue.network().neuron_count()
            );
            let trial = read(&cut, &pair)?;
            assert_eq!(trial.before, [(3_500, receptor(10))]);
            assert_eq!(trial.after, [(11_500, receptor(12))]);
            assert!(trial.paired.is_empty());
            assert!(trial.evidence.is_empty());
        }
        Ok(())
    }
}
