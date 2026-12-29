//! Infer a reference from the late activity of connected excitatory cells.
//! Input port identities are used only for the prescribed controls and audit.
use super::*;
#[path = "bridge.rs"]
pub(crate) mod bridge;
#[path = "partner_current.rs"]
mod current;
#[path = "echo.rs"]
pub(crate) mod echo;
use std::io::Write;

#[derive(Clone)]
struct Candidate {
    row: usize,
    score: f64,
    covariance: f64,
    gain: f32,
}

#[derive(Clone)]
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
            covariance: pairing.covariance().ok_or("missing covariance")?,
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

const SCALES: [&str; 4] = ["pool", "trace", "rms", "unit"];

impl Choice {
    fn chosen(&self) -> Option<&Candidate> {
        self.candidates
            .iter()
            .find(|c| Some(c.row) == self.selected)
    }
}

/// A common gain is a distinct, regional control. Only the rotated
/// control and the pool may read the other receivers' fitted slopes.
fn calibrate(choices: &mut [Choice], samples: &[Sample], rule: &str) {
    if !SCALES.contains(&rule) && rule != "rotate" {
        return;
    }
    let complete = choices.len();
    let mut slopes = choices
        .iter()
        .filter_map(|c| c.chosen().map(|x| x.gain))
        .collect::<Vec<_>>();
    if slopes.is_empty() {
        return;
    }
    if rule == "rotate" && slopes.len() == choices.len() {
        slopes.rotate_right(1);
    }
    for (j, choice) in choices.iter_mut().enumerate() {
        let Some(row) = choice.selected else { continue };
        let candidate = choice.candidates.iter_mut().find(|c| c.row == row).unwrap();
        candidate.gain = match rule {
            "pool" => {
                (slopes.iter().map(|&x| f64::from(x)).sum::<f64>() / slopes.len() as f64) as f32
            }
            "rotate" if slopes.len() == complete => slopes[j],
            "trace" | "rms" | "unit" => {
                let peak = samples.iter().map(|(_, z)| z[row]).fold(0f32, f32::max);
                let reference = match rule {
                    "trace" => 1. - (-1f64).exp(),
                    "rms" => ((1. - (-2f64).exp()) * 0.5).sqrt(),
                    _ => 1.,
                };
                if peak > 0. {
                    (reference / f64::from(peak)).min(1.) as f32
                } else {
                    candidate.gain
                }
            }
            _ => candidate.gain,
        };
    }
}

pub(crate) fn run(args: &[String]) -> Result<()> {
    let [s, path, extra @ ..] = args else {
        return Err("expected partner SEED CHOICES [FACTORS [SCALE]]".into());
    };
    let seed = s.parse::<u64>()?;
    let (arms, selected, report): (Vec<&str>, Option<&str>, Option<&String>) = match (seed, extra) {
        (22451..=22490, []) => (
            vec![
                "own",
                "specified",
                "fit",
                "choose",
                "learned",
                "delay",
                "random",
            ],
            Some("learned"),
            None,
        ),
        (22491..=22500, [file]) => {
            let mut list = vec!["specified", "choose", "learned", "rotate"];
            list.extend(SCALES);
            (list, None, Some(file))
        }
        (22501..=22540, [file, scale]) if SCALES.contains(&scale.as_str()) => (
            vec![
                "specified",
                "choose",
                "learned",
                "rotate",
                scale,
                "delay",
                "random",
            ],
            Some(scale),
            Some(file),
        ),
        (22541..=22580, [file, _, tag]) if tag == "current" => {
            (current::ARMS.to_vec(), Some("weighted"), Some(file))
        }
        _ => return Err("unexpected partner split or scale".into()),
    };
    let mut currents = if let [_, weights, _] = extra {
        let mut f = std::io::BufWriter::new(std::fs::File::create_new(weights)?);
        writeln!(f, "seed\tswap\ttarget\tsource\tbefore\tafter\tcov")?;
        Some(f)
    } else {
        None
    };
    let mut scales = report
        .map(std::fs::File::create_new)
        .transpose()?
        .map(std::io::BufWriter::new);
    if let Some(f) = &mut scales {
        writeln!(f, "seed\tswap\tarm\ttarget\tsource\tgain")?;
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
        let initial = currents.as_ref().map(|_| current::measure(&g, p.outputs()));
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
        let held = currents.as_ref().map(|_| current::measure(&g, p.outputs()));
        if let (Some(writer), Some(before), Some(after)) = (&mut currents, &initial, &held) {
            current::log(writer, t, &choices, &f.ids, before, after)?;
        }
        let original = f.record.take().unwrap();
        for &arm in &arms {
            let mut choices = choices.clone();
            let scale = if matches!(arm, "delay" | "random") {
                selected.unwrap()
            } else {
                arm
            };
            if let (Some(before), Some(after)) = (&initial, &held) {
                match scale {
                    "paired-rms" => {
                        for (c, site) in choices.iter_mut().zip(&f.sites) {
                            c.selected = Some(site.row);
                        }
                    }
                    "specified" | "rms" => (),
                    _ => current::select(&mut choices, &f.ids, before, after, scale),
                }
                calibrate(&mut choices, &original, "rms");
            } else {
                calibrate(&mut choices, &original, scale);
            }
            if let Some(writer) = &mut scales
                && !matches!(arm, "specified" | "choose")
            {
                for c in &choices {
                    if let Some(x) = c.chosen() {
                        writeln!(
                            writer,
                            "{seed}\t{shift}\t{arm}\t{}\t{}\t{}",
                            f.ids[c.target].0, f.ids[x.row].0, x.gain
                        )?;
                    }
                }
            }
            let mut series = form(t, &g, &p, &mut f, &original, &choices, arm)?;
            practise(&mut series, t, &p, &choices, arm)?;
            evaluate(probe, &series, &p, arm, Some(arm) == selected)?;
        }
    }
    if let Some(f) = &mut currents {
        f.flush()?;
    }
    if let Some(f) = &mut scales {
        f.flush()?;
    }
    out.flush()?;
    Ok(())
}

