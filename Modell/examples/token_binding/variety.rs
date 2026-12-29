//! Change only the distribution of the pictures presented during practice.
use super::*;
#[path = "imprint.rs"]
mod imprint;
#[path = "sources.rs"]
pub(super) mod sources;

const LIGHTS: [(&str, [u8; 2]); 4] = [
    ("old", [210, 255]),
    ("mid", [185, 230]),
    ("narrow", [205, 210]),
    ("wide", [160, 255]),
];

#[derive(Clone, Copy)]
struct Pictures {
    light: [u8; 2],
    varied: bool,
}

impl Pictures {
    fn frame(self, class: usize, visit: usize, cycle: usize) -> Result<Frame> {
        let (offset, stride) = if self.varied {
            (cycle, [2, 6][(cycle / 8) % 2])
        } else {
            (0, 2)
        };
        half(class, self.light[visit % 2], |line, j| {
            line == (visit + offset + stride * j) % 8
        })
    }
}

/// For fixed brightness and mask, two visits in a stride block differ
/// by two cycles modulo eight. The second pass adds the other two labels.
fn independent_shift(cycle: usize) -> usize {
    (cycle / 2) % 2 + 2 * (cycle / 16)
}

fn practice(
    t: Trial,
    g: &Model,
    p: &TokenPorts,
    edges: &[Contact],
    pictures: Pictures,
    arm: &str,
) -> Result<()> {
    let mut s = Series::new(g, edges, p)?;
    for k in 0..32 {
        let shift = if arm == "independent" {
            independent_shift(k)
        } else {
            0
        };
        let samples =
            s.present_with(t, p, shift, |class, visit| pictures.frame(class, visit, k))?;
        s.update(&samples, "centered", 10, None)?;
        if k == 15 && !matches!(arm, "independent" | "random" | "base") {
            s.evaluate(t, p, &format!("{arm}-16"), 16)?;
        }
    }
    s.evaluate(t, p, arm, 32)?;
    if arm == "local" {
        s.evaluate(t, p, "block-e", 32)?;
        s.evaluate(t, p, "block-i", 32)?;
    }
    Ok(())
}

/// Cross the two existing acquisition methods with the two factors from
/// the picture study. Every arm starts at the same end of acquisition.
fn combination(seed: u64) -> Result<()> {
    if !(15561..=15580).contains(&seed) {
        return Err("unplanned combination seed".into());
    }
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tcycles\tcancelled\tweights");
    let mut cycle = CYCLE;
    cycle.reverse();
    for swap in 0..4 {
        let t = trial(cycle, swap, seed);
        let (g, p, f, plain) = acquire_observed(t, Exposure::Paired, true)?;
        let local = residual::complementary(&f)?;
        let varied = Pictures {
            light: LIGHTS[1].1,
            varied: true,
        };
        for (arm, plan) in [
            (
                "fixed",
                Pictures {
                    light: LIGHTS[0].1,
                    varied: false,
                },
            ),
            (
                "old-varied",
                Pictures {
                    light: LIGHTS[0].1,
                    varied: true,
                },
            ),
            (
                "mid",
                Pictures {
                    light: LIGHTS[1].1,
                    varied: false,
                },
            ),
            ("local", varied),
        ] {
            practice(t, &g, &p, &plain, plan, &format!("plain-{arm}"))?;
            practice(t, &g, &p, &local, plan, arm)?;
        }
        let random = f.randomized(&g, &local, seed ^ ((swap as u64) << 32));
        practice(t, &g, &p, &random, varied, "random")?;
        practice(t, &g, &p, &[], varied, "base")?;
        let (g, p, f, _) = acquire_observed(t, Exposure::Independent, true)?;
        practice(
            t,
            &g,
            &p,
            &residual::complementary(&f)?,
            varied,
            "independent",
        )?;
    }
    Ok(())
}

