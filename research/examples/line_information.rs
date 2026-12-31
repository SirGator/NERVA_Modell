//! Offline inputs only. Paired probes are discarded before the next observation.
use nerva::{core::Polarity, runtime::ObservationEvent};
use nerva_qemu::{Result, capture::Frame, keyboard::Key};
use nerva_vm::model::{Model, PlasticitySettings, WINDOW_US};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeMap;
use std::hash::{DefaultHasher, Hash, Hasher};
use std::io;
use std::path::PathBuf;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Panel {
    checkpoint: PathBuf,
    donor: Option<PathBuf>,
    // Equalize the camera and its generator on same-age frozen states.
    camera_source: Option<PathBuf>,
    #[serde(default)]
    mute_recurrent_excitation: bool,
    offset: u64,
    feedback: Vec<String>,
    blocked: Option<String>,
    background: Vec<PathBuf>,
    images: Vec<PathBuf>,
    #[serde(default)]
    freeze_background: bool,
    #[serde(default)]
    matched_peer: bool,
    #[serde(default)]
    visual_controls: bool,
    // Optional zero-based pair index. Replay the entire preceding background
    // but instrument only this pair on isolated frozen forks.
    threshold_pair: Option<usize>,
    // Sorted (ID, current weight, recovered donor weight). Frozen visual probes only.
    revival: Option<Vec<(u64, f32, f32)>>,
    // Means of the same contact IDs over the 999 nonzero timing displacements.
    displaced: Option<Vec<(u64, f64)>>,
}

fn key(name: &str) -> Result<Key> {
    Key::ALL
        .iter()
        .copied()
        .find(|k| k.qcode() == name)
        .ok_or("unknown physical channel".into())
}

fn exchanged(input: &Frame) -> Result<Frame> {
    if !input.width().is_multiple_of(16) {
        return Err("unmatched receptor halves".into());
    }
    let mut rgb = input.rgb().to_vec();
    let stride = input.width() * 3;
    for row in rgb.chunks_exact_mut(stride) {
        row.rotate_left(stride / 2);
    }
    Frame::new(input.width(), input.height(), rgb)
}

fn load(path: &PathBuf, freeze_background: bool) -> Result<Model> {
    let m = Model::load_checkpoint(path)?;
    if m.processing_ids().len() != 256
        || m.sensor_config().channels() != 256
        || !m.config().learning
        || (!freeze_background && !m.config().development)
        || !m.config().homeostasis
        || m.diagnostic_learning_rule().three_factor_config().is_some()
        || !m.desktop_direction_regulation_enabled()
        || !m.visual_exposure_enabled()
    {
        return Err("wrong sensory model".into());
    }
    Ok(m)
}

// A same-age A/B comparison has no growth and allows no missing identities.
// This is opt-in. The original, earlier-donor experiment still uses the
// intersection of contacts surviving between ages.
fn matched_peer(m: &Model, donor: &Model) -> bool {
    let a = m.network();
    let b = donor.network();
    let rate = |model: &Model| model.diagnostic_learning_rule().rate_correction_tau_us();
    m.next_observation_us() == donor.next_observation_us()
        && !m.config().development
        && m.config() == donor.config()
        && m.plasticity() == donor.plasticity()
        && m.initial_hemispheres().is_some()
        && m.initial_hemispheres() == donor.initial_hemispheres()
        && m.processing_ids() == donor.processing_ids()
        && m.diagnostic_learning_rule().is_enabled()
        && donor.diagnostic_learning_rule().is_enabled()
        && matches!(
            (rate(m), rate(donor)),
            (None, Some(2_000_000.)) | (Some(2_000_000.), None)
        )
        && a.neuron_count() == b.neuron_count()
        && a.synapse_count() == b.synapse_count()
        && a.neurons().all(|cell| {
            b.neuron(cell.id()).is_some_and(|peer| {
                cell.polarity() == peer.polarity() && cell.position() == peer.position()
            })
        })
        && a.synapses().all(|s| {
            b.synapse(s.id()).is_some_and(|peer| {
                s.pre() == peer.pre()
                    && s.post() == peer.post()
                    && s.is_enabled() == peer.is_enabled()
                    && s.is_plastic() == peer.is_plastic()
                    && s.delay_us() == peer.delay_us()
                    && s.short_term_config() == peer.short_term_config()
            })
        })
}