fn form(
    t: Trial,
    g: &Model,
    p: &TokenPorts,
    f: &mut Field,
    original: &[Sample],
    choices: &[Choice],
    arm: &str,
) -> Result<Series> {
    let mut first = original.to_vec();
    transform(&mut first, choices, arm, &f.sites);
    f.record = Some(first);
    let mut links = residual::level(f, 1. / 16.)?;
    if matches!(arm, "random" | "local-e" | "local-i") {
        let random = f.randomized(g, &links, t.seed ^ ((t.swap as u64) << 32));
        // The label names the group kept local. Swap its complement.
        links = match arm {
            "local-e" => polarity::swap(g, &links, &random, Polarity::Inhibitory)?,
            "local-i" => polarity::swap(g, &links, &random, Polarity::Excitatory)?,
            _ => random,
        };
    }
    Series::new(g, &links, p)
}

// Group the existing physical presentations only during weight adaptation.
// All legacy conditions and the unchanged echo trajectory keep width 16.
fn grouping(arm: &str) -> (usize, u32) {
    match arm {
        "w32-20" => (32, 20),
        "w64-40" => (64, 40),
        "w16-5" => (16, 5),
        "w32-10" => (32, 10),
        "w64-10" => (64, 10),
        "w64-20" => (64, 20),
        _ => (16, 10),
    }
}

fn practise(
    series: &mut Series,
    t: Trial,
    p: &TokenPorts,
    choices: &[Choice],
    arm: &str,
) -> Result<()> {
    let (width, rate) = grouping(arm);
    let mut group = Vec::with_capacity(width);
    for k in 0..16 {
        let mut xs =
            series.present_with(t, p, 0, |class, visit| REFERENCE.frame(class, visit, k))?;
        transform(&mut xs, choices, arm, &series.field.sites);
        group.extend(xs);
        if group.len() == width {
            series.update(&group, "centered", rate, None)?;
            group.clear();
        }
    }
    assert!(group.is_empty());
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn grouping_changes_update_frequency_at_equal_nominal_rate_per_picture() {
        for (arms, rate) in [
            (["echo", "w32-20", "w64-40"], 10),
            (["w16-5", "w32-10", "w64-20"], 5),
        ] {
            for (j, arm) in arms.into_iter().enumerate() {
                let (width, step) = grouping(arm);
                assert_eq!(width, 16 << j);
                assert_eq!(step * (256 / width) as u32, rate * 16);
            }
        }
        assert_eq!(grouping("w64-10"), (64, 10));
        assert_eq!(grouping("local-i"), grouping("echo"));
    }

    #[test]
    fn only_the_shared_controls_depend_on_another_receivers_scale() {
        let make = |row, gain| Choice {
            target: row + 2,
            selected: Some(row),
            candidates: vec![Candidate {
                row,
                score: 1.,
                covariance: 1.,
                gain,
            }],
        };
        let xs = vec![(vec![], vec![5., 0.]), (vec![], vec![1., 0.5])];
        let scales = |method: &str, x| {
            let mut cells = [make(0, 0.25), make(1, x)];
            calibrate(&mut cells, &xs, method);
            cells.map(|c| c.chosen().unwrap().gain)
        };
        assert_eq!(scales("unit", 0.5), [0.2, 1.]);
        assert_eq!(scales("pool", 0.75), [0.5, 0.5]);
        assert_eq!(scales("rotate", 0.5), [0.5, 0.25]);
        for method in ["rms", "trace", "unit"] {
            assert_eq!(scales(method, 0.125), scales(method, 0.75));
        }
        let rms = scales("rms", 0.5);
        assert!(rms[0] > 0.13 && rms[0] < 0.132 && rms[1] == 1.);
    }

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
                covariance: 1.,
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
