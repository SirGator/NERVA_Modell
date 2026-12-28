//! Pair spike traces within the two adjacent windows. Only the stimulus
//! generator sees the class and assignment. Selection uses local activity.
use super::*;
#[path = "refinement.rs"]
mod refinement;
#[path = "retention.rs"]
mod retention;
use crate::{Contact, NeuronId, Polarity, Weight};
use nerva::{
    development::{CenteredPairing, PairingEvidence, PairingRule},
    math::decay_to_zero,
};
use std::collections::BTreeSet;

const ROUNDS: usize = 32;
const WEIGHT: f32 = 1.5 / ROUNDS as f32;
const RADIUS: f32 = 1.;
const VARIANTS: [&str; 4] = ["raw", "centered", "excitation", "later"];

struct Source {
    row: usize,
    polarity: Polarity,
    raw: PairingEvidence,
    centered: CenteredPairing,
    later: CenteredPairing,
}

impl Source {
    fn window(&self, variant: &str) -> PairingEvidence {
        match variant {
            "raw" => self.raw,
            "centered" | "excitation" => self.centered.evidence(),
            "later" => self.later.evidence(),
            _ => unreachable!(),
        }
    }
}

struct Site {
    row: usize,
    sources: Vec<Source>,
    existing: Vec<retention::Existing>,
}

type Sample = (Vec<f32>, Vec<f32>);

pub(super) struct Field {
    ids: Vec<NeuronId>,
    sites: Vec<Site>,
    previous: Vec<f32>,
    now: SimTime,
    image: Vec<f32>,
    // Opt in only for competition inside a finite training window.
    record: Option<Vec<Sample>>,
}

impl Field {
    fn new(model: &Model, ports: &TokenPorts) -> Result<Self> {
        let ids = model.processing_ids().to_vec();
        let receivers: Vec<_> = ports
            .inputs()
            .iter()
            .chain(ports.outputs())
            .copied()
            .collect();
        let net = model.network();
        let mut sites = Vec::new();
        for &id in &receivers {
            let target = net.neuron(id).unwrap();
            let present: BTreeSet<_> = net
                .incoming_synapse_ids(id)
                .iter()
                .map(|&s| net.synapse(s).unwrap().pre())
                .collect();
            let mut sources = vec![];
            for (row, &candidate) in ids.iter().enumerate() {
                if receivers.contains(&candidate) || present.contains(&candidate) {
                    continue;
                }
                let cell = net.neuron(candidate).unwrap();
                if cell.position().distance_to(target.position()) <= RADIUS {
                    sources.push(Source {
                        row,
                        polarity: cell.polarity(),
                        raw: Default::default(),
                        centered: Default::default(),
                        later: Default::default(),
                    });
                }
            }
            sites.push(Site {
                row: ids.iter().position(|&i| i == id).unwrap(),
                sources,
                existing: retention::existing(model, &ids, id)?,
            });
        }
        let now = SimTime(model.next_observation_us() - 1);
        let previous = read_spike_traces(net, &ids, now)?;
        Ok(Self {
            ids,
            sites,
            previous,
            now,
            image: vec![],
            record: None,
        })
    }

    fn increment(&mut self, model: &Model, now: SimTime, duration: u64) -> Result<Vec<f32>> {
        assert_eq!(now.duration_since(self.now), Some(duration));
        let current = read_spike_traces(model.network(), &self.ids, now)?;
        let mut delta = Vec::with_capacity(current.len());
        for ((&id, &old), &new) in self.ids.iter().zip(&self.previous).zip(&current) {
            let tau = model
                .network()
                .neuron(id)
                .unwrap()
                .params()
                .activity_trace_tau_us;
            let fresh = new - decay_to_zero(old, duration, tau);
            if !fresh.is_finite() || fresh < -1e-5 {
                return Err("invalid new spike activity".into());
            }
            delta.push(fresh.max(0.));
        }
        self.previous = current;
        self.now = now;
        Ok(delta)
    }

    pub(super) fn image(&mut self, model: &Model, now: SimTime) -> Result<()> {
        assert!(self.image.is_empty());
        self.image = self.increment(model, now, 48_000)?;
        Ok(())
    }

    pub(super) fn symbol(&mut self, model: &Model, now: SimTime) -> Result<()> {
        let paired = self.increment(model, now, 50_000)?;
        let image = std::mem::take(&mut self.image);
        for site in &mut self.sites {
            let (f, z) = (image[site.row], paired[site.row]);
            for old in &mut site.existing {
                old.observe(&image, &paired, [f, z])?;
            }
            for src in &mut site.sources {
                let x = image[src.row];
                src.raw.observe(x, f, z)?;
                src.centered.observe(x, f, z)?;
                src.later.observe(x, 0., z)?;
            }
        }
        if let Some(window) = &mut self.record {
            window.push((image, paired));
        }
        Ok(())
    }

    fn choose(&self, variant: &str) -> Result<Vec<Contact>> {
        self.select_missing(variant, 64, ROUNDS, &[])
    }

