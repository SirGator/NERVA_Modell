//! Cyclic relabelling of overlapping half-fields on a single trajectory per arm.
use super::{
    Exposure, FormationSelection, Frame, Model, Presentation, Result, SimTime, SpikeFormation,
    TokenPorts, apply, apply_within, observe_within, observer, present_symbol, read_spike_traces,
    report_structure, with_ports,
};

const CYCLE: [usize; 16] = [0, 0, 1, 0, 2, 0, 3, 1, 1, 2, 1, 3, 2, 2, 3, 3];

fn image(class: usize, omit: usize, light: u8) -> Result<Frame> {
    let mut pixels = vec![0; 8 * 8 * 3];
    for line in 0..8 {
        if line != omit {
            for j in 0..4 {
                let col = 4 * (class % 2) + j;
                let index = if class < 2 {
                    line * 8 + col
                } else {
                    col * 8 + line
                };
                pixels[3 * index..3 * index + 3].fill(light);
            }
        }
    }
    Frame::new(8, 8, pixels)
}

#[derive(Clone, Copy)]
struct Trial {
    cycle: [usize; 16],
    swap: usize,
    seed: u64,
    gap_ms: u64,
    rounds: usize,
    radius: f32,
    matched: bool,
    strength: Option<f32>,
    timing: bool,
}

impl Trial {
    fn acquire(
        self,
        model: &mut Model,
        ports: &TokenPorts,
        mode: Exposure,
    ) -> Result<(SpikeFormation, Option<SpikeFormation>)> {
        let config = Presentation {
            picture_us: 48_000,
            pulses: 9,
            rounds: self.rounds,
        };
        let birth = self
            .strength
            .unwrap_or_else(|| model.diagnostic_formation_geometry().1);
        let mut evidence = observe_within(model, ports, self.radius, birth)?;
        let mut native = self.matched.then(|| observer(model, ports)).transpose()?;
        let blank = image(0, 0, 0)?;
        let start = model.next_observation_us();
        let mut joint = [[0; 4]; 16];
        for repeat in 0..4 {
            let mut visits = [0; 4];
            for class in self.cycle {
                let ordinal = visits[class];
                visits[class] += 1;
                let frame = image(class, ordinal / 2, [210, 255][ordinal % 2])?;
                let early = model.step_for(&frame, config.picture_us)?;
                for data in std::iter::once(&mut evidence).chain(&mut native) {
                    data.sample(model.network(), SimTime(early.end_us))?;
                }
                let label_shift = match mode {
                    Exposure::Paired => 0,
                    Exposure::Independent => repeat,
                    Exposure::Silent => unreachable!(),
                };
                let token = (class + self.swap + label_shift) % 4;
                joint[4 * class + ordinal][token] += 1;
                let late = present_symbol(model, &blank, ports, Some(token), config)?;
                for data in std::iter::once(&mut evidence).chain(&mut native) {
                    data.sample(model.network(), late)?;
                    data.end_recording();
                }
            }
            assert_eq!(visits, [4; 4]);
        }
        if matches!(mode, Exposure::Independent) {
            assert_eq!(joint, [[1; 4]; 16]);
        }
        assert_eq!(evidence.samples(), 64);
        assert_eq!(model.next_observation_us() - start, 64 * 98_000);
        Ok((evidence, native))
    }

    fn evaluate(self, model: &mut Model, ports: &TokenPorts, arm: &str) -> Result<()> {
        let blank = image(0, 0, 0)?;
        let counts = |m: &Model| -> [u64; 4] {
            std::array::from_fn(|i| {
                m.network()
                    .neuron(ports.outputs()[i])
                    .unwrap()
                    .spike_count()
            })
        };
        let mut visits = [0; 4];
        for (index, class) in self.cycle.into_iter().cycle().take(48).enumerate() {
            let ordinal = visits[class];
            visits[class] += 1;
            let omit = 2 + ordinal / 2;
            let light = [190, 235][ordinal % 2];
            if self.gap_ms > 0 {
                model.step_for(&blank, self.gap_ms * 1000)?;
            }
            let before = model.token_activities(ports)?;
            let previous = counts(model);
            let frame = image(class, omit, light)?;
            let mut prefixes = Vec::new();
            let step = if self.timing {
                let offsets: [u64; 9] = std::array::from_fn(|i| (i as u64 + 1) * 5_000);
                model.step_with_network_prefixes(&frame, &offsets, |graph, now| {
                    let spikes: [u64; 4] = std::array::from_fn(|i| {
                        graph.neuron(ports.outputs()[i]).unwrap().spike_count() - previous[i]
                    });
                    prefixes.push((ports.spike_traces(graph, now), spikes));
                })?
            } else {
                model.step_for(&frame, 50_000)?
            };
            let input = read_spike_traces(model.network(), ports.inputs(), SimTime(step.end_us))?;
            let output = model.token_activities(ports)?;
            let spikes = counts(model);
            let mut row = format!(
                "{}\t{}\t{arm}\t{index}\t{class}\t{omit}\t{light}\t{}\t{}",
                self.seed, self.swap, step.start_us, step.end_us
            );
            use std::fmt::Write;
            for x in before.iter().chain(&input).chain(&output) {
                write!(row, "\t{x}").unwrap();
            }
            for i in 0..4 {
                write!(row, "\t{}", spikes[i] - previous[i]).unwrap();
            }
            if self.timing {
                for (i, (xs, counts)) in prefixes.into_iter().enumerate() {
                    row.push(if i == 0 { '\t' } else { '/' });
                    for x in xs? {
                        write!(row, "{x},").unwrap();
                    }
                    write!(
                        row,
                        "{},{},{},{}",
                        counts[0], counts[1], counts[2], counts[3]
                    )
                    .unwrap();
                }
            }
            println!("{row}");
        }
        assert_eq!(visits, [12; 4]);
        Ok(())
    }

