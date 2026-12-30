//! Offline, paired replay around the natural loss of four recurrent projections.
//! Each cut runs for one window only. No output is ever sent to the desktop.
use super::{Input, Model, ObservationEvent, Result, Settings, WINDOW_US, check_settings, output};
use nerva::core::{NeuronId, Polarity, SynapseId};
use nerva_qemu::capture::Frame;
use nerva_vm::model::{DevelopmentPolicy, hemispheres::Tissue};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{self, BufRead};
use std::path::PathBuf;

const LOSS: usize = 21;
const SOURCE: u64 = 261;
const FIRST: u64 = 1044;
const WINDOWS: usize = 44;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Replay {
    source: PathBuf,
    settings: Settings,
}

#[derive(Clone, Copy)]
struct Quartet {
    source: u64,
    ids: [SynapseId; 4],
    targets: [u64; 4],
    weights: [f32; 4],
    delays: [u64; 4],
}

impl Quartet {
    fn read(model: &Model, source: u64, parts: &[Vec<NeuronId>]) -> Result<Self> {
        let rank = |n: u64| {
            parts
                .iter()
                .flatten()
                .position(|q| q.0 == n)
                .ok_or("not a core cell")
        };
        let p = rank(source)?;
        let ids = std::array::from_fn(|i| SynapseId(1024 + 4 * (source - 256) + i as u64));
        let mut group = Self {
            source,
            ids,
            targets: [0; 4],
            weights: [0.; 4],
            delays: [0; 4],
        };
        for (i, id) in ids.into_iter().enumerate() {
            let e = model
                .network()
                .synapse(id)
                .ok_or("missing initial contact")?;
            let q = rank(e.post().0)?;
            let routed = match i {
                0 | 1 => p / 16 == q / 16,
                2 => p / 64 == q / 64 && (p / 16 + 1) % 4 == q / 16 % 4,
                _ => (p / 64 + 1) % 4 == q / 64,
            };
            if !routed || e.pre().0 != source || !e.is_enabled() || !e.is_plastic() {
                return Err("unexpected initial projection".into());
            }
            group.targets[i] = e.post().0;
            group.weights[i] = e.weight().get();
            group.delays[i] = e.delay_us();
        }
        Ok(group)
    }

    fn distance(&self, other: &Self) -> f64 {
        // Equalize nominal construction ranges (0.18–0.28 and 500–2000 us).
        (0..4)
            .map(|i| {
                let dw = (f64::from(self.weights[i]) - f64::from(other.weights[i])) / 0.1;
                let dt = self.delays[i].abs_diff(other.delays[i]) as f64 / 1500.;
                dw * dw + dt * dt
            })
            .sum()
    }

    fn description(&self, target: &Self) -> Value {
        json!({"source":self.source,"ids":self.ids.map(|s|s.0),"targets":self.targets,
         "weight":self.weights,"delay_us":self.delays,"distance":target.distance(self)})
    }
}

fn matched(model: &Model) -> Result<([Quartet; 3], usize)> {
    let layout = model.initial_hemispheres().ok_or("missing layout")?;
    if layout.sizes != [64; 4]
        || layout.bridges != 1
        || layout.tissue != Tissue::Clusters(4)
        || model.sensor_config().channels() != 256
        || model.config().core_fanout != 4
    {
        return Err("expected the four-part desktop geometry".into());
    }
    let parts = layout.members(model.processing_ids(), model.config().seed)?;
    let target = Quartet::read(model, SOURCE, &parts)?;
    let cells: Vec<_> = parts.iter().flatten().copied().collect();
    let cluster = cells
        .chunks(16)
        .find(|p| p.contains(&NeuronId(SOURCE)))
        .ok_or("missing source")?;
    let polarity = |id| model.network().neuron(id).unwrap().polarity();
    if polarity(NeuronId(SOURCE)) != Polarity::Excitatory {
        return Err("unexpected source polarity".into());
    }
    let mut candidates = cluster
        .iter()
        .filter(|n| n.0 != SOURCE && polarity(**n) == Polarity::Excitatory)
        .map(|n| Quartet::read(model, n.0, &parts))
        .collect::<Result<Vec<_>>>()?;
    candidates.sort_by(|a, b| {
        target
            .distance(a)
            .total_cmp(&target.distance(b))
            .then(a.source.cmp(&b.source))
    });
    if candidates.len() < 2 {
        return Err("fewer than two matched controls".into());
    }
    Ok(([target, candidates[0], candidates[1]], candidates.len()))
}

