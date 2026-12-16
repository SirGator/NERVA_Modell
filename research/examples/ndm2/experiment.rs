//! External worlds and interventions. No environment state goes into Agent.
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

fn session(job: Job) -> Result<Value> {
    let Job { seed, family, arm } = job;
    let mut a = Agent::new(seed, family, arm)?;
    let mut layout = Draw(family ^ 0x971d);
    let sites = layout.sample(SIDE * SIDE, None, 3 * 64 + OUTPUTS);
    let order = layout.sample(OUTPUTS, None, OUTPUTS);
    let gates = [&order[..3], &order[3..], &order[2..5]];
    let mut frame = Frame::blank();
    let mut previous: Option<usize> = None;
    let mut steps = vec![];
    let mut forks = vec![];
    let mut bits = 0u8;
    let mut snapshots = vec![];
    for t in 0..720 {
        let c = if t / 20 % 2 == 1 {
            1
        } else if (240..480).contains(&t) {
            2
        } else {
            0
        };
        let cue = |id: usize| &sites[64 * id..64 * (id + 1)];
        if t % 20 == 0 {
            if let Some(old) = previous {
                frame.toggle(cue(old));
            }
            frame.toggle(cue(c));
            previous = Some(c);
        }
        let fork = if arm == Mode::Joint && t >= 480 && t % 20 == 0 {
            let bytes = live::encode(&a)?;
            let mut other = frame.clone();
            other.toggle(cue(c));
            other.toggle(cue(1 - c));
            let (changed, _) =
                live::decode(&bytes)?.integrate(frame.clone(), Some(&tonic(&other)))?;
            let mut exact = live::decode(&bytes)?;
            exact.observe(frame.clone())?;
            forks.push(json!([
                t,
                stream::digest(&bytes),
                channel(changed.action),
                stream::digest(&postcard::to_stdvec(&changed.spikes)?)
            ]));
            Some(live::encode(&exact)?)
        } else {
            None
        };
        let (tick, r) = a.observe(frame.clone())?;
        if let Some(expected) = fork
            && expected != live::encode(&a)?
        {
            return Err("unmodified continuation changed".into());
        }
        let effect = tick.action.filter(|i| gates[c].contains(i));
        if let Some(i) = effect {
            frame.toggle(&[sites[192 + i]]);
            bits ^= 1 << i;
        }
        steps.push(json!([
            c,
            channel(tick.action),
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
        if (t + 1) % 240 == 0 {
            let fields = a
                .state
                .poles
                .iter()
                .map(|p| {
                    p.fields
                        .iter()
                        .map(|f| {
                            (
                                stream::digest(
                                    &f.weights
                                        .iter()
                                        .flat_map(|x| x.to_le_bytes())
                                        .collect::<Vec<_>>(),
                                ),
                                f.fast,
                                f.slow,
                            )
                        })
                        .collect::<Vec<_>>()
                })
                .collect::<Vec<_>>();
            snapshots
                .push(json!({"at":t+1,"fields":fields,"state":stream::digest(&live::encode(&a)?)}));
        }
    }
    Ok(
        json!({"job":job,"sites":sites,"order":order,"steps":steps,"forks":forks,"snapshots":snapshots}),
    )
}

pub(super) fn run() -> Result<()> {
    let job: Job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &session(job)?)?;
    Ok(())
}
