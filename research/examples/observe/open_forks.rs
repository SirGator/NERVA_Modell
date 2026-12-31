//! Offline only. Every branch starts at one recorded CPU checkpoint and
//! sees the original frames, physical actions and pointer-limit feedback.
//! No branch can supply an action to the guest or save a changed state.
use super::{Input, Model, ObservationEvent, Result, Settings, WINDOW_US, check_settings, output};
use nerva::core::{NeuronId, Polarity, SynapseId};
use nerva_qemu::capture::Frame;
use nerva_vm::model::PlasticitySettings;
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeMap;
use std::io::{self, BufRead};
use std::path::PathBuf;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Replay {
    source: PathBuf,
    expected: PathBuf,
    settings: Settings,
    #[serde(default)]
    stride: usize,
}

#[derive(Default)]
struct Cuts {
    copies: Vec<SynapseId>,
    local: Vec<SynapseId>,
    between: Vec<SynapseId>,
    available: [usize; 2],
    swaps: Vec<(SynapseId, SynapseId)>,
}

impl Cuts {
    fn new(model: &Model) -> Result<Self> {
        let layout = model
            .initial_hemispheres()
            .ok_or("missing hemisphere layout")?;
        let parts = layout.members(model.processing_ids(), model.config().seed)?;
        let mut group = BTreeMap::new();
        for (i, members) in parts.iter().enumerate() {
            for id in members {
                group.insert(*id, i);
            }
        }
        let net = model.network();
        // These contiguous ranges are checked in Model::load_checkpoint.
        let keys = model.config().keyboard.keys().len();
        let start = model.sensor_config().channels() + model.processing_ids().len() + keys;
        let mut cuts = Cuts::default();
        for i in start..start + keys {
            let before = cuts.copies.len();
            for e in net.outgoing_synapses(NeuronId(i as u64))? {
                if e.is_enabled() && group.contains_key(&e.post()) && !e.is_plastic() {
                    cuts.copies.push(e.id());
                }
            }
            if cuts.copies.len() != before + 3 {
                return Err("unexpected action copy projection".into());
            }
        }
        // Pair incoming core contacts by target and source polarity. Within
        // each stratum choose the closest available local weight, ties by ID.
        let mut strata: BTreeMap<_, [Vec<_>; 2]> = BTreeMap::new();
        let mut routes: BTreeMap<_, Vec<_>> = BTreeMap::new();
        for e in net.synapses().filter(|e| e.is_enabled()) {
            if let (Some(a), Some(b)) = (group.get(&e.pre()), group.get(&e.post())) {
                let source = net.neuron(e.pre()).ok_or("unknown source")?;
                let key = (e.post(), source.polarity() == Polarity::Inhibitory);
                let slot = usize::from(a != b);
                strata.entry(key).or_default()[slot].push((e.id(), e.weight().get()));
                cuts.available[slot] += 1;
                if a != b {
                    routes.entry((*a, *b, key.1)).or_default().push(e.id());
                }
            }
        }
        // Independent permutation control on uncut bridges. Within each
        // ordered part pair and sign, exchange weights of consecutive IDs.
        for mut route in routes.into_values() {
            route.sort_unstable();
            cuts.swaps
                .extend(route.chunks_exact(2).map(|p| (p[0], p[1])));
        }
        for [mut local, mut between] in strata.into_values() {
            between.sort_by_key(|e| e.0);
            for (id, w) in between {
                let Some((i, _)) = local.iter().enumerate().min_by(|(_, a), (_, b)| {
                    (a.1 - w)
                        .abs()
                        .total_cmp(&(b.1 - w).abs())
                        .then(a.0.cmp(&b.0))
                }) else {
                    break;
                };
                cuts.local.push(local.swap_remove(i).0);
                cuts.between.push(id);
            }
        }
        if cuts.local.is_empty() {
            return Err("no matched core projections".into());
        }
        Ok(cuts)
    }

    fn header(&self, model: &Model) -> Result<Value> {
        let edges = |ids: &[SynapseId]| {
            ids.iter()
                .map(|&id| {
                    let e = model.network().synapse(id).ok_or("missing contact")?;
                    let source = model.network().neuron(e.pre()).ok_or("missing cell")?;
                    Ok((
                        id.0,
                        e.pre().0,
                        e.post().0,
                        source.polarity() == Polarity::Inhibitory,
                        e.weight().get(),
                        e.delay_us(),
                    ))
                })
                .collect::<Result<Vec<_>>>()
        };
        Ok(json!({"available":self.available,
            "swaps":edges(&self.swaps.iter().flat_map(|&(a,b)| [a,b]).collect::<Vec<_>>())?, "local":edges(&self.local)?,
            "between":edges(&self.between)?, "copies":edges(&self.copies)?}))
    }
}

