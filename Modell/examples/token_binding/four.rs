//! Cyclic relabelling of overlapping half-fields on a single trajectory per arm.
#[path = "local.rs"]
mod local;
use super::competition::{self, Competition};
use super::separation::Observation;
use super::{
    Exposure, FormationSelection, Frame, Model, Presentation, Result, SimTime, SpikeFormation,
    TokenPorts, VisualParameters, apply, apply_within, observe_within, observer, present_symbol,
    read_spike_traces, report_structure, with_visual_parameters,
};
use std::io::{BufWriter, Write};

const CYCLE: [usize; 16] = [0, 0, 1, 0, 2, 0, 3, 1, 1, 2, 1, 3, 2, 2, 3, 3];

fn half(class: usize, light: u8, omit: impl Fn(usize, usize) -> bool) -> Result<Frame> {
    let mut pixels = vec![0; 8 * 8 * 3];
    for line in 0..8 {
        for j in 0..4 {
            if omit(line, j) {
                continue;
            }
            let col = 4 * (class % 2) + j;
            let index = if class < 2 {
                line * 8 + col
            } else {
                col * 8 + line
            };
            pixels[3 * index..3 * index + 3].fill(light);
        }
    }
    Frame::new(8, 8, pixels)
}

fn image(class: usize, omit: usize, light: u8) -> Result<Frame> {
    half(class, light, |i, _| i == omit)
}

#[derive(Clone, Copy, Default)]
enum Appearance {
    #[default]
    Line,
    Scatter,
    Full,
    Dim,
}

impl Appearance {
    fn frame(self, class: usize, ordinal: usize) -> Result<Frame> {
        let light = [210, 255][ordinal % 2];
        match self {
            Self::Line => image(class, ordinal / 2, light),
            Self::Scatter => half(class, light, |line, j| line == (ordinal + 2 * j) % 8),
            Self::Full => half(class, light, |_, _| false),
            Self::Dim => half(class, [184, 223][ordinal % 2], |_, _| false),
        }
    }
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
    appearance: Appearance,
    ranking: FormationSelection,
    train_gap_ms: u64,
    visual: VisualParameters,
}

#[derive(Clone, Copy)]
struct Portrait {
    index: usize,
    class: usize,
    omit: usize,
    light: u8,
}

impl Trial {
    fn acquire(
        self,
        model: &mut Model,
        ports: &TokenPorts,
        mode: Exposure,
        fields: Option<&mut local::Field>,
    ) -> Result<(SpikeFormation, Option<SpikeFormation>)> {
        self.acquire_rendered(model, ports, mode, fields, |class, ordinal, _| {
            self.appearance.frame(class, ordinal)
        })
    }

    fn acquire_rendered(
        self,
        model: &mut Model,
        ports: &TokenPorts,
        mode: Exposure,
        mut fields: Option<&mut local::Field>,
        render: impl Fn(usize, usize, usize) -> Result<Frame>,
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
                if model.next_observation_us() != start {
                    for _ in 0..self.train_gap_ms / 50 {
                        model.step_for(&blank, 50_000)?;
                    }
                }
                let frame = render(class, ordinal, repeat)?;
                let early = model.step_for(&frame, config.picture_us)?;
                if let Some(data) = fields.as_mut() {
                    data.image(model, SimTime(early.end_us))?;
                }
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
                if let Some(data) = fields.as_mut() {
                    data.symbol(model, late)?;
                }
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
        assert_eq!(
            model.next_observation_us() - start,
            64 * 98_000 + 63 * self.train_gap_ms * 1000
        );
        Ok((evidence, native))
    }

    fn evaluate(
        self,
        model: &mut Model,
        ports: &TokenPorts,
        arm: &str,
        recording: Option<&mut BufWriter<std::fs::File>>,
    ) -> Result<()> {
        let mut observations = recording
            .filter(|_| matches!(arm, "paired" | "base"))
            .map(|writer| Observation::start(model, ports, self.seed, self.swap, arm, writer))
            .transpose()?;
        let blank = image(0, 0, 0)?;
        let mut visits = [0; 4];
        for (index, class) in self.cycle.into_iter().cycle().take(48).enumerate() {
            let ordinal = visits[class];
            visits[class] += 1;
            let omit = 2 + ordinal / 2;
            let light = [190, 235][ordinal % 2];
            if self.gap_ms > 0 {
                model.step_for(&blank, self.gap_ms * 1000)?;
            }
            let view = Portrait {
                index,
                class,
                omit,
                light,
            };
            let row = self.response(model, ports, arm, view, observations.as_mut())?;
            println!("{row}");
        }
        assert_eq!(visits, [12; 4]);
        Ok(())
    }