// Within a target, IDs are sorted. Across targets, order by target neuron ID.
// These are acute controls on a frozen copy, never a normalization during learning.
fn redistribute(weights: &mut [f32], lengths: &[usize], arm: &str) -> Result<()> {
    fn total(w: &[f32]) -> f64 {
        w.iter().map(|&x| f64::from(x)).sum()
    }
    let before = total(weights);
    if lengths.contains(&0) || lengths.iter().sum::<usize>() != weights.len() {
        return Err("invalid visual grouping".into());
    }
    match arm {
        "per_target" | "rotated" => {
            let mut cursor = 0;
            for &n in lengths {
                let w = &mut weights[cursor..cursor + n];
                let sum = total(w);
                if arm == "per_target" {
                    w.fill((sum / n as f64) as f32);
                } else {
                    w.rotate_left(1);
                }
                if (total(w) - sum).abs() > 1e-6 * sum {
                    return Err("changed target budget".into());
                }
                cursor += n;
            }
        }
        "global" if !weights.is_empty() => {
            let mean = before / weights.len() as f64;
            weights.fill(mean as f32);
        }
        "reverse" => weights.reverse(),
        _ => {}
    }
    if (total(weights) - before).abs() > 1e-6 * before {
        return Err("changed donor budget".into());
    }
    Ok(())
}

// Transfer weights only, with the original identity as well as both endpoints.
// Newly formed or removed edges do not participate. Traces belong to the recipient.
fn transplant(m: &mut Model, donor: &Model, arm: &str) -> Result<([usize; 4], usize)> {
    let visual = matches!(
        arm,
        "visual" | "both" | "rotated" | "per_target" | "global" | "reverse"
    );
    let core = matches!(arm, "core" | "both" | "within" | "between");
    let layout = m.initial_hemispheres().ok_or("missing parts")?;
    let members = layout.members(m.processing_ids(), m.config().seed)?;
    let mut group_of = BTreeMap::new();
    for (i, cells) in members.iter().enumerate() {
        for cell in cells {
            group_of.insert(*cell, i);
        }
    }
    let mut edits = BTreeMap::new();
    let mut stats = [0; 4];
    for edge in m.network().synapses().filter(|s| s.is_enabled()) {
        let Some(old) = donor.network().synapse(edge.id()) else {
            continue;
        };
        if !old.is_enabled()
            || old.pre() != edge.pre()
            || old.post() != edge.post()
            || old.delay_us() != edge.delay_us()
            || m.processing_ids().binary_search(&edge.post()).is_err()
        {
            continue;
        }
        let group = if edge.pre().0 < 256 && visual {
            0
        } else if m.processing_ids().binary_search(&edge.pre()).is_ok() && core {
            let same = group_of[&edge.pre()] == group_of[&edge.post()];
            if (arm == "within" && !same) || (arm == "between" && same) {
                continue;
            }
            2
        } else {
            continue;
        };
        stats[group] += 1;
        edits.entry(edge.post()).or_insert_with(Vec::new).push((
            edge.id(),
            old.weight().get(),
            edge.weight().get(),
            group,
        ));
    }
    let mut reassigned = 0;
    for contacts in edits.values_mut() {
        contacts.sort_unstable_by_key(|e| e.0);
    }
    let mut weights: Vec<f32> = edits.values().flatten().map(|e| e.1).collect();
    let lengths: Vec<_> = edits.values().map(Vec::len).collect();
    redistribute(&mut weights, &lengths, arm)?;
    let mut remaining = weights.as_slice();
    for contacts in edits.values() {
        let (donor_weights, rest) = remaining.split_at(contacts.len());
        remaining = rest;
        let donor_weights = donor_weights.iter().copied();
        for (&(id, old, current, group), weight) in contacts.iter().zip(donor_weights) {
            reassigned += usize::from(weight != old);
            if weight != current {
                m.diagnostic_synapse_weight(id, weight)?;
                stats[group + 1] += 1;
            }
        }
    }
    if visual && stats[0] != 1024 {
        return Err("incomplete visual transfer".into());
    }
    Ok((stats, reassigned))
}