fn branches(model: &Model, cuts: &Cuts) -> Result<(BTreeMap<String, Model>, Value)> {
    let mut arms = BTreeMap::new();
    let mut cancelled = json!({});
    let active = model.plasticity();
    for (name, policy) in [
        ("intact", active),
        (
            "no_learning",
            PlasticitySettings {
                learning: false,
                ..active
            },
        ),
        (
            "pair_only",
            PlasticitySettings {
                learning: true,
                development: false,
                homeostasis: false,
            },
        ),
    ] {
        let mut branch = model.diagnostic_fork()?;
        if policy != active {
            branch.set_plasticity(policy)?;
        }
        arms.insert(name.to_owned(), branch);
    }
    let mut frozen = model.diagnostic_fork()?;
    frozen.freeze()?;
    let mut swapped = frozen.diagnostic_fork()?;
    for &(a, b) in &cuts.swaps {
        let weight = |id| frozen.network().synapse(id).unwrap().weight().get();
        swapped.diagnostic_synapse_weight(a, weight(b))?;
        swapped.diagnostic_synapse_weight(b, weight(a))?;
    }
    arms.insert("swapped".into(), swapped);
    let mut sham = frozen.diagnostic_fork()?;
    if sham.diagnostic_block_synapses(&[])? != 0 || !sham.same_replay_state(&frozen) {
        return Err("empty transmission block changed the checkpoint".into());
    }
    for (name, ids) in [
        ("frozen", &[][..]),
        ("local", &cuts.local),
        ("between", &cuts.between),
    ] {
        for off in [false, true] {
            let mut branch = frozen.diagnostic_fork()?;
            let mut block = ids.to_vec();
            if off {
                block.extend(&cuts.copies);
            }
            let key = format!("{name}{}", if off { "_no_copy" } else { "" });
            cancelled[&key] = json!(branch.diagnostic_block_synapses(&block)?);
            arms.insert(key, branch);
        }
    }
    Ok((arms, cancelled))
}

fn response(
    model: &mut Model,
    settings: &Settings,
    input: &Input,
    frame: &Frame,
    reference: &mut Option<Vec<(u64, u64, u32)>>,
) -> Result<Value> {
    input.apply_feedback(model, settings.blocked_motion_inhibition)?;
    let sensors = model.sensor_config().channels() as u64;
    let mut impulses = Vec::new();
    let step = model.step_observed(frame, WINDOW_US, |event| {
        if let ObservationEvent::ExternalInput {
            time,
            target,
            amplitude,
        } = event
            && target.0 < sensors
        {
            impulses.push((time.0, target.0, amplitude.to_bits()));
        }
    })?;
    if let Some(expected) = reference {
        if impulses != *expected {
            return Err("unmatched sensory input events".into());
        }
    } else {
        *reference = Some(impulses);
    }
    let keys = if settings.split_desktop_motor {
        model.desktop_keys()
    } else {
        step.keys
    };
    let motor: Vec<_> = model
        .config()
        .keyboard
        .keys()
        .iter()
        .map(|k| step.motor_counts[k.channel() as usize])
        .collect();
    Ok(json!({
        "start":step.start_us, "end":step.end_us, "motor":motor,
        "keys":keys.iter().map(|k| k.qcode()).collect::<Vec<_>>(),
        "core":step.core_counts, "copies":step.action_copy_arrivals,
        "feedback":step.feedback_arrivals, "sensory":step.sensory_spikes,
        "formed":step.formed.len(), "removed":step.pruned.len(),
        "core_homeostasis":step.homeostasis_changes, "changes":step.weight_changes,
    }))
}

pub(super) fn window(
    arms: &mut BTreeMap<String, Model>,
    settings: &Settings,
    input: &Input,
    frame: &Frame,
) -> Result<Value> {
    let mut row = json!({});
    let mut reference = None;
    for (name, arm) in arms {
        row[name] = response(arm, settings, input, frame, &mut reference)?;
    }
    Ok(row)
}

