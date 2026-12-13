//! Answer extraction in a paragraph and a separate readout over proposed spans.
//! Question overlap is available at several distances. No article IDs or offsets
//! from annotated answers are observable at prediction time.
use super::{Query, Word, joined, mix};

fn scale(x: usize) -> u64 {
    match x {
        0..=4 => x as u64,
        5..=7 => 5,
        8..=12 => 6,
        13..=20 => 7,
        21..=40 => 8,
        _ => 9,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn example() -> (Batch, Vec<Tips>) {
        let batch = Batch {
            words: ["Ada", "saw", "Liam", "Who", "whom"]
                .into_iter()
                .map(String::from)
                .collect(),
            sentences: vec![vec![0, 1, 2]],
            queries: (0..2)
                .map(|k| Query {
                    sentence: 0,
                    anchor: None,
                    group: 0,
                    question: vec![3 + k, 1],
                })
                .collect(),
        };
        let tips = (0..2)
            .map(|k| Tips {
                spans: vec![(0, 1), (2, 3)],
                gaps: vec![0., 0.4],
                anchor: Some(1),
                code: k,
            })
            .collect();
        (batch, tips)
    }

    #[test]
    fn only_question_modes_can_distinguish() -> Result<()> {
        for mode in [
            Mode::Order,
            Mode::Edges,
            Mode::Relation,
            Mode::Full,
            Mode::Evidence,
        ] {
            let (batch, tips) = example();
            let rows = generate(&batch, &tips, mode, 2048)?;
            assert_eq!(
                rows[0] == rows[1],
                matches!(mode, Mode::Order | Mode::Edges)
            );
        }
        Ok(())
    }

    #[test]
    fn native_feedback_can_promote_a_later_span() -> Result<()> {
        for mode in [Mode::Full, Mode::Evidence] {
            let (batch, tips) = example();
            let fitted = run(Request::Train {
                mode,
                width: 2048,
                batch,
                tips,
                labels: vec![vec![0], vec![1]],
                epochs: 5,
            })?;
            let state = serde_json::from_value(fitted["state"].clone())?;
            let (batch, tips) = example();
            let result = run(Request::Predict {
                mode,
                state,
                batch,
                tips,
            })?;
            let rows: Vec<Vec<f32>> = serde_json::from_value(result)?;
            assert!(rows[0][0] > rows[0][1] && rows[1][1] > rows[1][0]);
        }
        Ok(())
    }

    #[test]
    fn reject_repeated_candidates_and_outside_labels() -> Result<()> {
        let (batch, mut tips) = example();
        tips[1].spans[1] = (0, 1);
        assert!(generate(&batch, &tips, Mode::Relation, 64).is_err());
        let (batch, tips) = example();
        assert!(
            run(Request::Train {
                mode: Mode::Order,
                width: 64,
                batch,
                tips,
                labels: vec![vec![2], vec![1]],
                epochs: 1
            })
            .is_err()
        );
        let (batch, mut tips) = example();
        tips[0].gaps[1] = -0.1;
        assert!(generate(&batch, &tips, Mode::Order, 64).is_err());
        Ok(())
    }

    #[test]
    fn common_cues_cancel_and_other_scores_are_stable() -> Result<()> {
        let mut net = Readout::new(12, 2)?;
        let rows = vec![vec![1, 3], vec![1, 2]];
        let mut stats = Stats::default();
        correction(&mut net, &rows, &[1], Mode::Full, &mut stats)?;
        assert!(net.rows[1].is_empty());
        let v = evaluate(&mut net, &rows, Mode::Full)?;
        assert!((v[1] - v[0] - 1.).abs() < 1e-6);
        assert_eq!(evaluate(&mut net, &[vec![1, 6]], Mode::Full)?, vec![0.]);
        Ok(())
    }

    #[test]
    fn paragraph_only_accepts_longer_sequences_for_extraction() -> Result<()> {
        let (mut batch, _) = example();
        batch.sentences[0] = vec![0; 850];
        assert!(check_batch(&batch, Task::Locate).is_err());
        check_batch(&batch, Task::Extract)?;
        batch.sentences[0].resize(1025, 0);
        assert!(check_batch(&batch, Task::Extract).is_err());
        Ok(())
    }
}

use super::{Batch, Changes, MAX_INPUTS, Readout, Result, Snapshot, Stats, Task, check_batch};
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Deserialize, Clone, Copy, PartialEq, Debug)]
#[serde(rename_all = "snake_case")]
pub(in super::super) enum Mode {
    Order,
    Edges,
    Relation,
    Full,
    Evidence,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(in super::super) struct Tips {
    spans: Vec<(usize, usize)>,
    gaps: Vec<f64>,
    anchor: Option<usize>,
    code: u16,
}

#[derive(Deserialize)]
#[serde(tag = "phase", rename_all = "snake_case", deny_unknown_fields)]
pub(in super::super) enum Request {
    Train {
        mode: Mode,
        width: usize,
        batch: Batch,
        tips: Vec<Tips>,
        labels: Vec<Vec<usize>>,
        epochs: usize,
    },
    Predict {
        mode: Mode,
        state: Snapshot,
        batch: Batch,
        tips: Vec<Tips>,
    },
}

fn bucket(d: f64) -> u64 {
    [0., 0.04, 0.09, 0.18, 0.3, 0.5, 0.8, 1.2, 2., 4.].partition_point(|&v| v < d) as u64
}

fn linkcode(a: &Place) -> u64 {
    a.link + 4 * a.density + 256 * a.sentence
}

fn order(c: &Tips, k: usize, put: &mut impl FnMut(u64, u64)) {
    let d = bucket(c.gaps[k]);
    let second = bucket(*c.gaps.get(1).unwrap_or(&0.));
    let rank = k as u64;
    put(400, rank);
    put(401, d);
    put(402, joined(rank, d));
    put(403, joined(rank, second));
    put(404, joined(d, second));
    put(405, joined(rank, bucket(*c.gaps.last().unwrap())));
    if k > 0 {
        put(406, bucket(c.gaps[k] - c.gaps[k - 1]));
    }
    if k + 1 < c.spans.len() {
        put(407, bucket(c.gaps[k + 1] - c.gaps[k]));
    }
}

fn edge_features(words: &[&Word], a: usize, b: usize, put: &mut impl FnMut(u64, u64)) {
    let left = words[a];
    let begin = words[a + 1];
    let end = words[b];
    let right = words[b + 1];
    let width = scale(b - a);
    let form = joined(begin.form, end.form);
    put(0, width);
    put(1, form);
    put(2, joined(form, width));
    put(3, joined(left.word, right.word));
    put(4, joined(left.form, right.form));
    put(5, joined(begin.word, end.word));
    put(
        6,
        joined(joined(left.form, begin.form), joined(end.form, right.form)),
    );
    for (j, w) in [left, begin, end, right].into_iter().enumerate() {
        let t = 10 + 12 * j as u64;
        put(t, w.word);
        put(t + 1, w.form);
        put(t + 2, w.tail);
        put(t + 3, joined(w.word, width));
        put(t + 4, joined(w.form, width));
    }
    for (j, (u, v)) in [(left, begin), (end, right)].into_iter().enumerate() {
        let t = 60 + 10 * j as u64;
        put(t, joined(u.word, v.form));
        put(t + 1, joined(u.form, v.word));
        put(t + 2, joined(u.form, v.form));
        put(t + 3, joined(u.word, v.word));
        put(t + 4, joined(u.word, form));
        put(t + 5, joined(v.word, form));
    }
    let body = &words[a + 1..=b];
    let mut counts = [0usize; 5];
    let mut stops = 0;
    let mut shape = 0;
    for w in body {
        counts[kind(w) as usize] += 1;
        stops += usize::from(stop(w));
        shape = joined(shape, w.form);
    }
    put(80, shape);
    put(81, scale(stops));
    put(82, scale(a));
    put(83, scale(words.len() - b - 2));
    for (j, n) in counts.iter().enumerate().skip(1) {
        put(84 + j as u64, scale(*n));
        put(90 + j as u64, u64::from(*n == b - a));
    }
}

impl Context {
    fn relation(&self, words: &[&Word], c: &Tips, k: usize, put: &mut impl FnMut(u64, u64)) {
        let (a, b) = c.spans[k];
        let first = words[a + 1];
        let last = words[b];
        let width = scale(b - a);
        let gate = u64::from(c.code);
        let inside = &self.places[a + 1..=b];
        let n = inside.iter().filter(|w| w.link >= 2).count();
        let rare = inside.iter().filter(|w| w.link == 3).count();
        let pattern = joined(first.form, last.form);
        let agrees = u64::from(n == b - a) + 2 * u64::from(n > 0) + 4 * u64::from(rare > 0);
        let near = inside[0].left * 11 + inside[b - a - 1].right;
        let window = self.places[a].link * 64
            + self.places[a + 1].link * 16
            + self.places[b].link * 4
            + self.places[b + 1].link;
        let best = inside.iter().map(|x| x.density).max().unwrap();
        let clause = inside.iter().map(|x| x.sentence).max().unwrap();
        put(101, scale(n));
        put(102, scale(rare));
        put(103, near);
        put(104, agrees);
        put(105, best);
        put(106, clause);
        put(107, window);
        put(108, linkcode(&self.places[a + 1]));
        put(109, linkcode(&self.places[b]));
        put(110, joined(agrees, width));
        put(111, joined(best, pattern));
        put(112, joined(near, pattern));
        for (j, g) in [self.first, self.head, gate].into_iter().enumerate() {
            let t = 120 + j as u64 * 24;
            for (ix, val) in [
                first.form,
                last.form,
                pattern,
                width,
                agrees,
                near,
                window,
                best,
                clause,
                first.word,
                last.word,
                words[a].word,
                words[b + 1].word,
                joined(pattern, width),
                joined(first.form, words[a].form),
                joined(last.form, words[b + 1].form),
                joined(width, agrees),
                joined(pattern, agrees),
            ]
            .into_iter()
            .enumerate()
            {
                put(t + ix as u64, joined(g, val));
            }
        }
        if let Some(p) = c.anchor {
            let side = if b <= p {
                0
            } else if a > p {
                1
            } else {
                2
            };
            let t = joined(gate, side);
            put(200, t);
            put(201, joined(t, width));
            put(202, joined(t, pattern));
            put(203, joined(t, scale(a.abs_diff(p))));
            put(204, joined(t, scale((b - 1).abs_diff(p))));
            put(205, joined(t, words[a].word));
            put(206, joined(t, words[b + 1].word));
            put(207, joined(t, words[p + 1].word));
            put(208, joined(t, joined(first.form, words[a].form)));
            put(209, joined(t, joined(last.form, words[b + 1].form)));
        }
    }
}

// A separate answerability readout observes the question and all the text.
// It has no access to the second readout's decision, even while training.
fn evidence(
    ctx: &Context,
    words: &[&Word],
    q: &Query,
    vocab: &[Word],
    tips: &Tips,
    put: &mut impl FnMut(u64, u64),
) {
    let mut missing = [0usize; 5];
    let mut total = [0usize; 5];
    let mut partial = 0;
    let mut pairs = 0;
    let mut longest = 0;
    let mut run = 0;
    for (j, &id) in q.question.iter().enumerate() {
        let w = &vocab[id];
        let class = kind(w) as usize;
        let found = words.iter().any(|t| t.word == w.word);
        total[class] += 1;
        if !found {
            missing[class] += 1;
            partial += usize::from(w.letters.len() > 3 && !words.iter().any(|t| t.pre == w.pre));
            put(500, w.word);
            put(501, w.tail);
            put(502, joined(ctx.first, w.form));
            put(503, joined(w.form, scale(j)));
        }
        put(504, joined(w.word, u64::from(found)));
        put(505, joined(w.form, u64::from(found)));
        put(506, w.word);
        if j > 0
            && words
                .windows(2)
                .any(|p| p[0].word == vocab[q.question[j - 1]].word && p[1].word == w.word)
        {
            pairs += 1;
            run += 1;
            longest = longest.max(run);
        } else {
            run = 0;
        }
    }
    let missing_total = missing.iter().sum::<usize>();
    let size = q.question.len();
    let phrase = ctx.places.iter().map(|p| p.sentence).max().unwrap();
    put(507, 0);
    put(508, ctx.first);
    put(509, ctx.head);
    for (i, (a, b)) in missing.iter().zip(total).enumerate() {
        put(510 + i as u64, scale(*a));
        put(515 + i as u64, joined(scale(*a), scale(b)));
    }
    for (i, v) in [
        scale(size),
        scale(missing_total),
        scale(partial),
        (10 * missing_total / size) as u64,
        scale(pairs),
        scale(longest),
        phrase,
        scale(tips.spans[0].1 - tips.spans[0].0),
        bucket(*tips.gaps.get(1).unwrap_or(&0.)),
        bucket(*tips.gaps.last().unwrap()),
        scale(size - pairs),
        scale(words.len() / 10),
    ]
    .into_iter()
    .enumerate()
    {
        put(520 + i as u64, v);
        put(540 + i as u64, joined(ctx.first, v));
        put(560 + i as u64, joined(scale(missing_total), v));
    }
}

fn features(
    words: &[&Word],
    q: &Query,
    vocab: &[Word],
    tips: &Tips,
    mode: Mode,
    width: usize,
) -> Vec<Vec<usize>> {
    let ctx = matches!(mode, Mode::Relation | Mode::Full | Mode::Evidence)
        .then(|| Context::new(words, q, vocab));
    let n = if mode == Mode::Evidence {
        1
    } else {
        tips.spans.len()
    };
    (0..n)
        .map(|k| {
            let mut cue = Vec::with_capacity(150);
            let mut put = |tag, value| cue.push(mix(joined(tag, value)) as usize % width);
            let (a, b) = tips.spans[k];
            if matches!(mode, Mode::Order | Mode::Full) {
                order(tips, k, &mut put);
            }
            if mode != Mode::Order {
                edge_features(words, a, b, &mut put);
                if let Some(ctx) = &ctx {
                    ctx.relation(words, tips, k, &mut put);
                    if mode == Mode::Evidence {
                        evidence(ctx, words, q, vocab, tips, &mut put);
                    }
                }
            }
            cue.sort_unstable();
            cue.dedup();
            cue
        })
        .collect()
}

fn generate(
    batch: &Batch,
    tips: &[Tips],
    mode: Mode,
    width: usize,
) -> Result<Vec<Vec<Vec<usize>>>> {
    check_batch(batch, Task::Extract)?;
    if tips.len() != batch.queries.len()
        || tips.len() > 100_000
        || !(2..=MAX_INPUTS).contains(&width)
    {
        return Err("invalid review dimensions".into());
    }
    let vocab = batch.words.iter().map(|w| Word::new(w)).collect::<Vec<_>>();
    let edge = Word::default();
    let mut result = Vec::with_capacity(tips.len());
    for (q, c) in batch.queries.iter().zip(tips) {
        let s = &batch.sentences[q.sentence];
        if !(1..=8).contains(&c.spans.len())
            || c.spans.len() != c.gaps.len()
            || c.gaps[0] != 0.
            || c.spans
                .iter()
                .enumerate()
                .any(|(i, &(a, b))| a >= b || b > s.len() || c.spans[..i].contains(&(a, b)))
            || c.gaps.iter().any(|d| !d.is_finite())
            || c.gaps.windows(2).any(|v| v[0] > v[1])
            || c.code > 255
            || c.anchor.is_some_and(|p| p >= s.len())
        {
            return Err("malformed proposed spans".into());
        }
        let mut words = vec![&edge];
        words.extend(s.iter().map(|&j| &vocab[j]));
        words.push(&edge);
        result.push(features(&words, q, &vocab, c, mode, width));
    }
    Ok(result)
}

fn evaluate(net: &mut Readout, cues: &[Vec<usize>], mode: Mode) -> Result<Vec<f32>> {
    if mode == Mode::Evidence {
        return net.present(&cues[0]);
    }
    cues.iter()
        .map(|row| {
            let response = net.present(row)?;
            Ok(response[0] - response[1])
        })
        .collect()
}

fn correction(
    net: &mut Readout,
    rows: &[Vec<usize>],
    targets: &[usize],
    mode: Mode,
    stats: &mut Stats,
) -> Result<()> {
    let score = evaluate(net, rows, mode)?;
    if targets.is_empty() || targets.iter().any(|&i| i >= score.len()) {
        return Err("invalid review supervision".into());
    }
    // Lowest rank resolves a tie among valid targets and among their rivals.
    let top = |correct| {
        (0..score.len())
            .filter(|i| targets.contains(i) == correct)
            .reduce(|a, b| if score[a] >= score[b] { a } else { b })
    };
    if let (Some(a), Some(b)) = (top(true), top(false)) {
        let gap = 1. + f64::from(score[b]) - f64::from(score[a]);
        if gap > 0. {
            let mut d = Changes::new();
            for (j, delta) in [(a, 1), (b, -1)] {
                let (r, out) = if mode == Mode::Evidence {
                    (0, j)
                } else {
                    (j, 0)
                };
                for &i in &rows[r] {
                    *d.entry((i, out)).or_default() += delta;
                    if mode != Mode::Evidence {
                        *d.entry((i, 1)).or_default() -= delta;
                    }
                }
            }
            d.retain(|_, v| *v != 0);
            stats.update(net, None, d, gap)?;
        }
    }
    net.learned += 1;
    Ok(())
}

pub(in super::super) fn run(req: Request) -> Result<Value> {
    match req {
        Request::Train {
            mode,
            width,
            batch,
            tips,
            labels,
            epochs,
        } => {
            if !(1..=8).contains(&epochs) || labels.len() != tips.len() {
                return Err("invalid review course".into());
            }
            let cues = generate(&batch, &tips, mode, width)?;
            let mut net = Readout::new(width, 2)?;
            let mut reports = Vec::new();
            for t in 0..epochs {
                let mut ids = (0..tips.len()).collect::<Vec<_>>();
                ids.sort_unstable_by_key(|&i| mix(((21003 + t as u64) << 32) + i as u64));
                let mut stats = Stats::default();
                for i in ids {
                    correction(&mut net, &cues[i], &labels[i], mode, &mut stats)?;
                }
                reports.push(stats.report());
            }
            Ok(json!({"state":net.snapshot(true),"stats":reports}))
        }
        Request::Predict {
            mode,
            state,
            batch,
            tips,
        } => {
            if state.outputs != 2 {
                return Err("wrong review output count".into());
            }
            let cues = generate(&batch, &tips, mode, state.rows.len())?;
            let mut net = Readout::restore(&state)?;
            let rows = cues
                .iter()
                .map(|v| evaluate(&mut net, v, mode))
                .collect::<Result<Vec<_>>>()?;
            Ok(json!(rows))
        }
    }
}

fn kind(w: &Word) -> u64 {
    match w.letters.first() {
        Some(c) if c.is_numeric() => 3,
        Some(c) if c.is_alphabetic() => {
            if w.form % 5 == 1 || w.form == 7 {
                1
            } else {
                2
            }
        }
        Some(_) => 4,
        None => 0,
    }
}

fn stop(w: &Word) -> bool {
    matches!(w.letters.as_slice(), ['.'] | ['!'] | ['?'] | [';'])
}

#[derive(Default, Clone)]
struct Place {
    link: u64,
    left: u64,
    right: u64,
    left_word: u64,
    right_word: u64,
    density: u64,
    sentence: u64,
}

pub(super) struct Context {
    first: u64,
    head: u64,
    places: Vec<Place>,
}

impl Context {
    // Words include one empty position at each edge, as do the derived places.
    pub(super) fn new(words: &[&Word], q: &Query, vocab: &[Word]) -> Self {
        let first = vocab[q.question[0]].word;
        let head = joined(first, q.question.get(1).map_or(0, |&i| vocab[i].word));
        let n = words.len();
        let mut places = vec![Place::default(); n];
        let mut prefix = vec![0usize; n + 1];
        let mut prev = None;
        let mut start = 1;
        for i in 1..n - 1 {
            let w = words[i];
            let mut k = 0;
            for &j in &q.question {
                let other = &vocab[j];
                if w.word == other.word {
                    k = if w.letters.len() > 3 { 3 } else { 2 };
                    break;
                }
                if w.letters.len() >= 4 && w.pre == other.pre {
                    k = 1;
                }
            }
            places[i].link = k;
            let mut hits = 0;
            if k == 1 || k == 3 {
                hits = 1;
            }
            prefix[i + 1] = prefix[i] + hits;
            let (d, l) = prev.map_or((10, 0), |(j, t)| (scale(i - j), t));
            places[i].left = d;
            places[i].left_word = l;
            if hits > 0 {
                prev = Some((i, w.word));
            }
            if stop(w) || i == n - 2 {
                let total = prefix[i + 1] - prefix[start];
                for h in &mut places[start..=i] {
                    h.sentence = total.min(8) as u64;
                }
                start = i + 1;
            }
        }
        let mut next = None;
        for i in (1..n - 1).rev() {
            let (d, r) = next.map_or((10, 0), |(j, t)| (scale(j - i), t));
            let x = &mut places[i];
            x.right = d;
            x.right_word = r;
            if x.link == 1 || x.link == 3 {
                next = Some((i, words[i].word));
            }
            let count = |d: usize| prefix[(i + d + 1).min(n - 1)] - prefix[i.saturating_sub(d)];
            x.density = (count(5).min(5) * 9 + count(15).min(8)) as u64;
        }
        Self {
            first,
            head,
            places,
        }
    }

