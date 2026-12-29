//! Build previously absent symbol pathways from delayed feedback of
//! an observed output. Only the environment sees the emitted token.
use super::*;
#[path = "exploration.rs"]
pub(crate) mod exploration;
use crate::{NeuronRole, visual_tissue};
use std::cmp::Reverse;

const CAP: f32 = 0.35;
const PROBES: usize = 32;
const CONDITIONS: [&str; 4] = ["echo", "shift", "independent", "silent"];

fn tissue(seed: u64, visual: VisualParameters) -> Result<(Model, TokenPorts)> {
    layout(seed, visual, exploration::Anatomy::Original)
}

fn layout(
    seed: u64,
    visual: VisualParameters,
    anatomy: exploration::Anatomy,
) -> Result<(Model, TokenPorts)> {
    let model = visual_tissue(seed, visual)?;
    let net = model.network();
    let incoming = |j| {
        net.incoming_synapse_ids(j)
            .iter()
            .map(|&id| net.synapse(id).unwrap().pre())
    };
    let (mut sites, sources): (Vec<_>, Vec<_>) = model
        .processing_ids()
        .iter()
        .copied()
        .filter(|&j| net.neuron(j).unwrap().polarity() == Polarity::Excitatory)
        .partition(|&j| {
            incoming(j).all(|x| net.neuron(x).unwrap().role() != Some(NeuronRole::Sensory))
        });
    let distance = |i, j| {
        net.neuron(i)
            .unwrap()
            .position()
            .distance_to(net.neuron(j).unwrap().position())
    };
    let radius = model.diagnostic_formation_geometry().0;
    sites.sort_by_cached_key(|&j| {
        let old: BTreeSet<_> = incoming(j).collect();
        let coverage = sources
            .iter()
            .filter(|&&i| !old.contains(&i) && distance(i, j) <= radius)
            .count();
        (Reverse(coverage), j)
    });
    let inputs = sites.get(..4).ok_or("too few input cells")?.to_vec();
    let mut outputs = vec![];
    let mut reserved = BTreeSet::new();
    for &y in sites.iter().skip(4) {
        if reserved.contains(&y)
            || incoming(y).any(|x| inputs.contains(&x))
            || inputs.iter().any(|&x| distance(x, y) > RADIUS)
        {
            continue;
        }
        if anatomy != exploration::Anatomy::Original {
            let Some(x) = net.incoming_synapse_ids(y).iter().find_map(|&id| {
                let edge = net.synapse(id).unwrap();
                let x = edge.pre();
                (edge.is_enabled()
                    && edge.weight().get() >= 0.25
                    && x != y
                    && net.neuron(x).unwrap().polarity() == Polarity::Excitatory
                    && !outputs.contains(&x)
                    && (anatomy != exploration::Anatomy::Visual || sources.contains(&x)))
                .then_some(x)
            }) else {
                continue;
            };
            reserved.insert(x);
        }
        outputs.push(y);
        if outputs.len() == 4 {
            break;
        }
    }
    if outputs.len() != 4 {
        return Err("four unpaired outputs required".into());
    }
    let p = model.bind_token_ports(inputs, outputs)?;
    Ok((model, p))
}

fn emitted(xs: &[f32]) -> Option<usize> {
    let peak = xs.iter().copied().fold(0., f32::max);
    let mut peaks = xs.iter().enumerate().filter(|&(_, v)| *v == peak);
    let winner = peaks.next()?.0;
    (peak > 0. && peaks.next().is_none()).then_some(winner)
}

fn response(arm: &str, k: usize, out: Option<usize>) -> Option<usize> {
    let symbol = out?;
    match arm {
        "echo" => Some(symbol),
        "shift" => Some((symbol + 1) % 4),
        "independent" => Some(CYCLE[(k + 1) % CYCLE.len()]),
        "silent" => None,
        _ => unreachable!(),
    }
}

fn candidates(g: &Model, j: NeuronId) -> Vec<usize> {
    let net = g.network();
    let target = net.neuron(j).unwrap().position();
    let old: BTreeSet<_> = net
        .incoming_synapse_ids(j)
        .iter()
        .map(|&id| net.synapse(id).unwrap().pre())
        .collect();
    g.processing_ids()
        .iter()
        .enumerate()
        .filter_map(|(row, &i)| {
            let n = net.neuron(i).unwrap();
            (i != j
                && !old.contains(&i)
                && n.polarity() == Polarity::Excitatory
                && n.position().distance_to(target) <= RADIUS)
                .then_some(row)
        })
        .collect()
}

struct Probe {
    state: Model,
    links: Vec<Contact>,
    normalized: Vec<Contact>,
}

fn symbol(x: Option<usize>) -> String {
    x.map_or_else(|| "-".to_owned(), |j| j.to_string())
}

