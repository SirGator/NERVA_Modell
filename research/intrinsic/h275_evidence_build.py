"""Add read-only E-16 telemetry to a verified, reconstructed H275 crate."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess


def one(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f"Expected one H275 insertion point for {before!r}")
    return source.replace(before, after)


def instrument(source):
    source = one(source, 'const DT: u64', '''#[path = "hundred/evidence.rs"]
mod evidence;

const DT: u64''')
    source = one(
        source,
        'fn integrate(&mut self, model: &Kernel, tick: u32, pos: f64, neg: f64) -> bool {',
        '''fn integrate(&mut self, model: &Kernel, tick: u32, pos: f64, neg: f64,
        observation: Option<&mut Option<evidence::Electrical>>) -> bool {''',
    )
    source = one(source, '        let fired = s\n', '''        if let Some(observation) = observation {
            let time = SimTime(u64::from(tick) * DT);
            let mut unloaded = s;
            // H275's passive core cannot spike without arriving current.
            assert!(!unloaded.integrate_input_with_components(
                &model.params, time, 0.0, 0.0, 0.0
            ).expect("zero-current diagnostic projection"));
            *observation = Some(evidence::Electrical {
                before: unloaded.membrane_potential,
                threshold: model.params.threshold,
                refractory: time < s.refractory_until,
            });
        }
        let fired = s
''')
    source = one(
        source, '    let width = n / AREAS;\n    for (j, (cell, flag))',
        '    let width = n / AREAS;\n    let evidence_sink = evidence::sink();\n    for (j, (cell, flag))',
    )
    source = one(source, '        let owner = OWNER[i] as usize;\n', '''        let owner = OWNER[i] as usize;
        let copy_on = owner != 0 && b.copy[owner - 1];
        let selected = evidence_sink.filter(|_| evidence::sample(j, i, owner));
        let visual_drive = pos;
        let mut recurrent = [0.0; 4];
''')
    source = one(source, 'if owner != 0 && b.copy[owner - 1] {', 'if copy_on {')
    source = one(
        source, '                let weight = f64::from(cell.plastic.weights[k]);\n',
        '''                let weight = f64::from(cell.plastic.weights[k]);
                if selected.is_some() {
                    recurrent[k] = if src % 5 == 0 { -weight } else { weight };
                }
''',
    )
    source = one(source, '        let spike = cell.integrate(b.model, b.tick, pos, neg);', '''        let mut electrical = None;
        let spike = cell.integrate(b.model, b.tick, pos, neg,
            selected.map(|_| &mut electrical));
        if let Some(sink) = selected {
            evidence::write(sink, &evidence::Row {
                tick: b.tick, target: i, copy_owner: owner, visual, visual_drive,
                copy_drive: if copy_on { f64::from(COPY_GAIN) } else { 0.0 },
                sources: sources(i, n), recurrent, sum: (pos - neg) as f32,
                electrical, after: cell.voltage, spike,
            });
        }''')
    source = one(
        source, '    let mut net = Network::start(n, seed,',
        '    evidence::start(&OWNER, P)?;\n    let mut net = Network::start(n, seed,',
    )
    return one(
        source, '    if args[3] != "-" {\n',
        '    evidence::finish()?;\n    if args[3] != "-" {\n',
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("crate", type=Path, help="separate crate with the reconstructed H275 sources")
    parser.add_argument("archive", type=Path, help="original Intrinsic/H275 directory")
    args = parser.parse_args()
    crate = args.crate.resolve()
    expected = json.loads((args.archive / "study.json").read_bytes())["native"]
    examples = crate / "examples"
    for filename, digest in expected.items():
        path = examples / filename
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Reconstructed H275 source differs at {filename}")
    original = examples / "successor.rs"
    candidate = examples / "h275_evidence.rs"
    candidate.write_text(instrument(original.read_text()))
    shutil.copyfile(Path(__file__).with_name("h275_evidence.rs"), examples / "hundred/evidence.rs")
    subprocess.run(
        ["cargo", "build", "--offline", "--locked", "--release", "--example", "h275_evidence"],
        check=True, cwd=crate,
    )


if __name__ == "__main__":
    main()
