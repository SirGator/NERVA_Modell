//! Answer contiguous questions by learning an event position and conditional
//! boundary currents. No role inventory, answer choices or syntax at inference.
use super::continuation::{Changes, Stats};
use super::{MAX_INPUTS, Readout, Result, Snapshot};
use serde::Deserialize;
use serde_json::{Value, json};

#[path = "review.rs"]
pub(super) mod review;

#[derive(Clone, Copy, PartialEq, Deserialize)]
#[serde(rename_all = "snake_case")]
pub(super) enum Task {
    Locate,
    Read,
    Link,
    Extract,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Query {
    sentence: usize,
    question: Vec<usize>,
    group: u16,
    anchor: Option<usize>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Batch {
    words: Vec<String>,
    sentences: Vec<Vec<usize>>,
    queries: Vec<Query>,
}

#[derive(Deserialize)]
#[serde(tag = "phase", rename_all = "snake_case", deny_unknown_fields)]
pub(super) enum Request {
    Train {
        task: Task,
        width: usize,
        batch: Batch,
        targets: Vec<(usize, usize)>,
        epochs: usize,
    },
    ContinueExtract {
        state: Snapshot,
        batch: Batch,
        targets: Vec<Point>,
        epochs: usize,
    },
    Predict {
        task: Task,
        state: Snapshot,
        batch: Batch,
        details: bool,
    },
}

fn mix(mut x: u64) -> u64 {
    x ^= x >> 30;
    x = x.wrapping_mul(0xbf58476d1ce4e5b9);
    x ^= x >> 27;
    x = x.wrapping_mul(0x94d049bb133111eb);
    x ^ (x >> 31)
}

fn encoded(chars: impl Iterator<Item = char>) -> u64 {
    chars.fold(1u64, |acc, c| {
        acc.wrapping_mul(1_114_113).wrapping_add(c as u64 + 1)
    })
}

#[derive(Default, Clone)]
struct Word {
    word: u64,
    form: u64,
    pre: u64,
    tail: u64,
    last: u64,
    letters: Vec<char>,
}

impl Word {
    fn new(raw: &str) -> Self {
        let letters = raw.to_lowercase().chars().collect::<Vec<_>>();
        let mut shape = 0;
        for c in raw.chars().take(6) {
            let code = if c.is_uppercase() {
                1
            } else if c.is_lowercase() {
                2
            } else if c.is_numeric() {
                3
            } else {
                4
            };
            if shape % 5 != code {
                shape = 5 * shape + code;
            }
        }
        Self {
            word: encoded(letters.iter().copied()),
            form: shape,
            pre: encoded(letters.iter().copied().take(3)),
            tail: encoded(letters.iter().rev().copied().take(3)),
            last: encoded(letters.iter().rev().copied().take(2)),
            letters,
        }
    }
}

fn joined(x: u64, y: u64) -> u64 {
    mix(x.wrapping_add(43)) ^ y
}

fn locate(word: &Word, query: &Query, vocab: &[Word], emit: &mut impl FnMut(u64, u64)) {
    let mut best = (0, 0, false);
    let mut k = 0;
    for (j, &idx) in query.question.iter().enumerate() {
        let other = &vocab[idx];
        let common = word
            .letters
            .iter()
            .zip(&other.letters)
            .take_while(|(a, b)| a == b)
            .count();
        let same = word.letters == other.letters;
        let key = (if same { usize::MAX } else { common }, common, same);
        if key > best {
            best = key;
            k = j;
        }
    }
    let (_, n, exact) = best;
    let other = &vocab[query.question[k]];
    let a = word.letters.len() - n;
    let b = other.letters.len() - n;
    let shared = n.min(6) as u64;
    let tag = (shared << 1) + u64::from(exact);
    let rem = (a.min(5) * 6 + b.min(5)) as u64;
    emit(10, tag);
    emit(11, rem);
    emit(12, joined(rem, tag));
    emit(13, joined(word.last, tag));
    emit(14, joined(word.word, u64::from(exact)));
    emit(15, joined(word.form, tag));
    if n > 0 {
        emit(16, other.word);
        emit(17, joined(word.word, other.word));
        emit(18, joined(k as u64, tag));
        emit(19, joined(otherside(query.question.len(), k), tag));
    }
}
fn otherside(len: usize, k: usize) -> u64 {
    (len - 1 - k) as u64
}

fn signals(
    idx: usize,
    words: &[&Word],
    query: &Query,
    vocab: &[Word],
    width: usize,
    echo: &[u64],
    cue: &mut Vec<usize>,
) {
    let before = words[idx];
    let w = words[idx + 1];
    let after = words[idx + 2];
    let mut emit = |kind: u64, v: u64| cue.push(mix(joined(kind, v)) as usize % width);
    emit(0, 0);
    emit(1, w.word);
    emit(2, w.pre);
    emit(3, w.last);
    emit(4, w.tail);
    emit(5, before.word);
    emit(6, after.word);
    emit(7, w.form);
    emit(8, joined(before.form, w.form));
    emit(9, joined(after.form, w.form));
    if let Some(p) = query.anchor {
        let g = u64::from(query.group);
        let side = if idx < p {
            0
        } else if idx > p {
            2
        } else {
            1
        };
        let dist = idx.abs_diff(p);
        let lag = side * 16
            + match dist {
                0..=6 => dist as u64,
                7..=10 => 7,
                11..=16 => 8,
                _ => 9,
            };
        let relative = joined(g, side);
        let when = joined(g, lag);
        let pivot = words[p + 1];
        emit(20, lag);
        emit(21, joined(side, w.form));
        emit(22, joined(w.word, side));
        emit(23, joined(before.word, side));
        emit(24, joined(after.word, side));
        emit(25, joined(when, w.form));
        emit(26, g);
        emit(27, relative);
        emit(28, when);
        emit(29, joined(g, w.word));
        emit(30, joined(g, w.form));
        emit(31, joined(g, w.last));
        emit(32, joined(relative, w.form));
        emit(33, joined(g, before.word));
        emit(34, joined(g, after.word));
        emit(35, joined(relative, pivot.word));
        emit(36, joined(relative, pivot.last));
        emit(37, joined(relative, words[p].word));
        emit(38, joined(when, pivot.last));
        emit(39, joined(when, words[p].word));
        emit(40, joined(relative, words[p + 2].word));
        if !echo.is_empty() {
            // Only lexical coincidences are added. No answer offsets enter this channel.
            let here = echo[idx + 1];
            let window = echo[idx] + 4 * here + 16 * echo[idx + 2];
            emit(41, here);
            emit(42, window);
            emit(43, joined(window, w.form));
            emit(44, joined(window, side));
            emit(45, joined(here, w.word));
            emit(46, joined(here, w.last));
            emit(47, joined(g, window));
            emit(48, joined(g, here));
            emit(49, joined(lag, here));
            emit(50, joined(lag, window));
        }
    } else {
        locate(w, query, vocab, &mut emit);
    }
    cue.sort_unstable();
    cue.dedup();
}

type Point = (usize, usize);
type Volts = [f32; 3];

#[derive(Clone, Copy)]
struct Choice {
    span: Point,
    value: f64,
}

fn check_batch(batch: &Batch, task: Task) -> Result<()> {
    let n = batch.words.len();
    let valid = |line: &[usize], max: usize| {
        !line.is_empty() && line.len() <= max && line.iter().all(|i| *i < n)
    };
    if n == 0
        || n > 600_000
        || batch.words.iter().any(|w| w.is_empty() || w.len() > 4096)
        || batch.sentences.len() > 100_000
        || batch
            .sentences
            .iter()
            .any(|s| !valid(s, if task == Task::Extract { 1024 } else { 512 }))
        || !(1..=240_000).contains(&batch.queries.len())
    {
        return Err("invalid event vocabulary or sentences".into());
    }
    for q in &batch.queries {
        if q.sentence >= batch.sentences.len()
            || !valid(&q.question, 64)
            || match (task, q.anchor) {
                (Task::Locate | Task::Extract, None) => q.group != 0,
                (Task::Read | Task::Link, Some(j)) => {
                    j >= batch.sentences[q.sentence].len() || q.group > 255
                }
                _ => true,
            }
        {
            return Err("invalid event query".into());
        }
    }
    Ok(())
}

#[derive(Default)]
struct Activity {
    cues: Vec<Vec<usize>>,
    volts: Vec<Volts>,
}
impl Activity {
    fn present(
        &mut self,
        net: &mut Readout,
        task: Task,
        query: &Query,
        ids: &[usize],
        vocab: &[Word],
    ) -> Result<()> {
        let edge = Word::default();
        let mut words = Vec::with_capacity(ids.len() + 2);
        words.push(&edge);
        words.extend(ids.iter().map(|&j| &vocab[j]));
        words.push(&edge);
        self.volts.clear();
        let echo: Vec<u64> = if task == Task::Link {
            words
                .iter()
                .map(|word| {
                    query
                        .question
                        .iter()
                        .map(|&j| {
                            let other = &vocab[j];
                            if word.letters == other.letters {
                                2
                            } else if word.letters.len() >= 3 && word.pre == other.pre {
                                1
                            } else {
                                0
                            }
                        })
                        .max()
                        .unwrap_or_default()
                })
                .collect()
        } else {
            Vec::new()
        };
        if self.cues.len() < ids.len() {
            self.cues.resize_with(ids.len(), || Vec::with_capacity(36));
        }
        let context = (task == Task::Extract).then(|| review::Context::new(&words, query, vocab));
        for (i, cue) in self.cues.iter_mut().take(ids.len()).enumerate() {
            cue.clear();
            if let Some(ctx) = &context {
                ctx.boundary(i, &words, net.rows.len(), cue);
            } else {
                signals(i, &words, query, vocab, net.rows.len(), &echo, cue);
            }
            let result = net.present(cue)?;
            self.volts.push([result[0], result[1], result[2]]);
        }
        Ok(())
    }
    fn score(&self, (a, b): Point, task: Task) -> f64 {
        if task == Task::Locate {
            return f64::from(self.volts[a][0]);
        }
        2. * (f64::from(self.volts[a][0]) + f64::from(self.volts[b - 1][1]))
            + self.volts[a..b]
                .iter()
                .map(|v| f64::from(v[2]))
                .sum::<f64>()
    }
    fn add(&self, d: &mut Changes, (a, b): Point, sign: i32, task: Task) {
        let mut visit = |i: usize, j: usize, n: i32| {
            for &k in &self.cues[i] {
                *d.entry((k, j)).or_default() += sign * n;
            }
        };
        if task == Task::Locate {
            visit(a, 0, 1);
            return;
        }
        visit(a, 0, 2);
        visit(b - 1, 1, 2);
        for i in a..b {
            visit(i, 2, 1);
        }
    }
}

// Scan all contiguous spans in linear time. Remember a second start so
// excluding the gold span never discards the best rival at the same end.
fn choose(volts: &[Volts], task: Task, except: Option<Point>) -> Option<Choice> {
    let mut best: Option<Choice> = None;
    let mut starts = [(f64::NEG_INFINITY, 0); 2];
    let mut sum = 0.;
    for (i, [begin, end, inside]) in volts.iter().copied().enumerate() {
        let next = if task == Task::Locate {
            Choice {
                span: (i, i + 1),
                value: f64::from(begin),
            }
        } else {
            let value = 2. * f64::from(begin) - sum;
            if value > starts[0].0 {
                starts[1] = starts[0];
                starts[0] = (value, i);
            } else if value > starts[1].0 {
                starts[1] = (value, i);
            }
            sum += f64::from(inside);
            let k = usize::from(except == Some((starts[0].1, i + 1)));
            let (left, a) = starts[k];
            if !left.is_finite() {
                continue;
            }
            Choice {
                span: (a, i + 1),
                value: left + sum + 2. * f64::from(end),
            }
        };
        if except != Some(next.span) && best.is_none_or(|b| next.value > b.value) {
            best = Some(next);
        }
    }
    best
}

fn learn(
    task: Task,
    width: usize,
    batch: Batch,
    targets: Vec<Point>,
    epochs: usize,
) -> Result<Value> {
    learn_from(task, width, batch, targets, epochs, None)
}

fn learn_from(
    task: Task,
    width: usize,
    batch: Batch,
    targets: Vec<Point>,
    epochs: usize,
    initial: Option<Snapshot>,
) -> Result<Value> {
    check_batch(&batch, task)?;
    let n = targets.len();
    if !(1..=8).contains(&epochs) || n != batch.queries.len() || !(2..=MAX_INPUTS).contains(&width)
    {
        return Err("invalid event course".into());
    }
    for (q, &(a, b)) in batch.queries.iter().zip(&targets) {
        if a >= b || b > batch.sentences[q.sentence].len() || (task == Task::Locate && a + 1 != b) {
            return Err("invalid answer span".into());
        }
    }
    let vocab = batch.words.iter().map(|s| Word::new(s)).collect::<Vec<_>>();
    // A published snapshot contains efficacies but no past time integrals.
    // Output averaging starts with the first lesson of this new course.
    let mut net = match initial {
        Some(state) if state.outputs == 3 && state.rows.len() == width => Readout::restore(&state)?,
        Some(_) => return Err("wrong extraction snapshot".into()),
        None => Readout::new(width, 3)?,
    };
    let mut obs = Activity::default();
    let mut reports = Vec::new();
    for t in 0..epochs {
        let mut order = (0..n).collect::<Vec<_>>();
        order.sort_unstable_by_key(|&i| mix(((20015 + t as u64) << 32) + i as u64));
        let mut stats = Stats::default();
        for j in order {
            let q = &batch.queries[j];
            obs.present(&mut net, task, q, &batch.sentences[q.sentence], &vocab)?;
            let gold = targets[j];
            if let Some(other) = choose(&obs.volts, task, Some(gold)) {
                let gap = 1. + other.value - obs.score(gold, task);
                if gap > 0. {
                    let mut d = Changes::new();
                    obs.add(&mut d, gold, 1, task);
                    obs.add(&mut d, other.span, -1, task);
                    d.retain(|_, v| *v != 0);
                    stats.update(&mut net, None, d, gap)?;
                }
            }
            net.learned += 1;
        }
        reports.push(stats.report());
    }
    Ok(json!({"state":net.snapshot(true),"stats":reports}))
}

pub(super) fn run(req: Request) -> Result<Value> {
    match req {
        Request::Train {
            task,
            width,
            batch,
            targets,
            epochs,
        } => learn(task, width, batch, targets, epochs),
        Request::ContinueExtract {
            state,
            batch,
            targets,
            epochs,
        } => learn_from(
            Task::Extract,
            state.rows.len(),
            batch,
            targets,
            epochs,
            Some(state),
        ),
        Request::Predict {
            task,
            state,
            batch,
            details,
        } => {
            check_batch(&batch, task)?;
            if state.outputs != 3 {
                return Err("invalid event outputs".into());
            }
            let vocab = batch.words.iter().map(|s| Word::new(s)).collect::<Vec<_>>();
            let mut net = Readout::restore(&state)?;
            let mut obs = Activity::default();
            let mut answers = Vec::with_capacity(batch.queries.len());
            for q in &batch.queries {
                obs.present(&mut net, task, q, &batch.sentences[q.sentence], &vocab)?;
                let best = choose(&obs.volts, task, None).ok_or("no answer")?;
                let gap =
                    choose(&obs.volts, task, Some(best.span)).map(|alt| best.value - alt.value);
                let mut row = json!({"span":best.span,"gap":gap});
                if details {
                    row["volts"] = json!(obs.volts);
                }
                answers.push(row);
            }
            Ok(Value::Array(answers))
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn bounded_sweep_and_rival_match_all_spans() {
        for n in 1..16 {
            for seed in 0..12 {
                let mut obs = Activity::default();
                for i in 0..n {
                    let z = |k: u64| (mix((seed * 100 + 3 * i) as u64 + k) % 7) as f32 - 3.;
                    obs.volts.push([z(0), z(1), z(2)]);
                }
                for task in [Task::Locate, Task::Read] {
                    let mut points = vec![None];
                    for b in 1..=n {
                        for a in 0..b {
                            if task == Task::Read || a + 1 == b {
                                points.push(Some((a, b)));
                            }
                        }
                    }
                    for &ignore in &points {
                        let fast = choose(&obs.volts, task, ignore);
                        let mut slow = None;
                        let mut high = f64::NEG_INFINITY;
                        for span in points.iter().flatten() {
                            if Some(*span) == ignore {
                                continue;
                            }
                            let v = obs.score(*span, task);
                            if v > high {
                                slow = Some(*span);
                                high = v;
                            }
                        }
                        assert_eq!(fast.map(|q| q.span), slow);
                        if let Some(q) = fast {
                            assert_eq!(q.value, high);
                        }
                    }
                }
            }
        }
        let zero = [[0.; 3]; 4];
        assert_eq!(choose(&zero, Task::Read, None).unwrap().span, (0, 1));
        assert_eq!(
            choose(&zero, Task::Read, Some((0, 1))).unwrap().span,
            (0, 2)
        );
    }

    fn batch() -> Batch {
        Batch {
            words: vec!["A".into(), "moved".into(), "B".into()],
            sentences: vec![vec![0, 1, 2]],
            queries: (0..2)
                .map(|k| Query {
                    sentence: 0,
                    question: vec![k],
                    anchor: Some(1),
                    group: k as u16,
                })
                .collect(),
        }
    }
    #[test]
    fn continued_extraction_preserves_untouched_signed_contacts() -> Result<()> {
        let mut b = batch();
        for q in &mut b.queries {
            q.anchor = None;
            q.group = 0;
        }
        b.sentences[0].truncate(1);
        let mut state = Readout::new(8, 3)?.snapshot(false);
        state.rows[2] = vec![(0, 0.25), (1, -0.5)];
        let expected = serde_json::to_value(&state)?;
        let result = run(Request::ContinueExtract {
            state,
            batch: b,
            targets: vec![(0, 1); 2],
            epochs: 2,
        })?;
        assert_eq!(result["state"], expected);
        Ok(())
    }

    #[test]
    fn continued_extraction_rejects_a_binary_judge() -> Result<()> {
        let mut b = batch();
        for q in &mut b.queries {
            q.anchor = None;
            q.group = 0;
        }
        let state = Readout::new(32, 2)?.snapshot(false);
        assert!(
            run(Request::ContinueExtract {
                state,
                batch: b,
                targets: vec![(0, 1), (2, 3)],
                epochs: 1
            })
            .is_err()
        );
        Ok(())
    }

    #[test]
    fn two_answers_share_sentence_and_anchor() -> Result<()> {
        let result = learn(Task::Read, 8192, batch(), vec![(0, 1), (2, 3)], 6)?;
        let state = serde_json::from_value(result["state"].clone())?;
        let answers = run(Request::Predict {
            task: Task::Read,
            state,
            batch: batch(),
            details: true,
        })?;
        assert_eq!(answers[0]["span"], json!([0, 1]));
        assert_eq!(answers[1]["span"], json!([2, 3]));
        Ok(())
    }
    #[test]
    fn lexical_links_survive_a_shared_group() -> Result<()> {
        let mut b = batch();
        b.queries[1].group = 0;
        b.queries[1].question = vec![2];
        let mut net = Readout::new(8192, 3)?;
        let vocab = b.words.iter().map(|s| Word::new(s)).collect::<Vec<_>>();
        for task in [Task::Read, Task::Link] {
            let mut first = Activity::default();
            let mut second = Activity::default();
            first.present(&mut net, task, &b.queries[0], &b.sentences[0], &vocab)?;
            second.present(&mut net, task, &b.queries[1], &b.sentences[0], &vocab)?;
            assert_eq!(first.cues == second.cues, task == Task::Read);
        }
        Ok(())
    }

    #[test]
    fn reject_invalid_queries_and_labels() {
        let mut bad = batch();
        bad.queries[0].anchor = Some(3);
        assert!(check_batch(&bad, Task::Read).is_err());
        assert!(check_batch(&batch(), Task::Locate).is_err());
        assert!(learn(Task::Read, 8192, batch(), vec![(0, 1), (2, 4)], 1).is_err());
        assert!(learn(Task::Read, 8192, batch(), vec![(0, 0), (2, 3)], 1).is_err());
    }
}
