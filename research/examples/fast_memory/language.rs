//! Byte prediction by locally learned interpolation of sparse suffix traces.
//! Each occurrence contributes once, in chronological order. No tokenizer.
#[path = "suffix.rs"]
mod suffix;
use super::{Circuit, Result};
use nerva::primitives::Weight;
use serde_json::{Value, json};
use std::collections::BTreeMap;
use suffix::{Index, activate};

const D: usize = 10;
const OUTPUTS: usize = 256;
const FLOOR: f64 = 1.0 / OUTPUTS as f64;
const STAGES: usize = D + 2; // uniform prior, marginal, ..., longest suffix
type Prob = [f64; OUTPUTS];

#[derive(Default)]
struct Gate {
    log_scale: f64,
    energy: f64,
}

impl Gate {
    fn trust(&self, n: u32, types: u16) -> f64 {
        let n = f64::from(n);
        n / (n + f64::from(types) * self.log_scale.exp())
    }

    fn learn(&mut self, g: f64, short: f64, local: f64) -> f64 {
        let prediction = g * local + (1. - g) * short;
        let grad = g * (1. - g) * (local - short) / prediction;
        self.energy += grad * grad;
        self.log_scale = (self.log_scale - 0.25 * grad / (1. + self.energy).sqrt()).clamp(-6., 6.);
        prediction
    }
}

// Intrusive lists avoid per-node allocation. Index zero denotes no edge.
// For the node array alone, zero also serves as the marginal root.
#[derive(Default)]
struct Node {
    child: u32,
    sibling: u32,
    first: u32,
    count: u32,
    types: u16,
    symbol: u8,
}

#[derive(Default)]
struct Edge {
    next: u32,
    count: u32,
    symbol: u8,
}

impl Node {
    fn bucket(&self, depth: usize) -> usize {
        (depth * 32 + self.count.ilog2() as usize) * 9 + self.types.ilog2() as usize
    }
}

struct Memory {
    nodes: Vec<Node>,
    edges: Vec<Edge>,
    gates: Vec<Gate>,
}

impl Memory {
    fn train(bytes: &[u8]) -> Result<Self> {
        if bytes.is_empty() || bytes.len() > (u32::MAX as usize - 1) / (D + 1) {
            return Err("unsupported corpus length".into());
        }
        let mut m = Memory {
            nodes: vec![Node::default()],
            edges: vec![Edge::default()],
            gates: (0..(D + 1) * 32 * 9).map(|_| Gate::default()).collect(),
        };
        for (i, &y) in bytes.iter().enumerate() {
            m.teach(&bytes[i.saturating_sub(D)..i], y);
        }
        Ok(m)
    }

    fn find(&self, parent: usize, symbol: u8) -> usize {
        let mut next = self.nodes[parent].child;
        while next != 0 {
            let item = &self.nodes[next as usize];
            if item.symbol == symbol {
                break;
            }
            next = item.sibling;
        }
        next as usize
    }

    fn branch(&mut self, parent: usize, symbol: u8) -> usize {
        let index = self.find(parent, symbol);
        if index != 0 {
            return index;
        }
        let index = self.nodes.len();
        self.nodes.push(Node {
            sibling: self.nodes[parent].child,
            symbol,
            ..Default::default()
        });
        self.nodes[parent].child = index as u32;
        index
    }

    fn teach(&mut self, context: &[u8], y: u8) {
        let mut short = FLOOR;
        let mut index = 0;
        for depth in 0..=context.len().min(D) {
            if depth > 0 {
                index = self.branch(index, context[context.len() - depth]);
            }
            let node = &mut self.nodes[index];
            let mut k = node.first;
            while k != 0 && self.edges[k as usize].symbol != y {
                k = self.edges[k as usize].next;
            }
            if node.count != 0 {
                let gate = &mut self.gates[node.bucket(depth)];
                let g = gate.trust(node.count, node.types);
                let local = f64::from(self.edges[k as usize].count) / f64::from(node.count);
                // The next depth uses this pre-update prediction, never the updated counts.
                short = gate.learn(g, short, local);
            }
            if k == 0 {
                k = self.edges.len() as u32;
                self.edges.push(Edge {
                    next: node.first,
                    count: 0,
                    symbol: y,
                });
                node.first = k;
                node.types += 1;
            }
            self.edges[k as usize].count += 1;
            node.count += 1;
        }
    }

