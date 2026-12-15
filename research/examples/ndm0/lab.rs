//! External visual world and frozen assay. Nothing here selects a motor command.
use super::*;
use serde_json::{Value, json};
use std::collections::BTreeSet;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    family: u64,
    seconds: u64,
    arm: Arm,
}

fn snapshot(
    s: &Tissue,
    pulses: &[(usize, f32)],
    lag: u64,
    cut: Option<usize>,
) -> Result<BTreeSet<usize>> {
    let mut copy = s.diagnostic_fork()?;
    copy.set_learning_enabled(false);
    let at = s.current_time().0 + 1;
    if let Some(i) = cut {
        let mut update = nerva::runtime::GeometryUpdate::default();
        for &id in s.network().outgoing_synapse_ids(nid(COPY + i)) {
            update.enabled.push((id, false));
        }
        copy.apply_geometry(s.current_time(), update)?;
    }
    stimulate(&mut copy, at, pulses)?;
    copy.run_until(SimTime(at + lag))?;
    let mut result = BTreeSet::new();
    for event in copy.drain_event_log().into_events() {
        match event {
            ObservationEvent::SpikeEmitted(e)
                if e.time.0 == at + lag && e.neuron_id.0 < BODY as u64 =>
            {
                result.insert(e.neuron_id.0 as usize);
            }
            ObservationEvent::WeightChanged { .. } => return Err("probe mutation".into()),
            _ => {}
        }
    }
    Ok(result)
}

pub(super) fn probe(model: &Model, ports: &[Vec<usize>]) -> Result<Value> {
    let s = &model.sim;
    let blank = snapshot(s, &[], 1000, None)?;
    let natural = snapshot(s, &[], 1500, None)?;
    let mut visual = vec![];
    let mut perturbed = vec![];
    let mut motor = vec![];
    let mut cut = vec![];
    for (i, p) in ports.iter().enumerate() {
        for (skip, table) in [(0, &mut visual), (4, &mut perturbed)] {
            let mut frame = Frame::blank();
            frame.toggle(&p[skip..]);
            let (pulse, _) = model.retina.sense(&frame, None)?;
            table.push(&snapshot(s, &pulse, 1000, None)? - &blank);
        }
        let pulse = [(COPY + i, 1.6)];
        motor.push(&snapshot(s, &pulse, 1500, None)? - &natural);
        cut.push(&snapshot(s, &pulse, 1500, Some(i))? - &natural);
    }
    Ok(json!({"sec":model.step/10,"visual":visual,"perturbed":perturbed,"motor":motor,"cut":cut}))
}

fn session(job: &Job) -> Result<Value> {
    let Job {
        seed,
        family,
        seconds,
        arm,
    } = *job;
    if seconds == 0 || seconds > 86400 || !seconds.is_multiple_of(4) {
        return Err("invalid horizon".into());
    }
    let ports = senses::ports(family);
    let mut model = Model::new(seed, family, arm)?;
    let mut surface = Frame::blank();
    let mut permutation = Draw(0x5810705 ^ family);
    let mut probes = vec![probe(&model, &ports)?];
    let mut windows = vec![];
    for sec in 1..=seconds {
        let mut cells = [false; N];
        let mut counts = Report::default();
        let mut silent = 0;
        let mut saturated = 0;
        let mut changes = 0;
        let mut actions = vec![];
        let mut effects = vec![];
        let mut log = vec![];
        for _ in 0..10 {
            let effect = model.pending.map(|action| {
                if arm == Arm::Shuffle {
                    (permutation.number() % OUTPUTS as u64) as usize
                } else {
                    action
                }
            });
            if let Some(i) = effect {
                surface.toggle(&ports[i]);
            }
            effects.push(effect.map_or(-1, |i| i as i32));
            let tick = model.observe(surface.clone())?;
            actions.push(tick.action.map_or(-1, |i| i as i32));
            for &(_, i) in &tick.spikes {
                cells[i] = true;
            }
            saturated += usize::from(tick.active * 10 >= 9 * N);
            silent += usize::from(tick.active == 0);
            changes += tick.changes;
            counts.growth += tick.report.growth;
            counts.limited += tick.report.limited;
            counts.stable = tick.report.stable;
            counts.restored += tick.report.restored;
            log.push(tick.spikes);
        }
        windows.push(json!({"sec":sec,"active":cells.iter().filter(|&&b|b).count(),"changes":changes,
            "spikes":log.iter().map(Vec::len).sum::<usize>(),"hash":stream::digest(&postcard::to_stdvec(&log)?),
            "stable":counts.stable,"limited":counts.limited,"growth":counts.growth,"restored":counts.restored,
            "edges":model.sim.network().synapse_count(),"silent":silent,"saturated":saturated,
            "actions":actions,"effects":effects}));
        if sec.is_multiple_of(seconds / 4) {
            probes.push(probe(&model, &ports)?);
        }
    }
    let bytes = stream::encode(&model)?;
    Ok(
        json!({"seed":seed,"family":family,"arm":arm,"seconds":seconds,"ports":ports,"n":N,
        "windows":windows,"probes":probes,"state":stream::digest(&bytes)}),
    )
}

pub(super) fn run() -> Result<()> {
    let job: Job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &session(&job)?)?;
    Ok(())
}
