//! Visual receptor depression vs unchanged transmission with static gain.
//! Nothing outside the native synapse updates at individual spikes.
use super::*;
#[path = "partner.rs"]
pub(crate) mod partner;
use nerva::core::ShortTermConfig;

const STATIC: [u32; 6] = [20, 19, 18, 17, 16, 15];
const DYNAMIC: [u32; 7] = [4, 6, 8, 10, 12, 16, 24];

pub(super) fn profile(ms: u32) -> ShortTermConfig {
    ShortTermConfig {
        utilization: 1.,
        recovery_tau_us: ms as f32 * 1000.,
        facilitation_increment: 0.,
        facilitation_tau_us: 1000.,
    }
}

fn activate(g: &mut Model, ms: Option<u32>) -> Result<()> {
    let count = g.diagnostic_visual_release(ms.map(profile))?;
    assert_eq!(count, 256);
    Ok(())
}

fn train(t: Trial, gain: u32, recovery: Option<u32>, random: bool) -> Result<(Series, TokenPorts)> {
    train_with_exposure(t, gain, recovery, random, false)
}

fn train_with_exposure(
    t: Trial,
    gain: u32,
    recovery: Option<u32>,
    random: bool,
    adapt: bool,
) -> Result<(Series, TokenPorts)> {
    let mut t = t;
    t.visual.gain = gain as f32 / 10.;
    let (mut g, p) = with_visual_parameters(t.seed, true, true, 4, t.visual)?;
    if adapt {
        g.enable_visual_exposure()?;
    }
    assert_eq!(g.visual_exposure_enabled(), adapt);
    if recovery.is_some() {
        activate(&mut g, recovery)?;
    }
    let (g, p, mut f, _) = acquire_from(t, g, p, Exposure::Paired, true, |class, visit, _| {
        t.appearance.frame(class, visit)
    })?;
    Response::verify(&g, &p, &f);
    let mut links = Response::Neighbor.recruit(&mut f)?;
    if random {
        links = f.randomized(&g, &links, t.seed ^ ((t.swap as u64) << 32));
    }
    let learned = learn(t, &g, &p, &links, REFERENCE)?;
    if recovery.is_some() {
        assert_eq!(
            learned
                .graph
                .network()
                .synapses()
                .filter(|s| s.short_term().is_some_and(|(_, r)| r.updated_at.is_some()))
                .count(),
            256
        );
    }
    Ok((learned, p))
}

pub(crate) fn run(args: &[String]) -> Result<()> {
    let [s, options @ ..] = args else {
        return Err("expected release SEED [RECOVERY_MS STATIC_TENTHS]".into());
    };
    let seed = s.parse::<u64>()?;
    let choice = match options {
        [] if (22271..=22280).contains(&seed) => None,
        [ms, gain] if (22281..=22320).contains(&seed) => {
            let pair = (ms.parse::<u32>()?, gain.parse::<u32>()?);
            if !DYNAMIC.contains(&pair.0) || !STATIC.contains(&pair.1) {
                return Err("unknown release comparison".into());
            }
            Some(pair)
        }
        _ => return Err("unexpected release split".into()),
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
        let (mut original, p) = train(t, 20, None, false)?;
        evaluate(probe, &original, &p, "gain-20", false)?;
        for gain in STATIC[1..].iter().copied() {
            if choice.is_some_and(|(_, g)| g != gain) {
                continue;
            }
            let (s, q) = train(t, gain, None, false)?;
            assert_eq!(p, q);
            evaluate(probe, &s, &p, &format!("gain-{gain}"), false)?;
        }
        for ms in DYNAMIC {
            if choice.is_some_and(|(m, _)| m != ms) {
                continue;
            }
            let (mut s, q) = train(t, 20, Some(ms), false)?;
            assert_eq!(p, q);
            evaluate(probe, &s, &p, &format!("tau-{ms}"), choice.is_some())?;
            if choice.is_some() {
                // Evaluation forks inside measure. The learned state still
                // precedes the very first evaluation image on return.
                activate(&mut s.graph, None)?;
                evaluate(probe, &s, &p, "train-only", false)?;
                activate(&mut original.graph, Some(ms))?;
                evaluate(probe, &original, &p, "test-only", false)?;
                let (random, q) = train(t, 20, Some(ms), true)?;
                assert_eq!(p, q);
                evaluate(probe, &random, &p, "random", false)?;
            }
        }
    }
    Ok(())
}

