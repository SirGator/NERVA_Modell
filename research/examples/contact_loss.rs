//! Window-level availability changes. Sample masks without inspecting pulses, weights or readouts.
#[allow(dead_code)]
#[path = "density_links.rs"]
mod reference;

use nerva::{
    core::{SimTime, SynapseId},
    runtime::GeometryUpdate,
};
use serde::Deserialize;

#[derive(Clone, Copy, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
enum Mode {
    Full,
    Permanent,
    Redraw,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Experiment {
    job: reference::Job,
    mask_seed: u64,
    mode: Mode,
}

fn mask(mut state: u64) -> Vec<bool> {
    let mut enabled = vec![true; 16384];
    for row in enabled.as_chunks_mut::<64>().0 {
        let mut count = 0;
        while count < 8 {
            state = state.wrapping_add(0x9e3779b97f4a7c15);
            let x = (state ^ (state >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
            let y = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
            let k = ((y ^ (y >> 31)) % 64) as usize;
            if row[k] {
                row[k] = false;
                count += 1;
            }
        }
    }
    enabled
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let Experiment {
        job,
        mask_seed,
        mode,
    } = serde_json::from_reader(std::io::stdin().lock())?;
    let mut last = vec![true; 16384];
    let mut masks = Vec::new();
    let mut transitions = 0usize;
    let data = reference::run_with(job, |sim, at| {
        if sim.network().neuron_count() != 256
            || sim.network().synapse_count() != 16384
            || sim.pending_event_count() != 0
        {
            return Err("unsupported graph or non-empty queue at mask boundary".into());
        }
        if mode == Mode::Full || (mode == Mode::Permanent && at > 0) {
            return Ok(());
        }
        let key = mask_seed ^ at.wrapping_mul(0xa24baed4963ee407);
        let active = mask(key);
        let mut update = GeometryUpdate::default();
        for (i, &flag) in active.iter().enumerate() {
            if flag != last[i] {
                update.enabled.push((SynapseId(i as u64), flag));
            }
        }
        transitions += update.enabled.len();
        sim.apply_geometry(SimTime(at), update)?;
        if sim
            .network()
            .synapses()
            .any(|e| e.is_enabled() != active[e.id().0 as usize])
        {
            return Err("incorrect transmission state".into());
        }
        last = active;
        masks.push(key);
        Ok(())
    })?;
    serde_json::to_writer(
        std::io::stdout().lock(),
        &serde_json::json!({"native":data,"keys":masks,"transitions":transitions}),
    )?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn exact_loss_budget() {
        let m = mask(83061);
        assert!(
            m.as_chunks::<64>()
                .0
                .iter()
                .all(|row| row.iter().filter(|&&b| !b).count() == 8)
        );
        assert_eq!(m, mask(83061));
        assert_ne!(m, mask(83062));
    }
}
