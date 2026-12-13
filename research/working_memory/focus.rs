// Included only for the experimental two-camera executable.
// This controller sees only the projected impulses of either ring.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Division {
    initial: Rule,
    only: Rule,
    joint: Rule,
    gate: Vec<i32>,
}

struct Choice {
    scores: [i32; 30],
    second: bool,
    kind: usize,
}

impl Division {
    fn check(&self) -> Result<()> {
        for rule in [&self.initial, &self.only, &self.joint] {
            rule.validate()?;
            if rule.routes != self.joint.routes || rule.curve != self.joint.curve {
                return Err("incompatible specialists".into());
            }
        }
        if self.gate.len() != V + 1
            || self.gate.iter().map(|&x| i64::from(x).abs()).sum::<i64>() > LIMIT
        {
            return Err("invalid routing input".into());
        }
        Ok(())
    }

    fn input(&self, x: &[u32; V], n: usize) -> [i32; V + 1] {
        let mut a = [256; V + 1];
        for (z, &count) in a[1..].iter_mut().zip(x) {
            *z = feature(self.joint.curve, count, n);
        }
        a
    }

    fn project(rule: &Rule, x: &[i32; V + 1], at: SimTime) -> Result<[i32; 30]> {
        let mut values = [0; 30];
        let base = blank()?;
        for (v, weights) in values.iter_mut().zip(&rule.weights) {
            *v = drive(&base, x, weights, at)?;
        }
        Ok(values)
    }

    fn choose(&self, x: &[i32; V + 1], at: SimTime) -> Result<Choice> {
        let second = drive(&blank()?, x, &self.gate, at)? > 0;
        let rule = if second { &self.only } else { &self.initial };
        let scores = Self::project(rule, x, at)?;
        let kind = unique(&scores).unwrap_or(SILENT);
        Ok(Choice {
            scores,
            second,
            kind,
        })
    }
}

pub(super) fn active(n: usize, seed: u64, directory: &str) -> Result<()> {
    use std::io::{self, BufRead};
    let raw = fs::read(std::path::Path::new(directory).join("division.json"))?;
    let rule: Division = serde_json::from_slice(&raw)?;
    rule.check()?;
    if n > 1_000_000 {
        return Err("two camera experiment supports up to one million cells per ring".into());
    }
    let mut primary = super::Network::start(n, seed, None)?;
    let alternate_seed = seed.checked_add(1).ok_or("seed exhausted")?;
    let mut alternate = super::Network::start(n, alternate_seed, None)?;
    let mut reader = Reader::new(n, seed, rule.joint.clone())?;
    println!("{}", json!({"n":n,"tick":0,"seed":seed}));
    io::stdout().flush()?;
    let mut lines = io::stdin().lock().lines();
    while let Some(line) = lines.next() {
        let mut row = primary.step(serde_json::from_str(&line?)?)?;
        reader.tick = reader.tick.checked_add(4).ok_or("clock exhausted")?;
        let at = SimTime(u64::from(reader.tick) * DT);
        let x = rule.input(&primary.projected, n);
        let chosen = rule.choose(&x, at)?;
        let joint = unique(&Division::project(&rule.joint, &x, at)?).unwrap_or(SILENT);
        row["survey"] = json!({"second":chosen.second, "kind":chosen.kind, "joint":joint});
        let final_view = if chosen.kind != joint {
            println!("{}", json!({"refocus":true}));
            io::stdout().flush()?;
            let next = lines.next().ok_or("missing requested view")??;
            let response = alternate.step(serde_json::from_str(&next)?)?;
            let selected = rule.choose(&rule.input(&alternate.projected, n), at)?;
            row["probe"] = response;
            row["survey"]["recheck"] = json!(selected.second);
            selected
        } else {
            chosen
        };
        row["response"] = reader.advance(&final_view.scores, at)?;
        println!("{row}");
        io::stdout().flush()?;
    }
    Ok(())
}