#[test]
fn profiles_are_atomic_and_affect_only_receptor_fanout() -> Result<()> {
    let (mut g, p) = with_visual_parameters(22271, true, true, 4, Default::default())?;
    let original = postcard::to_stdvec(&g)?;
    assert!(g.diagnostic_visual_release(Some(profile(0))).is_err());
    assert_eq!(original, postcard::to_stdvec(&g)?);
    activate(&mut g, Some(8))?;
    for syn in g.network().synapses() {
        let visual = syn.pre().0 < 64;
        assert_eq!(syn.short_term_config(), visual.then(|| profile(8)));
        if visual {
            assert!(!p.inputs().contains(&syn.post()) && !p.outputs().contains(&syn.post()));
        }
    }
    let mut clone = g.diagnostic_fork()?;
    activate(&mut g, None)?;
    assert_eq!(original, postcard::to_stdvec(&g)?);
    let frame = crate::four::image(0, 3, 255)?;
    clone.step_for(&frame, 48_000)?;
    let mut seen = 0;
    for s in clone.network().synapses() {
        if let Some((_, state)) = s.short_term()
            && let Some(at) = state.updated_at
        {
            assert_eq!(state.resources, 0.);
            let next = SimTime(at.0 + 8_000);
            assert!((s.predicted_release_gain(next)? - (1. - (-1f32).exp())).abs() < 1e-6);
            seen += 1;
        }
    }
    assert_eq!(seen, 28 * 4);
    let mut fork = clone.diagnostic_fork()?;
    for model in [&mut fork, &mut clone] {
        model.step_for(&frame, 50_000)?;
    }
    assert!(postcard::to_stdvec(&fork)? == postcard::to_stdvec(&clone)?);
    Ok(())
}

/// Counterfactual at the existing sensor boundary, independent of the
/// downstream rule and of the time constant on the visual projection.
pub(crate) fn exposure(args: &[String]) -> Result<()> {
    let [s] = args else {
        return Err("expected exposure SEED".into());
    };
    let seed = s.parse::<u64>()?;
    if !(22371..=22410).contains(&seed) {
        return Err("unexpected exposure split".into());
    }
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
        let (mut original, p) = train(t, 20, None, false)?;
        evaluate(probe, &original, &p, "static", false)?;
        for (arm, recovery, adapt, random) in [
            ("release", Some(6), false, false),
            ("exposure", None, true, false),
            ("combined", Some(6), true, false),
            ("random", None, true, true),
        ] {
            let (s, q) = train_with_exposure(t, 20, recovery, random, adapt)?;
            assert_eq!(p, q);
            assert_eq!(s.graph.visual_exposure_enabled(), adapt);
            evaluate(probe, &s, &q, arm, arm == "exposure")?;
        }
        original.graph.enable_visual_exposure()?;
        evaluate(probe, &original, &p, "test-only", false)?;
    }
    Ok(())
}

/// Test the same learned circuit with both input mechanisms, varying
/// their activation time. Only the combined circuit gets contact lesions.
pub(crate) fn assembly(args: &[String]) -> Result<()> {
    let [s] = args else {
        return Err("expected assembly SEED".into());
    };
    let seed = s.parse::<u64>()?;
    if !(22411..=22450).contains(&seed) {
        return Err("unexpected assembly split".into());
    }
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
        let (mut original, p) = train(t, 20, None, false)?;
        evaluate(probe, &original, &p, "static", false)?;
        original.graph.enable_visual_exposure()?;
        activate(&mut original.graph, Some(6))?;
        evaluate(probe, &original, &p, "late-both", false)?;
        for (arm, recovery, adapt, changed) in [
            ("release", Some(6), false, "late-exposure"),
            ("exposure", None, true, "late-release"),
            ("combined", Some(6), true, "stop-release"),
        ] {
            let (mut s, q) = train_with_exposure(t, 20, recovery, false, adapt)?;
            assert_eq!(p, q);
            evaluate(probe, &s, &q, arm, arm == "combined")?;
            if !adapt {
                s.graph.enable_visual_exposure()?;
            } else {
                activate(
                    &mut s.graph,
                    if recovery.is_some() { None } else { Some(6) },
                )?;
            }
            assert!(s.graph.visual_exposure_enabled());
            evaluate(probe, &s, &q, changed, false)?;
        }
        let (s, q) = train_with_exposure(t, 20, Some(6), true, true)?;
        assert_eq!(p, q);
        evaluate(probe, &s, &q, "random", false)?;
    }
    Ok(())
}