fn check_cohort(rows: &[(u64, f32, f32)]) -> Result<()> {
    if rows.is_empty()
        || rows.windows(2).any(|p| p[0].0 >= p[1].0)
        || rows
            .iter()
            .any(|&(_, w, donor)| !(0.0..=2.0).contains(&donor) || (w != 0. && w != donor))
    {
        return Err("invalid visual cohort".into());
    }
    Ok(())
}

fn alignment_profiles(rows: &[(u64, f32, f32)], displaced: &[(u64, f64)]) -> Result<[Vec<f32>; 3]> {
    check_cohort(rows)?;
    if rows.len() != displaced.len()
        || rows
            .iter()
            .zip(displaced)
            .any(|(&(id, w, recovered), &(other, mean))| {
                id != other || w != recovered || w <= 0. || !(0.0..=2.0).contains(&mean)
            })
    {
        return Err("unmatched shifted weights".into());
    }
    let mass = rows.iter().map(|r| f64::from(r.1)).sum::<f64>();
    let other = displaced.iter().map(|r| r.1).sum::<f64>();
    if other <= 0. {
        return Err("zero displaced mass".into());
    }
    let raw = displaced.iter().map(|r| r.1 as f32).collect();
    let scaled: Vec<_> = displaced
        .iter()
        .map(|r| (r.1 * mass / other) as f32)
        .collect();
    let flat = vec![(mass / rows.len() as f64) as f32; rows.len()];
    for weights in [&scaled, &flat] {
        let total = weights.iter().map(|&v| f64::from(v)).sum::<f64>();
        if (total - mass).abs() > 1e-6 * mass || weights.iter().any(|&v| v > 2.) {
            return Err("unmatched activation budget".into());
        }
    }
    Ok([raw, scaled, flat])
}

fn set_cohort(
    m: &mut Model,
    rows: &[(u64, f32, f32)],
    arm: &str,
    profiles: Option<&[Vec<f32>; 3]>,
) -> Result<([usize; 4], usize)> {
    let mut changed = 0;
    for (i, &(id, current, recovered)) in rows.iter().enumerate() {
        let id = nerva::core::SynapseId(id);
        let edge = m.network().synapse(id).ok_or("missing visual contact")?;
        if edge.pre().0 >= 256
            || !(256..512).contains(&edge.post().0)
            || !edge.is_enabled()
            || !edge.is_plastic()
            || edge.weight().get() != current
        {
            return Err("wrong visual contact or weight".into());
        }
        let w = match arm {
            "mute" => 0.,
            "restore" => recovered,
            "permute" => rows[rows.len() - 1 - i].2,
            "displaced" => profiles.ok_or("no shift profile")?[0][i],
            "scaled" => profiles.ok_or("no shift profile")?[1][i],
            "flat" => profiles.ok_or("no shift profile")?[2][i],
            _ => return Err("unknown intervention".into()),
        };
        if current != w {
            m.diagnostic_synapse_weight(id, w)?;
            changed += 1;
        }
    }
    Ok(([rows.len(), changed, 0, 0], 0))
}

