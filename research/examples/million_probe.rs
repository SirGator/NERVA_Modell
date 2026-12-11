//! Recurrent A/D model on the live Debian task. The camera and keyboard pulse
//! are identical to the existing desktop_navigation example.
use nerva_qemu::test_world::{EpisodeSpec, MiniWorld, PixelEnvironment};
use nerva_qemu::{
    Result,
    keyboard::{Key, Keyboard},
    qmp::Qmp,
};
use nerva_vm::model::{
    HomeostasisScope, KeyboardLayout, Model, ModelConfig, audit::learned_parameters_equal,
};
use std::collections::{BTreeSet, VecDeque};
use std::time::Instant;
use std::{env, fs, io::Write, path::PathBuf, thread::sleep, time::Duration};

mod desktop;
use desktop::{camera, pulse};

// Shortest directed paths from any visual cell. Include inhibitory edges
// as this is only an upper bound on structural reachability.
fn topology(model: &Model, label: &str, file: &mut fs::File) -> Result<BTreeSet<u64>> {
    let n = model.network();
    let first = model.processing_ids()[0].0 as usize;
    let motor = first + model.processing_ids().len();
    let mut edges = vec![vec![]; n.neuron_count()];
    let mut sources = BTreeSet::new();
    for e in n
        .synapses()
        .filter(|e| e.is_enabled() && e.weight().get() > 0.)
    {
        let (pre, post) = (e.pre().0 as usize, e.post().0 as usize);
        edges[pre].push(post);
        if (motor..motor + 2).contains(&post) {
            sources.insert(pre as u64);
        }
    }
    let mut d = vec![-1i32; edges.len()];
    let mut q: VecDeque<_> = (0..first).collect();
    d[..first].fill(0);
    while let Some(i) = q.pop_front() {
        for &j in &edges[i] {
            if d[j] == -1 {
                d[j] = d[i] + 1;
                q.push_back(j);
            }
        }
    }
    let core = &d[first..motor];
    writeln!(
        file,
        "{label},{},{},{},{},{},{},{},{}",
        n.neuron_count(),
        n.synapse_count(),
        core.iter().filter(|&&x| x == 1).count(),
        core.iter().filter(|&&x| x > 0).count(),
        d[motor],
        d[motor + 1],
        sources.len(),
        sources
            .iter()
            .map(|x| x.to_string())
            .collect::<Vec<_>>()
            .join(" ")
    )?;
    Ok(sources)
}

