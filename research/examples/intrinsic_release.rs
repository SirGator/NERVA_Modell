//! Cross acute receptor release and fixed-weight developmental history on frozen forks.
//! Independent cue forks preserve queued events. Only the backgrounds advance the histories.
use nerva::core::{ShortTermConfig, SimTime};
use nerva::runtime::ObservationEvent;
use nerva_qemu::{Result, capture::Frame, keyboard::Key};
use nerva_vm::model::{Model, WINDOW_US, audit::AuditOptions};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeMap;
use std::io;
use std::path::PathBuf;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    checkpoints: [PathBuf; 2],
    offset: u64,
    feedback: Vec<String>,
    blocked: Option<String>,
    background: Vec<PathBuf>,
    // Each slot has one or two independently probed images. No labels.
    images: Vec<Vec<PathBuf>>,
}

const PROFILE: ShortTermConfig = ShortTermConfig {
    utilization: 0.9,
    facilitation_increment: 0.,
    recovery_tau_us: 8_000.,
    facilitation_tau_us: 8_000.,
};

fn key(code: &str) -> Result<Key> {
    Key::ALL
        .iter()
        .copied()
        .find(|k| k.qcode() == code)
        .ok_or("unknown physical feedback".into())
}

fn exchanged(input: &Frame) -> Result<Frame> {
    if !input.width().is_multiple_of(16) {
        return Err("unmatched receptor halves".into());
    }
    let mut rgb = input.rgb().to_vec();
    for row in rgb.chunks_exact_mut(input.width() * 3) {
        row.rotate_left(row.len() / 2);
    }
    Frame::new(input.width(), input.height(), rgb)
}

type Delays = BTreeMap<u64, u64>;
fn matched(c: &Model, p: &Model, offset: u64) -> Result<Delays> {
    if c.config() != p.config()
        || !c.config().learning
        || !c.config().homeostasis
        || c.config().development
        || c.sensor_config() != p.sensor_config()
        || c.sensor_config().channels() != 256
        || c.processing_ids() != p.processing_ids()
        || c.initial_hemispheres().is_none()
        || c.initial_hemispheres() != p.initial_hemispheres()
        || [c, p].iter().any(|m| {
            m.next_observation_us() != offset * WINDOW_US + 1
                || m.diagnostic_learning_rule().is_enabled()
                || !m.visual_exposure_enabled()
                || !m.processing_ids().iter().map(|n| n.0).eq(256..512)
        })
        || c.network().neuron_count() != p.network().neuron_count()
        || c.network().synapse_count() != p.network().synapse_count()
    {
        return Err("unmatched or non-control checkpoints".into());
    }
    let mut delays = Delays::new();
    for s in c.network().synapses() {
        let t = p.network().synapse(s.id()).ok_or("missing contact")?;
        let visual = s.pre().0 < 256;
        if s.pre() != t.pre()
            || s.post() != t.post()
            || s.weight() != t.weight()
            || s.is_plastic() != t.is_plastic()
            || s.is_enabled() != t.is_enabled()
            || s.delay_us() != t.delay_us()
            || t.short_term_config().is_some()
            || s.short_term_config() != visual.then_some(PROFILE)
        {
            return Err("unexpected contact, weight or release profile".into());
        }
        if visual {
            if !s.is_enabled() || !(256..512).contains(&s.post().0) {
                return Err("unmatched projection".into());
            }
            delays.insert(s.id().0, s.delay_us());
        }
    }
    if delays.len() != 1024 {
        return Err("wrong contact count".into());
    }
    Ok(delays)
}

fn switch(m: &mut Model, enabled: bool) -> Result<()> {
    if m.diagnostic_visual_release(enabled.then_some(PROFILE))? != 1024
        || m.network()
            .synapses()
            .filter(|s| s.pre().0 < 256)
            .any(|s| match s.short_term() {
                None => enabled,
                Some((cfg, x)) => {
                    !enabled
                        || cfg != PROFILE
                        || x.updated_at.is_some()
                        || x.resources != 1.
                        || x.utilization != PROFILE.utilization
                }
            })
    {
        return Err("unmatched initial release resources".into());
    }
    Ok(())
}