fn policy(model: &Model, pruning: bool) -> Result<Model> {
    let mut arm = model.diagnostic_fork()?;
    let old = arm.plasticity();
    arm.freeze()?;
    arm.diagnostic_development_policy(DevelopmentPolicy {
        pruning,
        ..Default::default()
    })?;
    arm.set_plasticity(old)?;
    Ok(arm)
}

struct Window<'a> {
    input: &'a Input,
    frame: &'a Frame,
    settings: &'a Settings,
    groups: &'a [Quartet; 3],
    sensory: Option<Vec<(u64, u64, u32)>>,
}

impl Window<'_> {
    fn step(&mut self, model: &mut Model) -> Result<Value> {
        self.input
            .apply_feedback(model, self.settings.blocked_motion_inhibition)?;
        let mut impulses = Vec::new();
        let mut arrivals = [[0u64; 4]; 3];
        let mut amplitudes = [[0f64; 4]; 3];
        let step = model.step_observed(self.frame, WINDOW_US, |event| match event {
            ObservationEvent::ExternalInput {
                time,
                target,
                amplitude,
            } if target.0 < 256 => impulses.push((time.0, target.0, amplitude.to_bits())),
            ObservationEvent::SynapticArrival {
                synapse_id,
                source,
                amplitude,
                ..
            } => {
                if let Some(i) = self.groups.iter().position(|g| g.source == source.0)
                    && let Some(j) = self.groups[i].ids.iter().position(|id| id == synapse_id)
                {
                    arrivals[i][j] += 1;
                    amplitudes[i][j] += f64::from(*amplitude);
                }
            }
            _ => {}
        })?;
        if let Some(expected) = &self.sensory {
            if *expected != impulses {
                return Err("visual events diverged".into());
            }
        } else {
            self.sensory = Some(impulses);
        }
        let motor: Vec<_> = model
            .config()
            .keyboard
            .keys()
            .iter()
            .map(|k| step.motor_counts[k.channel() as usize])
            .collect();
        let keys = if self.settings.split_desktop_motor {
            model.desktop_keys()
        } else {
            step.keys
        };
        Ok(
            json!({"start":step.start_us,"end":step.end_us,"motor":motor,
            "keys":keys.iter().map(|k|k.qcode()).collect::<Vec<_>>(),
            "copies":step.action_copy_arrivals,"feedback":step.feedback_arrivals,
            "core":step.core_counts,"events":step.core_events,"formed":step.formed.len(),
            "pruned":step.pruned,"changes":step.weight_changes,"homeostasis":step.homeostasis_changes,
            "arrivals":arrivals,"amplitude":amplitudes}),
        )
    }

    fn probe(&mut self, model: &Model) -> Result<Value> {
        let mut frozen = model.diagnostic_fork()?;
        frozen.freeze()?;
        let mut sham = frozen.diagnostic_fork()?;
        if sham.diagnostic_block_synapses(&[])? != 0 || !sham.same_replay_state(&frozen) {
            return Err("empty block changed model".into());
        }
        let mut probes = json!({});
        for (i, group) in self.groups.iter().enumerate() {
            // Same-cluster edges + adjacent-cluster edge versus the bridge.
            for (name, ids) in [
                ("local", &group.ids[..3]),
                ("bridge", &group.ids[3..]),
                ("both", &group.ids[..]),
            ] {
                let mut arm = frozen.diagnostic_fork()?;
                let cancelled = arm.diagnostic_block_synapses(ids)?;
                let mut row = self.step(&mut arm)?;
                row["cancelled"] = json!(cancelled);
                probes[format!("{i}_{name}")] = row;
            }
        }
        probes["intact"] = self.step(&mut frozen)?;
        Ok(probes)
    }
}

fn outgoing(model: &Model) -> Result<Value> {
    let contacts = model
        .network()
        .outgoing_synapses(NeuronId(SOURCE))?
        .filter(|e| e.is_enabled())
        .collect::<Vec<_>>();
    let core = contacts
        .iter()
        .filter(|e| (256..512).contains(&e.post().0))
        .count();
    let all = contacts.len();
    let mut motors = Vec::new();
    for edge in contacts {
        if let Some(index) = edge.post().0.checked_sub(512)
            && let Some(key) = model.config().keyboard.keys().get(index as usize)
        {
            motors.push((edge.id().0, edge.post().0, key.qcode()));
        }
    }
    Ok(json!({"all":all,"core":core,"motor":motors}))
}