    fn response(
        self,
        model: &mut Model,
        ports: &TokenPorts,
        arm: &str,
        view: Portrait,
        mut observations: Option<&mut Observation<'_>>,
    ) -> Result<String> {
        let Portrait {
            index,
            class,
            omit,
            light,
        } = view;
        let counts = |m: &Model| -> [u64; 4] {
            std::array::from_fn(|i| {
                m.network()
                    .neuron(ports.outputs()[i])
                    .unwrap()
                    .spike_count()
            })
        };
        let before = model.token_activities(ports)?;
        let previous = counts(model);
        let frame = image(class, omit, light)?;
        if let Some(obs) = &mut observations {
            obs.before(model);
        }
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
        if let Some(obs) = &mut observations {
            obs.after(model, SimTime(step.end_us))?;
        }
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
        Ok(row)
    }

    fn run(
        self,
        recording: &mut Option<BufWriter<std::fs::File>>,
        intervention: &mut Option<Competition>,
    ) -> Result<()> {
        let mut budget = Vec::new();
        for (arm, exposure) in [
            ("paired", Exposure::Paired),
            ("base", Exposure::Paired),
            ("random", Exposure::Paired),
            ("independent", Exposure::Independent),
        ] {
            let (mut model, ports) = with_visual_parameters(self.seed, true, true, 4, self.visual)?;
            let original = intervention
                .as_ref()
                .map(|_| competition::incoming(&model, &ports));
            let (evidence, native) = self.acquire(&mut model, &ports, exposure, None)?;
            let evidence = evidence.with_selection(self.ranking);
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
            if let Some(log) = intervention.as_mut() {
                log.apply(
                    self.seed,
                    self.swap,
                    arm,
                    &mut model,
                    original.as_ref().unwrap(),
                )?;
            }
            assert_eq!(now, model.next_observation_us());
            assert_eq!(traces, model.token_activities(&ports)?);
            report_structure(&ports, self.seed, self.swap, arm, &rounds);
            self.evaluate(&mut model, &ports, arm, recording.as_mut())?;
        }
        Ok(())
    }
}