    fn storage(&self, allocated: bool) -> usize {
        let capacity = |len, cap| if allocated { cap } else { len };
        size_of::<Self>()
            + capacity(self.gates.len(), self.gates.capacity()) * size_of::<Gate>()
            + capacity(self.nodes.len(), self.nodes.capacity()) * size_of::<Node>()
            + capacity(self.edges.len(), self.edges.capacity()) * size_of::<Edge>()
    }

    fn transfer(&self, from: usize, target: &mut Self, to: usize, minimum: u32) {
        let src = &self.nodes[from];
        let dst = &mut target.nodes[to];
        dst.types = src.types;
        dst.count = src.count;
        let mut edge = src.first;
        while edge != 0 {
            let e = &self.edges[edge as usize];
            target.edges.push(Edge {
                next: dst.first,
                symbol: e.symbol,
                count: e.count,
            });
            dst.first = (target.edges.len() - 1) as u32;
            edge = e.next;
        }
        let mut next = src.child;
        while next != 0 {
            let child = &self.nodes[next as usize];
            if child.count >= minimum {
                let index = target.branch(to, child.symbol);
                self.transfer(next as usize, target, index, minimum);
            }
            next = child.sibling;
        }
    }

    fn compact(mut self, budget: usize) -> Result<(Self, u32)> {
        // A child never has a higher count than its parent. Retaining full
        // frequency classes therefore needs no additional ancestor nodes.
        let mut bins = BTreeMap::<u32, (usize, usize)>::new();
        for node in &self.nodes {
            let bin = bins.entry(node.count).or_default();
            bin.0 += 1;
            bin.1 += usize::from(node.types);
        }
        let base = size_of::<Self>() + self.gates.capacity() * size_of::<Gate>();
        let (mut nodes, mut edges) = (self.nodes.len(), self.edges.len());
        let mut minimum = 1;
        for (freq, (n, e)) in bins {
            if base + nodes * size_of::<Node>() + edges * size_of::<Edge>() <= budget {
                break;
            }
            nodes -= n;
            edges -= e;
            minimum = freq + 1;
        }
        if nodes == 0 {
            return Err("budget too small for marginal".into());
        }
        let mut target = Self {
            nodes: Vec::with_capacity(nodes),
            edges: Vec::with_capacity(edges),
            gates: std::mem::take(&mut self.gates),
        };
        target.nodes.push(Node::default());
        target.edges.push(Edge::default());
        self.transfer(0, &mut target, 0, minimum);
        if target.nodes.len() != nodes
            || target.edges.len() != edges
            || target.storage(true) > budget
        {
            return Err("invalid pruned representation".into());
        }
        Ok((target, minimum))
    }

    fn path(&self, context: &[u8]) -> Vec<usize> {
        let mut index = 0;
        let mut path = vec![0];
        for &c in context.iter().rev().take(D) {
            index = self.find(index, c);
            if index == 0 {
                break;
            }
            path.push(index);
        }
        path
    }

    fn trust(&self, node: &Node, depth: usize, adaptive: bool) -> f64 {
        if adaptive {
            self.gates[node.bucket(depth)].trust(node.count, node.types)
        } else {
            Gate::default().trust(node.count, node.types)
        }
    }

    fn each(&self, node: &Node, mut emit: impl FnMut(usize, f64)) {
        let mut k = node.first;
        while k != 0 {
            let edge = &self.edges[k as usize];
            emit(
                edge.symbol as usize,
                f64::from(edge.count) / f64::from(node.count),
            );
            k = edge.next;
        }
    }

    // Short to long. Independent of the native reverse allocation of synaptic mass.
    fn distribution(&self, path: &[usize], limit: usize, adaptive: bool) -> Prob {
        let mut p = [FLOOR; OUTPUTS];
        for (depth, &k) in path.iter().take(limit + 1).enumerate() {
            let node = &self.nodes[k];
            let g = self.trust(node, depth, adaptive);
            for v in &mut p {
                *v *= 1. - g;
            }
            self.each(node, |i, freq| p[i] += g * freq);
        }
        p
    }

