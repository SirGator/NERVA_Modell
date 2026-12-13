"""Only the four binned populations of ring spikes are offered to recall.rs."""

from .build import replace


def connect(observer):
    src = replace(
        observer,
        "mod checkpoint;",
        """mod checkpoint;
#[path = "hundred/recall.rs"]
mod recall;""",
    )
    src = replace(src, "struct Network {", "struct Network {\n    projected: [u32; V],")
    src = replace(
        src,
        "            kernel: Kernel::new()?,",
        "            projected: [0; V],\n            kernel: Kernel::new()?,",
    )
    src = replace(
        src,
        "        let mut motor = [0u32; 2];",
        "        self.projected.fill(0);\n        let mut motor = [0u32; 2];",
    )
    src = replace(
        src,
        "            assert_eq!(population.iter()",
        """            for (dst, count) in self.projected.iter_mut().zip(population) {
                *dst += count;
            }
            assert_eq!(population.iter()""",
    )
    src = replace(src, "if args.len() != 4 {", "if args.len() != 5 {")
    src = replace(
        src, "expected SIZE SEED LOAD|- SAVE|-", "expected SIZE SEED LOAD|- SAVE|- POLICY"
    )
    src = replace(
        src,
        '    println!("{}", json!({"n":n,"tick":net.h.tick,"seed":seed}));',
        """    let mut memory = recall::Reader::open(n, seed, net.h.tick, &args[4], &args[2])?;
    println!("{}", json!({"n":n,"tick":net.h.tick,"seed":seed}));""",
    )
    src = replace(
        src,
        "        let row = net.step(serde_json::from_str(&line?)?)?;",
        """        let mut row = net.step(serde_json::from_str(&line?)?)?;
        row["response"] = memory.step(&net.projected)?;""",
    )
    src = replace(
        src,
        "        checkpoint::save(std::path::Path::new(&args[3]), &net.h, &net.cells)?;",
        """        memory.can_save(&args[3])?;
        checkpoint::save(std::path::Path::new(&args[3]), &net.h, &net.cells)?;
        memory.save(&args[3])?;""",
    )
    return src
