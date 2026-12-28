//! Reuse each receiver's own training window when its afferents compete.
//! The diagnostic prediction affects only which physical edges are formed.
use super::*;
use nerva::development::LocalResponse;

const DIVISORS: [u32; 7] = [64, 32, 16, 8, 4, 2, 1];

#[derive(Clone, Copy)]
struct Setting {
    all: bool,
    divisor: u32,
}

impl Setting {
    fn parse(name: &str) -> Result<Self> {
        let Some((scope, d)) = name.split_once('-') else {
            return Err("expected all or out followed by the divisor".into());
        };
        let divisor = d.parse()?;
        if !matches!(scope, "out" | "all") || !DIVISORS.contains(&divisor) {
            return Err("unknown competition setting".into());
        }
        Ok(Self {
            all: scope == "all",
            divisor,
        })
    }
}

/// Update only the current receiver's response for the next competition.
/// The first comparison uses the original pair to preserve f64 centering.
fn subtract(responses: &mut [(f32, f32)], x: &[f32], gain: f32, shift: usize) -> Result<()> {
    let mut estimate = LocalResponse::<1>::default();
    for (&u, &(f, z)) in x.iter().zip(responses.iter()) {
        estimate.observe(&[u], z - f)?;
    }
    let mean = estimate.estimate(&[0.], 0., 0.01)?;
    for (i, pair) in responses.iter_mut().enumerate() {
        let u = x[(i + shift) % x.len()];
        let change = estimate.estimate(&[u], gain, 0.01)? - mean;
        *pair = (0., (pair.1 - pair.0) - change);
    }
    Ok(())
}

fn choose(field: &Field, plan: Option<Setting>, shift: usize) -> Result<Vec<Contact>> {
    recruit(field, plan, shift, None, 0.)
}

pub(super) fn matched(field: &Field, signs: &[Vec<Polarity>]) -> Result<Vec<Contact>> {
    assert_eq!(field.sites.len(), signs.len());
    recruit(field, Some(Setting::parse("all-16")?), 0, Some(signs), 0.)
}

pub(super) fn level(field: &Field, fraction: f32) -> Result<Vec<Contact>> {
    recruit(field, Some(Setting::parse("all-16")?), 0, None, fraction)
}

fn recruit(
    field: &Field,
    plan: Option<Setting>,
    shift: usize,
    signs: Option<&[Vec<Polarity>]>,
    level: f32,
) -> Result<Vec<Contact>> {
    let window = field.record.as_ref().ok_or("training window missing")?;
    assert_eq!(window.len(), 64);
    let rule = PairingRule::new(window.len(), 0.01, 1e-6, 1., Weight::new(WEIGHT)?)?;
    let mut edges = vec![];
    for (j, site) in field.sites.iter().enumerate() {
        let gain = plan
            .filter(|p| p.all || j >= 4)
            .map_or(0., |p| 1. / p.divisor as f32);
        let mut r: Vec<_> = window
            .iter()
            .map(|(x, z)| (x[site.row], z[site.row]))
            .collect();
        let mut missing: Vec<_> = site
            .sources
            .iter()
            .map(|src| {
                let series: Vec<_> = window.iter().map(|(x, _)| x[src.row]).collect();
                (field.ids[src.row], src.polarity, series)
            })
            .collect();
        let post = field.ids[site.row];
        if shift == 0 {
            let candidates = missing.iter().map(|(i, p, x)| (*i, *p, x.as_slice()));
            let ids = match signs {
                None => {
                    rule.select_complementary_with_level(&r, candidates, ROUNDS, gain, level)?
                }
                Some(pattern) => {
                    rule.select_complementary_matched(&r, candidates, &pattern[j], gain)?
                }
            };
            edges.extend(ids.into_iter().map(|id| (id, post, WEIGHT)));
            continue;
        }
        // Only the misaligned negative control alters the time order of
        // the estimated contribution between individual choices.
        for _ in 0..ROUNDS {
            let ids = rule.select_complementary(
                &r,
                missing.iter().map(|(i, p, x)| (*i, *p, x.as_slice())),
                1,
                0.,
            )?;
            let Some(&id) = ids.first() else {
                break;
            };
            let which = missing.iter().position(|v| v.0 == id).unwrap();
            let (_, _, x) = missing.swap_remove(which);
            edges.push((id, post, WEIGHT));
            if gain > 0. {
                subtract(&mut r, &x, gain, shift)?;
            }
        }
    }
    Ok(edges)
}

pub(super) fn complementary(field: &Field) -> Result<Vec<Contact>> {
    choose(field, Some(Setting::parse("all-16")?), 0)
}

