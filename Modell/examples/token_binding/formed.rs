//! Only recruited contacts receive this profile. All variants fork the same
//! acquired tissue before the first difference during practice.
use super::*;

const TIMES: [u32; 6] = [4, 8, 12, 16, 24, 32];
const LOCATIONS: [&str; 4] = ["input", "output", "excitation", "all"];

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
struct Profile {
    target: &'static str,
    ms: u32,
}

impl Profile {
    fn name(self) -> String {
        format!("{}-{}", self.target, self.ms)
    }

    fn set(self, s: &mut Series, p: &TokenPorts, enabled: bool) -> Result<()> {
        let config = enabled.then(|| release::profile(self.ms));
        let changes = s
            .paths
            .iter()
            .filter(|path| {
                let post = s.field.ids[path.y];
                let excitatory = path.sign == Polarity::Excitatory;
                match self.target {
                    "input" => excitatory && p.inputs().contains(&post),
                    "output" => excitatory && p.outputs().contains(&post),
                    "excitation" => excitatory,
                    "all" => true,
                    _ => unreachable!(),
                }
            })
            .map(|path| (path.edge, config))
            .collect::<Vec<_>>();
        assert!(!changes.is_empty());
        s.graph.diagnostic_contact_release(&changes)
    }
}

fn profiles() -> impl Iterator<Item = Profile> {
    LOCATIONS
        .into_iter()
        .flat_map(|target| TIMES.map(move |ms| Profile { target, ms }))
}

pub(crate) fn run(args: &[String]) -> Result<()> {
    let [s, options @ ..] = args else {
        return Err("expected formed SEED [CHOICE]".into());
    };
    let seed = s.parse::<u64>()?;
    let choice = match options {
        [] if (22321..=22330).contains(&seed) => None,
        [name] if (22331..=22370).contains(&seed) => Some(
            profiles()
                .find(|p| p.name() == *name)
                .ok_or("invalid location or recovery")?,
        ),
        _ => return Err("unexpected release location split".into()),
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
        let mut original = learn(t, &g, &p, &links, REFERENCE)?;
        evaluate(probe, &original, &p, "static", false)?;
        let train = |contacts: &[Contact], profile: Profile| -> Result<Series> {
            let mut s = Series::new(&g, contacts, &p)?;
            profile.set(&mut s, &p, true)?;
            practise_series(s, t, &p, REFERENCE)
        };
        for profile in profiles() {
            if choice.is_some_and(|c| c.ms != profile.ms) {
                continue;
            }
            let mut learned = train(&links, profile)?;
            evaluate(
                probe,
                &learned,
                &p,
                &profile.name(),
                choice == Some(profile),
            )?;
            if choice == Some(profile) {
                profile.set(&mut learned, &p, false)?;
                evaluate(probe, &learned, &p, "train-only", false)?;
                profile.set(&mut original, &p, true)?;
                evaluate(probe, &original, &p, "test-only", false)?;
                let random = f.randomized(&g, &links, t.seed ^ ((t.swap as u64) << 32));
                evaluate(probe, &train(&random, profile)?, &p, "random", false)?;
            }
        }
    }
    Ok(())
}

#[test]
fn profiles_see_only_formed_synapses_and_persist_across_weight_changes() -> Result<()> {
    let mut cycle = CYCLE;
    cycle.reverse();
    let t = trial(cycle, 0, 22321);
    let (g, p, mut f, _) = acquire_observed(t, Exposure::Paired, true)?;
    let links = Response::Neighbor.recruit(&mut f)?;
    for target in LOCATIONS {
        let mut s = Series::new(&g, &links, &p)?;
        let plan = Profile { target, ms: 8 };
        plan.set(&mut s, &p, true)?;
        let bad = g
            .network()
            .synapses()
            .find(|e| e.pre().0 < 64)
            .unwrap()
            .id();
        let first = s.paths[0].edge;
        let old = postcard::to_stdvec(&s.graph)?;
        assert!(
            s.graph
                .diagnostic_contact_release(&[(first, None), (bad, None)])
                .is_err()
        );
        assert!(
            s.graph
                .diagnostic_contact_release(&[(first, None), (first, None)])
                .is_err()
        );
        assert!(old == postcard::to_stdvec(&s.graph)?);
        let mut samples =
            s.present_with(t, &p, 0, |class, visit| REFERENCE.frame(class, visit, 0))?;
        let states = |s: &Series| {
            s.graph
                .network()
                .synapses()
                .filter_map(|edge| edge.short_term().map(|x| (edge.id(), x)))
                .collect::<Vec<_>>()
        };
        let before = states(&s);
        assert!(
            before
                .iter()
                .any(|(_, (_, state))| state.updated_at.is_some())
        );
        for (i, _) in &before {
            assert!(s.paths.iter().any(|path| path.edge == *i));
            let syn = s.graph.network().synapse(*i).unwrap();
            assert!(
                target == "all"
                    || s.graph.network().neuron(syn.pre()).unwrap().polarity()
                        == Polarity::Excitatory
            );
            assert!(target != "input" || p.inputs().contains(&syn.post()));
            assert!(target != "output" || p.outputs().contains(&syn.post()));
        }
        Response::Neighbor.apply(&mut samples, &s.field.sites);
        s.update(&samples, "centered", 10, None)?;
        assert_eq!(before, states(&s));
        plan.set(&mut s, &p, false)?;
        assert!(states(&s).is_empty());
    }
    Ok(())
}
