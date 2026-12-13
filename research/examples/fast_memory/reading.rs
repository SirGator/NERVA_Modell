//! Induce a finite instruction set from question-answer supervision.
//! The fast search uses the singleton-key equivalence proved in Lean.
//! Test stories contain no labels. The actual store is the NERVA circuit.
use super::{Circuit, Result, Rule, choose};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io;

const SLOTS: usize = 16;
const ROWS: usize = SLOTS * (SLOTS + 1);
const SKIP: usize = 9999;

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Event {
    question: bool,
    kind: usize,
    x: usize,
    y: usize,
}

type Stories = Vec<Vec<Event>>;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Lessons {
    statements: usize,
    questions: usize,
    stories: Stories,
    targets: Vec<usize>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Trial {
    actions: Vec<usize>,
    queries: Vec<usize>,
    stories: Stories,
}

trait Store {
    fn get(&mut self, key: usize) -> Result<Option<usize>>;
    fn put(&mut self, key: usize, target: usize) -> Result<()>;
}

struct Table([Option<usize>; ROWS]);
impl Store for Table {
    fn get(&mut self, key: usize) -> Result<Option<usize>> {
        Ok(self.0[key])
    }
    fn put(&mut self, key: usize, target: usize) -> Result<()> {
        self.0[key] = Some(target);
        Ok(())
    }
}

impl Store for Circuit {
    fn get(&mut self, key: usize) -> Result<Option<usize>> {
        Ok(choose(&self.measure(&[key])?))
    }
    fn put(&mut self, key: usize, target: usize) -> Result<()> {
        self.write(&[key], target, Rule::Delta)?;
        Ok(())
    }
}

fn follow(store: &mut impl Store, start: usize) -> Result<Option<usize>> {
    let mut at = start;
    let mut visited = 0u32;
    while visited & (1 << at) == 0 {
        visited |= 1 << at;
        match store.get(at)? {
            Some(next) => at = next,
            None => return Ok((at != start).then_some(at)),
        }
    }
    Ok(None)
}

fn history(x: usize, y: usize) -> usize {
    SLOTS + SLOTS * x + y
}

fn apply(store: &mut impl Store, e: &Event, op: usize, active: usize) -> Result<()> {
    if op == 4 {
        return Ok(());
    }
    // A snapshot lasts only through the current write. All information
    // retained across statements is read back from the store itself.
    let mut previous = [None; SLOTS];
    for (x, prev) in previous.iter_mut().enumerate().take(active) {
        *prev = follow(store, x)?;
    }
    let (a, b) = if op.is_multiple_of(2) {
        (e.x, e.y)
    } else {
        (e.y, e.x)
    };
    if op < 2 {
        store.put(a, b)?;
    } else if let Some(resolved) = follow(store, b)? {
        store.put(a, resolved)?;
    } else {
        return Ok(());
    }
    for (x, prev) in previous.iter_mut().enumerate().take(active) {
        let new = follow(store, x)?;
        if let (Some(old), Some(dest)) = (*prev, new)
            && old != dest
        {
            store.put(history(x, dest), old)?;
        }
    }
    Ok(())
}

fn ask(store: &mut impl Store, e: &Event, mode: usize) -> Result<Option<usize>> {
    match mode {
        0 => follow(store, e.x),
        1 => follow(store, e.y),
        2 => store.get(history(e.x, e.y)),
        3 => store.get(history(e.y, e.x)),
        _ => Err("unknown question operation".into()),
    }
}

fn validate(stories: &Stories, na: usize, nq: usize, training: bool) -> Result<usize> {
    if !(1..=128).contains(&na) || !(1..=64).contains(&nq) || stories.is_empty() {
        return Err("unsupported lexicon or corpus".into());
    }
    let mut count = 0;
    for event in stories.iter().flatten() {
        let upper = if event.question { nq } else { na };
        if event.x >= SLOTS
            || event.y >= SLOTS
            || (event.kind >= upper && (training || event.kind != SKIP))
        {
            return Err("malformed variable binding".into());
        }
        count += usize::from(event.question);
    }
    Ok(count)
}

fn objective(set: &Lessons, actions: &[usize]) -> Result<(usize, Vec<usize>)> {
    let mut hits = vec![[0usize; 4]; set.questions];
    let mut at = 0;
    for story in &set.stories {
        let mut table = Table([None; ROWS]);
        let mut size = 0;
        for e in story {
            size = size.max(1 + e.x.max(e.y));
            if e.question {
                for (mode, score) in hits[e.kind].iter_mut().enumerate() {
                    if ask(&mut table, e, mode)? == Some(set.targets[at]) {
                        *score += 1;
                    }
                }
                at += 1;
            } else {
                apply(&mut table, e, actions[e.kind], size)?;
            }
        }
    }
    let mut total = 0;
    let mut selected = vec![];
    for scores in hits {
        let best = (1..4).fold(0, |i, j| if scores[j] > scores[i] { j } else { i });
        total += scores[best];
        selected.push(best);
    }
    Ok((total, selected))
}

fn learn(set: Lessons) -> Result<Value> {
    if validate(&set.stories, set.statements, set.questions, true)? != set.targets.len()
        || set.targets.iter().any(|&y| y >= SLOTS)
    {
        return Err("missing or invalid training response".into());
    }
    let mut best = None;
    let mut history = vec![];
    for initial in 0..5 {
        let mut actions = vec![initial; set.statements];
        let (mut value, mut queries) = objective(&set, &actions)?;
        let mut scores = vec![value];
        for _ in 0..4 {
            let start = value;
            for k in 0..actions.len() {
                let mut winner = actions[k];
                for candidate in 0..5 {
                    actions[k] = candidate;
                    let (found, q) = objective(&set, &actions)?;
                    if found > value {
                        value = found;
                        queries = q;
                        winner = candidate;
                    }
                }
                actions[k] = winner;
            }
            scores.push(value);
            if value == start {
                break;
            }
        }
        history.push(scores);
        if best.as_ref().is_none_or(|(v, _, _)| value > *v) {
            best = Some((value, actions, queries));
        }
    }
    let (value, actions, queries) = best.unwrap();
    Ok(json!({"actions":actions,"queries":queries,"hits":value,"search":history}))
}

fn trial(t: Trial) -> Result<Value> {
    validate(&t.stories, t.actions.len(), t.queries.len(), false)?;
    if t.actions.iter().any(|&v| v > 4) || t.queries.iter().any(|&v| v >= 4) {
        return Err("invalid learned operations".into());
    }
    let mut answers = vec![];
    for events in t.stories {
        let mut store = Circuit::new(ROWS, SLOTS)?;
        let mut size = 0;
        for e in events {
            size = size.max(1 + e.x.max(e.y));
            if e.kind == SKIP {
                if e.question {
                    answers.push(None);
                }
            } else if e.question {
                answers.push(ask(&mut store, &e, t.queries[e.kind])?);
            } else {
                apply(&mut store, &e, t.actions[e.kind], size)?;
            }
        }
    }
    Ok(json!(answers))
}

pub(super) fn run(command: &str) -> Result<()> {
    let reader = io::stdin().lock();
    let result = if command == "read-learn" {
        learn(serde_json::from_reader(reader)?)?
    } else {
        trial(serde_json::from_reader(reader)?)?
    };
    println!("{}", serde_json::to_string(&result)?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn event(x: usize, y: usize) -> Event {
        Event {
            x,
            y,
            kind: 0,
            question: false,
        }
    }

    fn trace(store: &mut impl Store) -> Result<()> {
        apply(store, &event(0, 1), 0, 5)?;
        apply(store, &event(0, 2), 1, 5)?;
        assert_eq!(follow(store, 2)?, Some(1));
        apply(store, &event(0, 3), 0, 5)?;
        assert_eq!(follow(store, 2)?, Some(3));
        assert_eq!(ask(store, &event(2, 3), 2)?, Some(1));
        apply(store, &event(0, 2), 3, 5)?;
        apply(store, &event(0, 4), 0, 5)?;
        assert_eq!(follow(store, 0)?, Some(4));
        assert_eq!(follow(store, 2)?, Some(3));
        assert_eq!(ask(store, &event(2, 3), 2)?, Some(1));
        assert_eq!(ask(store, &event(2, 4), 2)?, None);
        apply(store, &event(4, 0), 0, 5)?;
        assert_eq!(follow(store, 0)?, None);
        Ok(())
    }

    #[test]
    fn links_snapshots_history_and_cycles_agree() -> Result<()> {
        trace(&mut Table([None; ROWS]))?;
        trace(&mut Circuit::new(ROWS, SLOTS)?)
    }

    #[test]
    fn blind_stories_cannot_carry_answers_or_reuse_past_slots() -> Result<()> {
        let q = json!({"question":true,"kind":0,"x":1,"y":1});
        let mut t = json!({"stories":[[{"question":false,"kind":0,"x":1,"y":0},q],[q]],
                   "queries":[0],"actions":[0]});
        assert_eq!(trial(serde_json::from_value(t.clone())?)?, json!([0, null]));
        t["targets"] = json!([0, 1]);
        assert!(serde_json::from_value::<Trial>(t).is_err());
        Ok(())
    }
}