#[derive(Default, PartialEq)]
struct Raster {
    rates: Vec<(u64, u32)>,
    pulses: Vec<(u64, u64, u32)>,
    events: Vec<(u64, u64, u32)>,
    visual: Vec<(u64, u64)>,
    contacts: Vec<(u64, u64)>,
}

struct Response {
    core: Vec<usize>,
    new: Vec<u32>,
    queued: Vec<u32>,
}

fn step(
    m: &mut Model,
    image: &Frame,
    delays: &Delays,
    raster: &mut Option<Raster>,
) -> Result<Response> {
    let start = m.next_observation_us();
    let mut current = Raster::default();
    let mut new = Vec::new();
    let mut queued = Vec::new();
    m.enable_audit(AuditOptions {
        raw_events: false,
        input_spikes: true,
    });
    let row = m.step_observed(image, WINDOW_US, |event| match event {
        ObservationEvent::ExternalInput {
            time,
            target,
            amplitude,
        } => current.events.push((time.0, target.0, amplitude.to_bits())),
        ObservationEvent::SpikeEmitted(s) if s.neuron_id.0 < 256 => {
            current.visual.push((s.time.0, s.neuron_id.0))
        }
        ObservationEvent::SynapticArrival {
            time,
            source,
            synapse_id,
            amplitude,
            ..
        } if source.0 < 256 => {
            current.contacts.push((time.0, synapse_id.0));
            let out = if time.0 - start < delays[&synapse_id.0] {
                &mut queued
            } else {
                &mut new
            };
            out.push(amplitude.to_bits());
        }
        _ => {}
    })?;
    let audit = m.take_audit().ok_or("missing input audit")?;
    current.rates = audit
        .input_rates
        .iter()
        .map(|r| (r.channel, r.rate_hz.to_bits()))
        .collect();
    current.pulses = audit
        .input_spikes
        .iter()
        .map(|s| (s.at.0, s.channel.0, s.amplitude.to_bits()))
        .collect();
    if row.weight_changes != 0
        || row.homeostasis_changes != 0
        || !row.formed.is_empty()
        || !row.pruned.is_empty()
        || current.rates.len() != 256
        || current.pulses.len() != row.sensory_spikes
        || row.end_us != start + WINDOW_US - 1
        || row.core_counts.len() != 256
    {
        return Err("incomplete or plastic observation".into());
    }
    if let Some(first) = raster {
        if current != *first {
            return Err("camera or receptor raster changed".into());
        }
    } else {
        *raster = Some(current);
    }
    Ok(Response {
        core: row.core_counts,
        new,
        queued,
    })
}

fn probe(histories: &[[Model; 3]], image: &Frame, delays: &Delays) -> Result<Value> {
    let mut raster = None;
    let mut rows = json!({});
    let mut gains = BTreeMap::new();
    let mut tails = BTreeMap::new();
    for (history, models) in ["C", "Cplain"].into_iter().zip(histories) {
        for (name, index, enabled, group) in [
            (
                "native",
                0,
                None,
                if history == "C" { "native" } else { "off" },
            ),
            ("on", 0, Some(true), "fresh"),
            ("off", 0, Some(false), "off"),
            ("warm_on", 1, None, "warm"),
            ("warm_off", 2, None, "off"),
        ] {
            let mut m = models[index].diagnostic_fork()?;
            if let Some(value) = enabled {
                switch(&mut m, value)?;
            }
            let gain_sum: f64 = m
                .network()
                .synapses()
                .filter(|s| s.pre().0 < 256)
                .map(|s| {
                    s.predicted_release_gain(SimTime(m.next_observation_us()))
                        .map(f64::from)
                })
                .collect::<std::result::Result<Vec<_>, _>>()?
                .iter()
                .sum();
            m.record_executed_keys(&[])?;
            let r = step(&mut m, image, delays, &mut raster)?;
            // Within a history acute switches must preserve previously scheduled inputs.
            // With a common profile throughout the background, compare across histories.
            let tail = if index == 0 { history } else { name };
            if let Some(old) = tails.insert(tail, r.queued)
                && old != tails[tail]
            {
                return Err("different in-flight events at matched prior release".into());
            }
            let magnitude: f64 = r.new.iter().map(|&x| f64::from(f32::from_bits(x))).sum();
            if let Some(prev) = gains.insert(group, r.new)
                && prev != gains[group]
            {
                return Err("new visual amplitudes differ at matched release".into());
            }
            rows[history][name] = json!({"core":r.core,"gain":gain_sum/1024.,"drive":magnitude});
        }
        if history == "Cplain"
            && (rows[history]["native"] != rows[history]["off"]
                || rows[history]["native"] != rows[history]["warm_off"])
        {
            return Err("neutral intervention changed response".into());
        }
    }
    let r = raster.unwrap();
    let mut visual = vec![0u32; 256];
    for (_, id) in r.visual {
        visual[id as usize] += 1;
    }
    let fresh = &gains["fresh"];
    let off = &gains["off"];
    let differences = |x: &[u32], y: &[u32]| x.iter().zip(y).filter(|(a, b)| a != b).count();
    let reset_changes =
        differences(&gains["native"], &gains["warm"]) + differences(&tails["C"], &tails["warm_on"]);
    Ok(
        json!({"rows":rows,"visual":visual,"arrivals":off.len(),"pending":r.contacts.len()-off.len(),
        "changed":differences(fresh,off),"pending_changed":differences(&tails["C"], &tails["Cplain"]),
        "reset_changes": reset_changes}),
    )
}

