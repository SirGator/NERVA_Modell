//! Infer a reference from the late activity of connected excitatory cells.
//! Input port identities are used only for the prescribed controls and audit.
use super::*;
use std::io::Write;

struct Candidate {
    row: usize,
    score: f64,
    gain: f32,
}

struct Choice {
    target: usize,
    candidates: Vec<Candidate>,
    selected: Option<usize>,
}

fn choose(
    ids: &[NeuronId],
    target: usize,
    sources: &BTreeSet<NeuronId>,
    samples: &[Sample],
) -> Result<Choice> {
    let rule = PairingRule::new(64, 0.01, 1e-6, 1., Weight::new(1.)?)?;
    let sign = Polarity::Excitatory;
    let mut candidates = vec![];
    let mut evidence = vec![];
    for (row, &id) in ids.iter().enumerate() {
        if row == target || !sources.contains(&id) {
            continue;
        }
        let mut pairing = CenteredPairing::default();
        for (_, z) in samples {
            pairing.observe(z[row], 0., z[target])?;
        }
        let window = pairing.evidence();
        evidence.push((id, sign, window));
        candidates.push(Candidate {
            row,
            score: rule.score(sign, window).ok_or("short reference window")?,
            gain: rule.updated(sign, window, Weight::ZERO).get(),
        });
    }
    let selected = rule
        .select(evidence)
        .and_then(|winner| ids.iter().position(|&i| i == winner));
    Ok(Choice {
        target,
        candidates,
        selected,
    })
}

fn discover(g: &Model, field: &Field, target: usize) -> Result<Choice> {
    let net = g.network();
    let sources = net
        .incoming_synapse_ids(field.ids[target])
        .iter()
        .map(|&id| net.synapse(id).unwrap())
        .filter(|s| {
            s.is_enabled() && net.neuron(s.pre()).unwrap().polarity() == Polarity::Excitatory
        })
        .map(|s| s.pre())
        .collect();
    choose(
        &field.ids,
        target,
        &sources,
        field.record.as_deref().unwrap(),
    )
}

impl Choice {
    fn log(&self, out: &mut impl Write, field: &Field, t: Trial) -> Result<()> {
        let series = |row: usize| {
            field
                .record
                .as_ref()
                .unwrap()
                .iter()
                .map(|(_, z)| z[row].to_string())
                .collect::<Vec<_>>()
                .join(",")
        };
        let y = series(self.target);
        for c in &self.candidates {
            writeln!(
                out,
                "{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
                t.seed,
                t.swap,
                field.ids[self.target].0,
                field.ids[c.row].0,
                u8::from(self.selected == Some(c.row)),
                c.score,
                c.gain,
                series(c.row),
                y
            )?;
        }
        Ok(())
    }
}

fn transform(xs: &mut [Sample], choices: &[Choice], arm: &str, sites: &[Site]) {
    if arm == "own" {
        return;
    }
    if arm == "specified" {
        Response::Neighbor.apply(xs, sites);
        return;
    }
    // Read every sender before writing. A receiver can be a sender elsewhere.
    let mut replacements = vec![];
    for (j, choice) in choices.iter().enumerate() {
        let row = if arm == "fit" {
            sites[j].row
        } else if let Some(i) = choice.selected {
            i
        } else {
            continue;
        };
        let candidate = choice.candidates.iter().find(|c| c.row == row).unwrap();
        let mut response: Vec<f32> = xs
            .iter()
            .map(|(_, z)| {
                if arm == "choose" {
                    z[row] / 7.
                } else {
                    z[row] * candidate.gain
                }
            })
            .collect();
        if arm == "delay" {
            response.rotate_right(1);
        }
        replacements.push((choice.target, response));
    }
    for (row, values) in replacements {
        for ((_, z), value) in xs.iter_mut().zip(values) {
            z[row] = value;
        }
    }
}

