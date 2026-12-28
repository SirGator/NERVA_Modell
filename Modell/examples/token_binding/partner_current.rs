//! Rank the already connected sources by their activity or by the
//! covariance of the weight-scaled activity with the receiver.
use super::*;
use std::collections::BTreeMap;

pub(super) const ARMS: [&str; 9] = [
    "specified",
    "paired-rms",
    "rms",
    "cov",
    "weighted",
    "retained",
    "strength",
    "delay",
    "random",
];
pub(super) type Strength = BTreeMap<(NeuronId, NeuronId), f64>;

/// Multiple enabled contacts between the same endpoints add linearly.
pub(super) fn measure(g: &Model, receivers: &[NeuronId]) -> Strength {
    let net = g.network();
    let mut found = Strength::new();
    for &y in receivers {
        for &id in net.incoming_synapse_ids(y) {
            let contact = net.synapse(id).unwrap();
            let x = contact.pre();
            if contact.is_enabled()
                && x != y
                && net.neuron(x).unwrap().polarity() == Polarity::Excitatory
            {
                *found.entry((y, x)).or_default() += f64::from(contact.weight().get());
            }
        }
    }
    found
}

pub(super) fn log(
    out: &mut impl Write,
    trial: Trial,
    choices: &[Choice],
    ids: &[NeuronId],
    before: &Strength,
    after: &Strength,
) -> Result<()> {
    for choice in choices {
        for c in &choice.candidates {
            let key = (ids[choice.target], ids[c.row]);
            writeln!(
                out,
                "{}\t{}\t{}\t{}\t{}\t{}\t{}",
                trial.seed, trial.swap, key.0.0, key.1.0, before[&key], after[&key], c.covariance
            )?;
        }
    }
    Ok(())
}

pub(super) fn select(
    choices: &mut [Choice],
    ids: &[NeuronId],
    before: &Strength,
    after: &Strength,
    arm: &str,
) {
    for choice in choices {
        let rank = |c: &Candidate| {
            let key = (ids[choice.target], ids[c.row]);
            match arm {
                "cov" => c.covariance,
                "weighted" => c.covariance * before[&key],
                "retained" => c.covariance * after[&key],
                "strength" => before[&key],
                _ => unreachable!("unexpected ranking"),
            }
        };
        choice.selected = choice
            .candidates
            .iter()
            .filter(|c| c.score > f64::from(1e-6f32))
            .max_by(|a, b| {
                rank(a)
                    .total_cmp(&rank(b))
                    .then_with(|| ids[b.row].cmp(&ids[a.row]))
            })
            .map(|c| c.row);
    }
}

#[test]
fn ranking_is_local_and_distinguishes_acquisition_from_retention() {
    let ids = [6, 4, 2, 1].map(NeuronId);
    let initial = Strength::from([
        ((ids[0], ids[1]), 0.75),
        ((ids[0], ids[2]), 0.25),
        ((ids[0], ids[3]), 1.),
    ]);
    let mut held = initial.clone();
    held.insert((ids[0], ids[1]), 0.1);
    let mut choices = [Choice {
        target: 0,
        selected: None,
        candidates: vec![
            Candidate {
                row: 1,
                score: 1.,
                gain: 0.1,
                covariance: 0.5,
            },
            Candidate {
                row: 2,
                score: 1.,
                gain: 0.1,
                covariance: 1.,
            },
            Candidate {
                row: 3,
                score: 0.,
                gain: 0.,
                covariance: 0.,
            },
        ],
    }];
    for (arm, row) in [
        ("cov", 2),
        ("strength", 1),
        ("weighted", 1),
        ("retained", 2),
    ] {
        select(&mut choices, &ids, &initial, &held, arm);
        assert_eq!(choices[0].selected, Some(row));
    }
}