pub(super) fn run(args: &[String]) -> Result<()> {
    if let [cmd, tail @ ..] = args
        && cmd == "level"
    {
        return imprint::level::run(tail);
    }
    if let [cmd, tail @ ..] = args
        && cmd == "formed"
    {
        return imprint::neighbor::order_light::formed::run(tail);
    }
    if let [cmd, tail @ ..] = args
        && cmd == "explore"
    {
        return imprint::neighbor::order_light::release::partner::echo::exploration::run(tail);
    }
    if let [cmd, tail @ ..] = args
        && cmd == "echo"
    {
        return imprint::neighbor::order_light::release::partner::echo::run(tail);
    }
    if let [cmd, tail @ ..] = args
        && cmd == "bridge"
    {
        return imprint::neighbor::order_light::release::partner::bridge::run(tail);
    }
    if let [cmd, tail @ ..] = args
        && cmd == "partner"
    {
        return imprint::neighbor::order_light::release::partner::run(tail);
    }
    if let [cmd, tail @ ..] = args
        && cmd == "assembly"
    {
        return imprint::neighbor::order_light::release::assembly(tail);
    }
    if let [cmd, tail @ ..] = args
        && cmd == "exposure"
    {
        return imprint::neighbor::order_light::release::exposure(tail);
    }
    if let [cmd, tail @ ..] = args
        && cmd == "release"
    {
        return imprint::neighbor::order_light::release::run(tail);
    }
    if let [cmd, tail @ ..] = args
        && cmd == "order-light"
    {
        return imprint::neighbor::order_light::run(tail);
    }
    if let [cmd, tail @ ..] = args
        && cmd == "update"
    {
        return imprint::neighbor::update::run(tail);
    }
    if let [cmd, s] = args {
        match cmd.as_str() {
            "combination" => return combination(s.parse()?),
            "polarity" => return imprint::polarity::run(s.parse()?),
            "repeat" => return imprint::repeat::run(s.parse()?),
            "probe" => return imprint::repeat::probe(s.parse()?),
            "light" => return imprint::neighbor::light::run(s.parse()?),
            "neighbor" => return imprint::neighbor::run(s.parse()?),
            "imprint" => return imprint::run(s.parse()?),
            _ => {}
        }
    }
    let [seed] = args else {
        return Err("expected variety SEED".into());
    };
    let seed = seed.parse::<u64>()?;
    if !(15441..=15460).contains(&seed) {
        return Err("invalid variety seed".into());
    }
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tcycles\tcancelled\tweights");
    let mut cycle = CYCLE;
    cycle.reverse();
    for swap in 0..4 {
        let t = trial(cycle, swap, seed);
        let (g, p, f, first) = acquire(t, Exposure::Paired)?;
        for (name, light) in LIGHTS {
            for varied in [false, true] {
                let arm = match (name, varied) {
                    ("old", false) => "fixed".to_string(),
                    ("wide", true) => "local".to_string(),
                    (_, false) => name.to_string(),
                    (_, true) => format!("{name}-varied"),
                };
                practice(t, &g, &p, &first, Pictures { light, varied }, &arm)?;
            }
        }
        let primary = Pictures {
            light: LIGHTS[3].1,
            varied: true,
        };
        let random = f.randomized(&g, &first, seed ^ ((swap as u64) << 32));
        practice(t, &g, &p, &random, primary, "random")?;
        practice(t, &g, &p, &[], primary, "base")?;
        let (other, ports, _, initial) = acquire(t, Exposure::Independent)?;
        practice(t, &other, &ports, &initial, primary, "independent")?;
    }
    Ok(())
}

#[test]
fn same_count_disjoint_images_and_independent_pairing() -> Result<()> {
    use std::collections::BTreeMap;
    for class in 0..4 {
        for (name, light) in LIGHTS {
            for varied in [false, true] {
                let setting = Pictures { light, varied };
                let mut histogram = BTreeMap::new();
                for cycle in 0..32 {
                    for visit in 0..4 {
                        let frame = setting.frame(class, visit, cycle)?;
                        assert_eq!(frame.rgb().iter().filter(|&&b| b != 0).count(), 28 * 3);
                        assert!(frame.rgb().iter().all(|&b| b == 0 || b == light[visit % 2]));
                        assert!(!light.iter().any(|b| [190, 235].contains(b)));
                        if name == "old" && !varied {
                            assert_eq!(frame.rgb(), Appearance::Scatter.frame(class, visit)?.rgb());
                        }
                        let counts = histogram.entry(frame.rgb().to_vec()).or_insert([0; 4]);
                        counts[independent_shift(cycle)] += 1;
                    }
                }
                assert_eq!(histogram.len(), if varied { 32 } else { 4 });
                for counts in histogram.values() {
                    assert_eq!(*counts, [if varied { 1 } else { 8 }; 4]);
                }
            }
        }
    }
    Ok(())
}