fn main() -> Result<()> {
    let [socket, output, size, profile]: [String; 4] = env::args()
        .skip(1)
        .collect::<Vec<_>>()
        .try_into()
        .map_err(|_| "expected QMP_SOCKET|mini NEW_DIRECTORY N distributed|legacy")?;
    let output = PathBuf::from(output);
    fs::create_dir(&output)?;
    let output = output.canonicalize()?;
    let path = output.join("screen.ppm");
    let mut log = fs::File::create_new(output.join("trace.csv"))?;
    writeln!(
        log,
        "elapsed_s,phase,episode,step,generated,core,active,motor_source_spikes,motor_arrivals,motor,key,executed,weight_changes,formed,pruned,core_synapses"
    )?;
    let mut graph = fs::File::create_new(output.join("topology.csv"))?;
    writeln!(
        graph,
        "phase,neurons,synapses,direct,reachable,hops_a,hops_d,motor_sources,source_ids"
    )?;
    let mut config = ModelConfig {
        seed: env::var("NERVA_SEED")
            .unwrap_or_else(|_| "42".to_owned())
            .parse()?,
        distributed_io: match profile.as_str() {
            "distributed" => true,
            "legacy" => false,
            _ => return Err("unknown projection profile".into()),
        },
        keyboard: KeyboardLayout::Ad,
        processing_neurons: size.parse()?,
        homeostasis_scope: HomeostasisScope::Core,
        ..Default::default()
    };
    if let Some(value) = env::var_os("PRUNE_AFTER_US") {
        config.pruning_min_below_us = value.to_str().ok_or("invalid pruning interval")?.parse()?;
    }
    fs::write(output.join("model.txt"), format!("{config:#?}"))?;
    let seed = config.seed;
    let mut learning = Model::with_pixel_resolution(config, 16)?;
    let mut sources = topology(&learning, "initial", &mut graph)?;
    println!("initial topology ready, {} sources", sources.len());
    let mut kb = if socket == "mini" {
        None
    } else {
        fs::write(output.join("ready"), "ready")?;
        let wait = Instant::now();
        while !output.join("start").exists() {
            if wait.elapsed().as_secs() > 480 {
                return Err("recorder timeout".into());
            }
            sleep(Duration::from_millis(100));
        }
        let mut kb = Keyboard::new(Qmp::connect(&PathBuf::from(socket))?);
        camera(&kb.capture(&path)?)?;
        pulse(&mut kb, Key::R)?;
        Some(kb)
    };
    let start = Instant::now();
    let mut active = [BTreeSet::new(), BTreeSet::new()];
    // Same four training episodes and eight paired probes as the GTK task.
    let trials = [
        (3, 0),
        (3, 0),
        (3, 6),
        (3, 6),
        (3, 5),
        (2, 1),
        (4, 5),
        (3, 2),
        (3, 1),
        (2, 3),
        (4, 3),
        (3, 4),
    ];
    for (episode, (x, target)) in trials.into_iter().enumerate() {
        let training = episode < 4;
        let phase = if training { "explore" } else { "test" };
        if let Some(k) = &mut kb {
            if episode > 0 {
                pulse(k, Key::Space)?;
            }
            sleep(Duration::from_millis(450));
        }
        let mut scene = MiniWorld::new(EpisodeSpec {
            start: x,
            target,
            reversed: false,
        })?;
        let mut probe = if training {
            None
        } else {
            let mut p = learning.diagnostic_fork()?;
            p.freeze()?;
            Some(p)
        };
        let model = probe.as_mut().unwrap_or(&mut learning);
        for i in 0..if training { 4 } else { 12 } {
            // Only pixels reach the model. The shadow scene is used for
            // bookkeeping and early stopping after a correct model action.
            let image = match &mut kb {
                Some(k) => camera(&k.capture(&path)?)?,
                None => scene.observe()?,
            };
            let mut f = fs::File::create_new(output.join(format!("{episode:02}-{i:02}.ppm")))?;
            f.write_all(b"P6\n64 64\n255\n")?;
            f.write_all(image.rgb())?;
            let result = model.step(&image)?;
            let action = if training {
                (i < 3).then_some(if (episode as u64 ^ seed) & 1 == 0 {
                    Key::A
                } else {
                    Key::D
                })
            } else {
                result.action
            };
            if let Some(key) = action {
                if let Some(k) = &mut kb {
                    pulse(k, key)?;
                }
                scene.act(Some(key))?;
            }
            model.record_executed_keys(action.as_slice())?;
            active[usize::from(!training)].extend(result.core_events.iter().map(|p| p.0));
            let arrivals: usize = result
                .motor_inputs
                .iter()
                .map(|x| x.positive_arrivals + x.negative_arrivals)
                .sum();
            writeln!(
                log,
                "{:.4},{phase},{episode},{i},{},{},{},{},{arrivals},{},{},{},{},{},{},{}",
                start.elapsed().as_secs_f64(),
                result.sensory_spikes,
                result.core_events.len(),
                result.core_counts.iter().filter(|&&c| c > 0).count(),
                result
                    .core_events
                    .iter()
                    .filter(|v| sources.contains(&v.0))
                    .count(),
                result.motor_spikes,
                result.action.map(Key::qcode).unwrap_or("none"),
                action.map(Key::qcode).unwrap_or("none"),
                result.weight_changes,
                result.formed.len(),
                result.pruned.len(),
                result.core_synapses
            )?;
            if kb.is_some() {
                sleep(Duration::from_millis(if training { 450 } else { 130 }));
            }
            if !training && scene.assess().reached {
                break;
            }
        }
        if let Some(p) = &probe {
            assert!(learned_parameters_equal(learning.network(), p.network()));
        }
        if episode == 0 || episode == 1 {
            sources = topology(&learning, &format!("episode_{}", episode + 1), &mut graph)?;
        }
        if episode == 3 {
            sources = topology(&learning, "trained", &mut graph)?;
        }
        println!(
            "{phase} {episode} reached={} elapsed={:.2}",
            scene.assess().reached,
            start.elapsed().as_secs_f64()
        );
    }
    for (filename, ids) in ["explore_ids.txt", "test_ids.txt"].into_iter().zip(active) {
        fs::write(
            output.join(filename),
            ids.into_iter()
                .map(|x| format!("{x}\n"))
                .collect::<String>(),
        )?;
    }
    Ok(())
}