    // Long to short. Each firing neuron contributes one distinct distribution.
    // Synapses belong to a small active layer reused across variable contexts.
    fn native(&self, path: &[usize], circuit: &mut Circuit) -> Result<Prob> {
        let mut remainder = 1.;
        let mut edits = Vec::with_capacity((path.len() + 1) * OUTPUTS);
        for (depth, &k) in path.iter().enumerate().rev() {
            let node = &self.nodes[k];
            let g = self.trust(node, depth, true);
            let mut values = [0.; OUTPUTS];
            self.each(node, |i, freq| values[i] = remainder * g * freq);
            for (i, &value) in values.iter().enumerate() {
                let (synapse, _) = circuit.weight(2 * (depth + 1), i);
                edits.push((synapse, Weight::new(value as f32)?));
            }
            remainder *= 1. - g;
        }
        for i in 0..OUTPUTS {
            let (synapse, _) = circuit.weight(0, i);
            edits.push((synapse, Weight::new((remainder * FLOOR) as f32)?));
        }
        circuit.sim.set_synapse_weights(&edits)?;
        let drive = circuit.measure(&(0..=path.len()).collect::<Vec<_>>())?;
        let mut values = [0.; OUTPUTS];
        for (i, &v) in drive.iter().enumerate() {
            values[i] = f64::from(v);
        }
        Ok(values)
    }
}

#[derive(Default)]
struct Metric {
    count: usize,
    bits: f64,
    hits: usize,
    blocks: [f64; 10],
}

impl Metric {
    fn record(&mut self, p: Prob, y: usize, block: usize) -> Result<()> {
        if p.iter().any(|v| !v.is_finite() || *v <= 0.)
            || (p.iter().sum::<f64>() - 1.).abs() > 1e-10
        {
            return Err("invalid predictive distribution".into());
        }
        let bits = -p[y].log2();
        let best = (1..OUTPUTS).fold(0, |a, b| if p[b] > p[a] { b } else { a });
        self.hits += usize::from(best == y);
        self.bits += bits;
        self.blocks[block] += bits;
        self.count += 1;
        Ok(())
    }

    fn result(&self) -> Value {
        let n = self.count as f64;
        json!({"bytes":self.count, "hits":self.hits,"bpb":self.bits/n,
               "blocks":self.blocks.map(|v| v * 10. / n)})
    }
}

