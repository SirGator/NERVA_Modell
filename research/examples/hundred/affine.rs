// H103. Keep the two nearest neighbours, change the reciprocal long links.
// Every accepted size is a multiple of 40 and coprime to 11. Products fit
// in u64 even for the maximum size. There is no stored table of edges.
fn inverse(n: usize) -> u64 {
    let n = n as u64;
    (1..=10).map(|k| k * n + 1).find(|x| x % 11 == 0).unwrap() / 11
}

fn sources(i: usize, n: usize) -> [usize; 4] {
    [
        if i == 0 { n - 1 } else { i - 1 },
        if i + 1 == n { 0 } else { i + 1 },
        (inverse(n) * (i + n - 2) as u64 % n as u64) as usize,
        (11 * i + 2) % n,
    ]
}