fn explore(
    g: Model,
    p: &TokenPorts,
    seed: u64,
    arm: &str,
    events: &mut impl Write,
    choices: &mut impl Write,
) -> Result<Probe> {
    let study = exploration::Drive::scheduled(seed, arm);
    calibrate_ports(g, p, study, events, choices)
}

fn calibrate_ports(
    mut g: Model,
    p: &TokenPorts,
    mut study: exploration::Drive<'_>,
    events: &mut impl Write,
    choices: &mut impl Write,
) -> Result<Probe> {
    let seed = study.seed;
    let arm = study.arm;
    let blank = image(0, 0, 0)?;
    let config = Presentation {
        picture_us: 0,
        pulses: 9,
        rounds: 1,
    };
    let mut f = Field::new(&g, p)?;
    let mut sites = p
        .outputs()
        .iter()
        .map(|&id| {
            candidates(&g, id)
                .into_iter()
                .map(|i| (i, CenteredPairing::default()))
                .collect::<Vec<_>>()
        })
        .collect::<Vec<_>>();
    for k in 0..study.length {
        let (now, impulse) = study.present(&mut g, p, &blank, k)?;
        let first = f.increment(&g, now, 50_000)?;
        let ys = f.sites[4..]
            .iter()
            .map(|s| first[s.row])
            .collect::<Vec<_>>();
        let out = study.winner(&ys);
        let feedback = response(study.feedback, k, out);
        let now = present_symbol(&mut g, &blank, p, feedback, config)?;
        let last = f.increment(&g, now, 50_000)?;
        for (pool, &y) in sites.iter_mut().zip(&ys) {
            for (row, data) in pool {
                data.observe(last[*row], 0., y)?;
            }
        }
        let y = ys.iter().map(f32::to_string).collect::<Vec<_>>().join(",");
        let x = last
            .iter()
            .enumerate()
            .filter(|&(_, v)| *v > 0.)
            .map(|(row, v)| format!("{}:{v}", f.ids[row].0))
            .collect::<Vec<_>>()
            .join(",");
        writeln!(
            events,
            "{seed}\t{arm}\t{k}\t{}\t{impulse}\t{}\t{}\t{y}\t{x}",
            now.0,
            symbol(out),
            symbol(feedback)
        )?;
    }
    let rule = PairingRule::new(study.length, 0.01, 1e-6, 1., Weight::new(CAP)?)?;
    let sign = Polarity::Excitatory;
    let mut links = vec![];
    let mut normalized = vec![];
    for (pool, &dst) in sites.iter().zip(p.outputs()) {
        let best = rule.select(
            pool.iter()
                .map(|(row, data)| (f.ids[*row], sign, data.evidence())),
        );
        let mut weight = 0.;
        let mut score = 0.;
        if let Some(id) = best {
            let record = pool.iter().find(|(row, _)| f.ids[*row] == id).unwrap().1;
            weight = rule.updated(sign, record.evidence(), Weight::ZERO).get();
            score = rule.score(sign, record.evidence()).unwrap();
            links.push((id, dst, weight));
            let strength = record.correlation().unwrap_or_default().max(0.) * f64::from(CAP);
            normalized.push((id, dst, strength as f32));
        }
        let sources = pool
            .iter()
            .map(|(row, _)| f.ids[*row].0.to_string())
            .collect::<Vec<_>>()
            .join(",");
        let chosen = best.map_or_else(|| "-".to_owned(), |v| v.0.to_string());
        writeln!(
            choices,
            "{seed}\t{arm}\t{}\t{sources}\t{chosen}\t{score}\t{weight}",
            dst.0
        )?;
    }
    Ok(Probe {
        state: g,
        links,
        normalized,
    })
}

fn train(
    t: Trial,
    g: &Model,
    p: &TokenPorts,
    arm: &str,
    links: &[Contact],
    audit: &mut impl Write,
) -> Result<()> {
    let mut origin = g.diagnostic_fork()?;
    let ids = origin.diagnostic_insert_formed_synapses_within(links, RADIUS)?;
    assert_eq!(ids.len(), links.len());
    let (graph, p, mut field, _) =
        acquire_from(t, origin, p.clone(), Exposure::Paired, true, |c, i, _| {
            t.appearance.frame(c, i)
        })?;
    let mut choices = field.sites[4..]
        .iter()
        .map(|site| discover(&graph, &field, site.row))
        .collect::<Result<Vec<_>>>()?;
    current::select(
        &mut choices,
        &field.ids,
        &current::Strength::new(),
        &current::Strength::new(),
        "cov",
    );
    for choice in &choices {
        let target = field.ids[choice.target];
        let learned = ids
            .iter()
            .map(|&id| graph.network().synapse(id).unwrap())
            .find(|e| e.post() == target);
        let source = learned.map_or_else(|| "-".to_owned(), |e| e.pre().0.to_string());
        let w = learned.map_or(0., |e| e.weight().get());
        let selected = choice
            .selected
            .map_or_else(|| "-".to_owned(), |i| field.ids[i].0.to_string());
        let options = choice
            .candidates
            .iter()
            .map(|c| format!("{}:{}:{}", field.ids[c.row].0, c.score, c.covariance))
            .collect::<Vec<_>>()
            .join(",");
        writeln!(
            audit,
            "{}\t{}\t{arm}\t{}\t{source}\t{w}\t{selected}\t{options}",
            t.seed, t.swap, target.0
        )?;
    }
    let raw = field.record.take().unwrap();
    calibrate(&mut choices, &raw, "rms");
    let mut series = form(t, &graph, &p, &mut field, &raw, &choices, arm)?;
    practise(&mut series, t, &p, &choices, arm)?;
    evaluate(
        Trial {
            cycle: repeat::permutation(t.seed),
            ..t
        },
        &series,
        &p,
        arm,
        arm == "echo",
    )
}

