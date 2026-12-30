//! Learning a repeated contrast field before compressing the visual electrodes.
//! Only signed RGB changes, physical dimensions and exposure order enter here.
mod alignment;
mod contrast;
#[path = "../generalization/electrodes.rs"]
mod electrodes;
mod graph;
#[allow(dead_code)]
#[path = "../generalization/retina.rs"]
mod legacy;
mod regions;
mod spatial;
mod support;
#[cfg(test)]
mod tests;

use crate::{
    Result,
    engine::{Brain, WINDOW, connect},
    state::Files,
};
use nerva::{
    core::{NeuronId, SimTime, SynapseId},
    primitives::Weight,
    runtime::ObservationEvent,
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::{BTreeMap, BTreeSet};

type Image = Vec<(usize, [i16; 3])>;
const BANK: usize = 8;
const FIRST: usize = 2;
const RESIDUAL: usize = 6;
const IMAGE: u64 = 301;
const INITIAL: f32 = 0.0001;
const TAG: [u8; 8] = *b"NERVA-FG";

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
enum Return {
    Subtract,
    Add,
    Cut,
}

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Onset {
    minimum: u16,
    both: bool,
}

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Spread {
    strength: f32,
    probe: f32,
    delay: u64,
}

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Settings {
    /// Affinity for the prediction at the same position.
    direct: f32,
    /// Strength of each contact from the surrounding eight cells per polarity.
    neighbor: f32,
    /// Receptor threshold for recruiting a predictor in units of pixel contrast.
    threshold: u16,
    /// Initial coincidence potentiation. No learning at zero.
    rate: f32,
    feedback: Return,
    #[serde(skip_serializing_if = "Option::is_none")]
    onset: Option<Onset>,
    #[serde(skip_serializing_if = "Option::is_none")]
    spread: Option<Spread>,
    #[serde(skip_serializing_if = "Option::is_none")]
    alignment: Option<alignment::Settings>,
    /// Require nearby activity before learned motion can recruit a predictor.
    #[serde(skip_serializing_if = "Option::is_none")]
    regions: Option<regions::Settings>,
    /// Optional fixed measurements of the same signed residual spikes.
    #[serde(skip_serializing_if = "Option::is_none")]
    spatial: Option<spatial::Layout>,
    #[serde(skip_serializing_if = "Option::is_none")]
    support: Option<support::Settings>,
    /// Also project the same final spikes onto the original local electrodes.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    secondary_local: bool,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Study {
    width: usize,
    height: usize,
    settings: Settings,
    exposure: Vec<Image>,
    tests: Vec<Image>,
}

struct Field {
    width: usize,
    height: usize,
    pixels: Vec<usize>,
    offsets: BTreeMap<usize, usize>,
    edge: BTreeSet<usize>,
    regions: Option<regions::Map>,
}

#[derive(Debug)]
struct EdgeReached;

impl std::fmt::Display for EdgeReached {
    fn fmt(&self, out: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        out.write_str("predictor spike reaches the edge of the sparse field")
    }
}

impl std::error::Error for EdgeReached {}

fn neighbors(a: usize, w: usize, h: usize) -> impl Iterator<Item = usize> {
    let (x, y) = (a % w, a / w);
    (y.saturating_sub(1)..=(y + 1).min(h - 1)).flat_map(move |b| {
        (x.saturating_sub(1)..=(x + 1).min(w - 1)).filter_map(move |c| {
            let k = b * w + c;
            (k != a).then_some(k)
        })
    })
}

impl Field {
    fn signed_inputs(&self) -> usize {
        FIRST + self.pixels.len() * BANK
    }

    fn new(job: &Study, memory: &[(usize, [f32; 2])], margin: usize) -> Result<Self> {
        let (width, height) = (job.width, job.height);
        let area = width.checked_mul(height).ok_or("oversized plane")?;
        if area == 0
            || area > 16_777_216
            || !(0.0..=1.6).contains(&job.settings.direct)
            || !(0.0..=1.0).contains(&job.settings.neighbor)
            || !(0.0..=1.0).contains(&job.settings.rate)
            || !(1..=255).contains(&job.settings.threshold)
            || job.settings.onset.as_ref().is_some_and(|c| c.minimum == 0)
            || job
                .settings
                .regions
                .is_some_and(|s| !s.valid() || job.settings.alignment.is_none())
            || job.settings.support.as_ref().is_some_and(|s| {
                !s.valid() || (s.focus.is_some() && job.settings.alignment.is_none())
            })
            || job
                .settings
                .alignment
                .as_ref()
                .is_some_and(|a| job.settings.spread.is_none() || !(0.0..=1.6).contains(&a.veto))
            || job.settings.spread.as_ref().is_some_and(|s| {
                !(0.0..=0.06).contains(&s.strength)
                    || !(0.0..=0.06).contains(&s.probe)
                    || !(10..=1200).contains(&s.delay)
                    || job.settings.neighbor != 0.
                    || job.settings.onset.is_none()
                    || !(0.5..=0.8).contains(&job.settings.direct)
            })
        {
            return Err("invalid contrast study".into());
        }
        // For one step a single halo suffices. For recurrent propagation
        // additionally verify that no spike could reach any omitted cell.
        let mut active = BTreeSet::new();
        for &(pixel, weights) in memory {
            if pixel >= area
                || !active.insert(pixel)
                || !weights.iter().all(|w| (INITIAL..=1.).contains(w))
            {
                return Err("invalid or duplicate prediction weight".into());
            }
        }
        for row in job.exposure.iter().chain(&job.tests) {
            let mut ids = BTreeSet::new();
            for &(p, delta) in row {
                if p >= area
                    || !ids.insert(p)
                    || delta == [0; 3]
                    || delta.iter().any(|d| !(-255..=255).contains(d))
                {
                    return Err("invalid or duplicate pixel change".into());
                }
                active.insert(p);
            }
        }
        let mut field = active.clone();
        for _ in 0..margin {
            let mut next = BTreeSet::new();
            for &p in &active {
                for other in neighbors(p, width, height) {
                    if field.insert(other) {
                        next.insert(other);
                    }
                }
            }
            active = next;
            if active.is_empty() {
                break;
            }
        }
        let pixels: Vec<_> = field.into_iter().collect();
        let edge = if job.settings.spread.is_some() {
            let present: BTreeSet<_> = pixels.iter().copied().collect();
            pixels
                .iter()
                .enumerate()
                .filter_map(|(i, &pixel)| {
                    neighbors(pixel, width, height)
                        .any(|p| !present.contains(&p))
                        .then_some(i)
                })
                .collect()
        } else {
            BTreeSet::new()
        };
        let offsets = pixels
            .iter()
            .enumerate()
            .map(|(i, &p)| (p, FIRST + i * BANK))
            .collect();
        Ok(Self {
            width,
            height,
            regions: job.settings.regions.map(|s| s.map(&pixels, width)),
            pixels,
            offsets,
            edge,
        })
    }

    fn residuals(&self, events: &[(usize, u64)]) -> Result<Vec<i32>> {
        let mut signal = Vec::new();
        for &(cell, t) in events {
            if cell < FIRST || cell >= self.signed_inputs() {
                continue;
            }
            if (cell - FIRST) % BANK < 2 && self.edge.contains(&((cell - FIRST) / BANK)) {
                return Err(EdgeReached.into());
            }
            if (cell - FIRST) % BANK < RESIDUAL {
                continue;
            }
            if t != IMAGE {
                return Err("late residual after the common inhibitory pulse".into());
            }
            let p = self.pixels[(cell - FIRST) / BANK];
            if signal
                .last()
                .is_some_and(|v: &i32| v.unsigned_abs() as usize == p + 1)
            {
                return Err("conflicting signs at a receptor".into());
            }
            let sign = if (cell - FIRST) % BANK == RESIDUAL {
                1
            } else {
                -1
            };
            // Store a one-based signed address to distinguish both signs at zero.
            signal.push((p as i32 + 1) * sign);
        }
        Ok(signal)
    }

    fn measure(&self, signal: &[i32], layout: Option<spatial::Layout>) -> Result<Vec<usize>> {
        if let Some(layout) = layout {
            return Ok(layout.measure(signal, self.width));
        }
        let mut plane = vec![0_i16; self.width * self.height];
        for &s in signal {
            plane[s.unsigned_abs() as usize - 1] = if s > 0 { 255 } else { -255 };
        }
        let changes = legacy::Change::from_contrast(self.width, self.height, plane)
            .map_err(|e| e.to_string())?;
        let mut cue: Vec<_> = electrodes::receptors(&changes.entire(false))
            .into_iter()
            .map(|i| i - 64)
            .collect();
        cue.sort_unstable();
        Ok(cue)
    }
}

fn present(
    sim: &mut Brain,
    field: &Field,
    frame: &Image,
    step: usize,
    cfg: &Settings,
    training: bool,
) -> Result<Value> {
    let t = WINDOW * step as u64;
    if sim.pending_event_count() != 0 || sim.current_time().0 > t {
        return Err("previous pulse not settled".into());
    }
    if !frame.is_empty() {
        for neuron in u64::from(cfg.onset.is_some())..2 {
            sim.schedule_external_input(SimTime(t + 1), NeuronId(neuron), 1.6)?;
        }
    }
    for &(p, rgb) in frame {
        let start = field.offsets[&p];
        let raw = i32::from(rgb[0]) + i32::from(rgb[1]) + i32::from(rgb[2]);
        // Both training and testing receive exactly the same raw input paths.
        if raw.unsigned_abs() >= u32::from(cfg.threshold) * 3 {
            if cfg.onset.is_some() {
                // Each pixel contributes one event. The two onset receptors
                // integrate these pulses without a frame-level decision.
                let id = field.signed_inputs() + usize::from(raw < 0);
                sim.schedule_external_input(SimTime(t + 1), NeuronId(id as u64), 1.)?;
                if cfg.alignment.is_some() {
                    let receptor =
                        alignment::sensor(field, (start - FIRST) / BANK, usize::from(raw < 0));
                    sim.schedule_external_input(SimTime(t + 1), NeuronId(receptor as u64), 1.6)?;
                }
            }
            let cell = start + usize::from(raw < 0);
            sim.schedule_external_input(SimTime(t + IMAGE), NeuronId(cell as u64), 1.6)?;
        }
        for j in 0..2 {
            let value = raw as f32 / 765. * if j == 0 { 1. } else { -1. };
            if let Some(contrast) = cfg.support.and_then(|s| s.contrast) {
                contrast.stimulate(
                    sim,
                    field.pixels.len(),
                    2 * ((start - FIRST) / BANK) + j,
                    t,
                    value,
                )?;
            }
            sim.schedule_external_input(
                SimTime(t + IMAGE),
                NeuronId((start + RESIDUAL + j) as u64),
                value,
            )?;
        }
    }
    sim.run_until(SimTime(t + WINDOW))?;
    if sim.pending_event_count() != 0 {
        return Err("unsettled background response".into());
    }
    let mut spikes = Vec::new();
    let mut changes = Vec::new();
    for event in sim.drain_event_log().into_events() {
        match event {
            ObservationEvent::SpikeEmitted(s) => {
                spikes.push((s.neuron_id.0 as usize, s.time.0 - t))
            }
            ObservationEvent::WeightChanged { synapse_id, .. } => {
                let count = 2 * field.pixels.len();
                let id = synapse_id.0 as usize;
                let learned_center = cfg.support.is_some_and(|s| s.learn)
                    && id >= sim.network().synapse_count() - count;
                if !training || cfg.rate == 0. || (id >= count && !learned_center) {
                    return Err("unexpected predictor update".into());
                }
                changes.push(synapse_id.0);
            }
            _ => (),
        }
    }
    spikes.sort_unstable();
    changes.sort_unstable();
    let signal = field.residuals(&spikes)?;
    let supported = cfg
        .support
        .map(|_| support::readout(field, &spikes, sim.network().neuron_count(), &signal))
        .transpose()?;
    let active = supported.as_deref().unwrap_or(&signal);
    let mut cue = field.measure(active, cfg.spatial)?;
    if cfg.secondary_local {
        cue.extend(field.measure(active, None)?.into_iter().map(|j| 128 + j));
    }
    let mut out = json!({"spikes":spikes,"changes":changes,"signal":signal,"cue":cue});
    if let Some(mask) = supported {
        out["supported"] = json!(mask);
    }
    Ok(out)
}

fn test_contacts(sim: &mut Brain, field: &Field, spread: &Spread) -> Result<usize> {
    if sim.pending_event_count() != 0 {
        return Err("late pre-exposure activity".into());
    }
    let predictor = |id: NeuronId| {
        let i = id.0 as usize;
        (FIRST..field.signed_inputs()).contains(&i) && (i - FIRST) % BANK < 2
    };
    let mut replacements = Vec::new();
    let target = Weight::new(spread.probe)?;
    for i in 0..sim.network().synapse_count() {
        let id = SynapseId(i as u64);
        let edge = sim
            .network()
            .synapse(id)
            .ok_or("missing recurrent contact")?;
        if predictor(edge.pre()) && predictor(edge.post()) {
            if edge.weight().get() != spread.strength
                || edge.is_plastic()
                || edge.delay_us() != spread.delay
            {
                return Err("unintended recurrent learning".into());
            }
            replacements.push((id, target));
        }
    }
    if !replacements.is_empty() {
        sim.set_synapse_weights(&replacements)?;
    }
    for &(id, w) in &replacements {
        if sim.network().synapse(id).is_none_or(|s| s.weight() != w) {
            return Err("incomplete recurrent intervention".into());
        }
    }
    Ok(replacements.len())
}

/// The sparse field can acquire new coordinates on later images. Save only
/// changed onset weights by physical pixel, never the active test footprint.
/// A new process starts the foreground circuit at rest between isolated frames.
#[derive(Serialize, Deserialize)]
struct Snapshot {
    dimensions: [usize; 2],
    settings: Vec<u8>,
    memory: Vec<(usize, [f32; 2])>,
}

const SUPPORT_TAG: [u8; 8] = *b"NERVA-FS";

#[derive(Serialize, Deserialize)]
struct Extended {
    predictor: Snapshot,
    centers: Vec<(usize, [f32; 2])>,
}

#[cfg(test)]
fn run(study: Study) -> Result<Value> {
    evaluate(study, &Files::default())
}

pub(super) fn evaluate(study: Study, files: &Files) -> Result<Value> {
    if study.tests.is_empty() && files.save.is_none() {
        return Err("empty sensory test".into());
    }
    let dimensions = [study.width, study.height];
    let settings = serde_json::to_vec(&study.settings)?;
    let restored = if study.settings.support.is_some() {
        files.read::<Extended>(SUPPORT_TAG)?
    } else {
        files.read::<Snapshot>(TAG)?.map(|predictor| Extended {
            predictor,
            centers: vec![],
        })
    };
    let (mut memory, centers) = match restored {
        Some(state)
            if state.predictor.dimensions == dimensions && state.predictor.settings == settings =>
        {
            (state.predictor.memory, state.centers)
        }
        Some(_) => return Err("incompatible prediction field or settings".into()),
        None => (vec![], vec![]),
    };
    if let Some(s) = study.settings.support {
        let mut keys = BTreeSet::new();
        let previous: BTreeSet<_> = memory.iter().map(|x| x.0).collect();
        for &(p, values) in &centers {
            if !s.learn || !keys.insert(p) || values.iter().any(|w| !(s.center..=1.).contains(w)) {
                return Err("invalid support memory".into());
            }
            if !previous.contains(&p) {
                memory.push((p, [INITIAL; 2]));
            }
        }
    }
    // At an allocation boundary a spike may have omitted destinations.
    // Discard the whole attempt, including all learning. A wider silent
    // margin is the only change. No guessed completion enters the network.
    let mut margin = 1;
    loop {
        let field = Field::new(&study, &memory, margin)?;
        match attempt(&study, files, &memory, &centers, field) {
            Err(e) if e.is::<EdgeReached>() => margin *= 2,
            other => return other,
        }
    }
}

fn attempt(
    study: &Study,
    files: &Files,
    memory: &[(usize, [f32; 2])],
    centers: &[(usize, [f32; 2])],
    field: Field,
) -> Result<Value> {
    let mut sim = graph::build(&field, &study.settings)?;
    let count = 2 * field.pixels.len();
    let last = sim.network().synapse_count() - count;
    for (offset, rows) in [(0, memory), (last, centers)] {
        if rows.is_empty() {
            continue;
        }
        let mut changes = Vec::with_capacity(2 * rows.len());
        for &(p, pair) in rows {
            let first = offset + 2 * ((field.offsets[&p] - FIRST) / BANK);
            for (j, w) in pair.into_iter().enumerate() {
                changes.push((SynapseId((first + j) as u64), Weight::new(w)?));
            }
        }
        sim.set_synapse_weights(&changes)?;
    }
    let mut exposure = Vec::new();
    for (i, p) in study.exposure.iter().enumerate() {
        exposure.push(present(&mut sim, &field, p, i, &study.settings, true)?);
    }
    sim.freeze_learning();
    let changed = study
        .settings
        .spread
        .as_ref()
        .map(|s| test_contacts(&mut sim, &field, s))
        .transpose()?;
    let read = |offset: usize| -> Result<Vec<f32>> {
        (offset..offset + count)
            .map(|id| {
                Ok(sim
                    .network()
                    .synapse(SynapseId(id as u64))
                    .ok_or("missing sensory contact")?
                    .weight()
                    .get())
            })
            .collect()
    };
    let weights = read(0)?;
    let central = study.settings.support.map(|_| read(last)).transpose()?;
    let mut tests = Vec::new();
    for p in &study.tests {
        let mut copy = sim.diagnostic_fork()?;
        tests.push(present(
            &mut copy,
            &field,
            p,
            study.exposure.len(),
            &study.settings,
            false,
        )?);
    }
    if files.save.is_some() {
        let changed_pairs = |values: &[f32], initial| {
            field
                .pixels
                .iter()
                .zip(values.as_chunks::<2>().0)
                .filter_map(|(&p, &w)| (w != [initial; 2]).then_some((p, w)))
                .collect()
        };
        let predictor = Snapshot {
            dimensions: [study.width, study.height],
            settings: serde_json::to_vec(&study.settings)?,
            memory: changed_pairs(&weights, INITIAL),
        };
        if let (Some(s), Some(w)) = (study.settings.support, central.as_ref()) {
            files.write(
                SUPPORT_TAG,
                &Extended {
                    predictor,
                    centers: changed_pairs(w, s.center),
                },
            )?;
        } else {
            files.write(TAG, &predictor)?;
        }
    }
    let mut out = json!({"settings":study.settings,"pixels":field.pixels,"cells":sim.network().neuron_count(),
        "contacts":sim.network().synapse_count(),"weights":weights,"exposure":exposure,"tests":tests});
    if let Some(n) = changed {
        out["recurrent_contacts"] = json!(n);
    }
    if let Some(values) = central {
        out["centers"] = json!(values);
    }
    Ok(out)
}
