//! Compare two local signals at two learning stages. Only the observations
//! provided to the local rule change. No symbol is presented during testing.
use super::*;
#[path = "light.rs"]
pub(in super::super) mod light;
#[path = "order_light.rs"]
pub(in super::super) mod order_light;
#[path = "update.rs"]
pub(in super::super) mod update;

#[derive(Clone, Copy)]
enum Response {
    Own,
    Neighbor,
    Delayed,
}

impl Response {
    /// Index by actual recipients. All four partners must be connected by
    /// active synapses. This experiment takes the port pairing as given.
    fn verify(g: &Model, p: &TokenPorts, f: &Field) {
        let graph = g.network();
        assert_eq!(f.sites.len(), 8);
        for (pair, (&x, &y)) in p.inputs().iter().zip(p.outputs()).enumerate() {
            assert_eq!(f.ids[f.sites[pair].row], x);
            assert_eq!(f.ids[f.sites[4 + pair].row], y);
            assert_eq!(graph.neuron(x).unwrap().polarity(), Polarity::Excitatory);
            assert!(graph.incoming_synapse_ids(y).iter().any(|&link| {
                let contact = graph.synapse(link).unwrap();
                contact.pre() == x && contact.is_enabled()
            }));
        }
    }

    /// The two port sets are disjoint. Only the later samples of the
    /// receiving outputs change. No source, stimulus or model state changes.
    fn apply(self, samples: &mut [Sample], sites: &[Site]) {
        let delay = match self {
            Self::Own => return,
            Self::Neighbor => 0,
            Self::Delayed => 1,
        };
        let n = samples.len();
        for j in 0..4 {
            let input = sites[j].row;
            let output = sites[j + 4].row;
            for k in 0..n {
                samples[k].1[output] = samples[(k + n - delay) % n].1[input] / 7.;
            }
        }
    }

    fn recruit(self, field: &mut Field) -> Result<Vec<Contact>> {
        self.apply(field.record.as_mut().unwrap(), &field.sites);
        residual::level(field, 1. / 16.)
    }
}

pub(in super::super) fn run(seed: u64) -> Result<()> {
    use Response::*;
    if !(22091..=22130).contains(&seed) {
        return Err("unplanned neighbor seed".into());
    }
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
        let own = Own.recruit(&mut f)?;
        let paired = Neighbor.recruit(&mut f)?;
        let delayed = Delayed.recruit(&mut f)?;
        let random = f.randomized(&g, &paired, seed ^ ((shift as u64) << 32));
        let check = |arm: &str, g: &Model, contacts: &[Contact], signal: Response| -> Result<()> {
            let s = train_with(t, g, &p, contacts, arm, [0.; 2], |xs, field| {
                signal.apply(xs, &field.sites)
            })?;
            s.evaluate(probe, &p, arm, 16)?;
            if arm == "local" {
                for lesion in ["block-e", "block-i"] {
                    s.evaluate(probe, &p, lesion, 16)?;
                }
            }
            Ok(())
        };
        check("fixed", &g, &own, Own)?;
        check("practice", &g, &own, Neighbor)?;
        check("birth", &g, &paired, Own)?;
        check("local", &g, &paired, Neighbor)?;
        check("delay", &g, &delayed, Delayed)?;
        check("random", &g, &random, Neighbor)?;
        check("base", &g, &[], Neighbor)?;
        let (gi, pi, mut fi, _) = acquire_observed(t, Exposure::Independent, true)?;
        assert_eq!(p, pi);
        Response::verify(&gi, &pi, &fi);
        check("independent", &gi, &Neighbor.recruit(&mut fi)?, Neighbor)?;
    }
    Ok(())
}

#[test]
fn the_pair_changes_only_later_output_observations() -> Result<()> {
    use Response::*;
    let t = trial(CYCLE, 1, 22031);
    let (g, p, mut f, _) = acquire_observed(t, Exposure::Paired, true)?;
    Response::verify(&g, &p, &f);
    let original = f.record.clone().unwrap();
    let own = Own.recruit(&mut f)?;
    assert_eq!(f.record.as_ref().unwrap(), &original);
    for (response, shift) in [(Neighbor, 0), (Delayed, 1)] {
        let changed = response.recruit(&mut f)?;
        assert_ne!(own, changed);
        for (k, (x, z)) in f.record.as_ref().unwrap().iter().enumerate() {
            let mut expected = original[k].1.clone();
            for j in 0..4 {
                expected[f.sites[4 + j].row] =
                    original[(k + 64 - shift) % 64].1[f.sites[j].row] / 7.;
            }
            assert_eq!(x, &original[k].0);
            assert_eq!(z, &expected);
        }
    }
    Ok(())
}
