//! Cross proposed contacts with the acquisition state before any new edge is active.
use super::*;
#[path = "level.rs"]
pub(super) mod level;
#[path = "neighbor.rs"]
pub(super) mod neighbor;
#[path = "polarity.rs"]
pub(super) mod polarity;
#[path = "repeat.rs"]
pub(super) mod repeat;

const PRACTICE: Pictures = Pictures {
    light: LIGHTS[0].1,
    varied: true,
};

fn varied(class: usize, visit: usize, repeat: usize) -> Result<Frame> {
    PRACTICE.frame(class, visit, [0, 1, 4, 5][repeat])
}

fn train(
    t: Trial,
    model: &Model,
    ports: &TokenPorts,
    contacts: &[Contact],
    name: &str,
) -> Result<Series> {
    train_with(t, model, ports, contacts, name, [0.; 2], |_, _| {})
}

fn train_with(
    t: Trial,
    model: &Model,
    ports: &TokenPorts,
    contacts: &[Contact],
    name: &str,
    levels: [f32; 2],
    adjust: impl Fn(&mut [Sample], &Field),
) -> Result<Series> {
    let mut series = Series::new(model, contacts, ports)?;
    let receivers: Vec<_> = series.field.sites[4..].iter().map(|s| s.row).collect();
    for k in 0..16 {
        let shift = if name == "independent" { k % 4 } else { 0 };
        let mut samples = series.present_with(t, ports, shift, |class, visit| {
            PRACTICE.frame(class, visit, k)
        })?;
        adjust(&mut samples, &series.field);
        series.update_by(&samples, "centered", 10, None, |p| {
            if receivers.contains(&p.y) {
                levels[usize::from(p.sign == Polarity::Inhibitory)]
            } else {
                0.
            }
        })?;
    }
    Ok(series)
}

fn practise(
    t: Trial,
    model: &Model,
    ports: &TokenPorts,
    contacts: &[Contact],
    name: &str,
) -> Result<()> {
    let series = train(t, model, ports, contacts, name)?;
    series.evaluate(t, ports, name, 16)?;
    if name == "local" {
        for lesion in ["block-e", "block-i"] {
            series.evaluate(t, ports, lesion, 16)?;
        }
    }
    Ok(())
}

pub(super) fn run(seed: u64) -> Result<()> {
    if !(15581..=15600).contains(&seed) {
        return Err("unplanned imprint seed".into());
    }
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tcycles\tcancelled\tweights");
    let mut cycle = CYCLE;
    cycle.reverse();
    for swap in 0..4 {
        let t = trial(cycle, swap, seed);
        let (f, pf, ff, _) = acquire_observed(t, Exposure::Paired, true)?;
        let (v, pv, vf, _) = acquire_with(t, Exposure::Paired, true, varied)?;
        assert_eq!(pf, pv);
        assert_eq!(ff.ids, vf.ids);
        let old = residual::complementary(&ff)?;
        let new = residual::complementary(&vf)?;
        for (arm, g, edges) in [
            ("fixed", &f, &old),
            ("fv", &f, &new),
            ("vf", &v, &old),
            ("local", &v, &new),
        ] {
            practise(t, g, &pf, edges, arm)?;
        }
        let random = vf.randomized(&v, &new, seed ^ ((swap as u64) << 32));
        practise(t, &v, &pv, &random, "random")?;
        practise(t, &v, &pv, &[], "base")?;
        let (ind, pi, fi, _) = acquire_with(t, Exposure::Independent, true, varied)?;
        practise(t, &ind, &pi, &residual::complementary(&fi)?, "independent")?;
    }
    Ok(())
}

#[test]
fn acquisition_covers_all_offsets_for_each_class_and_light() -> Result<()> {
    use std::collections::BTreeSet;
    for class in 0..4 {
        for b in 0..2 {
            let mut seen = BTreeSet::new();
            for repeat in 0..4 {
                for visit in [b, 2 + b] {
                    let frame = varied(class, visit, repeat)?;
                    let pixels = frame.rgb();
                    assert_eq!(pixels.iter().filter(|&&c| c != 0).count(), 3 * 28);
                    assert!(pixels.iter().all(|&c| c == 0 || c == PRACTICE.light[b]));
                    if repeat == 0 {
                        assert_eq!(pixels, Appearance::Scatter.frame(class, visit)?.rgb());
                    }
                    assert!(seen.insert(pixels.to_vec()));
                }
            }
        }
    }
    Ok(())
}
