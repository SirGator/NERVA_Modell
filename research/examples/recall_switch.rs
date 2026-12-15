//! LR-0080. Change the inhibitory weights in disposable probe forks.
//! Only the continuous, unobserved trajectory can influence later learning.
#[path = "aesm/graph.rs"]
mod graph;
use nerva::{
    config::{LearningConfig, RuntimeConfig},
    core::{Network, NeuronId, Polarity, SimTime, SynapseId},
    framework::GraphBuilder,
    learning::PairStdp,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeSet;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Tissue = Simulation<PairStdp>;
const FRAME: u64 = 32000;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    ports: Vec<u64>,
    boosted: bool,
    again: bool,
    plastic: bool,
    random_order: Vec<usize>,
}

fn choose(net: &Network, j: &Job) -> Result<(Vec<SynapseId>, usize)> {
    let ports: BTreeSet<_> = j.ports.iter().copied().map(NeuronId).collect();
    if ports.len() != 64 || j.ports.len() != 64 || ports.iter().any(|id| net.neuron(*id).is_none())
    {
        return Err("invalid ports".into());
    }
    let mut pool = vec![];
    let mut local = BTreeSet::new();
    for e in net.synapses() {
        if net.neuron(e.pre()).unwrap().polarity() != Polarity::Inhibitory {
            continue;
        }
        pool.push(e.id());
        if !ports.contains(&e.pre())
            && !ports.contains(&e.post())
            && graph::distance(net, e.pre(), e.post()) <= 0.9
        {
            local.insert(e.id());
        }
    }
    let n = local.len();
    if j.random_order.is_empty() {
        return Ok((local.into_iter().collect(), n));
    }
    if j.random_order.len() != net.synapse_count()
        || j.random_order
            .iter()
            .copied()
            .collect::<BTreeSet<_>>()
            .into_iter()
            .ne(0..net.synapse_count())
    {
        return Err("invalid contact ranks".into());
    }
    pool.sort_unstable_by_key(|id| j.random_order[id.0 as usize]);
    pool.truncate(n);
    let common = pool.iter().filter(|k| local.contains(k)).count();
    Ok((pool, common))
}

fn switch(s: &mut Tissue, ids: &[SynapseId], high: bool) -> Result<()> {
    let w = Weight::new(if high { 0.84 } else { 0.48 })?;
    s.set_synapse_weights(&ids.iter().map(|&id| (id, w)).collect::<Vec<_>>())?;
    Ok(())
}

#[derive(Clone, Copy)]
enum Input {
    Pause,
    Both,
    Order { reverse: bool, omit: bool },
}

fn run_frame(s: &mut Tissue, ports: &[u64], t: u64, input: Input, training: bool) -> Result<Value> {
    if !matches!(input, Input::Pause) {
        for (i, &id) in ports.iter().enumerate() {
            if matches!(input, Input::Order { omit: true, .. }) && i % 4 == 0 {
                continue;
            }
            let late = matches!(input,Input::Order {reverse,..} if (i>=32)^reverse);
            s.schedule_external_input(
                SimTime(t + if late { 3000 } else { 1000 }),
                NeuronId(id),
                1.6,
            )?;
        }
        if training {
            for id in 0..256 {
                s.schedule_external_input(SimTime(t + 4200), NeuronId(id), 0.2)?;
            }
        }
    }
    s.run_until(SimTime(t + FRAME))?;
    let mut spikes = vec![];
    let mut changes = 0;
    let mut arrivals = 0;
    for e in s.drain_event_log().into_events() {
        match e {
            ObservationEvent::SpikeEmitted(x) => spikes.push((x.time.0 - t, x.neuron_id.0)),
            ObservationEvent::WeightChanged { .. } => changes += 1,
            ObservationEvent::SynapticArrival { .. } => arrivals += 1,
            _ => {}
        }
    }
    Ok(json!({"spikes":spikes,"changes":changes,"arrivals":arrivals}))
}

