use nerva::framework::aesm::{Aesm, AesmConfig, Conduction};
use nerva::runtime::GeometryUpdate;

const LEARN_WINDOW: u64 = 24_000;
const DELAY_MIN: u64 = 95;
const DELAY_MAX: u64 = 565;
const DELAY_STEP: u64 = 20;
const COLLISION_RADIUS: u64 = 35;
const NFRAMES: usize = 128;
type Delays = BTreeMap<SynapseId, u64>;

fn window_pulses(tape: &Trace, i: usize) -> &[(u64, usize)] {
    let start = i as u64 * LEARN_WINDOW;
    let begin = tape.partition_point(|p| p.0 <= start);
    let end = tape.partition_point(|p| p.0 <= start + LEARN_WINDOW);
    &tape[begin..end]
}

fn randomized_tape(tape: &Trace, seed: u64) -> Result<Trace> {
    let mut draw = Draw(seed);
    let mut output = Vec::new();
    for i in 0..NFRAMES {
        let pulses = window_pulses(tape, i);
        let mut addresses = BTreeMap::<usize, Vec<u64>>::new();
        for &(t, receptor) in pulses {
            addresses.entry(receptor).or_default().push(t);
        }
        let mut groups = BTreeMap::<usize, Vec<(usize, Vec<u64>)>>::new();
        for (addr, times) in addresses {
            groups.entry(times.len()).or_default().push((addr, times));
        }
        let start = output.len();
        for group in groups.values() {
            let mut ids = group.iter().map(|(a, _)| *a).collect::<Vec<_>>();
            for idx in (1..ids.len()).rev() {
                let j = ((idx + 1) as f32 * draw.unit()) as usize;
                ids.swap(idx, j);
            }
            for ((_, times), addr) in group.iter().zip(ids) {
                output.extend(times.iter().map(|&t| (t, addr)));
            }
        }
        output[start..].sort_unstable();
        if !pulses
            .iter()
            .map(|x| x.0)
            .eq(output[start..].iter().map(|x| x.0))
        {
            return Err("temporal permutation changed per-window timestamp mass".into());
        }
    }
    Ok(output)
}

fn delays(net: &Network) -> Delays {
    net.synapses()
        .filter(|e| e.is_plastic())
        .map(|e| (e.id(), e.delay_us()))
        .collect()
}

fn snapshot(base: &Network, cfg: &Delays) -> Result<Network> {
    let mut net = base.clone();
    for (&id, &dt) in cfg {
        net.synapse_mut(id)
            .ok_or("projection identity lost")?
            .set_delay_us(dt)?;
    }
    Ok(net)
}

fn replay_equal(
    events: &[ObservationEvent],
    lo: u64,
    hi: u64,
    planned: &[(u64, usize)],
) -> Result<()> {
    let mut replay = events
        .iter()
        .filter_map(|e| match e {
            ObservationEvent::SpikeEmitted(s)
                if s.neuron_id.0 < IN as u64 && lo < s.time.0 && s.time.0 <= hi =>
            {
                Some((s.time.0, s.neuron_id.0 as usize))
            }
            _ => None,
        })
        .collect::<Vec<_>>();
    replay.sort_unstable();
    if replay != planned {
        return Err("replay changed training input spike times".into());
    }
    Ok(())
}

fn align(base: &Network, tape: &Trace) -> Result<(Delays, Vec<usize>)> {
    let cfg = AesmConfig {
        weight_plasticity: false,
        conduction: Some(Conduction {
            min_us: DELAY_MIN,
            max_us: DELAY_MAX,
            step_us: DELAY_STEP,
            window_us: 1_800,
            confirmations: 2,
        }),
        ..Default::default()
    };
    let mut sim = Aesm::new(runtime(base.clone(), false)?, cfg)?;
    let mut progress = Vec::new();
    for i in 0..NFRAMES {
        let drive = window_pulses(tape, i);
        for &(t, a) in drive {
            sim.schedule_external_input(SimTime(t), nid(a), 1.125)?;
        }
        let end = (i as u64 + 1) * LEARN_WINDOW;
        let measured = sim.run_window(SimTime(end), true)?;
        replay_equal(&measured.events, end - LEARN_WINDOW, end, drive)?;
        progress.push(measured.stats.delay_changes as usize);
    }
    sim.validate_checkpoint()?;
    confirm_budget(base, sim.network())?;
    Ok((delays(sim.network()), progress))
}

fn nearby(events: &[(u64, SynapseId)], proposed: u64, original: u64) -> usize {
    let a = events.partition_point(|p| p.0 < proposed.saturating_sub(COLLISION_RADIUS));
    let b = events.partition_point(|p| p.0 <= proposed + COLLISION_RADIUS);
    (b - a).saturating_sub(usize::from(proposed.abs_diff(original) <= COLLISION_RADIUS))
}

