//! Diagnostic replay. A natural graph never receives a polarity schedule.
use super::*;

fn signs(g: &Model, field: &Field, edges: &[Contact]) -> Vec<Vec<Polarity>> {
    field
        .sites
        .iter()
        .map(|site| {
            edges
                .iter()
                .filter(|e| e.1 == field.ids[site.row])
                .map(|e| g.network().neuron(e.0).unwrap().polarity())
                .collect()
        })
        .collect()
}

/// Replace the members of one polarity only, within the same site and
/// rank. A short matched prefix invalidates the intervention.
pub(in super::super) fn swap(
    g: &Model,
    base: &[Contact],
    replacements: &[Contact],
    p: Polarity,
) -> Result<Vec<Contact>> {
    if base.len() != replacements.len() {
        return Err("unmatched acquisition length".into());
    }
    let sign = |e: &Contact| g.network().neuron(e.0).unwrap().polarity();
    base.iter()
        .zip(replacements)
        .map(|(a, b)| {
            if a.1 != b.1 || sign(a) != sign(b) || a.2 != b.2 {
                return Err("unmatched acquisition slot".into());
            }
            Ok(if sign(a) == p { *b } else { *a })
        })
        .collect()
}

pub(in super::super) fn run(seed: u64) -> Result<()> {
    if !(22001..=22020).contains(&seed) {
        return Err("unplanned polarity seed".into());
    }
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tcycles\tcancelled\tweights");
    let mut cycle = CYCLE;
    cycle.reverse();
    for shift in 0..4 {
        let t = trial(cycle, shift, seed);
        let (g, p, f, _) = acquire_observed(t, Exposure::Paired, true)?;
        let (_, v_ports, v, _) = acquire_with(t, Exposure::Paired, true, varied)?;
        assert_eq!(p, v_ports);
        assert_eq!(f.ids, v.ids);
        let ff = residual::complementary(&f)?;
        let vv = residual::complementary(&v)?;
        let fv = residual::matched(&v, &signs(&g, &f, &ff))?;
        let vf = residual::matched(&f, &signs(&g, &v, &vv))?;
        let ex = swap(&g, &ff, &fv, Polarity::Excitatory)?;
        let inh = swap(&g, &ff, &fv, Polarity::Inhibitory)?;
        let random = f.randomized(&g, &ff, seed ^ ((shift as u64) << 32));
        for (arm, edges) in [
            ("local", &ff),
            ("fv", &fv),
            ("vf", &vf),
            ("vv", &vv),
            ("only-i", &inh),
            ("only-e", &ex),
            ("random", &random),
        ] {
            practise(t, &g, &p, edges, arm)?;
        }
        practise(t, &g, &p, &[], "base")?;
        let (ind, pi, fi, _) = acquire_observed(t, Exposure::Independent, true)?;
        practise(t, &ind, &pi, &residual::complementary(&fi)?, "independent")?;
    }
    Ok(())
}

#[test]
fn own_pattern_replays_but_a_truncated_list_is_rejected() -> Result<()> {
    let t = trial(CYCLE, 2, 15071);
    let (g, _, f, _) = acquire_observed(t, Exposure::Paired, true)?;
    let ff = residual::complementary(&f)?;
    let same = residual::matched(&f, &signs(&g, &f, &ff))?;
    assert_eq!(same, ff);
    assert!(swap(&g, &ff, &same[1..], Polarity::Inhibitory).is_err());
    Ok(())
}