fn probe(s: &Tissue, j: &Job, ids: &[SynapseId], t: u64, omit: bool) -> Result<Value> {
    let mut groups = vec![];
    for high in [false, true] {
        let mut branch = s.diagnostic_fork()?;
        branch.set_learning_enabled(false);
        switch(&mut branch, ids, high)?;
        let mut pair = vec![];
        for opposite in [false, true] {
            let reverse = (j.seed % 2 == 1) ^ opposite;
            let mut clone = branch.diagnostic_fork()?;
            pair.push(run_frame(
                &mut clone,
                &j.ports,
                t,
                Input::Order { reverse, omit },
                false,
            )?);
        }
        groups.push(pair);
    }
    let pending = ids.iter().filter(|&&id| s.has_pending_arrival(id)).count();
    Ok(json!({"groups":groups,"pending_edges":pending,"at":t}))
}

fn build(j: &Job) -> Result<(Tissue, Vec<SynapseId>, usize)> {
    let net = graph::build(256, j.seed, true)?;
    let (contacts, common) = choose(&net, j)?;
    let params = LearningConfig {
        enabled: true,
        a_plus: 0.005,
        a_minus: 0.0056,
        tau_plus_us: 2000.,
        tau_minus_us: 2000.,
        stdp_window_us: 3500,
        max_weight: 1.,
        ..Default::default()
    };
    let mut s = GraphBuilder::new(
        net,
        PairStdp::try_from_config(&params)?,
        RuntimeConfig::default(),
        5.,
    )
    .build()?;
    s.set_learning_enabled(j.plastic);
    switch(&mut s, &contacts, j.boosted)?;
    Ok((s, contacts, common))
}

fn run(j: Job) -> Result<Value> {
    let (mut s, ids, common) = build(&j)?;
    let start = graph::snapshot(s.network());
    let mut checks = vec![probe(&s, &j, &ids, 0, false)?];
    let mut train = vec![];
    for i in 0..50 {
        let input = match i {
            0..=15 | 18..=33 => Input::Order {
                reverse: (j.seed % 2 == 1) ^ (i >= 18 && !j.again),
                omit: false,
            },
            42..=49 => Input::Both,
            _ => Input::Pause,
        };
        train.push(run_frame(&mut s, &j.ports, i * FRAME, input, true)?);
        if matches!(i, 15 | 17..=33 | 41 | 49) {
            checks.push(probe(&s, &j, &ids, (i + 1) * FRAME, false)?);
        }
    }
    checks.push(probe(&s, &j, &ids, 50 * FRAME, true)?);
    s.validate_checkpoint()?;
    Ok(
        json!({"start":start,"end":graph::snapshot(s.network()),"train":train,"probes":checks,
        "selected":ids.iter().map(|id| id.0).collect::<Vec<_>>(),"local_overlap":common}),
    )
}
fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(job)?)?;
    Ok(())
}

#[test]
fn probe_changes_only_inhibitory_fork_weights_and_leaves_future_training_intact() -> Result<()> {
    let j = Job {
        seed: 80000,
        ports: (0..64).collect(),
        boosted: false,
        again: false,
        plastic: true,
        random_order: vec![],
    };
    let (mut s, ids, n) = build(&j)?;
    assert!(n > 0);
    run_frame(&mut s, &j.ports, 0, Input::Both, true)?;
    let before = postcard::to_stdvec(&s)?;
    probe(&s, &j, &ids, FRAME, false)?;
    assert_eq!(before, postcard::to_stdvec(&s)?);
    let mut branch = s.diagnostic_fork()?;
    switch(&mut branch, &ids, true)?;
    for edge in s.network().synapses() {
        let other = branch.network().synapse(edge.id()).unwrap();
        if ids.contains(&edge.id()) {
            assert_eq!(
                s.network().neuron(edge.pre()).unwrap().polarity(),
                Polarity::Inhibitory
            );
            assert_eq!((edge.weight().get(), other.weight().get()), (0.48, 0.84));
        } else {
            assert_eq!(edge, other);
        }
    }
    Ok(())
}
