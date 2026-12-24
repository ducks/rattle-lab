// Exact search over dense 2-2-2-1 networks. Input is an expected grid,
// then indices of observations which must match that grid.
use std::io::{self, Read};

const N: usize = 289;
const BINS: usize = 4096;
type Node = [i32; 3];
type Grid = [i32; N];

fn relu([a, b, c]: Node, x: i32, y: i32) -> i32 {
    (a * x + b * y + c).max(0)
}

fn nodes(r: i32) -> Vec<Node> {
    let mut result = Vec::new();
    for a in -r..=r {
        for b in -r..=r {
            for c in -r..=r {
                result.push([a, b, c]);
            }
        }
    }
    result
}

#[derive(Clone, Copy)]
struct Term {
    node: Node,
    gain: i32,
    key: u64,
    anchor: i32,
    next: usize,
    constant: bool,
}

fn bin(key: u64) -> usize {
    (key.wrapping_mul(0x9e3779b97f4a7c15) >> 52) as usize
}

// A linear projection of observed differences, modulo 2^64. Collisions
// only increase the number of exact checks. A constant bias cancels.
fn project(indices: &[usize], mut value: impl FnMut(usize) -> i32) -> (i32, u64) {
    let anchor = value(indices[0]);
    let mut code = 0u64;
    for &i in &indices[1..] {
        code = code
            .wrapping_mul(1000003)
            .wrapping_add((value(i) - anchor) as u64);
    }
    (anchor, code)
}

fn search(expected: &Grid, observed: &[usize], r: i32) -> Option<[i32; 15]> {
    let triples = nodes(r);
    let first: Vec<Grid> = triples
        .iter()
        .map(|&t| std::array::from_fn(|i| relu(t, (i / 17) as i32 - 8, (i % 17) as i32 - 8)))
        .collect();
    let (anchor, key) = project(observed, |i| expected[i]);
    let flat = expected.iter().all(|&v| v == anchor);
    let mut terms: Vec<Term> = Vec::with_capacity(2100);
    // Distinct observations mapped to an identical hidden pair must
    // have equal labels. Values of each hidden node are in 0..=51.
    let mut seen = [usize::MAX; 52 * 52];
    // Swapping the two first nodes just swaps both downstream input columns.
    for (u, h) in first.iter().enumerate() {
        'pair: for (v, g) in first[..=u].iter().enumerate() {
            let pair = u * first.len() + v;
            for &i in observed {
                // Two hidden nodes are each bounded by 3*(h+g)+3.
                if expected[i].abs() > 18 * (h[i] + g[i]) + 21 {
                    continue 'pair;
                }
                let cell = (52 * h[i] + g[i]) as usize;
                let previous = seen[cell];
                if previous / N == pair && expected[previous % N] != expected[i] {
                    continue 'pair;
                }
                seen[cell] = pair * N + i;
            }
            let mut heads = [usize::MAX; BINS];
            terms.clear();
            let mut constants = [false; 1855];
            for &node in &triples {
                let (value, code) = project(observed, |i| relu(node, h[i], g[i]));
                // Fold identical constant contributions. A zero projection
                // alone never establishes constancy.
                let constant = code == 0 && (0..N).all(|i| relu(node, h[i], g[i]) == value);
                for gain in -r..=r {
                    // All zero-gain nodes contribute the same zero function.
                    if gain == 0 && node != [0, 0, 0] {
                        continue;
                    }
                    let fixed = constant || gain == 0;
                    if fixed {
                        let index = (927 + gain * value) as usize;
                        if constants[index] {
                            continue;
                        }
                        constants[index] = true;
                    }
                    let right = code.wrapping_mul(gain as u64);
                    let slot = bin(right);
                    // Insert first so two identical terms are possible.
                    terms.push(Term {
                        node,
                        gain,
                        key: right,
                        anchor: value * gain,
                        next: heads[slot],
                        constant: fixed,
                    });
                    heads[slot] = terms.len() - 1;
                    let left = key.wrapping_sub(right);
                    let mut j = heads[bin(left)];
                    while j != usize::MAX {
                        let t = terms[j];
                        j = t.next;
                        if t.key != left {
                            continue;
                        }
                        if flat && ((fixed && t.constant) || (node == t.node && gain == -t.gain)) {
                            continue;
                        }
                        let bias = anchor - value * gain - t.anchor;
                        if bias.abs() > r {
                            continue;
                        }
                        let differs = |i: usize| {
                            gain * relu(node, h[i], g[i]) + t.gain * relu(t.node, h[i], g[i]) + bias
                                != expected[i]
                        };
                        if observed.iter().any(|&i| differs(i)) {
                            continue;
                        }
                        if (0..N).any(differs) {
                            let [a, b, c] = triples[u];
                            let [d, e, f] = triples[v];
                            let [k, l, m] = node;
                            let [p, q, s] = t.node;
                            return Some([a, b, c, d, e, f, k, l, m, p, q, s, gain, t.gain, bias]);
                        }
                    }
                }
            }
        }
    }
    None
}

