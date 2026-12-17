#[derive(Serialize)]
pub struct MatchedProbe {
    mode: &'static str,
    assignments_moved: usize,
    fallback_targets: usize,
    references: Vec<Trace>,
    probes: Vec<Trace>,
    jittered: Vec<Trace>,
}

fn shift_histogram(net: &Network, cells: &[SynapseId], values: &Delays) -> Result<Vec<i64>> {
    let mut h = cells
        .iter()
        .map(|&id| {
            let old = net.synapse(id).ok_or("missing endpoint")?.delay_us();
            Ok(values[&id] as i64 - old as i64)
        })
        .collect::<Result<Vec<_>>>()?;
    h.sort_unstable();
    Ok(h)
}

fn sparse_reassignment(
    net: &Network,
    ids: &[SynapseId],
    learned: &Delays,
    draw: &mut Draw,
) -> Result<Option<Delays>> {
    let mut deltas = shift_histogram(net, ids, learned)?;
    deltas.retain(|d| *d != 0);
    deltas.sort_unstable_by_key(|d| std::cmp::Reverse(d.abs()));
    let mut unused = ids
        .iter()
        .map(|&id| {
            Ok((
                id,
                net.synapse(id).ok_or("missing original edge")?.delay_us(),
            ))
        })
        .collect::<Result<Vec<_>>>()?;
    let mut result = Delays::new();
    for d in deltas {
        let permitted = unused
            .iter()
            .enumerate()
            .filter_map(|(i, &(_, old))| {
                let new = old as i64 + d;
                (DELAY_MIN as i64..=DELAY_MAX as i64)
                    .contains(&new)
                    .then_some((i, new as u64))
            })
            .collect::<Vec<_>>();
        if permitted.is_empty() {
            return Ok(None);
        }
        let picked = (draw.unit() * permitted.len() as f32) as usize;
        let (where_at, dt) = permitted[picked];
        let (id, _) = unused.swap_remove(where_at);
        result.insert(id, dt);
    }
    result.extend(unused);
    Ok(Some(result))
}

pub fn matched_shift_controls(
    seed: u64,
    family: u64,
    archived: &[(u64, u64, u64)],
    references: &[Vec<Drive>],
    probes: &[Vec<Drive>],
) -> Result<Vec<MatchedProbe>> {
    let shape = Shape {
        name: "E".into(),
        cells: NC,
        coarse_degree: 48,
        matched_degree: false,
        local: true,
    };
    let (base, _) = population(seed, 16, &shape, 21.)?;
    let original = delays(&base);
    let mut learned = Delays::new();
    for &(id, start, end) in archived {
        let key = SynapseId(id);
        if original.get(&key) != Some(&start)
            || !(DELAY_MIN..=DELAY_MAX).contains(&end)
            || learned.insert(key, end).is_some()
        {
            return Err("archived adaptive setting incompatible with the paired graph".into());
        }
    }
    if learned.len() != original.len() {
        return Err("incomplete learned setting".into());
    }
    let mut by_target = vec![Vec::<SynapseId>::new(); NC];
    for e in base.synapses().filter(|e| e.is_plastic()) {
        by_target[e.post().0 as usize - IN].push(e.id());
    }
    let mut swapped = learned.clone();
    let mut sparse = Delays::new();
    let mut draw = Draw(seed ^ family ^ 0x9007_01);
    let mut fallback = 0;
    for ids in by_target {
        for pair in ids.chunks_exact(2) {
            if original[&pair[0]] != original[&pair[1]] {
                return Err("paired initial delay mismatch".into());
            }
            if draw.unit() < 0.5 {
                swapped.insert(pair[0], learned[&pair[1]]);
                swapped.insert(pair[1], learned[&pair[0]]);
            }
        }
        let replacement = sparse_reassignment(&base, &ids, &learned, &mut draw)?;
        if let Some(ok) = replacement {
            sparse.extend(ok);
        } else {
            fallback += 1;
            sparse.extend(ids.iter().map(|&id| (id, learned[&id])));
        }
        let expected = shift_histogram(&base, &ids, &learned)?;
        if shift_histogram(&base, &ids, &sparse)? != expected
            || shift_histogram(&base, &ids, &swapped)? != expected
        {
            return Err("matched delta distributions differ".into());
        }
    }
    let in_traces = |episodes: &[Vec<Drive>]| {
        episodes
            .iter()
            .map(|p| front(seed, 16, PROBE_PERIOD, p).map(|[_, _, o]| o))
            .collect::<Result<Vec<_>>>()
    };
    let refs = in_traces(references)?;
    let tests = in_traces(probes)?;
    let offset = tests
        .iter()
        .enumerate()
        .map(|(i, x)| jitter(x, family ^ (i as u64) ^ 0xc07713))
        .collect::<Vec<_>>();
    [
        ("learned", &learned, 0),
        ("subsite_swapped", &swapped, 0),
        ("sparse_reassigned", &sparse, fallback),
    ]
    .into_iter()
    .map(|(mode, spec, fallback_targets)| {
        let net = snapshot(&base, spec)?;
        confirm_budget(&base, &net)?;
        let s = runtime(net, false)?;
        let read = |signals: &[Trace]| {
            signals
                .iter()
                .map(|q| read_cortex(&s, IN, NC, q, W))
                .collect::<Result<Vec<_>>>()
        };
        Ok(MatchedProbe {
            mode,
            assignments_moved: spec.iter().filter(|(k, dt)| learned[k] != **dt).count(),
            fallback_targets,
            references: read(&refs)?,
            probes: read(&tests)?,
            jittered: read(&offset)?,
        })
    })
    .collect()
}