type Arrivals = Vec<(u64, u64, u32)>;
fn record(
    m: &mut Model,
    frame: &Frame,
    expected: &mut Option<Arrivals>,
    audit: bool,
) -> Result<Value> {
    let mut inputs = Vec::new();
    let mut integrated = Vec::new();
    let mut spikes = Vec::new();
    if audit {
        m.set_dynamics_auditing(true);
    }
    let mut visual = vec![0u32; 256];
    let mut arrivals = Vec::new();
    let start = m.next_observation_us();
    let step = m.step_observed(frame, WINDOW_US, |event| {
        if audit {
            match event {
                ObservationEvent::SynapticArrival {
                    time,
                    synapse_id,
                    source,
                    target,
                    amplitude,
                } if (256..512).contains(&target.0) => {
                    inputs.push((time.0, target.0, source.0, synapse_id.0, *amplitude));
                }
                ObservationEvent::NeuronIntegrated {
                    time,
                    target,
                    potential_before,
                    potential_after,
                    threshold,
                    refractory_until,
                    summed_input,
                    spiked,
                    ..
                } if (256..512).contains(&target.0) => {
                    integrated.push((
                        time.0,
                        target.0,
                        *potential_before,
                        *summed_input,
                        *threshold,
                        refractory_until.0,
                        *potential_after,
                        *spiked,
                    ));
                }
                ObservationEvent::SpikeEmitted(s) if (256..512).contains(&s.neuron_id.0) => {
                    spikes.push((s.time.0, s.neuron_id.0));
                }
                _ => {}
            }
        }
        if let ObservationEvent::ExternalInput {
            time,
            target,
            amplitude,
        } = event
            && target.0 < 256
        {
            arrivals.push((time.0, target.0, amplitude.to_bits()));
        }
        if let ObservationEvent::SpikeEmitted(spike) = event
            && spike.neuron_id.0 < 256
        {
            visual[spike.neuron_id.0 as usize] += 1;
        }
    })?;
    if !m.plasticity().homeostasis && step.homeostasis_changes != 0 {
        return Err("homeostasis during a frozen observation".into());
    }
    if let Some(other) = expected {
        if arrivals != *other {
            return Err("different external visual events across conditions".into());
        }
    } else {
        *expected = Some(arrivals);
    }
    let keys = m.config().keyboard.keys();
    let motor: Vec<_> = keys
        .iter()
        .map(|k| step.motor_counts[k.channel() as usize])
        .collect();
    let proposed: Vec<_> = m.desktop_keys().iter().map(|k| k.qcode()).collect();
    let mut row = json!({"visual":visual,"core":step.core_counts,"motor":motor,"keys":proposed,
        "end":step.end_us,"pulses":step.sensory_spikes,"arrivals":expected.as_ref().unwrap().len(), "last_input_us":expected.as_ref().unwrap().iter().map(|(t,_,_)|t-start).max(),
        "changes":step.weight_changes,"formed":step.formed.len(),"removed":step.pruned.len(),
        "copies":step.action_copy_arrivals});
    if audit {
        let edges: Vec<_> = m
            .network()
            .synapses()
            .filter(|s| s.pre().0 < 256 && s.is_enabled() && (256..512).contains(&s.post().0))
            .map(|s| {
                (
                    s.id().0,
                    s.pre().0,
                    s.post().0,
                    s.delay_us(),
                    s.weight().get(),
                )
            })
            .collect();
        row["audit"] = json!({"start":start,"integrated":integrated,"inputs":inputs,"spikes":spikes,"edges":edges});
    }
    Ok(row)
}

