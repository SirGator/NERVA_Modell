//! Associate coincident words between two descriptions, without task labels.
//! Normalize observed pair counts once, then route spikes through frozen contacts.
use super::{
    GAP, LIMIT, MAX_INPUTS, Neuron, Polarity, Result, SimTime, Synapse, SynapseId, Weight, cell,
    id, validate,
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeMap;

type Words = (usize, Vec<usize>);
type Pair = (Words, Words);
type Edges = Vec<(usize, usize, f32)>;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Request {
    inputs: usize,
    #[serde(default)]
    lessons: Vec<Pair>,
    #[serde(default)]
    prior: Option<Edges>,
    #[serde(default)]
    probes: Vec<Pair>,
}

fn present(words: &Words, cells: &mut [Neuron], t: SimTime, teaching: bool) -> Result<()> {
    let (n, cue) = words;
    if *n == 0 || *n > 256 || *n < cue.len() || (teaching && *n != cue.len()) {
        return Err("invalid word count".into());
    }
    if !cue.is_empty() {
        validate(cue, cells.len())?;
        for &i in cue {
            if cells[i].integrate_input(t, 1.1)?.is_none() {
                return Err("missing word impulse".into());
            }
        }
    }
    Ok(())
}

pub(super) fn run(r: Request) -> Result<Value> {
    let n = r.inputs;
    if !(1..=MAX_INPUTS).contains(&n)
        || r.lessons.len() + r.probes.len() > LIMIT
        || (r.prior.is_some() != r.lessons.is_empty())
    {
        return Err("expected either a course or frozen associations".into());
    }
    let mut left = (0..n)
        .map(|i| cell(i, Polarity::Excitatory, 1.))
        .collect::<Result<Vec<_>>>()?;
    let mut right = (n..2 * n)
        .map(|i| cell(i, Polarity::Excitatory, 1.))
        .collect::<Result<Vec<_>>>()?;
    let mut sum = cell(2 * n, Polarity::Excitatory, 1e9)?;
    let mut clock = 0;
    let export = r.prior.is_none();
    let edges = if let Some(edges) = r.prior {
        edges
    } else {
        let mut a = vec![0u32; n];
        let mut b = vec![0u32; n];
        let mut shared = BTreeMap::<(usize, usize), u32>::new();
        let count = r.lessons.len() as f64;
        for (x, y) in r.lessons {
            clock += GAP;
            present(&x, &mut left, SimTime(clock), true)?;
            present(&y, &mut right, SimTime(clock), true)?;
            for &i in &x.1 {
                a[i] += 1;
                for &j in &y.1 {
                    *shared.entry((i, j)).or_default() += 1;
                }
            }
            for j in y.1 {
                b[j] += 1;
            }
        }
        let mut edges = Vec::new();
        for ((i, j), both) in shared {
            let l = f64::from(a[i]);
            let h = f64::from(b[j]);
            let centered = f64::from(both) - l * h / count;
            if centered > 0. {
                edges.push((i, j, (centered / ((l + 2.) * (h + 2.)).sqrt()) as f32));
            }
        }
        edges
    };
    let mut rows: Vec<Vec<(usize, Synapse)>> = (0..n).map(|_| Vec::new()).collect();
    for (number, &(i, j, w)) in edges.iter().enumerate() {
        if i >= n
            || j >= n
            || !(0.0..=1.).contains(&w)
            || w == 0.
            || rows[i].last().is_some_and(|(k, _)| *k >= j)
        {
            return Err("invalid word association".into());
        }
        let syn = Synapse::new(
            SynapseId(number as u64),
            id(i),
            id(n + j),
            Weight::new(w)?,
            10,
            false,
        )?;
        rows[i].push((j, syn));
    }
    let mut readings = Vec::new();
    for (x, y) in r.probes {
        clock += GAP;
        present(&x, &mut left, SimTime(clock), false)?;
        present(&y, &mut right, SimTime(clock), false)?;
        let mut back = vec![0f32; y.1.len()];
        let mut total = 0.;
        for i in x.1 {
            let mut best = 0f32;
            for (p, &j) in y.1.iter().enumerate() {
                if let Ok(k) = rows[i].binary_search_by_key(&j, |&(j, _)| j) {
                    let w = f32::from(rows[i][k].1.signed_amplitude(Polarity::Excitatory));
                    best = best.max(w);
                    back[p] = back[p].max(w);
                }
            }
            total += best;
        }
        let mean = (total + back.iter().sum::<f32>()) / (x.0 + y.0) as f32;
        if sum.integrate_input(SimTime(clock + 10), mean)?.is_some()
            || sum.membrane_potential() != mean
        {
            return Err("association carryover".into());
        }
        readings.push(sum.membrane_potential());
    }
    Ok(json!({"edges":edges.len(),"state":export.then_some(edges),"scores":readings}))
}

#[cfg(test)]
mod tests {
    use super::*;
    fn action(v: Value) -> Result<Value> {
        run(serde_json::from_value(v)?)
    }

    #[test]
    fn word_association_is_directional_and_requires_coincidence() -> Result<()> {
        let queries = json!([
            [[1, [0]], [1, [1]]],
            [[1, [1]], [1, [0]]],
            [[2, [0]], [1, [1]]],
            [[1, []], [2, [1, 2]]]
        ]);
        let trained = action(
            json!({"inputs":3,"lessons":[[[1,[0]],[1,[1]]],[[1,[2]],[1,[2]]]],"probes":queries}),
        )?;
        let w = 0.5f32 / 3.;
        assert_eq!(trained["scores"], json!([w, 0., (w + w) / 3., 0.]));
        let later = action(json!({"inputs":3,"prior":trained["state"],"probes":queries}))?;
        assert_eq!(trained["scores"], later["scores"]);
        Ok(())
    }

    #[test]
    fn constant_words_do_not_earn_association() -> Result<()> {
        let r = action(json!({"inputs":2,"lessons":[[[1,[0]],[1,[1]]],[[1,[0]],[1,[0]]]]}))?;
        assert_eq!(r["edges"], 0);
        assert!(action(json!({"inputs":2,"prior":[[0,0,1.],[0,0,1.]]})).is_err());
        assert!(action(json!({"inputs":2,"prior":[],"probes":[[[0,[]],[1,[1]]]]})).is_err());
        Ok(())
    }
}