fn spread(base: &Network, tape: &Trace, seed: u64) -> Result<(Delays, Vec<usize>)> {
    let mut sim = runtime(base.clone(), false)?;
    let mut signs = vec![(0_i8, 0_u8); base.synapse_count()];
    let mut progress = Vec::new();
    for i in 0..NFRAMES {
        let drive = window_pulses(tape, i);
        schedule_relay(&mut sim, drive)?;
        let end = (i as u64 + 1) * LEARN_WINDOW;
        sim.run_until(SimTime(end))?;
        let events = sim.drain_event_log().into_events();
        replay_equal(&events, end - LEARN_WINDOW, end, drive)?;
        let mut arrivals = vec![Vec::<(u64, SynapseId)>::new(); NC];
        let mut observed = vec![false; base.synapse_count()];
        for e in events {
            if let ObservationEvent::SynapticArrival {
                time,
                synapse_id,
                source,
                target,
                amplitude,
            } = e
                && source.0 < IN as u64
                && (IN..IN + NC).contains(&(target.0 as usize))
                && amplitude > 0.
                && time.0 > end - LEARN_WINDOW
                && !std::mem::replace(&mut observed[synapse_id.0 as usize], true)
            {
                arrivals[target.0 as usize - IN].push((time.0, synapse_id));
            }
        }
        let mut proposals = Vec::new();
        let mut seen = vec![false; base.synapse_count()];
        for events in &mut arrivals {
            events.sort_unstable();
            for &(t, id) in events.iter() {
                let old = sim
                    .network()
                    .synapse(id)
                    .ok_or("missing contact")?
                    .delay_us();
                let earlier = old.saturating_sub(DELAY_STEP).max(DELAY_MIN);
                let later = (old + DELAY_STEP).min(DELAY_MAX);
                let now = nearby(events, t, t);
                let score_early = nearby(events, t - (old - earlier), t);
                let score_late = nearby(events, t + (later - old), t);
                let mut rng =
                    Draw(seed ^ id.0.wrapping_mul(0x9e3779b9) ^ (i as u64).rotate_left(17));
                let sign = if score_early.min(score_late) >= now {
                    0
                } else if score_early < score_late
                    || (score_early == score_late && rng.unit() < 0.5)
                {
                    -1
                } else {
                    1
                };
                let idx = id.0 as usize;
                seen[idx] = true;
                let (old_sign, streak) = signs[idx];
                let count = if sign != 0 && sign == old_sign {
                    streak.saturating_add(1)
                } else {
                    u8::from(sign != 0)
                };
                signs[idx] = (sign, count);
                if count >= 2 {
                    let dt = if sign < 0 { earlier } else { later };
                    if dt != old {
                        proposals.push((id, dt));
                    }
                }
            }
        }
        for (i, s) in signs.iter_mut().enumerate() {
            if !seen[i] {
                *s = (0, 0);
            }
        }
        progress.push(proposals.len());
        sim.apply_geometry(
            SimTime(end),
            GeometryUpdate {
                delays: proposals,
                ..Default::default()
            },
        )?;
    }
    confirm_budget(base, sim.network())?;
    Ok((delays(sim.network()), progress))
}

fn shuffle_delays(base: &Network, cfg: &Delays, seed: u64) -> Result<Delays> {
    let mut rng = Draw(seed);
    let mut run = vec![Vec::new(); NC];
    for e in base.synapses().filter(|e| e.is_plastic()) {
        run[e.post().0 as usize - IN].push(e.id());
    }
    let mut output = Delays::new();
    for ids in run {
        let mut values = ids.iter().map(|id| cfg[id]).collect::<Vec<_>>();
        for j in (1..values.len()).rev() {
            let i = ((j + 1) as f32 * rng.unit()) as usize;
            values.swap(i, j);
        }
        for (id, dt) in ids.into_iter().zip(values) {
            output.insert(id, dt);
        }
    }
    if output.len() != cfg.len() {
        return Err("reassignment changed the contact pool".into());
    }
    Ok(output)
}

fn jitter(trace: &Trace, seed: u64) -> Trace {
    let mut rng = Draw(seed);
    let mut v = trace
        .iter()
        .map(|&(t, a)| {
            let step = (rng.unit() * 81.) as u64;
            (t + step - 40, a)
        })
        .collect::<Vec<_>>();
    v.sort_unstable();
    v
}

fn confirm_budget(base: &Network, adapted: &Network) -> Result<()> {
    if base.neuron_count() != 880
        || adapted.neuron_count() != 880
        || base.synapse_count() != 9696
        || adapted.synapse_count() != 9696
    {
        return Err("changed number of cells or contacts".into());
    }
    for (a, b) in base.synapses().zip(adapted.synapses()) {
        if a.id() != b.id()
            || a.pre() != b.pre()
            || a.post() != b.post()
            || a.weight() != b.weight()
            || a.is_plastic() != b.is_plastic()
            || !b.is_enabled()
            || (!a.is_plastic() && a.delay_us() != b.delay_us())
        {
            return Err("conduction altered anatomy or synaptic weights".into());
        }
    }
    Ok(())
}