pub(super) fn selected(t: Trial) -> Result<(Model, TokenPorts, Vec<Contact>)> {
    let (origin, ports, field, _) = acquire_observed(t, Exposure::Paired, true)?;
    let edges = complementary(&field)?;
    Ok((origin, ports, edges))
}

fn fit(t: Trial, model: &Model, ports: &TokenPorts, edges: &[Contact], arm: &str) -> Result<()> {
    let mut run = Series::new(model, edges, ports)?;
    for k in 0..16 {
        let shift = if arm == "independent" { k % 4 } else { 0 };
        run.cycle(t, ports, shift, "centered", 10)?;
    }
    run.evaluate(t, ports, arm, 16)?;
    if arm == "local" {
        for block in ["block-e", "block-i"] {
            run.evaluate(t, ports, block, 16)?;
        }
    }
    Ok(())
}

fn execute(t: Trial, selected: Option<Setting>) -> Result<()> {
    let (origin, ports, field, plain) = acquire_observed(t, Exposure::Paired, true)?;
    assert_eq!(choose(&field, None, 0)?, plain);
    fit(t, &origin, &ports, &plain, "fixed")?;
    if let Some(p) = selected {
        let links = choose(&field, Some(p), 0)?;
        fit(t, &origin, &ports, &links, "local")?;
        fit(t, &origin, &ports, &choose(&field, Some(p), 1)?, "shifted")?;
        let random = field.randomized(&origin, &links, t.seed ^ ((t.swap as u64) << 32));
        fit(t, &origin, &ports, &random, "random")?;
        fit(t, &origin, &ports, &[], "base")?;
        let (control, other, independent, _) = acquire_observed(t, Exposure::Independent, true)?;
        fit(
            t,
            &control,
            &other,
            &choose(&independent, Some(p), 0)?,
            "independent",
        )?;
    } else {
        for scope in ["out", "all"] {
            for d in DIVISORS {
                let name = format!("{scope}-{d}");
                let links = choose(&field, Some(Setting::parse(&name)?), 0)?;
                fit(t, &origin, &ports, &links, &name)?;
            }
        }
    }
    Ok(())
}

pub(super) fn run(args: &[String]) -> Result<()> {
    let [stage, s, rest @ ..] = args else {
        return Err("expected residual STAGE SEED [CHOICE]".into());
    };
    let seed = s.parse()?;
    let mut cycle = CYCLE;
    let selected = match (stage.as_str(), rest) {
        ("development", []) if (15511..=15520).contains(&seed) => None,
        ("confirmation", [name]) if (15521..=15540).contains(&seed) => {
            cycle.reverse();
            Some(Setting::parse(name)?)
        }
        _ => return Err("invalid stage or seed".into()),
    };
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tcycles\tcancelled\tweights");
    for shift in 0..4 {
        execute(trial(cycle, shift, seed), selected)?;
    }
    Ok(())
}

#[test]
fn previous_contact_removes_redundant_change_and_preserves_orthogonal_change() -> Result<()> {
    // x and y have zero covariance. The selected x initially contributes
    // twice as much as y. Its near-duplicate must now lose to y.
    let x = [-1., -1., 1., 1.];
    let y = [-1., 1., -1., 1.];
    for p in [-1., 1.] {
        let mut r: Vec<_> = (0..4).map(|i| (1., 1. + 2. * p * x[i] + y[i])).collect();
        subtract(&mut r, &x, 1., 0)?;
        for (i, &(_, v)) in r.iter().enumerate() {
            assert!((v - y[i] - 2. * p * x[i] / 101.).abs() < 1e-6);
        }
    }
    Ok(())
}

#[test]
fn captured_window_preserves_timing_and_zero_gain_order() -> Result<()> {
    let t = trial(CYCLE, 1, 15071);
    let (_, _, plain, expected) = acquire(t, Exposure::Paired)?;
    let (_, _, field, before) = acquire_observed(t, Exposure::Paired, true)?;
    assert_eq!(field.previous, plain.previous);
    assert!(plain.record.is_none());
    assert_eq!(expected, before);
    assert_eq!(expected, choose(&field, None, 0)?);
    let changed = choose(&field, Some(Setting::parse("out-4")?), 0)?;
    let inputs = field.sites[..4]
        .iter()
        .map(|s| field.ids[s.row])
        .collect::<BTreeSet<_>>();
    let selected = |e: &[Contact]| {
        e.iter()
            .copied()
            .filter(|x| inputs.contains(&x.1))
            .collect::<Vec<_>>()
    };
    assert_eq!(selected(&changed), selected(&expected));
    assert_ne!(expected, changed);
    Ok(())
}
