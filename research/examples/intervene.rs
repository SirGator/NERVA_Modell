//! Offline paired sensory contrasts. The live process accepts none of these commands.
#[path = "observe/protocol.rs"]
mod protocol;
use nerva::core::{Polarity, SynapseId};
use nerva_qemu::{Result, capture::Frame, keyboard::Key};
use nerva_vm::model::{Model, Step};
use protocol::{Input, Settings, feedback, octant};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeMap;
use std::io::{self, Write};
use std::path::PathBuf;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Experiment {
    settings: Settings,
    history: Vec<Input>,
    checkpoints: Vec<usize>,
    stimuli: Vec<PathBuf>,
    horizon: usize,
    regions: bool,
    /// Optional last physical action at each split, shared by every
    /// stimulus and intervention. Never inferred from a replay's prediction.
    #[serde(default)]
    pending: Option<Vec<Vec<String>>>,
    /// Existing local correction, exclusively for the replay comparison.
    #[serde(default)]
    rate_correction: bool,
}

#[derive(Default)]
struct Edges {
    visual: Vec<SynapseId>,
    // For each target and presynaptic sign, split by source octant.
    strata: BTreeMap<(u64, bool), Vec<(u8, SynapseId)>>,
}

impl Edges {
    fn new(model: &Model) -> Self {
        let start = model.sensor_config().channels() as u64;
        let end = start + model.processing_ids().len() as u64;
        let mut edges = Edges::default();
        for e in model.network().synapses().filter(|s| s.is_enabled()) {
            if e.pre().0 < start {
                edges.visual.push(e.id());
            } else if e.pre().0 < end {
                let source = model.network().neuron(e.pre()).unwrap();
                let key = (e.post().0, source.polarity() == Polarity::Inhibitory);
                edges
                    .strata
                    .entry(key)
                    .or_default()
                    .push((octant(source.position()), e.id()));
            }
        }
        edges
    }

    fn blocks(&self, group: u8) -> [Vec<SynapseId>; 3] {
        let (mut full, mut paired, mut other) = (Vec::new(), Vec::new(), Vec::new());
        for bucket in self.strata.values() {
            let inside = bucket.iter().filter(|x| x.0 == group).map(|x| x.1);
            let outside = bucket.iter().filter(|x| x.0 != group).map(|x| x.1);
            full.extend(inside.clone());
            for (a, b) in inside.zip(outside) {
                paired.push(a);
                other.push(b);
            }
        }
        [full, paired, other]
    }
}

fn read(model: &Model, step: &Step, split_desktop: bool) -> Value {
    let desktop_keys;
    let selected = if split_desktop {
        desktop_keys = model.desktop_keys();
        &desktop_keys
    } else {
        &step.keys
    };
    let keys: Vec<_> = selected.iter().map(|k| k.qcode()).collect();
    let motor: Vec<_> = model
        .config()
        .keyboard
        .keys()
        .iter()
        .map(|k| step.motor_counts[k.channel() as usize])
        .collect();
    json!({"motor":motor,"keys":keys})
}

fn probe(
    state: &Model,
    stimuli: &[Frame],
    horizon: usize,
    block: Option<&[SynapseId]>,
    pending: &[Key],
    split_desktop: bool,
) -> Result<Value> {
    let mut branch = state.diagnostic_fork()?;
    let cancelled = match block {
        Some(ids) => branch.diagnostic_block_synapses(ids)?,
        None => 0,
    };
    let mut responses = Vec::new();
    for frame in stimuli {
        let mut fork = branch.diagnostic_fork()?;
        let mut sequence = Vec::new();
        for i in 0..horizon {
            fork.record_executed_keys(if i == 0 { pending } else { &[] })?;
            let step = fork.step(frame)?;
            sequence.push(read(&fork, &step, split_desktop));
        }
        responses.push(sequence);
    }
    let ids: Vec<_> = block.unwrap_or_default().iter().map(|i| i.0).collect();
    Ok(json!({"ids":ids,"cancelled":cancelled,"responses":responses}))
}

fn panel(
    model: &Model,
    stimuli: &[Frame],
    horizon: usize,
    regions: bool,
    pending: &[Key],
    split_desktop: bool,
) -> Result<Value> {
    let mut state = model.diagnostic_fork()?;
    state.freeze()?;
    let edges = Edges::new(&state);
    let mut out = json!({
        "initial_time":state.next_observation_us(),
        "synapses":state.network().synapse_count(),
        "intact":probe(&state,stimuli,horizon,None,pending,split_desktop)?,
        "sham":probe(&state,stimuli,horizon,Some(&[]),pending,split_desktop)?,
        "no_vision":probe(&state,stimuli,horizon,Some(&edges.visual),pending,split_desktop)?,
    });
    if out["intact"] != out["sham"] {
        return Err("sham diverged".into());
    }
    if regions {
        for group in 1..=8 {
            let [full, paired, other] = edges.blocks(group);
            out[format!("group{group}")] = json!({
                "full":probe(&state,stimuli,horizon,Some(&full),pending,split_desktop)?,
                "paired":probe(&state,stimuli,horizon,Some(&paired),pending,split_desktop)?,
                "other":probe(&state,stimuli,horizon,Some(&other),pending,split_desktop)?,
            });
        }
    }
    Ok(out)
}

