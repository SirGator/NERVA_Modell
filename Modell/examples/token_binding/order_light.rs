//! Change only the light levels in the frames presented in the practice phase.
//! Neither brightness nor a class label enters the synapse update.
use super::*;
#[path = "formed.rs"]
pub(crate) mod formed;
#[path = "release.rs"]
pub(crate) mod release;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
struct Schedule {
    low: u8,
    order: &'static str,
}

const REFERENCE: Schedule = Schedule {
    low: 210,
    order: "mix",
};
fn grid() -> impl Iterator<Item = Schedule> {
    [160, 185, 210]
        .into_iter()
        .flat_map(|low| ["mix", "low", "high"].map(move |order| Schedule { low, order }))
}
impl Schedule {
    fn name(self) -> String {
        format!("{}-{}", self.low, self.order)
    }

    fn level(self, visit: usize, k: usize) -> u8 {
        let n = match self.order {
            "mix" => visit,
            "low" => k,
            "high" => k + 1,
            _ => unreachable!(),
        };
        [self.low, 255][n % 2]
    }

    fn frame(self, class: usize, visit: usize, k: usize) -> Result<Frame> {
        Pictures {
            light: [self.level(visit, k); 2],
            varied: true,
        }
        .frame(class, visit, k)
    }
}

fn learn(t: Trial, g: &Model, p: &TokenPorts, links: &[Contact], plan: Schedule) -> Result<Series> {
    practise_series(Series::new(g, links, p)?, t, p, plan)
}

fn practise_series(mut s: Series, t: Trial, p: &TokenPorts, plan: Schedule) -> Result<Series> {
    for k in 0..16 {
        let mut xs = s.present_with(t, p, 0, |class, visit| plan.frame(class, visit, k))?;
        Response::Neighbor.apply(&mut xs, &s.field.sites);
        s.update(&xs, "centered", 10, None)?;
    }
    Ok(s)
}

fn evaluate(t: Trial, series: &Series, p: &TokenPorts, name: &str, lesions: bool) -> Result<()> {
    let mut groups = vec![(name, vec![])];
    if lesions {
        for (arm, sign) in [
            ("block-e", Polarity::Excitatory),
            ("block-i", Polarity::Inhibitory),
        ] {
            let ids = series
                .paths
                .iter()
                .filter(|path| path.sign == sign)
                .map(|path| path.edge)
                .collect();
            groups.push((arm, ids));
        }
    }
    light::measure(t, series, p, name, &format!("check-{name}"), &groups, false)
}

pub(in super::super::super) fn run(args: &[String]) -> Result<()> {
    let [s, options @ ..] = args else {
        return Err("expected order-light SEED [CHOICE]".into());
    };
    let seed = s.parse::<u64>()?;
    let choice = match options {
        [] if (22221..=22230).contains(&seed) => None,
        [name] if (22231..=22270).contains(&seed) => Some(
            grid()
                .find(|p| p.name() == *name && *p != REFERENCE)
                .ok_or("invalid lighting choice")?,
        ),
        _ => return Err("unexpected lighting trial split".into()),
    };
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tweights\tcancelled");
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
        let links = Response::Neighbor.recruit(&mut f)?;
        for plan in grid() {
            if let Some(selected) = choice
                && plan != REFERENCE
                && plan.low != selected.low
            {
                continue;
            }
            let series = learn(t, &g, &p, &links, plan)?;
            evaluate(probe, &series, &p, &plan.name(), choice == Some(plan))?;
        }
        if let Some(selected) = choice {
            let random = f.randomized(&g, &links, seed ^ ((shift as u64) << 32));
            let series = learn(t, &g, &p, &random, selected)?;
            evaluate(probe, &series, &p, "random", false)?;
        }
    }
    Ok(())
}

#[test]
fn same_mask_and_light_multisets_for_every_order() -> Result<()> {
    for plan in grid() {
        for part in 0..2 {
            let mut visits = [[0; 2]; 8];
            for k in part * 8..part * 8 + 8 {
                for j in 0..4 {
                    let light = plan.level(j, k);
                    visits[(j + k) % 8][usize::from(light == 255)] += 1;
                    if plan == REFERENCE {
                        for class in 0..4 {
                            assert_eq!(PRACTICE.frame(class, j, k)?, plan.frame(class, j, k)?);
                        }
                    }
                }
            }
            assert_eq!(visits, [[2, 2]; 8]);
        }
    }
    Ok(())
}
#[test]
fn reference_replays_the_original_neighbor_rule() -> Result<()> {
    let mut cycle = CYCLE;
    cycle.reverse();
    let t = trial(cycle, 2, 22221);
    let (g, p, mut field, _) = acquire_observed(t, Exposure::Paired, true)?;
    let links = Response::Neighbor.recruit(&mut field)?;
    let old = train_with(t, &g, &p, &links, "local", [0.; 2], |xs, f| {
        Response::Neighbor.apply(xs, &f.sites)
    })?;
    let fresh = learn(t, &g, &p, &links, REFERENCE)?;
    assert!(postcard::to_stdvec(&old.graph)? == postcard::to_stdvec(&fresh.graph)?);
    Ok(())
}