fn next_random(state: &mut u64) -> f64 {
    *state = state.wrapping_add(0x9e3779b97f4a7c15);
    let mut x = *state;
    x = (x ^ (x >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    x = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
    ((x ^ (x >> 31)) >> 11) as f64 / (1u64 << 53) as f64
}

fn verify(p: &Prob, native: &Prob) -> Result<f64> {
    let mut error: f64 = 0.;
    for (&a, &b) in p.iter().zip(native) {
        if !b.is_finite() || b < 0. {
            return Err("invalid membrane potential".into());
        }
        error = error.max((a - b).abs());
    }
    if error > 1e-5 || (native.iter().sum::<f64>() - 1.).abs() > 1e-5 {
        return Err("native trace discrepancy".into());
    }
    Ok(error)
}

fn generate(
    m: &mut Memory,
    index: Option<&Index>,
    circuit: &mut Circuit,
    prompt: &str,
    seed: u64,
) -> Result<Value> {
    let mut context = prompt.as_bytes().to_vec();
    let mut state = seed;
    let mut error: f64 = 0.;
    for _ in 0..160 {
        let path = activate(m, index, &context);
        let native = m.native(&path, circuit)?;
        error = error.max(verify(&m.distribution(&path, D, true), &native)?);
        let mut u = next_random(&mut state) * native.iter().sum::<f64>();
        let token = native
            .iter()
            .position(|&p| {
                u -= p;
                u < 0.
            })
            .ok_or("sampling failed")? as u8;
        context.push(token);
        if token == b'\n' {
            break;
        }
    }
    let completion = &context[prompt.len()..];
    Ok(
        json!({"seed":seed,"prompt":prompt,"bytes":completion,"ended":completion.last()==Some(&b'\n'),
              "text": String::from_utf8_lossy(completion), "error":error}),
    )
}

fn evaluate(
    m: &mut Memory,
    index: Option<&Index>,
    test: &[u8],
    circuit: &mut Circuit,
) -> Result<Value> {
    if test.is_empty() || !test.len().is_multiple_of(10) {
        return Err("ten equal sections required".into());
    }
    let mut scores = BTreeMap::<&str, Metric>::new();
    let mut error: f64 = 0.;
    let mut checks = vec![];
    for (i, &byte) in test.iter().enumerate() {
        let context = &test[i.saturating_sub(D)..i];
        let path = activate(m, index, context);
        let block = i / (test.len() / 10);
        let y = byte as usize;
        for (name, limit) in [("marginal", 0), ("bigram", 1), ("wb4", 4), ("wb10", D)] {
            scores.entry(name).or_default().record(
                m.distribution(&path, limit, false),
                y,
                block,
            )?;
        }
        let p = m.distribution(&path, D, true);
        scores.entry("adaptive").or_default().record(p, y, block)?;
        if i % 500 == 0 {
            let native = m.native(&path, circuit)?;
            error = error.max(verify(&p, &native)?);
            checks.push(json!({"offset":i,"p":&native[..]}));
        }
        let reversed = context.iter().rev().copied().collect::<Vec<_>>();
        let reverse_path = activate(m, index, &reversed);
        let scrambled = m.distribution(&reverse_path, D, true);
        scores
            .entry("reversed")
            .or_default()
            .record(scrambled, y, block)?;
    }
    let metrics = scores
        .into_iter()
        .map(|(k, v)| (k, v.result()))
        .collect::<BTreeMap<_, _>>();
    let mut samples = vec![];
    for prompt in ["I ", "The ", "What ", "My "] {
        for seed in 741..=744 {
            samples.push(generate(m, index, circuit, prompt, seed)?);
        }
    }
    Ok(
        json!({"metrics":metrics,"test_error":error,"checks":checks,"samples":samples,
              "nodes":m.nodes.len(), "edges":m.edges.len()-1,
              "bytes_used":m.storage(false),"bytes_allocated":m.storage(true),
              "gates":m.gates.iter().map(|v| v.log_scale).collect::<Vec<_>>() }),
    )
}

pub(super) fn run(args: &[String]) -> Result<()> {
    let mut circuit = Circuit::new(STAGES, OUTPUTS)?;
    let result = match args {
        [cmd, train, target] if cmd == "language-pack" => {
            Index::save(&std::fs::read(train)?, std::path::Path::new(target))?;
            json!({"file_bytes":std::fs::metadata(target)?.len(),"reversible":true})
        }
        [cmd, path, test] if cmd == "language-index" => {
            let (index, mut active) = Index::load(&std::fs::read(path)?)?;
            let heldout = std::fs::read(test)?;
            let mut report = evaluate(&mut active, Some(&index), &heldout, &mut circuit)?;
            report["active_allocated"] = json!(active.storage(true));
            report["bytes_allocated"] = json!(index.allocated() + active.storage(true));
            report["index_allocated"] = json!(index.allocated());
            report["file_bytes"] = json!(std::fs::metadata(path)?.len());
            for key in ["nodes", "edges", "bytes_used"] {
                report.as_object_mut().unwrap().remove(key);
            }
            report
        }
        [cmd, path, prompt, seed] if cmd == "complete-index" => {
            let (index, mut active) = Index::load(&std::fs::read(path)?)?;
            generate(
                &mut active,
                Some(&index),
                &mut circuit,
                prompt,
                seed.parse()?,
            )?
        }
        [cmd, train, test, budget] if cmd == "language-budget" => {
            let m = Memory::train(&std::fs::read(train)?)?;
            let allocated = m.storage(true);
            let used = m.storage(false);
            let (mut bounded, minimum) = m.compact(budget.parse()?)?;
            let heldout = std::fs::read(test)?;
            let mut report = evaluate(&mut bounded, None, &heldout, &mut circuit)?;
            report["minimum"] = json!(minimum);
            report["full_used"] = json!(used);
            report["full_allocated"] = json!(allocated);
            report["budget"] = json!(budget.parse::<usize>()?);
            report["layout"] = json!({"overhead":size_of::<Memory>() + bounded.gates.capacity()*size_of::<Gate>(),
                "node":size_of::<Node>(), "edge":size_of::<Edge>()});
            report
        }
        [cmd, train, test] if cmd == "language-test" => {
            let mut m = Memory::train(&std::fs::read(train)?)?;
            let heldout = std::fs::read(test)?;
            evaluate(&mut m, None, &heldout, &mut circuit)?
        }
        [cmd, train, prompt, seed] if cmd == "complete" => {
            let mut m = Memory::train(&std::fs::read(train)?)?;
            generate(&mut m, None, &mut circuit, prompt, seed.parse()?)?
        }
        _ => {
            return Err(
                "usage: fast_memory language-test TRAIN TEST | language-budget TRAIN TEST BYTES | complete TRAIN PROMPT SEED | language-pack TRAIN NEW_FILE | language-index FILE TEST | complete-index FILE PROMPT SEED".into(),
            );
        }
    };
    println!("{}", serde_json::to_string(&result)?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn pruning_keeps_ancestors_and_all_retained_probabilities() -> Result<()> {
        let input = b"abcabcabcz";
        let m = Memory::train(input)?;
        let bytes = m.storage(false);
        let (same, min) = Memory::train(input)?.compact(bytes)?;
        assert_eq!(min, 1);
        assert_eq!(
            same.distribution(&same.path(b"abc"), D, true),
            m.distribution(&m.path(b"abc"), D, true)
        );
        let (smaller, min) = Memory::train(input)?.compact(bytes - 1)?;
        assert_eq!(min, 2);
        assert_eq!(smaller.path(b"z"), vec![0]);
        for i in 0..=input.len() {
            let ctx = &input[..i];
            let mut active = m.path(ctx);
            active.retain(|&k| m.nodes[k].count >= min);
            assert_eq!(
                m.distribution(&active, D, true),
                smaller.distribution(&smaller.path(ctx), D, true)
            );
        }
        assert!(m.compact(10).is_err());
        Ok(())
    }

    #[test]
    fn adaptation_moves_towards_the_better_predictor() {
        for (prior, local) in [(0.01, 0.3), (0.25, 0.), (0.4, 0.4)] {
            let mut gate = Gate::default();
            let g = gate.trust(4, 2);
            let before = gate.learn(g, prior, local);
            let next = gate.trust(4, 2);
            let after = next * local + (1. - next) * prior;
            assert!(after >= before);
            assert_eq!(before == after, prior == local);
        }
    }

    #[test]
    fn unseen_bytes_back_off_to_a_normalized_marginal() -> Result<()> {
        let m = Memory::train(b"aba")?;
        assert_eq!(m.path(b"z"), vec![0]);
        let base = m.distribution(&[0], D, false);
        assert!((base[b'a' as usize] - (2. + 2. * FLOOR) / 5.).abs() < 1e-14);
        let after = m.distribution(&m.path(b"a"), D, false);
        assert!((after[b'b' as usize] - (1. + base[b'b' as usize]) / 2.).abs() < 1e-14);
        assert!(after.iter().all(|v| *v > 0.));
        assert!((1. - after.iter().sum::<f64>()).abs() < 1e-12);
        Ok(())
    }

    #[test]
    fn every_byte_and_missing_branches_match_the_simulation() -> Result<()> {
        let mut bytes = (0..=255).collect::<Vec<u8>>();
        bytes.extend_from_slice(b"erre\nerre\n");
        let m = Memory::train(&bytes)?;
        let mut circuit = Circuit::new(STAGES, OUTPUTS)?;
        for context in [&b"erre\nerre"[..], b"", &[0, 255], b"e", &[127, 128, 129]] {
            let path = m.path(context);
            let native = m.native(&path, &mut circuit)?;
            assert!(verify(&m.distribution(&path, D, true), &native)? < 1e-6);
        }
        Ok(())
    }

    #[test]
    fn deterministic_generation_stops_on_a_sampled_newline() -> Result<()> {
        let mut m = Memory::train(b"I see\nI see\nI see\n")?;
        let mut circuit = Circuit::new(STAGES, OUTPUTS)?;
        let first = generate(&mut m, None, &mut circuit, "I ", 742)?;
        assert_eq!(first, generate(&mut m, None, &mut circuit, "I ", 742)?);
        assert_eq!(first["ended"], true);
        let text = first["text"].as_str().unwrap();
        assert!(text.ends_with('\n'));
        assert_eq!(text.matches('\n').count(), 1);
        Ok(())
    }
}
