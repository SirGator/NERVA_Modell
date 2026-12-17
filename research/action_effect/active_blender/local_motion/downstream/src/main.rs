#[path = "../../native/src/graph.rs"]
mod feature_graph;
mod pools;

use feature_graph::{ADDRESSES, AFTER_LATCH, BEFORE_LATCH, PAIRED, Pulse};
use nerva::runtime::ObservationEvent;
use pools::{DIRECTIONS, Mode, Regional, Relay};
use serde::{Deserialize, Serialize};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    mode: Mode,
    #[serde(default)]
    relay: Relay,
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
                    .any(|&(at, address)| !(1..=3_000).contains(&at) || address >= ADDRESSES)
            {
                return Err("invalid signed receptor packet list".into());
            }
        }
        Ok(())
    }
}

#[derive(Debug, Eq, PartialEq, Serialize)]
struct Motion {
    time_us: u64,
    x: usize,
    y: usize,
    channel: usize,
    dx: i32,
}

#[derive(Debug, Eq, PartialEq, Serialize)]
struct Region {
    time_us: u64,
    x: usize,
    y: usize,
    direction: i32,
}

#[derive(Clone, Debug, Default, Eq, PartialEq, Serialize)]
struct Arrivals {
    excitatory_arrivals: usize,
    inhibitory_arrivals: usize,
    excitation_times: usize,
    peak_excitatory_batch: usize,
    #[serde(skip)]
    last_excitation: Option<u64>,
    #[serde(skip)]
    current_batch: usize,
}

impl Arrivals {
    fn observe(&mut self, time: u64, amplitude: f32) {
        if amplitude > 0. {
            self.excitatory_arrivals += 1;
            if self.last_excitation != Some(time) {
                self.last_excitation = Some(time);
                self.current_batch = 0;
                self.excitation_times += 1;
            }
            self.current_batch += 1;
            self.peak_excitatory_batch = self.peak_excitatory_batch.max(self.current_batch);
        } else if amplitude < 0. {
            self.inhibitory_arrivals += 1;
        }
    }
}

#[derive(Debug, Eq, PartialEq, Serialize)]
struct PoolField {
    x: usize,
    y: usize,
    direction: i32,
    #[serde(flatten)]
    arrivals: Arrivals,
}

#[derive(Debug, Eq, PartialEq, Serialize)]
struct PoolAudit {
    fast: Vec<PoolField>,
    slow: Vec<PoolField>,
}

#[derive(Default, Debug, Eq, PartialEq, Serialize)]
struct Trial {
    before: Vec<Pulse>,
    after: Vec<Pulse>,
    paired: Vec<Motion>,
    evidence: Vec<Motion>,
    fast: Vec<Region>,
    slow: Vec<Region>,
    fast_flags: Vec<(u64, i32)>,
    slow_flags: Vec<(u64, i32)>,
    mixed: Vec<(u64, i32)>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pool_audit: Option<PoolAudit>,
}

fn direction(index: usize) -> i32 {
    2 * (index % DIRECTIONS) as i32 - 1
}

fn read(model: &Regional, pair: &Pair, relay: Relay) -> Result<Trial> {
    let mut branch = model.motion.trial(&pair.before, &pair.after)?;
    let mut trial = Trial::default();
    let mut pool_arrivals =
        (!relay.is_legacy()).then(|| vec![Arrivals::default(); model.fast_flag - model.fast]);
    for event in branch.drain_event_log().into_events() {
        if let Some(fields) = &mut pool_arrivals
            && let ObservationEvent::SynapticArrival {
                time,
                target,
                amplitude,
                ..
            } = &event
            && (model.fast..model.fast_flag).contains(&(target.0 as usize))
        {
            fields[target.0 as usize - model.fast].observe(time.0, *amplitude);
        }
        let ObservationEvent::SpikeEmitted(spike) = event else {
            continue;
        };
        let cell = spike.neuron_id.0 as usize;
        let time_us = spike.time.0;
        if (BEFORE_LATCH..AFTER_LATCH).contains(&cell) {
            trial.before.push((time_us, cell - BEFORE_LATCH));
        } else if (AFTER_LATCH..PAIRED).contains(&cell) {
            trial.after.push((time_us, cell - AFTER_LATCH));
        } else if (PAIRED..model.motion.veto).contains(&cell)
            || (model.motion.evidence..model.original_end).contains(&cell)
        {
            let (stage, offset) = if cell >= model.motion.evidence {
                (&mut trial.evidence, model.motion.evidence)
            } else {
                (&mut trial.paired, PAIRED)
            };
            let feature = model.motion.features[cell - offset];
            stage.push(Motion {
                time_us,
                x: feature.x,
                y: feature.y,
                channel: feature.channel,
                dx: feature.dx,
            });
        } else if (model.fast..model.fast_flag).contains(&cell) {
            let (stage, offset) = if cell >= model.slow {
                (&mut trial.slow, model.slow)
            } else {
                (&mut trial.fast, model.fast)
            };
            let index = cell - offset;
            let (x, y) = model.centres[index / DIRECTIONS];
            stage.push(Region {
                time_us,
                x,
                y,
                direction: direction(index),
            });
        } else if (model.fast_flag..model.slow_flag).contains(&cell) {
            trial
                .fast_flags
                .push((time_us, direction(cell - model.fast_flag)));
        } else if (model.slow_flag..model.mixed).contains(&cell) {
            trial
                .slow_flags
                .push((time_us, direction(cell - model.slow_flag)));
        } else if cell >= model.mixed {
            trial.mixed.push((time_us, direction(cell - model.mixed)));
        }
    }
    if let Some(mut arrivals) = pool_arrivals {
        let fields = |arrivals: Vec<Arrivals>| {
            arrivals
                .into_iter()
                .enumerate()
                .map(|(index, arrivals)| {
                    let (x, y) = model.centres[index / DIRECTIONS];
                    PoolField {
                        x,
                        y,
                        direction: direction(index),
                        arrivals,
                    }
                })
                .collect()
        };
        let slow = arrivals.split_off(model.slow - model.fast);
        trial.pool_audit = Some(PoolAudit {
            fast: fields(arrivals),
            slow: fields(slow),
        });
    }
    Ok(trial)
}