    pub(super) fn boundary(&self, i: usize, words: &[&Word], width: usize, cue: &mut Vec<usize>) {
        let mut emit = |k, v| cue.push(mix(joined(k, v)) as usize % width);
        let q = self.first;
        let h = self.head;
        let before = words[i];
        let w = words[i + 1];
        let after = words[i + 2];
        let f = w.form;
        let shape = kind(w);
        let a = &self.places[i + 1];
        let window = self.places[i].link * 16 + a.link * 4 + self.places[i + 2].link;
        let lr = a.left * 11 + a.right;
        emit(0, 0);
        emit(1, w.word);
        emit(2, before.word);
        emit(3, after.word);
        emit(4, w.tail);
        emit(5, f);
        emit(6, joined(f, before.form));
        emit(7, joined(f, after.form));
        emit(8, joined(before.word, f));
        emit(9, joined(after.word, f));
        emit(10, joined(q, w.word));
        emit(11, joined(q, before.word));
        emit(12, joined(q, after.word));
        emit(13, joined(q, f));
        emit(14, joined(h, f));
        emit(15, joined(q, joined(f, before.form)));
        emit(16, joined(q, joined(f, after.form)));
        emit(17, q);
        emit(18, h);
        emit(19, joined(h, w.word));
        emit(20, a.link);
        emit(21, window);
        emit(22, joined(window, shape));
        emit(23, joined(a.link, w.word));
        emit(24, joined(q, window));
        emit(25, joined(h, window));
        emit(26, joined(q, joined(shape, a.link)));
        emit(27, lr);
        emit(28, joined(q, lr));
        emit(29, joined(shape, lr));
        emit(30, joined(q, joined(shape, lr)));
        emit(31, a.density);
        emit(32, joined(a.density, shape));
        emit(33, joined(a.density, a.link));
        emit(34, a.sentence);
        emit(35, joined(a.sentence, shape));
        emit(36, joined(a.sentence, a.link));
        emit(37, joined(q, joined(a.density, shape)));
        emit(38, joined(a.left_word, a.left));
        emit(39, joined(a.right_word, a.right));
        emit(40, joined(h, before.word));
        emit(41, joined(h, after.word));
        emit(42, joined(q, joined(a.left_word, a.left)));
        emit(43, joined(q, joined(a.right_word, a.right)));
        emit(44, scale(i));
        emit(45, joined(scale(i), shape));
        cue.sort_unstable();
        cue.dedup();
    }
}