pub(crate) fn run(args: &[String]) -> Result<()> {
    let [s, path] = args else {
        return Err("expected partner SEED CHOICES".into());
    };
    let seed = s.parse::<u64>()?;
    if !(22451..=22490).contains(&seed) {
        return Err("unexpected partner split".into());
    }
    let mut out = std::io::BufWriter::new(std::fs::File::create_new(path)?);
    writeln!(
        out,
        "seed\tswap\ttarget\tsource\tselected\tscore\tgain\tx\ty"
    )?;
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
        let (mut g, p) = with_visual_parameters(seed, true, true, 4, t.visual)?;
        g.enable_visual_exposure()?;
        activate(&mut g, Some(6))?;
        let (g, p, mut f, _) = acquire_from(t, g, p, Exposure::Paired, true, |class, visit, _| {
            t.appearance.frame(class, visit)
        })?;
        Response::verify(&g, &p, &f);
        let choices = f.sites[4..]
            .iter()
            .map(|site| discover(&g, &f, site.row))
            .collect::<Result<Vec<_>>>()?;
        for c in &choices {
            c.log(&mut out, &f, t)?;
        }
        let original = f.record.take().unwrap();
        for arm in [
            "own",
            "specified",
            "fit",
            "choose",
            "learned",
            "delay",
            "random",
        ] {
            let mut first = original.clone();
            transform(&mut first, &choices, arm, &f.sites);
            f.record = Some(first);
            let mut links = residual::level(&f, 1. / 16.)?;
            if arm == "random" {
                links = f.randomized(&g, &links, t.seed ^ ((t.swap as u64) << 32));
            }
            let mut series = Series::new(&g, &links, &p)?;
            for k in 0..16 {
                let mut xs = series
                    .present_with(t, &p, 0, |class, visit| REFERENCE.frame(class, visit, k))?;
                transform(&mut xs, &choices, arm, &series.field.sites);
                series.update(&xs, "centered", 10, None)?;
            }
            evaluate(probe, &series, &p, arm, arm == "learned")?;
        }
    }
    out.flush()?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_observed_nonself_sources_compete_and_ties_use_cell_id() -> Result<()> {
        let ids = [8, 3, 10, 4].map(NeuronId);
        let mut present: BTreeSet<_> = ids[..3].iter().copied().collect();
        let data = (0..64)
            .map(|k| {
                let x = (k % 2) as f32;
                (vec![], vec![x, x, x * 2., x * 4.])
            })
            .collect::<Vec<_>>();
        let choice = choose(&ids, 2, &present, &data)?;
        assert_eq!(choice.selected, Some(1));
        assert_eq!(choice.candidates.len(), 2);
        assert!(choice.candidates.iter().all(|c| c.gain == 1.));
        present.insert(ids[3]);
        assert_eq!(choose(&ids, 2, &present, &data)?.selected, Some(3));
        assert!(choose(&ids, 2, &present, &data[1..]).is_err());
        Ok(())
    }

    #[test]
    fn silent_contacts_preserve_own_observation() -> Result<()> {
        let ids = [8, 3].map(NeuronId);
        let mut data = vec![(vec![], vec![1., 0.]); 64];
        data[4].1[1] = 7.;
        let c = choose(&ids, 1, &ids.into_iter().collect(), &data)?;
        assert_eq!(c.selected, None);
        let reference = data.clone();
        transform(&mut data, &[c], "learned", &[]);
        assert_eq!(data, reference);
        Ok(())
    }

    #[test]
    fn simultaneous_replacements_and_delay_read_only_original_late_activity() {
        let choices = [0, 1].map(|target| Choice {
            target,
            selected: Some(1 - target),
            candidates: vec![Candidate {
                row: 1 - target,
                score: 1.,
                gain: 0.5,
            }],
        });
        let mut data = vec![
            (vec![0.1], vec![2., 4., 8.]),
            (vec![0.2], vec![10., 6., 8.]),
        ];
        let mut delayed = data.clone();
        transform(&mut data, &choices, "learned", &[]);
        transform(&mut delayed, &choices, "delay", &[]);
        assert_eq!(
            data,
            vec![(vec![0.1], vec![2., 1., 8.]), (vec![0.2], vec![3., 5., 8.])]
        );
        assert_eq!(
            delayed,
            vec![(vec![0.1], vec![3., 5., 8.]), (vec![0.2], vec![2., 1., 8.])]
        );
    }
}