#[test]
fn fresh_release_and_recovery() -> Result<()> {
    let mut state = nerva::core::ShortTermState::new(PROFILE)?;
    let first = state.release(PROFILE, SimTime(1))?;
    assert_eq!(first, 0.9);
    let next = state.release(PROFILE, SimTime(8001))?;
    let expected = first * (1. - first * (-1.0f32).exp());
    assert!((next - expected).abs() < 1e-6);
    assert_eq!(state.release(PROFILE, SimTime(800001))?, first);
    Ok(())
}

fn main() -> Result<()> {
    let plan: Plan = serde_json::from_reader(io::stdin().lock())?;
    if plan.background.len() != 96
        || plan.images.len() != 48
        || plan.images.iter().any(|s| !(1..=2).contains(&s.len()))
    {
        return Err("unmatched image slots".into());
    }
    let c = Model::load_checkpoint(&plan.checkpoints[0])?;
    let p = Model::load_checkpoint(&plan.checkpoints[1])?;
    let delays = matched(&c, &p, plan.offset)?;
    let mut histories = Vec::new();
    for mut source in [c, p] {
        source.freeze()?;
        let mut on = source.diagnostic_fork()?;
        let mut off = source.diagnostic_fork()?;
        switch(&mut on, true)?;
        switch(&mut off, false)?;
        histories.push([source, on, off]);
    }
    if !histories[1][0].same_replay_state(&histories[1][2]) {
        return Err("off sham changed Cplain".into());
    }
    let feedback = plan
        .feedback
        .iter()
        .map(|s| key(s))
        .collect::<Result<Vec<_>>>()?;
    let mut slots = Vec::new();
    for (i, images) in plan.images.iter().enumerate() {
        for j in 2 * i..2 * i + 2 {
            let frame = Frame::read_ppm(&plan.background[j])?;
            let mut raster = None;
            for m in histories.iter_mut().flatten() {
                m.record_executed_keys(if j == 0 { &feedback } else { &[] })?;
                if j == 0
                    && let Some(s) = &plan.blocked
                {
                    m.record_desktop_direction_limit(key(s)?)?;
                }
                step(m, &frame, &delays, &mut raster)?;
            }
        }
        let a = histories[0][1].network();
        let b = histories[1][1].network();
        if a.synapses().filter(|s| s.pre().0 < 256).any(|s| {
            b.synapse(s.id())
                .is_none_or(|t| t.short_term() != s.short_term())
        }) {
            return Err("different conditioned release traces".into());
        }
        let mut slot = Vec::new();
        for path in images {
            let frame = Frame::read_ppm(path)?;
            slot.push([
                probe(&histories, &frame, &delays)?,
                probe(&histories, &exchanged(&frame)?, &delays)?,
            ]);
        }
        slots.push(slot);
    }
    println!(
        "{}",
        json!({"framework":env!("NERVA_OBSERVER_FRAMEWORK"),"offset":plan.offset,
        "contacts":delays.len(),"profile":PROFILE,"slots":slots})
    );
    Ok(())
}