pub(super) fn run(args: &[String]) -> Result<()> {
    if let [flag, rest @ ..] = args
        && flag == "--local"
    {
        return local::run(rest);
    }
    let (path, args) = match args {
        [flag, path, tail @ ..] if flag == "--separation" => (Some(path), tail),
        _ => (None, args),
    };
    let timing = args.first().is_some_and(|s| s == "--timing");
    let mut appearance = Appearance::Line;
    let mut train_gap_ms = 0;
    let mut visual = VisualParameters::default();
    let integrated = args.first().is_some_and(|s| s == "--integration");
    let mut ranking = FormationSelection::Covariance;
    let ranked = args.first().is_some_and(|s| s == "--ranking");
    let varied = args.first().is_some_and(|s| s == "--appearance");
    let mut mask = None;
    let (radius, matched, amount, args) = match args {
        [flag, bits, meta, rest @ ..] if flag == "--competition" => {
            mask = Some((bits.parse::<u8>()?, meta));
            appearance = Appearance::Scatter;
            visual = VisualParameters {
                gain: 2.,
                membrane_ms: 35,
            };
            (1., false, Some(1.5), rest)
        }
        [flag, gain, tau, rest @ ..] if flag == "--integration" => {
            visual = VisualParameters {
                gain: gain.parse()?,
                membrane_ms: tau.parse()?,
            };
            if !matches!(visual.gain, 1. | 1.5 | 2.)
                || !matches!(visual.membrane_ms, 20 | 35 | 55 | 80)
            {
                return Err("unsupported sensory scale or membrane time".into());
            }
            appearance = Appearance::Scatter;
            (1., false, Some(1.5), rest)
        }
        [flag, kind, rest @ ..] if flag == "--ranking" => {
            ranking = match kind.as_str() {
                "covariance" => FormationSelection::Covariance,
                "correlation" => FormationSelection::Correlation,
                "weighted" => FormationSelection::WeightedCovariance,
                _ => return Err("unsupported formation ranking".into()),
            };
            appearance = Appearance::Scatter;
            (1., false, Some(1.5), rest)
        }
        [flag, kind, gap, rest @ ..] if flag == "--appearance" => {
            appearance = match kind.as_str() {
                "line" => Appearance::Line,
                "scatter" => Appearance::Scatter,
                "full" => Appearance::Full,
                "dim" => Appearance::Dim,
                _ => return Err("unsupported training image".into()),
            };
            train_gap_ms = gap.parse()?;
            if !matches!(train_gap_ms, 0 | 50 | 200) {
                return Err("unsupported training gap".into());
            }
            (1., false, Some(1.5), rest)
        }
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
    if varied
        && (rounds != 32
            || gap_ms != 50
            || !matches!(series.as_str(), "development" | "appearance"))
    {
        return Err("appearance requires 32 contacts, 50 ms test gap and its own series".into());
    }
    if ranked
        && (rounds != 32
            || gap_ms != 50
            || !matches!(series.as_str(), "development" | "correlation"))
    {
        return Err("ranking requires 32 contacts, 50 ms test gap and its own series".into());
    }
    if integrated
        && (rounds != 32
            || gap_ms != 50
            || !matches!(series.as_str(), "development" | "integration"))
    {
        return Err("integration requires 32 contacts, 50 ms test gap and its own series".into());
    }
    if mask.is_some()
        && (rounds != 32
            || gap_ms != 50
            || !matches!(series.as_str(), "development" | "competition"))
    {
        return Err("competition requires the integration reference".into());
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
        "appearance" if varied => {
            cycle.reverse();
            15161..15181
        }
        "correlation" if ranked => {
            cycle.reverse();
            15181..15201
        }
        "integration" if integrated => {
            cycle.reverse();
            15201..15221
        }
        "competition" if mask.is_some() => {
            cycle.reverse();
            15221..15241
        }
        _ => return Err("unknown four-way series".into()),
    };
    let mut intervention = mask
        .map(|(m, file)| Competition::new(m, file))
        .transpose()?;
    let mut recording = match path {
        Some(file)
            if integrated
                && series == "integration"
                && visual.gain == 2.
                && visual.membrane_ms == 35 =>
        {
            Some(BufWriter::new(std::fs::File::create_new(file)?))
        }
        Some(_) => return Err("separation requires the original integration reference".into()),
        None => None,
    };
    print_header(timing);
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
                appearance,
                ranking,
                train_gap_ms,
                visual,
                strength: amount.map(|sum| sum / rounds as f32),
            }
            .run(&mut recording, &mut intervention)?;
        }
    }
    if let Some(mut out) = recording {
        out.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn changing_learning_masks_preserves_test_images_and_brightness_budgets() -> Result<()> {
        for class in 0..4 {
            for i in 0..4 {
                let light = [210u8, 255][i % 2];
                let line = Appearance::Line.frame(class, i)?;
                assert_eq!(line, image(class, i / 2, light)?);
                let dots = Appearance::Scatter.frame(class, i)?;
                assert_ne!(line, dots);
                let sum = |x: &Frame| {
                    x.rgb()
                        .iter()
                        .step_by(3)
                        .map(|&c| u32::from(c))
                        .sum::<u32>()
                };
                assert_eq!(sum(&line), 28 * u32::from(light));
                assert_eq!(sum(&dots), sum(&line));
                assert_eq!(
                    sum(&Appearance::Full.frame(class, i)?),
                    32 * u32::from(light)
                );
                assert!(sum(&Appearance::Dim.frame(class, i)?).abs_diff(sum(&line)) <= 8);
                for omit in 2..8 {
                    let test = image(class, omit, light)?;
                    assert_ne!(dots, test);
                    assert_ne!(line, test);
                }
            }
        }
        Ok(())
    }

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
    fn integration_grid_preserves_anatomical_assignment() -> Result<()> {
        let (_, prior) = super::super::with_ports(15071, true, true, 4)?;
        for gain in [1., 1.5, 2.] {
            for membrane_ms in [20, 35, 55, 80] {
                let (_, ports) = with_visual_parameters(
                    15071,
                    true,
                    true,
                    4,
                    VisualParameters { gain, membrane_ms },
                )?;
                assert_eq!(prior.inputs(), ports.inputs());
                assert_eq!(prior.outputs(), ports.outputs());
            }
        }
        for args in [
            ["--integration", "2.5", "35", "development", "32", "50"],
            ["--integration", "NaN", "55", "development", "32", "50"],
            ["--integration", "1.5", "30", "integration", "32", "50"],
            ["--integration", "1.5", "35", "confirmation", "32", "50"],
            ["--integration", "2", "80", "integration", "16", "50"],
        ] {
            assert!(run(&args.map(String::from)).is_err());
        }
        Ok(())
    }

    #[test]
    fn anatomical_pairs_exist_without_seed_filtering() -> Result<()> {
        for seed in 15071..15221 {
            let (_, ports) = super::super::with_ports(seed, true, true, 4)?;
            assert_eq!(ports.outputs().len(), 4);
        }
        Ok(())
    }
}

fn print_header(timing: bool) {
    println!(
        "seed\tswap\tarm\tindex\tclass\tomit\tlight\tstart_us\tend_us\tbefore0\tbefore1\tbefore2\tbefore3\tin0\tin1\tin2\tin3\tout0\tout1\tout2\tout3\tspikes0\tspikes1\tspikes2\tspikes3{}",
        if timing { "\tprefixes" } else { "" }
    );
}