pub(super) fn run() -> Result<()> {
    if std::env::args_os().len() != 2 {
        return Err("offline replay accepts no other options".into());
    }
    let mut lines = io::stdin().lock().lines();
    let plan: Replay = serde_json::from_str(&lines.next().ok_or("missing replay")??)?;
    let mut live = Model::load_checkpoint(plan.source)?;
    check_settings(&live, &plan.settings)?;
    if live.next_observation_us() != 55_000_001
        || !live.config().development
        || !live.config().learning
    {
        return Err("expected a learning 55 s checkpoint".into());
    }
    let (groups, n) = matched(&live)?;
    output(&json!({"groups":groups.map(|q| q.description(&groups[0])),
        "candidates":n,"framework":option_env!("NERVA_OBSERVER_FRAMEWORK")}))?;
    let mut alternatives = None;
    for i in 0..WINDOWS {
        let input: Input = serde_json::from_str(&lines.next().ok_or("incomplete replay")??)?;
        let frame = Frame::read_ppm(&input.frame)?;
        let mut trial = Window {
            input: &input,
            frame: &frame,
            settings: &plan.settings,
            groups: &groups,
            sensory: None,
        };
        let mut row = json!({});
        if i == LOSS {
            row["outgoing_before"] = outgoing(&live)?;
            let mut paused = live.diagnostic_fork()?;
            paused.diagnostic_pause_development()?;
            let sham = policy(&live, true)?;
            row["sham_initial_equal"] = json!(live.same_replay_state(&sham));
            alternatives = Some((paused, sham, policy(&live, false)?));
        }
        // Keep all four original contacts available after their natural loss.
        // Pausing graph edits leaves synaptic learning and cellular clocks active.
        let reference = if i <= LOSS {
            &live
        } else {
            &alternatives.as_ref().unwrap().0
        };
        row["probe"] = trial.probe(reference)?;
        row["live"] = trial.step(&mut live)?;
        let expected = if i == LOSS {
            (FIRST..FIRST + 4).collect::<Vec<_>>()
        } else {
            vec![]
        };
        if row["live"]["pruned"] != json!(expected) || row["live"]["formed"] != 0 {
            return Err("another graph edit invalidates this comparison".into());
        }
        if let Some((paused, sham, keep)) = &mut alternatives {
            if i == LOSS {
                row["outgoing_after"] = outgoing(&live)?;
            }
            row["paused"] = trial.step(paused)?;
            row["sham"] = trial.step(sham)?;
            row["keep"] = trial.step(keep)?;
            row["sham_equal"] = json!(live.same_replay_state(sham));
        }
        output(&row)?;
    }
    if lines.next().is_some() {
        return Err("unexpected extra observations".into());
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn model() -> Result<Model> {
        let config: Settings = serde_json::from_value(json!({
            "seed":33024,"cells":256,"resolution":16,"coding":"poisson","rgb":false,
            "keyboard":"full","plastic":true,"feedback":true,"fanout":4,
            "architecture":"cortical","distributed":true,"split_desktop_motor":true,
            "hemispheres":{"sizes":[64,64,64,64],"bridges":1,"tissue":{"Clusters":4}},
            "desktop_direction_regulation":true,"desktop_button_regulation":true,
            "visual_exposure":true
        }))?;
        config.build()
    }

    #[test]
    fn original_source_and_controls_are_homologous_at_construction() -> Result<()> {
        let model = model()?;
        let (groups, n) = matched(&model)?;
        let target = groups[0];
        assert_eq!(n, 10);
        assert_eq!(target.ids.map(|s| s.0), [1044, 1045, 1046, 1047]);
        assert_eq!(target.targets, [364, 375, 456, 384]);
        assert_eq!(target.distance(&target), 0.);
        assert!(target.distance(&groups[1]) <= target.distance(&groups[2]));
        assert_ne!(groups[1].source, groups[2].source);
        Ok(())
    }

    #[test]
    fn pausing_graph_changes_preserves_the_original_and_active_learning() -> Result<()> {
        let mut original = model()?;
        original.step(&Frame::new(16, 16, vec![160; 768])?)?;
        let control = original.diagnostic_fork()?;
        let mut paused = original.diagnostic_fork()?;
        paused.diagnostic_pause_development()?;
        let retained = policy(&original, false)?;
        let sham = policy(&original, true)?;
        assert!(original.same_replay_state(&control));
        assert!(paused.plasticity().learning && paused.plasticity().homeostasis);
        assert!(!paused.plasticity().development);
        assert_eq!(retained.plasticity(), original.plasticity());
        assert_eq!(sham.plasticity(), original.plasticity());
        assert_eq!(
            retained.next_observation_us(),
            original.next_observation_us()
        );
        assert!(!retained.same_replay_state(&sham));
        Ok(())
    }
}
