//! Transfer after a continuous period of unlabelled core exploration.
//! Fork *after* observing the feedback to vary just the inserted weights.
use super::*;

#[derive(Copy, Clone, PartialEq, Eq)]
pub(super) enum Design {
    Transfer,
    Density,
    Circuit,
    Grouping,
}

impl Design {
    fn conditions(self, seed: u64) -> Result<[(&'static str, u64, &'static str); 4]> {
        let (divisor, alternate) = match (self, seed) {
            (Self::Transfer, 22701..=22740) => (8, ("sparse", 32, "echo")),
            (Self::Density, 22741..=22780) => (32, ("dense", 8, "echo")),
            (Self::Grouping, 22821..=22860) | (Self::Circuit, 22781..=22820) => {
                (32, ("short", 32, "echo"))
            }
            _ => return Err("unexpected exploration split".into()),
        };
        Ok([
            ("echo", divisor, "echo"),
            ("shift", divisor, "shift"),
            ("independent", divisor, "independent"),
            alternate,
        ])
    }
}

fn constant(contacts: &[Contact]) -> Vec<Contact> {
    contacts.iter().map(|&(x, y, _)| (x, y, CAP)).collect()
}

pub(super) fn run(args: &[String], design: Design) -> Result<()> {
    let [s, events, growth, magnitudes, ports, partners] = args else {
        return Err("expected transfer SEED EVENTS GROWTH STRENGTH PORTS PARTNERS".into());
    };
    let seed = s.parse::<u64>()?;
    let conditions = design.conditions(seed)?;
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
    let grouped = design == Design::Grouping;
    for (arm, d, feedback) in conditions.into_iter().take(if grouped { 1 } else { 4 }) {
        let mut drive = Drive::new(seed, arm, Stimulus::Hidden(d, 0.));
        let n = if grouped || design == Design::Circuit && arm != "short" {
            256
        } else {
            128
        };
        drive.length = n;
        drive.feedback = feedback;
        let probe = calibrate_ports(
            origin.diagnostic_fork()?,
            &p,
            drive,
            &mut events,
            &mut choices,
        )?;
        assert_eq!(probe.state.next_observation_us(), 100_000 * n as u64 + 1);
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
    let fixed = constant(&main.links);

    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tweights\tcancelled");
    for shift in 0..4 {
        let t = trial(cycle, shift, seed);
        if grouped {
            for arm in [
                "echo", "w32-20", "w64-40", "w16-5", "w32-10", "w64-10", "w64-20",
            ] {
                train(t, &main.state, &p, arm, &fixed, &mut audit)?;
            }
            continue;
        }
        let alternate = &runs[3];
        let alternate_fixed = constant(&alternate.links);
        if design == Design::Circuit {
            for ((arm, _, _), r) in conditions.iter().zip(&runs) {
                train(t, &r.state, &p, arm, &constant(&r.links), &mut audit)?;
            }
            for (arm, contacts) in [
                ("correlation", main.normalized.as_slice()),
                ("empty", &[]),
                ("fixed", &assigned),
                ("random", &fixed),
                ("local-e", &fixed),
                ("local-i", &fixed),
            ] {
                train(t, &main.state, &p, arm, contacts, &mut audit)?;
            }
            continue;
        }
        for ((arm, _, _), r) in conditions.iter().zip(&runs) {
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
        if design == Design::Transfer {
            train(
                t,
                &alternate.state,
                &p,
                "sparse-slope",
                &alternate.links,
                &mut audit,
            )?;
            train(
                t,
                &alternate.state,
                &p,
                "sparse-constant",
                &alternate_fixed,
                &mut audit,
            )?;
        } else {
            train(
                t,
                &alternate.state,
                &p,
                "dense-constant",
                &alternate_fixed,
                &mut audit,
            )?;
            train(
                t,
                &main.state,
                &p,
                "dense-links",
                &alternate.normalized,
                &mut audit,
            )?;
            train(
                t,
                &alternate.state,
                &p,
                "sparse-links",
                &main.normalized,
                &mut audit,
            )?;
        }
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

#[test]
fn density_swaps_the_rate_but_preserves_the_feedback_conditions() -> Result<()> {
    for design in [Design::Transfer, Design::Density] {
        let dense = design == Design::Transfer;
        let seed = if dense { 22740 } else { 22741 };
        let plans = design.conditions(seed)?;
        assert_eq!(plans[0].1, if dense { 8 } else { 32 });
        assert_eq!(plans[3].1, if dense { 32 } else { 8 });
        assert_eq!(plans.map(|x| x.2), ["echo", "shift", "independent", "echo"]);
        assert!(
            design
                .conditions(if dense { 22741 } else { 22740 })
                .is_err()
        );
    }
    Ok(())
}