    fn select_missing(
        &self,
        variant: &str,
        samples: usize,
        slots: usize,
        connected: &[Contact],
    ) -> Result<Vec<Contact>> {
        let occupied = connected
            .iter()
            .map(|e| (e.0, e.1))
            .collect::<BTreeSet<_>>();
        // Only selection is enabled. Keep the same birth weight as the reference.
        let rule = PairingRule::new(samples, 0.01, 1e-6, 1., Weight::new(WEIGHT)?)?;
        let mut contacts = Vec::new();
        for site in &self.sites {
            let mut missing: Vec<_> = site
                .sources
                .iter()
                .filter(|src| !occupied.contains(&(self.ids[src.row], self.ids[site.row])))
                .filter(|src| variant != "excitation" || src.polarity == Polarity::Excitatory)
                .map(|src| {
                    let window = src.window(variant);
                    assert_eq!(window.samples(), samples);
                    (self.ids[src.row], src.polarity, window)
                })
                .collect();
            for _ in 0..slots {
                let Some(id) = rule.select(missing.iter().copied()) else {
                    break;
                };
                contacts.push((id, self.ids[site.row], WEIGHT));
                missing.retain(|entry| entry.0 != id);
            }
        }
        Ok(contacts)
    }
}

fn next(state: &mut u64) -> u64 {
    *state = state.wrapping_add(0x9e37_79b9_7f4a_7c15);
    let z = (*state ^ (*state >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
    let z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
    z ^ (z >> 31)
}

impl Field {
    fn randomized(&self, model: &Model, contacts: &[Contact], mut state: u64) -> Vec<Contact> {
        let mut edges = Vec::new();
        for site in &self.sites {
            let post = self.ids[site.row];
            let mut candidates: Vec<_> = site.sources.iter().collect();
            for &(id, _, w) in contacts.iter().filter(|c| c.1 == post) {
                let polarity = model.network().neuron(id).unwrap().polarity();
                let n = candidates.iter().filter(|x| x.polarity == polarity).count();
                let index = (next(&mut state) % n as u64) as usize;
                let (selected, _) = candidates
                    .iter()
                    .enumerate()
                    .filter(|(_, x)| x.polarity == polarity)
                    .nth(index)
                    .unwrap();
                let src = candidates.swap_remove(selected);
                edges.push((self.ids[src.row], post, w));
            }
        }
        assert_eq!(contacts.len(), edges.len());
        edges
    }
}

fn describe(
    model: &Model,
    ports: &TokenPorts,
    trial: Trial,
    arm: &str,
    contacts: &[Contact],
    info: &str,
) {
    let ids = ports
        .inputs()
        .iter()
        .chain(ports.outputs())
        .map(|i| i.0.to_string())
        .collect::<Vec<_>>()
        .join(",");
    let edges = contacts
        .iter()
        .map(|&(pre, post, w)| {
            assert_eq!(w, WEIGHT);
            let sign = if model.network().neuron(pre).unwrap().polarity() == Polarity::Excitatory {
                "E"
            } else {
                "I"
            };
            format!("{}>{}:{}", pre.0, post.0, sign)
        })
        .collect::<Vec<_>>()
        .join(",");
    eprintln!(
        "{}\t{}\t{arm}\t{ids}\t{WEIGHT}\t{}{info}",
        trial.seed,
        trial.swap,
        if edges.is_empty() { "-" } else { &edges }
    );
}

impl Trial {
    fn probe(self, origin: &Model, ports: &TokenPorts, arm: &str, edges: &[Contact]) -> Result<()> {
        self.probe_with(origin, ports, arm, edges, None)
    }

    fn probe_with(
        self,
        origin: &Model,
        ports: &TokenPorts,
        arm: &str,
        edges: &[Contact],
        retention: Option<(&Field, retention::Mode)>,
    ) -> Result<()> {
        let mut fork = origin.diagnostic_fork()?;
        let info = match retention {
            Some((field, mode)) => retention::modify(&mut fork, ports, field, mode)?,
            None => String::new(),
        };
        let ids = fork.diagnostic_insert_formed_synapses_within(edges, RADIUS)?;
        assert_eq!(ids.len(), edges.len());
        let block = match arm {
            "block-e" => Some(Polarity::Excitatory),
            "block-i" => Some(Polarity::Inhibitory),
            _ => None,
        };
        if let Some(p) = block {
            let blocked = ids
                .into_iter()
                .zip(edges)
                .filter_map(|(id, &(pre, _, _))| {
                    (origin.network().neuron(pre).unwrap().polarity() == p).then_some(id)
                })
                .collect::<Vec<_>>();
            if !blocked.is_empty() {
                assert_eq!(fork.diagnostic_block_synapses(&blocked)?, 0);
            }
        }
        assert_eq!(origin.next_observation_us(), fork.next_observation_us());
        assert_eq!(
            origin.token_activities(ports)?,
            fork.token_activities(ports)?
        );
        describe(origin, ports, self, arm, edges, &info);
        self.evaluate(&mut fork, ports, arm, None)
    }

    fn local(self, choice: Option<&str>) -> Result<()> {
        let (mut model, ports) = with_visual_parameters(self.seed, true, true, 4, self.visual)?;
        let mut field = Field::new(&model, &ports)?;
        let (cov, _) = self.acquire(&mut model, &ports, Exposure::Paired, Some(&mut field))?;
        let mut reference = model.diagnostic_fork()?;
        let edges = apply_within(&mut reference, &cov, None, ROUNDS, RADIUS)?
            .into_iter()
            .flatten()
            .collect::<Vec<_>>();
        describe(&model, &ports, self, "reference", &edges, "");
        self.evaluate(&mut reference, &ports, "reference", None)?;
        if let Some(variant) = choice {
            let edges = field.choose(variant)?;
            for arm in ["local", "block-e", "block-i"] {
                self.probe(&model, &ports, arm, &edges)?;
            }
            self.probe(&model, &ports, "base", &[])?;
            let shuffled = field.randomized(&model, &edges, self.seed ^ ((self.swap as u64) << 32));
            self.probe(&model, &ports, "random", &shuffled)?;
            let (mut independent, other) =
                with_visual_parameters(self.seed, true, true, 4, self.visual)?;
            let mut field = Field::new(&independent, &other)?;
            self.acquire(
                &mut independent,
                &other,
                Exposure::Independent,
                Some(&mut field),
            )?;
            self.probe(&independent, &other, "independent", &field.choose(variant)?)?;
        } else {
            for variant in VARIANTS {
                self.probe(&model, &ports, variant, &field.choose(variant)?)?;
            }
        }
        Ok(())
    }
}

pub(super) fn run(args: &[String]) -> Result<()> {
    if let [flag, tail @ ..] = args
        && flag == "refinement"
    {
        return refinement::run(tail);
    }
    if let [flag, tail @ ..] = args
        && flag == "retention"
    {
        return retention::run(tail);
    }
    let (seed, choice) = match args {
        [series, seed] if series == "development" => (seed.parse::<u64>()?, None),
        [series, seed, choice]
            if series == "confirmation" && VARIANTS.contains(&choice.as_str()) =>
        {
            (seed.parse::<u64>()?, Some(choice.as_str()))
        }
        _ => {
            return Err(
                "expected --four --local development SEED or confirmation SEED VARIANT".into(),
            );
        }
    };
    let mut cycle = CYCLE;
    if choice.is_some() {
        if !(15241..=15260).contains(&seed) {
            return Err("invalid confirmation seed".into());
        }
        cycle.reverse();
    } else if !(15071..=15080).contains(&seed) {
        return Err("invalid development seed".into());
    }
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts");
    for swap in 0..4 {
        trial(cycle, swap, seed).local(choice)?;
    }
    Ok(())
}

#[test]
fn same_presentations_leave_original_graph_and_reference_evidence_unchanged() -> Result<()> {
    let trial = Trial {
        cycle: CYCLE,
        swap: 2,
        seed: 15071,
        gap_ms: 50,
        rounds: ROUNDS,
        radius: RADIUS,
        matched: false,
        strength: Some(WEIGHT),
        timing: false,
        appearance: Appearance::Scatter,
        ranking: FormationSelection::Covariance,
        train_gap_ms: 0,
        visual: VisualParameters::default(),
    };
    let (mut original, ports) = with_visual_parameters(trial.seed, true, true, 4, trial.visual)?;
    let mut observed = original.diagnostic_fork()?;
    let mut field = Field::new(&observed, &ports)?;
    let (standard, _) = trial.acquire(&mut original, &ports, Exposure::Paired, None)?;
    let (recorded, _) = trial.acquire(&mut observed, &ports, Exposure::Paired, Some(&mut field))?;
    assert_eq!(
        original.token_activities(&ports)?,
        observed.token_activities(&ports)?
    );
    assert_eq!(
        original.next_observation_us(),
        observed.next_observation_us()
    );
    let local = field.choose("centered")?;
    let shuffled = field.randomized(&observed, &local, trial.seed);
    let schedule = |edges: &[Contact]| {
        edges
            .iter()
            .map(|&(i, j, w)| (j, w, observed.network().neuron(i).unwrap().polarity()))
            .collect::<Vec<_>>()
    };
    assert_eq!(schedule(&local), schedule(&shuffled));
    assert_ne!(local, shuffled);
    assert!(schedule(&local).iter().any(|e| e.2 == Polarity::Inhibitory));
    assert_eq!(
        apply_within(&mut original, &standard, None, ROUNDS, RADIUS)?,
        apply_within(&mut observed, &recorded, None, ROUNDS, RADIUS)?
    );
    Ok(())
}

fn trial(cycle: [usize; 16], swap: usize, seed: u64) -> Trial {
    Trial {
        cycle,
        swap,
        seed,
        gap_ms: 50,
        rounds: ROUNDS,
        radius: RADIUS,
        matched: false,
        strength: Some(WEIGHT),
        timing: false,
        appearance: Appearance::Scatter,
        ranking: FormationSelection::Covariance,
        train_gap_ms: 0,
        visual: VisualParameters {
            gain: 2.,
            membrane_ms: 35,
        },
    }
}