#[derive(Serialize)]
struct Record {
    mode: Mode,
    #[serde(skip_serializing_if = "Relay::is_legacy")]
    relay: Relay,
    cells: usize,
    contacts: usize,
    regions: usize,
    trials: Vec<Trial>,
}

fn run(job: Job) -> Result<Record> {
    if job.pairs.is_empty() || job.pairs.len() > 512 {
        return Err("expected one to 512 ordered capture pairs".into());
    }
    for pair in &job.pairs {
        pair.validate()?;
    }
    let model = Regional::build(job.mode, job.relay)?;
    let network = model.motion.tissue.network();
    let trials = job
        .pairs
        .iter()
        .map(|pair| read(&model, pair, job.relay))
        .collect::<Result<_>>()?;
    Ok(Record {
        mode: job.mode,
        relay: job.relay,
        cells: network.neuron_count(),
        contacts: network.synapse_count(),
        regions: model.centres.len(),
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
    use feature_graph::{CHANNELS, WIDTH};

    fn fixture() -> Pair {
        let mut before = Vec::new();
        let mut after = Vec::new();
        for (start, end) in [(1, 3), (20, 21)] {
            for y in 0..5 {
                for channel in 0..CHANNELS {
                    before.push((100, (y * WIDTH + start) * CHANNELS + channel));
                    after.push((200, (y * WIDTH + end) * CHANNELS + channel));
                }
            }
        }
        before.sort_unstable();
        after.sort_unstable();
        Pair { before, after }
    }

    #[test]
    fn native_mix_needs_both_local_offset_classes() -> Result<()> {
        let input = fixture();
        let relay = Relay::Legacy;
        let intact = read(&Regional::build(Mode::Intact, relay)?, &input, relay)?;
        assert_eq!(intact.mixed, vec![(13_500, 1)]);
        assert!(!intact.fast.is_empty() && !intact.slow.is_empty());
        for mode in [Mode::CutFast, Mode::CutSlow] {
            let cut = read(&Regional::build(mode, relay)?, &input, relay)?;
            assert_eq!(cut.evidence, intact.evidence);
            assert_eq!(cut.fast, intact.fast);
            assert_eq!(cut.slow, intact.slow);
            assert!(cut.mixed.is_empty());
        }
        let cut = read(&Regional::build(Mode::CutToPools, relay)?, &input, relay)?;
        assert_eq!(cut.evidence, intact.evidence);
        assert!(cut.fast.is_empty() && cut.slow.is_empty() && cut.mixed.is_empty());
        Ok(())
    }

    #[test]
    fn fixed_local_phase_preserves_multiple_same_field_votes() -> Result<()> {
        let input = fixture();
        let serial = Relay::Serial;
        let simultaneous = Relay::Simultaneous;
        let sequential = Regional::build(Mode::Intact, serial)?;
        let control = Regional::build(Mode::Intact, simultaneous)?;
        let serial_net = sequential.motion.tissue.network();
        let simultaneous_net = control.motion.tissue.network();
        assert_eq!(serial_net.neuron_count(), simultaneous_net.neuron_count());
        assert_eq!(serial_net.synapse_count(), simultaneous_net.synapse_count());
        let sequential = read(&sequential, &input, serial)?;
        let control = read(&control, &input, simultaneous)?;
        assert_eq!(sequential.before, control.before);
        assert_eq!(sequential.after, control.after);
        assert_eq!(sequential.paired, control.paired);
        assert_eq!(sequential.evidence, control.evidence);
        let sequential_audit = sequential.pool_audit.as_ref().unwrap();
        let control_audit = control.pool_audit.as_ref().unwrap();
        for (fields, controls, spikes, original_spikes) in [
            (
                &sequential_audit.fast,
                &control_audit.fast,
                &sequential.fast,
                &control.fast,
            ),
            (
                &sequential_audit.slow,
                &control_audit.slow,
                &sequential.slow,
                &control.slow,
            ),
        ] {
            assert!(
                fields
                    .iter()
                    .any(|field| field.arrivals.excitatory_arrivals > 1)
            );
            for (field, control) in fields.iter().zip(controls) {
                let arrivals = &field.arrivals;
                assert_eq!(
                    arrivals.excitatory_arrivals,
                    control.arrivals.excitatory_arrivals
                );
                assert_eq!(
                    arrivals.inhibitory_arrivals,
                    control.arrivals.inhibitory_arrivals
                );
                assert_eq!(arrivals.excitation_times, arrivals.excitatory_arrivals);
                let matches = |spike: &&Region| {
                    (spike.x, spike.y, spike.direction) == (field.x, field.y, field.direction)
                };
                assert_eq!(
                    spikes.iter().filter(matches).count(),
                    arrivals.excitatory_arrivals
                );
                assert!(original_spikes.iter().filter(matches).count() <= 1);
            }
        }
        Ok(())
    }
}
