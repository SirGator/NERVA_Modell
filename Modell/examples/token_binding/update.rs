//! The contact list is fixed before the first difference between the arms.
use super::*;

const DIVISORS: [u32; 5] = [0, 32, 8, 2, 1];
fn coefficient(d: u32) -> f32 {
    if d == 0 { 0. } else { 1. / d as f32 }
}

pub(in super::super::super) fn run(args: &[String]) -> Result<()> {
    let [s, options @ ..] = args else {
        return Err("expected update SEED [DIVISOR]".into());
    };
    let seed = s.parse::<u64>()?;
    let choice = match options {
        [] if (22131..=22140).contains(&seed) => None,
        [d] if (22141..=22180).contains(&seed) => {
            let divisor = d.parse()?;
            if !DIVISORS[1..].contains(&divisor) {
                return Err("invalid adjustment level".into());
            }
            Some(coefficient(divisor))
        }
        _ => return Err("unexpected adjustment split".into()),
    };
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tcycles\tcancelled\tweights");
    let mut cycle = CYCLE;
    cycle.reverse();
    for shift in 0..4 {
        let t = trial(cycle, shift, seed);
        let probe = Trial {
            cycle: repeat::permutation(seed),
            ..t
        };
        let (g, p, mut f, _) = acquire_observed(t, Exposure::Paired, true)?;
        Response::verify(&g, &p, &f);
        let paired = Response::Neighbor.recruit(&mut f)?;
        let check =
            |arm: &str, graph: &Model, contacts: &[Contact], levels: [f32; 2]| -> Result<()> {
                let learned = train_with(t, graph, &p, contacts, arm, levels, |xs, field| {
                    Response::Neighbor.apply(xs, &field.sites)
                })?;
                learned.evaluate(probe, &p, arm, 16)?;
                if arm == "local" {
                    for lesion in ["block-e", "block-i"] {
                        learned.evaluate(probe, &p, lesion, 16)?;
                    }
                }
                Ok(())
            };
        if let Some(b) = choice {
            check("fixed", &g, &paired, [0., 0.])?;
            check("only-e", &g, &paired, [b, 0.])?;
            check("only-i", &g, &paired, [0., b])?;
            check("local", &g, &paired, [b, b])?;
            let random = f.randomized(&g, &paired, seed ^ ((shift as u64) << 32));
            check("random", &g, &random, [b, b])?;
            check("base", &g, &[], [b, b])?;
            let (gi, pi, mut fi, _) = acquire_observed(t, Exposure::Independent, true)?;
            assert_eq!(p, pi);
            Response::verify(&gi, &pi, &fi);
            check(
                "independent",
                &gi,
                &Response::Neighbor.recruit(&mut fi)?,
                [b, b],
            )?;
        } else {
            for d in DIVISORS {
                check(&format!("d{d}"), &g, &paired, [coefficient(d); 2])?;
            }
        }
    }
    Ok(())
}

#[test]
fn level_one_agrees_with_raw_and_zero_with_centered_evidence() -> Result<()> {
    let t = trial(CYCLE, 2, 22031);
    let (g, p, mut f, _) = acquire_observed(t, Exposure::Paired, true)?;
    let edges = Response::Neighbor.recruit(&mut f)?;
    for (mode, b) in [("raw", 1.), ("centered", 0.)] {
        let mut a = Series::new(&g, &edges, &p)?;
        let mut other = Series::new(&g, &edges, &p)?;
        let mut samples = a.present(t, &p, 0)?;
        Response::Neighbor.apply(&mut samples, &a.field.sites);
        a.update(&samples, mode, 10, None)?;
        other.update_by(&samples, "centered", 10, None, |_| b)?;
        for path in &a.paths {
            let weight = |s: &Series| s.graph.network().synapse(path.edge).unwrap().weight().get();
            assert!((weight(&a) - weight(&other)).abs() < 1e-6);
        }
    }
    Ok(())
}
