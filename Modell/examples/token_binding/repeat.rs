//! Repeat the same check in the trained and an independent class order.
use super::*;

fn permutation(seed: u64) -> [usize; 16] {
    let mut cycle = CYCLE;
    let mut rng = seed ^ 0x84b9dd00b1c75eef;
    for n in (1..16).rev() {
        let j = (next(&mut rng) % (n as u64 + 1)) as usize;
        cycle.swap(j, n);
    }
    cycle
}

pub(in super::super) fn run(seed: u64) -> Result<()> {
    if !(22051..=22090).contains(&seed) {
        return Err("unplanned repeat seed".into());
    }
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tcycles\tcancelled\tweights");
    let mut cycle = CYCLE;
    cycle.reverse();
    for shift in 0..4 {
        let t = trial(cycle, shift, seed);
        let probe = Trial {
            cycle: permutation(seed),
            ..t
        };
        let (g, p, f, _) = acquire_observed(t, Exposure::Paired, true)?;
        let edges = residual::level(&f, 1. / 16.)?;
        let centered = residual::complementary(&f)?;
        let random = f.randomized(&g, &edges, seed ^ ((shift as u64) << 32));
        for (arm, contacts) in [
            ("local", &edges[..]),
            ("fixed", &centered),
            ("random", &random),
            ("base", &[]),
        ] {
            let learned = train(t, &g, &p, contacts, arm)?;
            learned.evaluate(probe, &p, arm, 16)?;
            if matches!(arm, "local" | "fixed") {
                learned.evaluate(t, &p, &format!("original-{arm}"), 16)?;
            }
            if arm == "local" {
                for lesion in ["block-e", "block-i"] {
                    learned.evaluate(probe, &p, lesion, 16)?;
                }
            }
        }
        let (gi, pi, fi, _) = acquire_observed(t, Exposure::Independent, true)?;
        let independent = train(t, &gi, &pi, &residual::level(&fi, 1. / 16.)?, "independent")?;
        independent.evaluate(probe, &pi, "independent", 16)?;
    }
    Ok(())
}

#[test]
fn the_held_order_preserves_counts_but_changes_all_graphs() {
    let mut unique = BTreeSet::new();
    let mut trained = CYCLE;
    trained.reverse();
    for seed in 22051..=22090 {
        let p = permutation(seed);
        assert!(unique.insert(p));
        assert_ne!(trained, p);
        for c in 0..4 {
            assert_eq!(p.iter().filter(|&&k| k == c).count(), 4);
        }
    }
}

#[test]
fn shuffled_probe_and_lesion_preserve_the_learned_state() -> Result<()> {
    let seed = 22031;
    let mut cycle = CYCLE;
    cycle.reverse();
    let t = trial(cycle, 0, seed);
    let probe = Trial {
        cycle: permutation(seed),
        ..t
    };
    let (graph, ports, field, _) = acquire_observed(t, Exposure::Paired, true)?;
    let edges = residual::level(&field, 1. / 16.)?;
    let learned = train(t, &graph, &ports, &edges, "local")?;
    let before = postcard::to_stdvec(&learned.graph)?;
    learned.evaluate(probe, &ports, "local", 16)?;
    learned.evaluate(probe, &ports, "block-i", 16)?;
    assert!(postcard::to_stdvec(&learned.graph)? == before);
    Ok(())
}
