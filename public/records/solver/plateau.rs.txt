// Enumerate ternary behaviors for discovery. The separate replay visits
// all 3^15 concrete vectors directly, without symmetry or deduplication.
use std::collections::HashMap;
use std::io::{self, Read};

type Weights = [i32; 15];
type Grid = [i8; 289];
type Mask = [u64; 5];

fn eval(w: &Weights, (x, y): (i32, i32)) -> i8 {
    let node = |i: usize, a: i32, b: i32| (a * w[i] + b * w[i + 1] + w[i + 2]).max(0);
    let h = node(0, x, y);
    let g = node(3, x, y);
    i8::try_from(w[12] * node(6, h, g) + w[13] * node(9, h, g) + w[14]).unwrap()
}

fn weights(mut code: usize) -> Weights {
    std::array::from_fn(|_| {
        let v = (code % 3) as i32 - 1;
        code /= 3;
        v
    })
}

fn behaviors(points: &[(i32, i32)]) -> Vec<(Grid, Weights)> {
    let mut unique = HashMap::new();
    for code in 0..3usize.pow(15) {
        let w = weights(code);
        if w[0..3] > w[3..6] || (w[6..9].as_ref(), w[12]) > (w[9..12].as_ref(), w[13]) {
            continue;
        }
        if (w[12] == 0 && w[6..9] != [0; 3]) || (w[13] == 0 && w[9..12] != [0; 3]) {
            continue;
        }
        let grid: Grid = std::array::from_fn(|i| eval(&w, points[i]));
        unique.entry(grid).or_insert(w);
    }
    let mut result: Vec<_> = unique.into_iter().collect();
    result.sort_unstable_by_key(|(_, w)| *w);
    result
}

fn subset(x: &Mask, y: &Mask) -> bool {
    (0..5).all(|i| x[i] & y[i] == x[i])
}

fn discover(points: &[(i32, i32)], input: &[usize]) {
    let all = behaviors(points);
    for &target in input {
        let w = weights(target);
        let expected: Grid = std::array::from_fn(|i| eval(&w, points[i]));
        let mut layers: [Vec<(Mask, Weights)>; 8] = Default::default();
        for (grid, v) in &all {
            let mut d = [0u64; 5];
            let mut i = 0;
            for (r, layer) in layers.iter_mut().enumerate() {
                while i < (2 * r + 3).pow(2) {
                    if grid[i] != expected[i] {
                        d[i / 64] |= 1 << (i % 64)
                    }
                    i += 1;
                }
                if d == [0; 5] || layer.iter().any(|(a, _)| subset(a, &d)) {
                    continue;
                }
                layer.retain(|(a, _)| !subset(&d, a));
                layer.push((d, *v));
            }
        }
        let rivals: Vec<Vec<_>> = layers
            .iter()
            .map(|l| l.iter().map(|(_, w)| *w).collect())
            .collect();
        println!("{rivals:?}");
    }
}

fn verify(points: &[(i32, i32)], input: &[usize]) {
    let mut values = input.iter().copied();
    while let Some(target) = values.next() {
        let w = weights(target);
        let expected: Grid = std::array::from_fn(|i| eval(&w, points[i]));
        let suites: [Vec<usize>; 8] = std::array::from_fn(|r| {
            let count = values.next().unwrap();
            (0..count)
                .map(|_| {
                    let i = values.next().unwrap();
                    assert!(i < (2 * r + 3).pow(2));
                    i
                })
                .collect()
        });
        for code in 0..3usize.pow(15) {
            let v = weights(code);
            for (r, suite) in suites.iter().enumerate().rev() {
                let agrees = |&i: &usize| eval(&v, points[i]) == expected[i];
                if suite.iter().all(agrees) {
                    assert!(
                        (0..(2 * r + 3).pow(2)).all(|i| agrees(&i)),
                        "rival {code}, target {target}, radius {}",
                        r + 1
                    );
                    break;
                }
            }
        }
        println!("{target} ok");
    }
}

// A post-hoc upper bound check for one early suite at the largest horizon.
fn endpoint(points: &[(i32, i32)], input: &[usize]) {
    let mut it = input.iter().copied();
    while let Some(target) = it.next() {
        let w = weights(target);
        let labels: Grid = std::array::from_fn(|i| eval(&w, points[i]));
        let count = it.next().unwrap();
        let ids: Vec<usize> = (0..count).map(|_| it.next().unwrap()).collect();
        let rival = (0..3usize.pow(15)).find(|&code| {
            let v = weights(code);
            ids.iter().all(|&i| eval(&v, points[i]) == labels[i])
                && (0..289).any(|i| eval(&v, points[i]) != labels[i])
        });
        println!(
            "{}",
            rival.map_or_else(|| "ok".to_owned(), |code| code.to_string())
        );
    }
}

fn main() {
    let mut points: Vec<_> = (-8i32..=8)
        .flat_map(|x| (-8i32..=8).map(move |y| (x, y)))
        .collect();
    points.sort_by_key(|(x, y)| x.abs().max(y.abs()));
    let mut buf = String::new();
    io::stdin().read_to_string(&mut buf).unwrap();
    let input: Vec<usize> = buf.split_whitespace().map(|s| s.parse().unwrap()).collect();
    match std::env::args().nth(1).as_deref() {
        Some("discover") => discover(&points, &input),
        Some("endpoint") => endpoint(&points, &input),
        Some("verify") => verify(&points, &input),
        _ => panic!("expected discover, verify or endpoint"),
    }
}