pub(crate) fn run(args: &[String]) -> Result<()> {
    let [s, events, choices, audit] = args else {
        return Err("expected echo SEED EVENTS CHOICES PARTNERS".into());
    };
    let seed = s.parse::<u64>()?;
    if !(22621..=22660).contains(&seed) {
        return Err("unexpected echo split".into());
    }
    let create = |p: &str| std::fs::File::create_new(p).map(std::io::BufWriter::new);
    let mut events = create(events)?;
    let mut choices = create(choices)?;
    let mut audit = create(audit)?;
    writeln!(
        events,
        "seed\tarm\tindex\tend_us\tpulse\temitted\treturned\ty\tx"
    )?;
    writeln!(
        choices,
        "seed\tarm\ttarget\teligible\tchosen\tscore\tweight"
    )?;
    writeln!(
        audit,
        "seed\tswap\tarm\ttarget\tsource\tweight\tpartner\tcandidates"
    )?;
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tweights\tcancelled");
    let mut cycle = CYCLE;
    cycle.reverse();
    let (mut origin, p) = tissue(seed, trial(cycle, 0, seed).visual)?;
    origin.enable_visual_exposure()?;
    activate(&mut origin, Some(6))?;
    let runs = CONDITIONS
        .iter()
        .map(|a| {
            explore(
                origin.diagnostic_fork()?,
                &p,
                seed,
                a,
                &mut events,
                &mut choices,
            )
        })
        .collect::<Result<Vec<_>>>()?;
    let assigned = p
        .inputs()
        .iter()
        .zip(p.outputs())
        .map(|(&x, &y)| (x, y, CAP))
        .collect::<Vec<_>>();
    for shift in 0..4 {
        let t = trial(cycle, shift, seed);
        for (&arm, r) in CONDITIONS.iter().zip(&runs) {
            train(t, &r.state, &p, arm, &r.links, &mut audit)?;
        }
        let r = &runs[0];
        train(t, &origin, &p, "rest", &r.links, &mut audit)?;
        train(t, &r.state, &p, "empty", &[], &mut audit)?;
        train(t, &r.state, &p, "fixed", &assigned, &mut audit)?;
        train(t, &r.state, &p, "random", &r.links, &mut audit)?;
    }
    events.flush()?;
    choices.flush()?;
    audit.flush()?;
    Ok(())
}

#[test]
fn feedback_follows_the_observed_winner_and_independent_events_balance() {
    assert_eq!(emitted(&[0.; 4]), None);
    assert_eq!(emitted(&[0., 1., 1., 0.]), None);
    let observed = emitted(&[0., 1., 0., 3.]);
    assert_eq!(response("echo", 0, observed), Some(3));
    assert_eq!(response("shift", 0, observed), Some(0));
    let mut counts = [[0; 4]; 4];
    for k in 0..PROBES {
        let input = CYCLE[k % 16];
        counts[input][response("independent", k, Some(input)).unwrap()] += 1;
        for arm in CONDITIONS {
            assert_eq!(response(arm, k, None), None);
        }
    }
    assert_eq!(counts, [[2; 4]; 4]);
}

#[test]
fn exploration_uses_only_missing_afferents_and_keeps_the_neural_clock() -> Result<()> {
    let seed = 22621;
    let (g, p) = tissue(seed, trial(CYCLE, 0, seed).visual)?;
    for &j in p.outputs() {
        let rows = candidates(&g, j);
        assert!(
            p.inputs()
                .iter()
                .all(|i| rows.iter().any(|&r| g.processing_ids()[r] == *i))
        );
    }
    let mut probe = explore(
        g.diagnostic_fork()?,
        &p,
        seed,
        "echo",
        &mut vec![],
        &mut vec![],
    )?;
    let n = probe.links.len();
    assert!(n > 0 && n <= 4);
    assert_eq!(
        probe
            .state
            .diagnostic_insert_formed_synapses_within(&probe.links, RADIUS)?
            .len(),
        n
    );
    assert_eq!(
        probe.state.next_observation_us(),
        g.next_observation_us() + 3_200_000
    );
    assert_eq!(g.next_observation_us(), 1);
    Ok(())
}
