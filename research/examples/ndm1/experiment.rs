//! The environment and assays run outside the learning rule and the VM adapter.
use super::*;
use serde_json::{Value, json};

#[derive(Deserialize, Serialize, Copy, Clone)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    family: u64,
    arm: Mode,
}

fn channel(i: Option<usize>) -> i32 {
    i.map_or(-1, |i| i as i32)
}

fn branches(a: &Agent, frame: &Frame, ports: &[Vec<usize>], previous: usize) -> Result<Value> {
    let bytes = live::encode(a)?;
    let mut replies = vec![];
    for effect in [Some(previous), None, Some((previous + 1) % OUTPUTS)] {
        let mut next = frame.clone();
        if let Some(i) = effect {
            next.toggle(&ports[i]);
        }
        for gate in ["intact", "zero", "rotate"] {
            let mut fork = live::decode(&bytes)?;
            if gate == "zero" {
                fork.state.poles[previous].q.fill(0.);
            }
            if gate == "rotate" {
                fork.state.poles[previous].q.rotate_left(BODY / 2);
            }
            let (tick, r) = fork.observe(next.clone())?;
            replies.push(
                json!({"effect":channel(effect),"gate":gate,"choice":channel(tick.action),
                "response":r,"hash":stream::digest(&postcard::to_stdvec(&tick.spikes)?)}),
            );
        }
    }
    Ok(
        json!({"at":a.tissue.step,"previous":previous,"state":stream::digest(&bytes),"replies":replies}),
    )
}

fn session(job: Job) -> Result<Value> {
    let Job { seed, family, arm } = job;
    let mut a = Agent::new(seed, family, arm)?;
    let ports = senses::ports(family);
    let mut frame = Frame::blank();
    let mut probes = vec![lab::probe(&a.tissue, &ports)?];
    let mut interventions = vec![];
    let mut steps = vec![];
    let mut bits = 0_u8;
    for step in 1..=600 {
        let blocked = |i: usize| {
            let offset = (i + OUTPUTS - (family % OUTPUTS as u64) as usize) % OUTPUTS;
            match step {
                201..=400 => offset < 2,
                401..=600 => (2..4).contains(&offset),
                _ => false,
            }
        };
        let effect = a.tissue.pending.filter(|&i| !blocked(i));
        if let Some(i) = effect {
            frame.toggle(&ports[i]);
            bits ^= 1 << i;
        }
        let (tick, r) = a.observe(frame.clone())?;
        steps.push(json!([
            channel(tick.action),
            channel(effect),
            bits,
            tick.pixels,
            tick.active,
            tick.spikes.len(),
            tick.changes,
            tick.report.growth,
            stream::digest(&postcard::to_stdvec(&tick.spikes)?),
            r.missing,
            r.novel,
            r.current
        ]));
        if step % 200 == 0 {
            probes.push(lab::probe(&a.tissue, &ports)?);
        }
        if arm == Mode::Joint
            && (100..600).contains(&step)
            && step % 10 == 0
            && let Some(i) = tick.action
        {
            interventions.push(branches(&a, &frame, &ports, i)?);
        }
    }
    Ok(
        json!({"job":job,"ports":ports,"steps":steps,"probes":probes,
        "interventions":interventions,"state":stream::digest(&live::encode(&a)?)}),
    )
}

pub(super) fn run() -> Result<()> {
    let job: Job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &session(job)?)?;
    Ok(())
}
