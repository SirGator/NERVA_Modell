//! The selection uses actual receiver means from each acquisition.
//! All later contact updates are the original centered ones.
use super::*;

const DIVISORS: [u32; 9] = [0, 256, 64, 32, 16, 8, 4, 2, 1];

fn fraction(d: u32) -> f32 {
    if d == 0 { 0. } else { 1. / d as f32 }
}

pub(in super::super) fn run(args: &[String]) -> Result<()> {
    let [s, options @ ..] = args else {
        return Err("expected level SEED [DIVISOR]".into());
    };
    let seed = s.parse::<u64>()?;
    let choice = match options {
        [] if (22021..=22030).contains(&seed) => None,
        [d] if (22031..=22050).contains(&seed) => {
            let d = d.parse::<u32>()?;
            if !DIVISORS[1..].contains(&d) {
                return Err("invalid level".into());
            }
            Some(fraction(d))
        }
        _ => return Err("invalid level split".into()),
    };
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tcycles\tcancelled\tweights");
    let mut cycle = CYCLE;
    if choice.is_some() {
        cycle.reverse();
    }
    for shift in 0..4 {
        let t = trial(cycle, shift, seed);
        let (g, p, v, _) = acquire_with(t, Exposure::Paired, true, varied)?;
        if let Some(a) = choice {
            let (f, fp, field, _) = acquire_observed(t, Exposure::Paired, true)?;
            assert_eq!(p, fp);
            practise(t, &f, &fp, &residual::complementary(&field)?, "repeated")?;
            practise(t, &f, &fp, &residual::level(&field, a)?, "repeated-level")?;
            practise(t, &g, &p, &residual::complementary(&v)?, "fixed")?;
            let edges = residual::level(&v, a)?;
            let random = v.randomized(&g, &edges, seed ^ ((shift as u64) << 32));
            practise(t, &g, &p, &edges, "local")?;
            practise(t, &g, &p, &random, "random")?;
            practise(t, &g, &p, &[], "base")?;
            let (ind, pi, fi, _) = acquire_with(t, Exposure::Independent, true, varied)?;
            practise(t, &ind, &pi, &residual::level(&fi, a)?, "independent")?;
        } else {
            for d in DIVISORS {
                let edges = residual::level(&v, fraction(d))?;
                practise(t, &g, &p, &edges, &format!("d{d}"))?;
            }
        }
    }
    Ok(())
}

#[test]
fn the_zero_setting_uses_the_original_sources_for_both_exposures() -> Result<()> {
    let t = trial(CYCLE, 2, 15071);
    let (_, _, f, _) = acquire_observed(t, Exposure::Paired, true)?;
    let (_, _, v, _) = acquire_with(t, Exposure::Paired, true, varied)?;
    for field in [f, v] {
        let original = residual::complementary(&field)?;
        assert_eq!(original, residual::level(&field, 0.)?);
        assert_ne!(original, residual::level(&field, 1.)?);
    }
    Ok(())
}
