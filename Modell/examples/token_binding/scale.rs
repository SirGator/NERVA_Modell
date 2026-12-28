//! Consolidate only the newly formed contacts to the four output cells.
use super::*;
use nerva::development::{AfferentMass, MassBasis};

#[derive(Clone, Copy)]
struct Setting(MassBasis, u32);

fn grid() -> impl Iterator<Item = Setting> {
    [
        (MassBasis::Total, [80, 100, 120, 140, 150]),
        (MassBasis::Excitation, [70, 85, 100, 115, 130]),
        (MassBasis::Difference, [65, 80, 95, 110, 125]),
    ]
    .into_iter()
    .flat_map(|(basis, values)| values.map(move |v| Setting(basis, v)))
}
impl Setting {
    fn name(self) -> String {
        let label = match self.0 {
            MassBasis::Total => "sum",
            MassBasis::Excitation => "exc",
            MassBasis::Difference => "net",
        };
        format!("{label}-{}", self.1)
    }
}

/// Nonlocal diagnostic. Find one multiplier giving the same total strength
/// as local consolidation, with the original cap on each output and edge.
fn matched(masses: &[AfferentMass], gains: &mut [f64], limits: &[f64]) {
    let magnitude = |i: usize| masses[i].magnitude(MassBasis::Total);
    let goal: f64 = gains
        .iter()
        .enumerate()
        .map(|(i, g)| magnitude(i) * g)
        .sum();
    let mut lo: f64 = 0.;
    let mut hi = gains.iter().copied().fold(0., f64::max);
    for _ in 0..64 {
        let mid = (lo + hi) * 0.5;
        let sum: f64 = limits
            .iter()
            .enumerate()
            .map(|(i, &bound)| magnitude(i) * mid.min(bound))
            .sum();
        if sum < goal {
            lo = mid;
        } else {
            hi = mid;
        }
    }
    for (g, &limit) in gains.iter_mut().zip(limits) {
        *g = hi.min(limit);
    }
}

fn apply(
    s: &Series,
    fork: &mut Model,
    ports: &TokenPorts,
    setting: Option<Setting>,
    common: bool,
) -> Result<String> {
    let rows: Vec<_> = ports
        .outputs()
        .iter()
        .map(|&id| s.field.ids.iter().position(|&i| i == id).unwrap())
        .collect();
    let mut mass = vec![AfferentMass::default(); rows.len()];
    let mut old = Vec::with_capacity(s.paths.len());
    for p in &s.paths {
        let w = fork.network().synapse(p.edge).unwrap().weight();
        if let Some(j) = rows.iter().position(|&i| i == p.y) {
            mass[j].observe(p.sign, w);
        }
        old.push(w.get());
    }
    if let Some(Setting(basis, t)) = setting {
        let (goal, sum, cap) = (
            Weight::new(t as f32 / 100.)?,
            Weight::new(1.5)?,
            Weight::new(0.25)?,
        );
        let mut gains: Vec<_> = mass
            .iter()
            .map(|m| m.factor(basis, goal, sum, cap))
            .collect();
        if common {
            let limits: Vec<_> = mass.iter().map(|m| m.limit(sum, cap)).collect();
            matched(&mass, &mut gains, &limits);
        }
        let mut batch = vec![];
        for (p, &x) in s.paths.iter().zip(&old) {
            if let Some(j) = rows.iter().position(|&i| i == p.y) {
                let w = (gains[j] * f64::from(x)) as f32;
                if w != x {
                    batch.push((p.edge, Weight::new(w)?));
                }
            }
        }
        if !batch.is_empty() {
            fork.diagnostic_contact_weights(&batch)?;
        }
    }
    Ok(format!(
        "\t{}",
        old.iter().map(f32::to_string).collect::<Vec<_>>().join(",")
    ))
}

fn measure(
    s: &Series,
    t: Trial,
    ports: &TokenPorts,
    arm: &str,
    setting: Option<Setting>,
) -> Result<()> {
    s.measure_with(t, ports, arm, 16, |fork| {
        apply(s, fork, ports, setting, arm == "common")
    })
}

fn train(
    t: Trial,
    model: &Model,
    ports: &TokenPorts,
    edges: &[Contact],
    independent: bool,
) -> Result<Series> {
    let mut s = Series::new(model, edges, ports)?;
    for k in 0..16 {
        s.cycle(
            t,
            ports,
            if independent { k % 4 } else { 0 },
            "centered",
            10,
        )?;
    }
    Ok(s)
}

pub(super) fn run(args: &[String]) -> Result<()> {
    let (seed, choice) = match args {
        [cmd, seed] if cmd == "development" => (seed.parse::<u64>()?, None),
        [cmd, seed, arm] if cmd == "confirmation" => (
            seed.parse()?,
            Some(
                grid()
                    .find(|r| r.name() == *arm)
                    .ok_or("unknown scaling setting")?,
            ),
        ),
        _ => return Err("expected scale development SEED or confirmation SEED SETTING".into()),
    };
    let allowed = if choice.is_some() {
        15351..=15370
    } else {
        15341..=15350
    };
    if !allowed.contains(&seed) {
        return Err("invalid scale seed".into());
    }
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tcycles\tcancelled\tweights\tbefore");
    let mut cycle = CYCLE;
    cycle.reverse();
    for swap in 0..4 {
        let t = trial(cycle, swap, seed);
        let (origin, ports, field, edges) = acquire(t, Exposure::Paired)?;
        let s = train(t, &origin, &ports, &edges, false)?;
        measure(&s, t, &ports, "fixed", None)?;
        if choice.is_some() {
            for name in ["local", "common", "block-e", "block-i"] {
                measure(&s, t, &ports, name, choice)?;
            }
            let shuffled = field.randomized(&origin, &edges, seed ^ ((swap as u64) << 32));
            let (other, ids, _, independent) = acquire(t, Exposure::Independent)?;
            for (name, model, p, links) in [
                ("base", &origin, &ports, &[][..]),
                ("random", &origin, &ports, shuffled.as_slice()),
                ("independent", &other, &ids, independent.as_slice()),
            ] {
                let s = train(t, model, p, links, name == "independent")?;
                measure(&s, t, p, name, choice)?;
            }
        } else {
            for setting in grid() {
                measure(&s, t, &ports, &setting.name(), Some(setting))?;
            }
        }
    }
    Ok(())
}

#[test]
fn matching_total_strength_respects_individual_caps() -> Result<()> {
    let mut masses = [AfferentMass::default(); 4];
    for (m, x) in masses.iter_mut().zip([0., 0.25, 0.125, 0.0625]) {
        m.observe(Polarity::Excitatory, Weight::new(x)?);
    }
    let mut gains = [1., 1., 2., 4.];
    matched(&masses, &mut gains, &[1., 1., 2., 4.]);
    for (got, bound) in gains.into_iter().zip([1., 1., 2., 4.]) {
        assert!(got <= bound && bound - got < 1e-14);
    }
    gains = [1., 1., 1., 2.];
    matched(&masses, &mut gains, &[1., 1., 2., 4.]);
    assert!((gains[2] - 4. / 3.).abs() < 1e-14);
    assert_eq!(gains[1], 1.);
    assert_eq!(gains[2], gains[3]);
    Ok(())
}
