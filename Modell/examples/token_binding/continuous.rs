//! Present every learning and test frame on one persistent Sensory trajectory.
//! The evidence window groups two observations. It never writes to the model.
use super::{
    Exposure, FormationSelection, Frame, Model, Presentation, Result, SimTime, SpikeFormation,
    TokenPorts, apply, observer, picture, present_symbol, read_spike_traces, report_structure,
    tissue,
};

const TRAIN: &[u8] = b"0000100110101111";
const TEST: &[u8] = b"000010011010111100010111";

#[derive(Clone, Copy)]
struct Schedule {
    flip: usize,
    training: usize,
    test: usize,
}

fn gap(model: &mut Model, blank: &Frame, frames: usize) -> Result<()> {
    for _ in 0..frames {
        model.step_for(blank, 50_000)?;
    }
    Ok(())
}

fn acquire(
    model: &mut Model,
    ports: &TokenPorts,
    swap: usize,
    mode: Exposure,
    schedule: Schedule,
) -> Result<SpikeFormation> {
    let presentation = Presentation {
        picture_us: 48_000,
        pulses: 9,
        rounds: 8,
    };
    let mut evidence = observer(model, ports)?;
    let mut counts = [0; 2];
    let blank = picture(0, 0, 0)?;
    let start = model.next_observation_us();
    for (i, &symbol) in TRAIN.iter().enumerate() {
        let side = usize::from(symbol - b'0') ^ schedule.flip;
        let ordinal = counts[side];
        counts[side] += 1;
        if i != 0 {
            gap(model, &blank, schedule.training)?;
        }
        let frame = picture(side, ordinal / 2 % 2, [210, 255][ordinal % 2])?;
        let early = model.step_for(&frame, presentation.picture_us)?;
        evidence.sample(model.network(), SimTime(early.end_us))?;
        let token = match mode {
            Exposure::Paired => Some(side ^ swap),
            Exposure::Independent => Some(side ^ swap ^ (ordinal / 4)),
            Exposure::Silent => None,
        };
        let late = present_symbol(model, &blank, ports, token, presentation)?;
        evidence.sample(model.network(), late)?;
        evidence.end_recording();
    }
    assert_eq!(counts, [8, 8]);
    assert_eq!(evidence.samples(), 16);
    assert_eq!(
        model.next_observation_us() - start,
        16 * 98_000 + 15 * schedule.training as u64 * 50_000
    );
    Ok(evidence)
}

fn evaluate(
    model: &mut Model,
    ports: &TokenPorts,
    seed: u64,
    swap: usize,
    arm: &str,
    schedule: Schedule,
) -> Result<()> {
    let blank = picture(0, 0, 0)?;
    let mut counts = [0; 2];
    let spikes = |m: &Model, i: usize| {
        m.network()
            .neuron(ports.outputs()[i])
            .unwrap()
            .spike_count()
    };
    for (index, &symbol) in TEST.iter().enumerate() {
        let side = usize::from(symbol - b'0') ^ schedule.flip;
        let ordinal = counts[side];
        counts[side] += 1;
        let omit = 2 + ordinal / 2;
        let light = [190, 235][ordinal % 2];
        gap(model, &blank, schedule.test)?;
        let before = model.token_activities(ports)?;
        let n0 = spikes(model, 0);
        let n1 = spikes(model, 1);
        let step = model.step_for(&picture(side, omit, light)?, 50_000)?;
        let a = read_spike_traces(model.network(), ports.inputs(), SimTime(step.end_us))?;
        let b = model.token_activities(ports)?;
        let (s0, s1) = (spikes(model, 0) - n0, spikes(model, 1) - n1);
        println!(
            "{seed}\t{swap}\t{arm}\t{side}\t{omit}\t{light}\t{}\t{}\t{}\t{}\t{index}\t{}\t{}\t{}\t{}\t{s0}\t{s1}",
            a[0], a[1], b[0], b[1], step.start_us, step.end_us, before[0], before[1]
        );
    }
    assert_eq!(counts, [12, 12]);
    Ok(())
}

pub(super) fn run(args: &[String]) -> Result<()> {
    let [series, train_ms, test_ms] = args else {
        return Err("expected --continuous SERIES TRAIN_GAP_MS TEST_GAP_MS".into());
    };
    let (seeds, flip) = match series.as_str() {
        "development" => (15041..15051, 0),
        "confirmation" => (15051..15071, 1),
        _ => return Err("unknown continuous series".into()),
    };
    let frames = |ms: &str| -> Result<usize> {
        match ms {
            "0" => Ok(0),
            "50" => Ok(1),
            "200" => Ok(4),
            _ => Err("invalid blank interval".into()),
        }
    };
    let schedule = Schedule {
        flip,
        training: frames(train_ms)?,
        test: frames(test_ms)?,
    };
    println!(
        "seed\tswap\tarm\tside\tomit\tlight\tin0\tin1\tout0\tout1\tindex\tstart_us\tend_us\tbefore0\tbefore1\tspikes0\tspikes1"
    );
    eprintln!("seed\tswap\tarm\tports\tcontacts_per_round");
    for seed in seeds {
        for swap in 0..2 {
            let mut budget = Vec::new();
            for (arm, exposure) in [
                ("paired", Exposure::Paired),
                ("base", Exposure::Paired),
                ("random", Exposure::Paired),
                ("independent", Exposure::Independent),
                ("silent", Exposure::Silent),
            ] {
                let (mut model, ports) = tissue(seed, true, true)?;
                let evidence = acquire(&mut model, &ports, swap, exposure, schedule)?;
                let now = model.next_observation_us();
                let traces = model.token_activities(&ports)?;
                let rounds = match arm {
                    "base" => vec![],
                    "random" => apply(
                        &mut model,
                        &evidence.with_selection(FormationSelection::Random { seed }),
                        Some(&budget),
                        8,
                    )?,
                    _ => apply(&mut model, &evidence, None, 8)?,
                };
                if arm == "paired" {
                    budget = rounds.clone();
                }
                assert_eq!(now, model.next_observation_us());
                assert_eq!(traces, model.token_activities(&ports)?);
                report_structure(&ports, seed, swap, arm, &rounds);
                evaluate(&mut model, &ports, seed, swap, arm, schedule)?;
            }
        }
    }
    Ok(())
}