fn main() -> Result<()> {
    let plan: Experiment = serde_json::from_reader(io::stdin().lock())?;
    if plan.stimuli.len() < 2
        || plan.horizon == 0
        || plan.checkpoints.is_empty()
        || plan.checkpoints.iter().any(|&i| i > plan.history.len())
        || plan.checkpoints.windows(2).any(|p| p[0] >= p[1])
        || plan
            .pending
            .as_ref()
            .is_some_and(|p| p.len() != plan.checkpoints.len())
        || plan.settings.verify
        || plan.settings.bare
        || (plan.settings.split_desktop_motor && plan.settings.keyboard != "full")
    {
        return Err("invalid offline trial".into());
    }
    if plan.rate_correction && (!plan.settings.plastic || plan.settings.rate_correction) {
        return Err(
            "this comparison needs active pair STDP and a single correction setting".into(),
        );
    }
    let mut settings = plan.settings;
    settings.rate_correction |= plan.rate_correction;
    let mut model = settings.build()?;
    let stimuli = plan
        .stimuli
        .iter()
        .map(|p| Frame::read_ppm(p))
        .collect::<Result<Vec<_>>>()?;
    let mut trajectory = Vec::new();
    let mut out = io::stdout().lock();
    for (n, item) in plan.history.iter().map(Some).chain([None]).enumerate() {
        if let Ok(index) = plan.checkpoints.binary_search(&n) {
            let result = panel(&model, &stimuli, plan.horizon, plan.regions, &[],
                               settings.split_desktop_motor)?;
            let mut item = json!({"n":n,"panel":result,"prefix":trajectory});
            if let Some(copies) = &plan.pending {
                let keys = feedback(&copies[index])?;
                item["pending"] = json!(copies[index]);
                item["with_copy"] = if keys.is_empty() {
                    item["panel"].clone()
                } else {
                    panel(&model, &stimuli, plan.horizon, plan.regions, &keys,
                          settings.split_desktop_motor)?
                };
            }
            serde_json::to_writer(&mut out, &item)?;
            writeln!(out)?;
            out.flush()?;
            trajectory.clear();
        }
        let Some(input) = item else { break };
        input.apply_feedback(&mut model, settings.blocked_motion_inhibition)?;
        let step = model.step(&Frame::read_ppm(&input.frame)?)?;
        trajectory.push(read(&model, &step, settings.split_desktop_motor));
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn paired_edges_and_frozen_forks() -> Result<()> {
        let config: Settings = serde_json::from_value(json!({"seed":42,"cells":64,"resolution":8,
            "coding":"poisson","rgb":true,"keyboard":"navigation","plastic":true,"feedback":true,
            "fanout":4,"architecture":"cortical"}))?;
        let mut model = config.build()?;
        let a = Frame::new(8, 8, vec![255; 192])?;
        let b = Frame::new(8, 8, vec![0; 192])?;
        model.step(&a)?;
        let before = model.diagnostic_fork()?;
        let edges = Edges::new(&model);
        let mut paired = 0;
        for g in 1..=8 {
            let [all, left, right] = edges.blocks(g);
            assert_eq!(left.len(), right.len());
            paired += left.len();
            for (x, y) in left.iter().zip(&right) {
                assert!(all.contains(x) && !all.contains(y));
                let bucket = |id| {
                    let s = model.network().synapse(id).unwrap();
                    (
                        s.post(),
                        model.network().neuron(s.pre()).unwrap().polarity(),
                    )
                };
                assert_eq!(bucket(*x), bucket(*y));
            }
        }
        assert!(paired > 0);
        let report = panel(&model, &[a.clone(), b], 2, true, &[], false)?;
        assert_eq!(
            report["no_vision"]["responses"][0],
            report["no_vision"]["responses"][1]
        );
        assert!(model.same_replay_state(&before));
        let keys = [Key::Left];
        let copied = panel(&model, std::slice::from_ref(&a), 3, false, &keys, false)?;
        let mut reference = model.diagnostic_fork()?;
        reference.freeze()?;
        for i in 0..3 {
            reference.record_executed_keys(if i == 0 { &keys } else { &[] })?;
            let step = reference.step(&a)?;
            assert_eq!(copied["intact"]["responses"][0][i], read(&reference, &step, false));
        }
        assert!(model.same_replay_state(&before));
        Ok(())
    }
}