fn main() -> Result<()> {
    let plan: Panel = serde_json::from_reader(io::stdin().lock())?;
    if plan.background.len() != 2 * plan.images.len() || plan.images.is_empty() {
        return Err("each probe needs two background inputs".into());
    }
    if let Some(rows) = &plan.revival {
        if !plan.freeze_background || plan.donor.is_some() || plan.threshold_pair.is_some() {
            return Err("cohort probe requires frozen copies and no other intervention".into());
        }
        check_cohort(rows)?;
    }
    let profiles = plan
        .displaced
        .as_ref()
        .map(|d| alignment_profiles(plan.revival.as_deref().ok_or("no contact group")?, d))
        .transpose()?;
    if let Some(i) = plan.threshold_pair
        && (!plan.visual_controls || i >= plan.images.len())
    {
        return Err("threshold audit requires a valid visual control pair".into());
    }
    if plan.visual_controls && !plan.matched_peer {
        return Err("visual controls require a matched peer".into());
    }
    if plan.matched_peer && (!plan.freeze_background || plan.donor.is_none()) {
        return Err("matched peer requires a donor and frozen background".into());
    }
    let mut active = load(&plan.checkpoint, plan.freeze_background)?;
    let donor = plan
        .donor
        .as_ref()
        .map(|path| load(path, plan.matched_peer))
        .transpose()?;
    if active.next_observation_us() != plan.offset * WINDOW_US + 1
        || donor.as_ref().is_some_and(|d| {
            if plan.matched_peer {
                !matched_peer(&active, d)
            } else {
                d.config().seed != active.config().seed
                    || d.next_observation_us() >= active.next_observation_us()
            }
        })
    {
        return Err("mismatched source or donor".into());
    }
    if plan.freeze_background {
        active.freeze()?;
    }
    if let Some(path) = &plan.camera_source {
        if !plan.freeze_background || plan.donor.is_some() || plan.revival.is_some() {
            return Err("camera transfer requires only frozen copies".into());
        }
        let mut source = load(path, true)?;
        source.freeze()?;
        active.diagnostic_copy_camera_from(&source)?;
    }
    let blocked_recurrent = if plan.mute_recurrent_excitation {
        if plan.camera_source.is_none() {
            return Err("recurrent block requires the matched frozen camera probe".into());
        }
        let network = active.network();
        let edges: Vec<_> = network
            .synapses()
            .filter(|s| {
                s.is_enabled()
                    && (256..512).contains(&s.pre().0)
                    && (256..512).contains(&s.post().0)
                    && network
                        .neuron(s.pre())
                        .is_some_and(|cell| cell.polarity() == Polarity::Excitatory)
            })
            .map(|s| s.id())
            .collect();
        if edges.is_empty() {
            return Err("no enabled excitatory core contacts to block".into());
        }
        active.diagnostic_block_synapses(&edges)?;
        edges.len()
    } else {
        0
    };
    let mut fixed = active.diagnostic_fork()?;
    fixed.set_plasticity(PlasticitySettings {
        learning: false,
        ..active.plasticity()
    })?;
    let feedback = plan
        .feedback
        .iter()
        .map(|s| key(s))
        .collect::<Result<Vec<_>>>()?;
    let blank = Frame::new(16, 16, vec![0; 16 * 16 * 3])?;
    let layout: Vec<_> = active
        .config()
        .keyboard
        .keys()
        .iter()
        .map(|k| k.qcode())
        .collect();
    let mut output = Vec::new();
    let mut visual_signature = DefaultHasher::new();
    for (i, pair) in plan.background.as_chunks::<2>().0.iter().enumerate() {
        let mut history = Vec::new();
        for (j, path) in pair.iter().enumerate() {
            let frame = Frame::read_ppm(path)?;
            let mut reference = None;
            let mut counts = [0usize; 2];
            for (k, m) in [&mut active, &mut fixed].into_iter().enumerate() {
                if i == 0 && j == 0 {
                    m.record_executed_keys(&feedback)?;
                    if let Some(code) = &plan.blocked {
                        m.record_desktop_direction_limit(key(code)?)?;
                    }
                } else {
                    m.record_executed_keys(&[])?;
                }
                let r = record(m, &frame, &mut reference, false)?;
                counts[k] = r["changes"].as_u64().unwrap() as usize;
                if plan.freeze_background
                    && (counts[k] != 0 || r["formed"] != 0 || r["removed"] != 0)
                {
                    return Err("plasticity during a frozen background".into());
                }
            }
            if counts[1] != 0 {
                return Err("disabled weight learning changed weights".into());
            }
            history.push(counts[0]);
        }
        if plan.threshold_pair.is_some_and(|selected| selected != i) {
            continue;
        }
        let image = Frame::read_ppm(&plan.images[i])?;
        let mut responses = Vec::new();
        for cue in [image.clone(), exchanged(&image)?] {
            let mut reference: [Option<Arrivals>; 5] = Default::default();
            let mut answers = json!({});
            let conditions: &[&str] = if profiles.is_some() {
                &["active", "restore", "displaced", "scaled", "flat"]
            } else if plan.revival.is_some() {
                &["active", "mute", "restore", "permute"]
            } else if plan.threshold_pair.is_some() {
                &["visual", "per_target", "global"]
            } else if plan.visual_controls {
                &[
                    "active",
                    "off",
                    "visual",
                    "rotated",
                    "per_target",
                    "global",
                    "reverse",
                ]
            } else {
                &[
                    "active", "off", "visual", "core", "both", "rotated", "within", "between",
                ]
            };
            for &condition in conditions {
                let transfer = !matches!(condition, "active" | "off");
                if transfer && donor.is_none() && plan.revival.is_none() {
                    continue;
                }
                let mut m = if condition == "off" { &fixed } else { &active }.diagnostic_fork()?;
                m.freeze()?;
                let (edits, reassigned) = if transfer {
                    if let Some(rows) = &plan.revival {
                        set_cohort(&mut m, rows, condition, profiles.as_ref())?
                    } else {
                        transplant(&mut m, donor.as_ref().unwrap(), condition)?
                    }
                } else {
                    ([0; 4], 0)
                };
                let mut rows = Vec::new();
                for (lag, events) in reference.iter_mut().enumerate() {
                    m.record_executed_keys(&[])?;
                    let audit = plan.threshold_pair.is_some();
                    let row = record(&mut m, if lag == 0 { &cue } else { &blank }, events, audit)?;
                    if row["changes"] != 0
                        || row["formed"] != 0
                        || row["removed"] != 0
                        || row["copies"] != 0
                        // At the window boundary the sensor may still deliver a queued
                        // event at the old rate. Preserve it and report the affected pairs.
                        || (lag > 1 && (row["pulses"] != 0 || row["arrivals"]!=0))
                    {
                        return Err(format!("invalid probe at pair {i} lag {lag}: changes {}, formed {}, removed {}, copies {}, pulses {}, arrivals {}", row["changes"],row["formed"],row["removed"],row["copies"],row["pulses"],row["arrivals"]).into());
                    }
                    rows.push(row);
                    if audit || plan.revival.is_some() {
                        break;
                    }
                }
                answers[condition] =
                    json!({"transfer":edits,"reassigned":reassigned,"windows":rows});
            }
            if plan.camera_source.is_some() {
                reference.hash(&mut visual_signature);
            }
            responses.push(answers);
        }
        output.push(json!({"history":history,"responses":responses}));
        if plan.threshold_pair.is_some() {
            break;
        }
    }
    let mut result = json!({
        "framework":option_env!("NERVA_OBSERVER_FRAMEWORK"), "layout":layout, "pairs":output,
    });
    if plan.camera_source.is_some() {
        result["visual_signature"] = json!(visual_signature.finish());
        result["blocked_recurrent"] = json!(blocked_recurrent);
    }
    println!("{result}");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn redistribution_keeps_the_declared_budget() -> Result<()> {
        for (arm, expected) in [
            ("visual", [0., 1., 2., 2.]),
            ("rotated", [1., 0., 2., 2.]),
            ("reverse", [2., 2., 1., 0.]),
            ("per_target", [0.5, 0.5, 2., 2.]),
            ("global", [1.25; 4]),
        ] {
            let mut w = [0., 1., 2., 2.];
            redistribute(&mut w, &[2, 2], arm)?;
            assert_eq!(w, expected);
        }
        assert!(redistribute(&mut [1., 2.], &[1, 0, 1], "per_target").is_err());
        Ok(())
    }

    #[test]
    fn cohort_requires_unique_ordered_ids_and_the_expected_amounts() {
        assert!(check_cohort(&[(9, 0., 0.1), (12, 0.2, 0.2)]).is_ok());
        assert!(check_cohort(&[(9, 0., 0.1), (9, 0., 0.1)]).is_err());
        assert!(check_cohort(&[(9, 0.2, 0.1)]).is_err());
        assert!(check_cohort(&[(9, 0., f32::NAN)]).is_err());
        assert!(check_cohort(&[]).is_err());
    }

    #[test]
    fn displaced_profiles_keep_ids_and_scale_only_the_total() -> Result<()> {
        let rows = [(0, 0.5, 0.5), (1, 1.5, 1.5)];
        let [raw, scaled, flat] = alignment_profiles(&rows, &[(0, 0.75), (1, 0.25)])?;
        assert_eq!(raw, [0.75, 0.25]);
        assert_eq!(scaled, [1.5, 0.5]);
        assert_eq!(flat, [1., 1.]);
        assert!(alignment_profiles(&rows, &[(1, 0.75), (0, 0.25)]).is_err());
        assert!(alignment_profiles(&rows, &[(0, 0.), (1, 0.)]).is_err());
        Ok(())
    }

    #[test]
    fn halves_swap_in_place_per_row() -> Result<()> {
        let f = Frame::new(16, 2, (0..96).collect())?;
        let g = exchanged(&f)?;
        assert_eq!(&g.rgb()[..24], &f.rgb()[24..48]);
        assert_eq!(&g.rgb()[48..72], &f.rgb()[72..96]);
        assert_eq!(f, exchanged(&g)?);
        assert!(exchanged(&Frame::new(15, 1, vec![0; 45])?).is_err());
        Ok(())
    }

    #[test]
    fn background_freeze_requires_explicit_request() -> Result<()> {
        let mut plan =
            json!({"checkpoint":"m","offset":0,"feedback":[],"background":[],"images":[]});
        assert!(!serde_json::from_value::<Panel>(plan.clone())?.freeze_background);
        plan["freeze_background"] = json!(true);
        assert!(serde_json::from_value::<Panel>(plan)?.freeze_background);
        Ok(())
    }
}
