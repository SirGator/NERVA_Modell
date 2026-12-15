//! LR-0078. Only the host sees the intervention schedule. Local rules
//! receive physical pulses and permission to commit specific changes.
#[path = "aesm/graph.rs"]
mod graph;
use nerva::{
    config::{LearningConfig, RuntimeConfig},
    core::{Network, NeuronId, Polarity, SimTime, SynapseId},
    development::retina::{AfferentLayout, Change, RetinalProjection},
    framework::{
        GraphBuilder,
        aesm::{
            AesmConfig, Budget, ContactCompetition, DevelopingTissue, DevelopmentPlan, EntryWeight,
            Wiring, WiringGate,
        },
    },
    learning::PairStdp,
    runtime::ObservationEvent,
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeSet;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const N: usize = 256;
const FRAME: u64 = 32_000;

#[derive(Clone, Copy, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
enum Cut {
    All,
    New,
    Old,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Frame {
    probe: bool,
    pulses: Vec<(usize, u64)>,
    omit: bool,
    drive: bool,
    form: bool,
    prune: bool,
    cut: Option<Cut>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Session {
    seed: u64,
    ports: Vec<u64>,
    images: Vec<Vec<Change>>,
    stdp: bool,
    exchange: Option<ContactCompetition>,
    entry: Option<EntryWeight>,
    frames: Vec<Frame>,
}

fn initialize(j: &Session) -> Result<DevelopingTissue> {
    let rule = LearningConfig {
        enabled: true,
        a_plus: 0.005,
        a_minus: 0.0056,
        tau_plus_us: 2000.,
        tau_minus_us: 2000.,
        stdp_window_us: 3500,
        max_weight: 1.,
        ..Default::default()
    };
    let cfg = AesmConfig {
        weight_plasticity: j.stdp,
        budget: Some(Budget {
            refill: 29,
            ..Default::default()
        }),
        wiring: Some(Wiring::default()),
        ..Default::default()
    };
    Ok(GraphBuilder::new(
        graph::build(N, j.seed, true)?,
        PairStdp::try_from_config(&rule)?,
        RuntimeConfig::default(),
        5.,
    )
    .build_aesm(cfg)?
    .with_development(DevelopmentPlan {
        competition: j.exchange,
        entry_weight: j.entry.unwrap_or_default(),
        ..Default::default()
    })?)
}

fn currents(j: &Session) -> Result<Vec<Vec<f32>>> {
    if j.ports.len() != N / 4
        || j.ports.iter().copied().collect::<BTreeSet<_>>().len() != N / 4
        || j.ports.iter().any(|&p| p >= N as u64)
    {
        return Err("invalid ports".into());
    }
    if j.images.is_empty() {
        let mut data = vec![vec![0.; N]; 2];
        for (k, &p) in j.ports.iter().enumerate() {
            data[k / (N / 8)][p as usize] = 1.6;
        }
        return Ok(data);
    }
    // Same frozen transduction and dose as LR-0077. No response reaches the eye.
    let mut eye = RetinalProjection::with_layout(
        1280,
        800,
        j.ports.iter().copied().map(NeuronId).collect(),
        j.seed + 710_000,
        AfferentLayout::RepeatedBranches,
    )?;
    let mut rows = vec![];
    for (i, image) in j.images.iter().enumerate() {
        let mut row = vec![0f64; N];
        for (id, v) in eye.project(image, SimTime(i as u64 + 1))? {
            row[id.0 as usize] += f64::from(v);
        }
        rows.push(
            row.into_iter()
                .map(|a| (a * 0.3305686925982451) as f32)
                .collect(),
        );
    }
    Ok(rows)
}

/// Match surviving old and new excitatory contacts from the same
/// source. No probe outcome is used to select the interrupted paths.
struct Cuts {
    all: Vec<SynapseId>,
    new: Vec<SynapseId>,
    old: Vec<SynapseId>,
}
impl Cuts {
    fn build(net: &Network, original: &BTreeSet<SynapseId>) -> Self {
        let mut cuts = Self {
            all: vec![],
            new: vec![],
            old: vec![],
        };
        let mut used = BTreeSet::new();
        for e in net
            .synapses()
            .filter(|e| e.is_enabled() && !original.contains(&e.id()))
        {
            cuts.all.push(e.id());
            let found = net
                .outgoing_synapse_ids(e.pre())
                .iter()
                .copied()
                .filter(|id| original.contains(id) && !used.contains(id))
                .filter_map(|id| net.synapse(id))
                .filter(|other| other.is_enabled())
                .min_by_key(|other| {
                    (
                        (other.weight().get() - e.weight().get()).abs().to_bits(),
                        other.delay_us().abs_diff(e.delay_us()),
                        other.id(),
                    )
                });
            if let Some(other) = found {
                used.insert(other.id());
                cuts.new.push(e.id());
                cuts.old.push(other.id());
            }
        }
        cuts
    }
    fn edges(&self, which: Option<Cut>) -> &[SynapseId] {
        match which {
            None => &[],
            Some(Cut::All) => &self.all,
            Some(Cut::New) => &self.new,
            Some(Cut::Old) => &self.old,
        }
    }
    fn export(&self, net: &Network) -> Result<Value> {
        let mut rows = vec![];
        for (&a, &b) in self.new.iter().zip(&self.old) {
            let mut pair = vec![];
            for id in [a, b] {
                let e = net.synapse(id).unwrap();
                if net.neuron(e.pre()).unwrap().polarity() != Polarity::Excitatory {
                    return Err("nonexcitatory intervention".into());
                }
                pair.push((
                    id.0,
                    e.pre().0,
                    e.post().0,
                    e.delay_us(),
                    e.weight().get(),
                    net.synaptic_attenuation(id, 5.)?,
                ));
            }
            rows.push(pair);
        }
        Ok(json!({"all":self.all.iter().map(|id|id.0).collect::<Vec<_>>(),"pairs":rows}))
    }
}

fn run(j: Session) -> Result<Value> {
    let mut sys = initialize(&j)?;
    let inputs = currents(&j)?;
    let initial = graph::snapshot(sys.network());
    let original = sys.network().synapse_ids().collect::<BTreeSet<_>>();
    let mut at = 0;
    let mut events = vec![];
    let mut cuts = None;
    let mut last_id = original.last().copied().unwrap();
    let mut matched = None;
    let mut before = None;
    for frame in &j.frames {
        if frame.probe && (frame.drive || frame.form || frame.prune)
            || !frame.probe && (frame.cut.is_some() || frame.omit)
        {
            return Err("invalid intervention phase".into());
        }
        let mut pulses = vec![];
        for &(index, t) in &frame.pulses {
            if !(1..=FRAME).contains(&t) {
                return Err("pulse outside window".into());
            }
            let row = inputs.get(index).ok_or("unknown physical stimulus")?;
            for (k, &id) in j.ports.iter().enumerate() {
                let v = row[id as usize];
                if v > 0. && !(frame.omit && k % 4 == 0) {
                    pulses.push((SimTime(at + t), NeuronId(id), v));
                }
            }
        }
        let report = if frame.probe {
            let muted = if frame.cut.is_some() {
                let plan = cuts.get_or_insert_with(|| Cuts::build(sys.network(), &original));
                if matched.is_none() {
                    matched = Some(plan.export(sys.network())?);
                }
                plan.edges(frame.cut)
            } else {
                &[]
            };
            sys.probe(SimTime(at + FRAME), pulses, muted)?
        } else {
            cuts = None;
            if at == 18 * FRAME {
                before = Some(graph::snapshot(sys.network()));
            }
            for (time, id, v) in pulses {
                sys.schedule_external_input(time, id, v)?;
            }
            if frame.drive {
                for id in 0..N {
                    sys.schedule_external_input(SimTime(at + 4200), NeuronId(id as u64), 0.2)?;
                }
            }
            sys.run_controlled_window(
                SimTime(at + FRAME),
                true,
                WiringGate {
                    formation: frame.form,
                    pruning: frame.prune,
                },
            )?
        };
        let spikes = report
            .events
            .iter()
            .filter_map(|e| match e {
                ObservationEvent::SpikeEmitted(s) => Some((s.time.0 - at, s.neuron_id.0)),
                _ => None,
            })
            .collect::<Vec<_>>();
        let mut event =
            json!({"at":at,"stats":report.stats,"spikes":spikes,"s":sys.network().synapse_count()});
        if j.entry.is_some() && report.stats.formed > 0 {
            let mut positive = BTreeSet::new();
            for e in &report.events {
                if let ObservationEvent::SynapticArrival {
                    synapse_id,
                    target,
                    amplitude,
                    ..
                } = e
                    && *amplitude > 0.
                {
                    positive.insert((*target, *synapse_id));
                }
            }
            let mut entries = vec![];
            for e in sys.network().synapses().filter(|e| e.id() > last_id) {
                let k = positive
                    .range((e.post(), SynapseId(0))..=(e.post(), SynapseId(u64::MAX)))
                    .count();
                entries.push((e.id().0, e.post().0, k, e.weight().get()));
            }
            last_id = sys.network().synapse_ids().last().unwrap();
            event["entries"] = json!(entries);
        }
        events.push(event);
        if !frame.probe {
            at += FRAME;
        }
    }
    sys.validate_checkpoint()?;
    Ok(
        json!({"initial":initial,"before":before,"end":graph::snapshot(sys.network()),
        "matched":matched,"events":events,"sim_us":at,"currents":inputs}),
    )
}

fn main() -> Result<()> {
    let request = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(request)?)?;
    Ok(())
}