fn main() {
    let mut text = String::new();
    io::stdin().read_to_string(&mut text).unwrap();
    let mut numbers = text.split_whitespace();
    let expected: Grid = std::array::from_fn(|_| numbers.next().unwrap().parse().unwrap());
    assert!(expected.iter().all(|&n| (-1857..=1857).contains(&n)));
    let observed: Vec<usize> = numbers.map(|s| s.parse().unwrap()).collect();
    assert!(!observed.is_empty() && observed.len() <= N && observed.iter().all(|&i| i < N));
    match search(&expected, &observed, 3) {
        Some(w) => println!("{w:?}"),
        None => println!("null"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    // Direct signed evaluation, with no grouping or symmetry reduction.
    fn eval(w: &[i32; 15], i: usize) -> i32 {
        let x = (i / 17) as i32 - 8;
        let y = (i % 17) as i32 - 8;
        let h = (w[0] * x + w[1] * y + w[2]).max(0);
        let g = (w[3] * x + w[4] * y + w[5]).max(0);
        let a = (w[6] * h + w[7] * g + w[8]).max(0);
        let b = (w[9] * h + w[10] * g + w[11]).max(0);
        w[12] * a + w[13] * b + w[14]
    }

    #[test]
    fn all_ternary_networks() {
        let reference = [1, -1, 1, 1, 1, -1, 1, -1, 0, 0, 1, 1, -1, 1, 1];
        let expected: Grid = std::array::from_fn(|i| eval(&reference, i));
        let order: [usize; N] = std::array::from_fn(|i| (i * 71 + 13) % N);
        let mut last = 0;
        for mut k in 0..3usize.pow(15) {
            let w = std::array::from_fn(|_| {
                let v = (k % 3) as i32 - 1;
                k /= 3;
                v
            });
            if let Some(n) = order.iter().position(|&i| eval(&w, i) != expected[i]) {
                last = last.max(n);
            }
        }
        assert!(last > 0 && last < N - 1);
        let witness = search(&expected, &order[..last], 1).unwrap();
        assert!(order[..last]
            .iter()
            .all(|&i| eval(&witness, i) == expected[i]));
        assert_ne!(eval(&witness, order[last]), expected[order[last]]);
        assert_eq!(search(&expected, &order[..=last], 1), None);
        println!(
            "Direct enumeration of 3^15 networks confirms resolution at {} labels",
            last + 1
        );
    }

    #[test]
    fn extreme_outputs() {
        let expected: Grid = std::array::from_fn(|i| eval(&[3; 15], i));
        let index = [N - 1];
        // An extreme label fixes every coefficient at +3.
        assert_eq!(search(&expected, &index, 3), None);
        let mut other = expected;
        other[0] -= 1;
        let w = search(&other, &index, 3).unwrap();
        assert_eq!(w, [3; 15]);
        let mut negative = [3; 15];
        negative[12..].fill(-3);
        let reversed: Grid = std::array::from_fn(|i| eval(&negative, i));
        assert_eq!(search(&reversed, &index, 3), None);
    }
}