pub(super) fn run() -> Result<()> {
    if std::env::args_os().len() != 2 {
        return Err("offline fork replay takes no other options".into());
    }
    let mut lines = io::stdin().lock().lines();
    let replay: Replay = serde_json::from_str(&lines.next().ok_or("missing replay")??)?;
    let model = Model::load_checkpoint(&replay.source)?;
    check_settings(&model, &replay.settings)?;
    if !model.config().learning
        || !model.config().feedback
        || model
            .diagnostic_learning_rule()
            .three_factor_config()
            .is_some()
    {
        return Err("active pair learning and action-copy feedback required".into());
    }
    let cuts = Cuts::new(&model)?;
    let (mut arms, cancelled) = branches(&model, &cuts)?;
    output(&json!({"cuts":cuts.header(&model)?, "cancelled":cancelled,
        "start":model.next_observation_us(), "framework":option_env!("NERVA_OBSERVER_FRAMEWORK")}))?;
    for (index, line) in lines.enumerate() {
        let input: Input = serde_json::from_str(&line?)?;
        let frame = Frame::read_ppm(&input.frame)?;
        // The fresh contrast measures only one window of divergence. The
        // evolving intact branch, including its learning traces, continues.
        let isolated = if replay.stride != 0 && index.is_multiple_of(replay.stride) {
            let cuts = Cuts::new(&arms["intact"])?;
            let (mut probes, cancelled) = branches(&arms["intact"], &cuts)?;
            let header = cuts.header(&arms["intact"])?;
            let row = window(&mut probes, &replay.settings, &input, &frame)?;
            Some((probes.remove("intact").unwrap(), header, cancelled, row))
        } else {
            None
        };
        let mut row = window(&mut arms, &replay.settings, &input, &frame)?;
        if let Some((original, cuts, cancelled, result)) = isolated {
            if !original.same_replay_state(&arms["intact"]) || (index == 0 && row != result) {
                return Err("isolated fork changed intact replay".into());
            }
            row["isolated"] = json!({"cuts":cuts, "cancelled":cancelled, "arms":result});
        }
        output(&row)?;
    }
    if !arms["intact"].same_replay_state(&Model::load_checkpoint(replay.expected)?) {
        return Err("intact replay diverged from saved child".into());
    }
    output(&json!({"verified":true}))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn settings() -> Result<Settings> {
        Ok(serde_json::from_value(json!({
            "seed":33024,"cells":256,"resolution":16,"coding":"poisson","rgb":false,
            "keyboard":"full","plastic":true,"feedback":true,"fanout":4,
            "architecture":"cortical","distributed":true,"split_desktop_motor":true,
            "hemispheres":{"sizes":[64,64,64,64],"bridges":1,"tissue":{"Clusters":4}},
            "desktop_direction_regulation":true,"desktop_button_regulation":true,
            "visual_exposure":true
        }))?)
    }

    #[test]
    fn swapping_bridges_preserves_endpoints_delays_and_exact_weight_multiset() -> Result<()> {
        let model = settings()?.build()?;
        let cuts = Cuts::new(&model)?;
        let (arms, _) = branches(&model, &cuts)?;
        let swapped = &arms["swapped"];
        let sorted = |m: &Model| {
            let mut weights = m
                .network()
                .synapses()
                .map(|e| e.weight().get().to_bits())
                .collect::<Vec<_>>();
            weights.sort_unstable();
            weights
        };
        assert_eq!(sorted(swapped), sorted(&model));
        assert!(!cuts.swaps.is_empty());
        for &(a, b) in &cuts.swaps {
            let old = model.network().synapse(a).unwrap();
            let new = swapped.network().synapse(a).unwrap();
            assert_eq!(
                (old.pre(), old.post(), old.delay_us()),
                (new.pre(), new.post(), new.delay_us())
            );
            assert_eq!(new.weight(), model.network().synapse(b).unwrap().weight());
        }
        Ok(())
    }

    #[test]
    fn arms_start_from_the_same_experience_and_filter_only_copy_transmissions() -> Result<()> {
        let config = settings()?;
        let mut model = config.build()?;
        let frame = Frame::new(16, 16, vec![192; 16 * 16 * 3])?;
        model.step(&frame)?;
        let cuts = Cuts::new(&model)?;
        assert_eq!(cuts.copies.len(), 315);
        assert_eq!(cuts.between.len(), cuts.local.len());
        let (mut arms, _) = branches(&model, &cuts)?;
        assert!(model.same_replay_state(&arms["intact"]));
        let input = Input {
            frame: PathBuf::new(),
            feedback: vec!["kp_6".into()],
            blocked_motion: Some("kp_6".into()),
        };
        let mut reference = None;
        let observed = response(&mut model, &config, &input, &frame, &mut reference)?;
        assert!(!reference.as_ref().unwrap().is_empty());
        assert_eq!(observed["copies"], 3);
        for (name, branch) in &mut arms {
            let row = response(branch, &config, &input, &frame, &mut reference)?;
            assert_eq!(
                row["copies"],
                if name.ends_with("_no_copy") { 0 } else { 3 }
            );
            assert_eq!(observed["sensory"], row["sensory"]);
            if !matches!(name.as_str(), "intact" | "pair_only") {
                assert_eq!(row["changes"], 0);
            }
            if name == "intact" {
                assert_eq!(observed, row);
                assert!(model.same_replay_state(branch));
            }
        }
        Ok(())
    }
}