#[derive(Serialize)]
struct AdaptiveArm {
    name: &'static str,
    windows: Vec<usize>,
    shifts: Vec<(u64, u64, u64)>,
    pair_gaps: Vec<u64>,
    references: Vec<Trace>,
    probes: Vec<Trace>,
    jittered: Vec<Trace>,
}

#[derive(Serialize)]
pub struct AdaptiveStudy {
    cells: usize,
    contacts: usize,
    intake: Vec<usize>,
    receivers: Vec<Trace>,
    arms: Vec<AdaptiveArm>,
}

pub fn adaptive_conduction(
    seed: u64,
    family: u64,
    exposure: &[Drive],
    reference: &[Vec<Drive>],
    probes: &[Vec<Drive>],
) -> Result<AdaptiveStudy> {
    if exposure.len() != NFRAMES
        || reference.len() != 4
        || probes.len() != 4
        || reference.iter().chain(probes).any(|p| p.len() != 4)
    {
        return Err("unexpected repetition protocol".into());
    }
    let [_, _, stream] = front(seed, 16, LEARN_WINDOW, exposure)?;
    let bits = stream
        .into_iter()
        .filter(|p| p.0 <= NFRAMES as u64 * LEARN_WINDOW)
        .collect::<Trace>();
    let mixed = randomized_tape(&bits, seed ^ family ^ 0x900733)?;
    let refs = reference
        .iter()
        .map(|x| front(seed, 16, PROBE_PERIOD, x).map(|[_, _, o]| o))
        .collect::<Result<Vec<_>>>()?;
    let tests = probes
        .iter()
        .map(|x| front(seed, 16, PROBE_PERIOD, x).map(|[_, _, o]| o))
        .collect::<Result<Vec<_>>>()?;
    let perturbed = tests
        .iter()
        .enumerate()
        .map(|(i, x)| jitter(x, family ^ (i as u64) ^ 0xc07713))
        .collect::<Vec<_>>();
    let shape = Shape {
        name: "E".into(),
        cells: NC,
        coarse_degree: 48,
        matched_degree: false,
        local: true,
    };
    let (base, _) = population(seed, 16, &shape, 21.)?;
    let start = delays(&base);
    let (aligned, a) = align(&base, &bits)?;
    let (aligned_random, ar) = align(&base, &mixed)?;
    let (spread_out, s) = spread(&base, &bits, seed)?;
    let (spread_random, sr) = spread(&base, &mixed, seed)?;
    let aligned_shuffled = shuffle_delays(&base, &aligned, seed ^ 0x9012)?;
    let spread_shuffled = shuffle_delays(&base, &spread_out, seed ^ 0x9012)?;
    let mut prescribed = base.clone();
    perturb(&mut prescribed, Intervention::DelayLane)?;
    let variants = [
        ("frozen", start.clone(), vec![]),
        ("prescribed", delays(&prescribed), vec![]),
        ("aligned", aligned, a),
        ("aligned_shuffled", aligned_shuffled, vec![]),
        ("aligned_permuted_exposure", aligned_random, ar),
        ("spread", spread_out, s),
        ("spread_shuffled", spread_shuffled, vec![]),
        ("spread_permuted_exposure", spread_random, sr),
    ];
    let mut arms = Vec::new();
    for (name, delays, windows) in variants {
        let net = snapshot(&base, &delays)?;
        confirm_budget(&base, &net)?;
        let mut gaps = Vec::new();
        let mut ordered = BTreeMap::<(u64, usize), Vec<u64>>::new();
        let mut shifts = Vec::new();
        for e in net.synapses().filter(|e| e.is_plastic()) {
            let dt = e.delay_us();
            let pair = coarse(e.pre().0 as usize, 16);
            ordered.entry((e.post().0, pair)).or_default().push(dt);
            shifts.push((e.id().0, start[&e.id()], dt));
        }
        for v in ordered.values() {
            if v.len() != 2 {
                return Err("missing physical receptor pair".into());
            }
            gaps.push(v[0].abs_diff(v[1]));
        }
        let runtime = runtime(net, false)?;
        let decode = |items: &[Trace]| {
            items
                .iter()
                .map(|p| read_cortex(&runtime, IN, NC, p, W))
                .collect::<Result<Vec<_>>>()
        };
        arms.push(AdaptiveArm {
            name,
            windows,
            shifts,
            pair_gaps: gaps,
            references: decode(&refs)?,
            probes: decode(&tests)?,
            jittered: decode(&perturbed)?,
        });
    }
    Ok(AdaptiveStudy {
        cells: base.neuron_count(),
        contacts: base.synapse_count(),
        intake: (0..NFRAMES)
            .map(|i| window_pulses(&bits, i).len())
            .collect(),
        receivers: tests,
        arms,
    })
}