    fn run(self) -> Result<()> {
        let mut budget = Vec::new();
        for (arm, exposure) in [
            ("paired", Exposure::Paired),
            ("base", Exposure::Paired),
            ("random", Exposure::Paired),
            ("independent", Exposure::Independent),
        ] {
            let (mut model, ports) = with_ports(self.seed, true, true, 4)?;
            let (evidence, native) = self.acquire(&mut model, &ports, exposure)?;
            let now = model.next_observation_us();
            let traces = model.token_activities(&ports)?;
            let rounds = match arm {
                "base" => vec![],
                "random" => apply_within(
                    &mut model,
                    &evidence.with_selection(FormationSelection::Random { seed: self.seed }),
                    Some(&budget),
                    self.rounds,
                    self.radius,
                )?,
                _ => {
                    let limits = native
                        .map(|local| {
                            apply(&mut model.diagnostic_fork()?, &local, None, self.rounds)
                        })
                        .transpose()?;
                    apply_within(
                        &mut model,
                        &evidence,
                        limits.as_deref(),
                        self.rounds,
                        self.radius,
                    )?
                }
            };
            if arm == "paired" {
                budget = rounds.clone();
            }
            assert_eq!(now, model.next_observation_us());
            assert_eq!(traces, model.token_activities(&ports)?);
            report_structure(&ports, self.seed, self.swap, arm, &rounds);
            self.evaluate(&mut model, &ports, arm)?;
        }
        Ok(())
    }
}

pub(super) fn run(args: &[String]) -> Result<()> {
    let timing = args.first().is_some_and(|s| s == "--timing");
    let (radius, matched, amount, args) = match args {
        [flag, rest @ ..] if flag == "--timing" => (1., false, Some(1.5), rest),
        [flag, amount, rest @ ..] if flag == "--strength" => {
            let sum = amount.parse::<f32>()?;
            if !matches!(sum, 0.5 | 0.75 | 1. | 1.5 | 2.) {
                return Err("unsupported weight budget".into());
            }
            (1., false, Some(sum), rest)
        }
        [flag, distance, budget, rest @ ..] if flag == "--radius" => {
            let r = distance.parse::<f32>()?;
            if !matches!(r, 0.25 | 0.375 | 0.5 | 1.)
                || !matches!(budget.as_str(), "matched" | "open")
            {
                return Err("expected radius and open or matched budget".into());
            }
            (r, budget == "matched", None, rest)
        }
        _ => (0.25, false, None, args),
    };
    let [series, limit, pause] = args else {
        return Err("expected --four SERIES ROUNDS PAUSE_MS".into());
    };
    let rounds = limit.parse()?;
    let gap_ms = pause.parse()?;
    if !(matches!(rounds, 8 | 16) || rounds == 32 && amount.is_some()) || !matches!(gap_ms, 0 | 50)
    {
        return Err("unsupported contact or pause budget".into());
    }
    if timing
        && (rounds != 32 || gap_ms != 50 || !matches!(series.as_str(), "development" | "timing"))
    {
        return Err("timing requires 32 contacts, 50 ms gap and its own series".into());
    }
    let mut cycle = CYCLE;
    let seeds = match series.as_str() {
        "development" => 15071..15081,
        "confirmation" => {
            cycle.reverse();
            15081..15101
        }
        "reach" => {
            cycle.reverse();
            15101..15121
        }
        "strength" => {
            cycle.reverse();
            15121..15141
        }
        "timing" if timing => {
            cycle.reverse();
            15141..15161
        }
        _ => return Err("unknown four-way series".into()),
    };
    println!(
        "seed\tswap\tarm\tindex\tclass\tomit\tlight\tstart_us\tend_us\tbefore0\tbefore1\tbefore2\tbefore3\tin0\tin1\tin2\tin3\tout0\tout1\tout2\tout3\tspikes0\tspikes1\tspikes2\tspikes3{}",
        if timing { "\tprefixes" } else { "" }
    );
    eprintln!("seed\tswap\tarm\tports\tcontacts_per_round");
    for seed in seeds {
        for swap in 0..4 {
            Trial {
                seed,
                swap,
                cycle,
                gap_ms,
                rounds,
                radius,
                matched,
                timing,
                strength: amount.map(|sum| sum / rounds as f32),
            }
            .run()?;
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn both_series_balance_every_ordered_transition() {
        for mut cycle in [CYCLE, {
            let mut r = CYCLE;
            r.reverse();
            r
        }] {
            let mut transitions = [[0; 4]; 4];
            let after = cycle;
            cycle.rotate_right(1);
            for (i, j) in cycle.into_iter().zip(after) {
                transitions[i][j] += 1;
            }
            assert_eq!(transitions, [[1; 4]; 4]);
        }
    }

    #[test]
    fn anatomical_pairs_exist_without_seed_filtering() -> Result<()> {
        for seed in 15071..15161 {
            let (_, ports) = with_ports(seed, true, true, 4)?;
            assert_eq!(ports.outputs().len(), 4);
        }
        Ok(())
    }
}
