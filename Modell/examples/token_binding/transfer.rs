//! Transfer after a continuous period of unlabelled core exploration.
//! Fork *after* observing the feedback to vary just the inserted weights.
use super::*;

const CONDITIONS: [(&str, u64, &str); 4] = [
    ("echo", 8, "echo"),
    ("shift", 8, "shift"),
    ("independent", 8, "independent"),
    ("sparse", 32, "echo"),
];

fn constant(contacts: &[Contact]) -> Vec<Contact> {
    contacts.iter().map(|&(x, y, _)| (x, y, CAP)).collect()
}

pub(super) fn run(args: &[String]) -> Result<()> {
    let [s, events, growth, magnitudes, ports, partners] = args else {
        return Err("expected transfer SEED EVENTS GROWTH STRENGTH PORTS PARTNERS".into());
    };
    let seed = s.parse::<u64>()?;
    if !(22701..=22740).contains(&seed) {
        return Err("unexpected transfer split".into());
    }
    let create = |p: &str| std::fs::File::create_new(p).map(std::io::BufWriter::new);
    let mut events = create(events)?;
    let mut choices = create(growth)?;
    let mut strength = create(magnitudes)?;
    let mut metadata = create(ports)?;
    let mut audit = create(partners)?;
    writeln!(
        events,
        "seed\tarm\tindex\tend_us\tpulse\temitted\treturned\ty\tx"
    )?;
    writeln!(
        choices,
        "seed\tarm\ttarget\teligible\tchosen\tscore\tweight"
    )?;
    writeln!(strength, "seed\tarm\ttarget\tsource\tnormalized")?;
    writeln!(
        audit,
        "seed\tswap\tarm\ttarget\tsource\tweight\tpartner\tcandidates"
    )?;
    let mut cycle = CYCLE;
    cycle.reverse();
    let (mut origin, p) = layout(seed, trial(cycle, 0, seed).visual, Anatomy::Strong)?;
    origin.enable_visual_exposure()?;
    activate(&mut origin, Some(6))?;
    describe(&origin, &p, seed, &mut metadata)?;
    let mut runs = Vec::new();
    for (arm, d, feedback) in CONDITIONS {
        let mut drive = Drive::new(seed, arm, Stimulus::Hidden(d, 0.));
        drive.length = 128;
        drive.feedback = feedback;
        let probe = calibrate_ports(
            origin.diagnostic_fork()?,
            &p,
            drive,
            &mut events,
            &mut choices,
        )?;
        assert_eq!(probe.state.next_observation_us(), 12_800_001);
        for &(x, y, w) in &probe.normalized {
            writeln!(strength, "{seed}\t{arm}\t{}\t{}\t{w}", y.0, x.0)?;
        }
        runs.push(probe);
    }
    let assigned = p
        .inputs()
        .iter()
        .zip(p.outputs())
        .map(|(&x, &y)| (x, y, CAP))
        .collect::<Vec<_>>();
    let main = &runs[0];
    let sparse = &runs[3];
    let fixed = constant(&main.links);
    let sparse_fixed = constant(&sparse.links);
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tweights\tcancelled");
    for shift in 0..4 {
        let t = trial(cycle, shift, seed);
        for ((arm, _, _), r) in CONDITIONS.iter().zip(&runs) {
            train(t, &r.state, &p, arm, &r.normalized, &mut audit)?;
        }
        for (arm, contacts) in [
            ("slope", main.links.as_slice()),
            ("constant", &fixed),
            ("empty", &[]),
            ("fixed", &assigned),
            ("random", &main.normalized),
        ] {
            train(t, &main.state, &p, arm, contacts, &mut audit)?;
        }
        train(
            t,
            &sparse.state,
            &p,
            "sparse-slope",
            &sparse.links,
            &mut audit,
        )?;
        train(
            t,
            &sparse.state,
            &p,
            "sparse-constant",
            &sparse_fixed,
            &mut audit,
        )?;
    }
    for log in [
        &mut audit,
        &mut events,
        &mut choices,
        &mut metadata,
        &mut strength,
    ] {
        log.flush()?;
    }
    Ok(())
}

#[test]
fn no_reassignment_or_filling_missing_sources_for_the_control() {
    let contacts = [
        (NeuronId(19), NeuronId(43), 0.17),
        (NeuronId(191), NeuronId(7), 0.11),
    ];
    assert_eq!(
        constant(&contacts),
        vec![
            (NeuronId(19), NeuronId(43), CAP),
            (NeuronId(191), NeuronId(7), CAP)
        ]
    );
    assert!(constant(&[]).is_empty());
}
