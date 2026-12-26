// Use plateau's exact family, point order and behavior reduction.
// Preserve two antichains so an error confined to the outer ring
// cannot hide an old error during the suite-size calculation.
#[allow(dead_code)]
mod family {
    include!("plateau.rs");

    fn retain_minimum(layer: &mut Vec<Mask>, d: Mask) {
        if !layer.iter().any(|a| subset(a, &d)) {
            layer.retain(|a| !subset(&d, a));
            layer.push(d);
        }
    }

    pub fn run() {
        let mut points: Vec<_> = (-8i32..=8)
            .flat_map(|x| (-8i32..=8).map(move |y| (x, y)))
            .collect();
        points.sort_by_key(|(x, y)| x.abs().max(y.abs()));
        let mut input = String::new();
        io::stdin().read_to_string(&mut input).unwrap();
        let mode = std::env::args().nth(1);
        if matches!(mode.as_deref(), Some("replay" | "audit")) {
            for line in input.lines() {
                let mut row = line.split_whitespace().map(|s| s.parse::<usize>().unwrap());
                let target = weights(row.next().unwrap());
                let tests: Vec<_> = row.collect();
                let outside = tests.iter().filter(|&&i| i >= 49).count();
                assert!(
                    outside == 1
                        || (mode.as_deref() == Some("audit") && outside == 0 && tests.len() == 4)
                );
                let y: Grid = std::array::from_fn(|i| eval(&target, points[i]));
                for code in 0..3usize.pow(15) {
                    let w = weights(code);
                    let same = |i: usize| eval(&w, points[i]) == y[i];
                    if tests.iter().all(|&i| same(i)) {
                        assert!((0..49).all(same), "missed rival {code}");
                    }
                }
                println!("ok");
            }
            return;
        }
        let all = behaviors(&points);
        for code in input.split_whitespace() {
            let w = weights(code.parse().unwrap());
            let expected: Grid = std::array::from_fn(|i| eval(&w, points[i]));
            let mut visible = Vec::new();
            let mut hidden = Vec::new();
            for (grid, _) in &all {
                let mut d = [0; 5];
                for i in 0..289 {
                    if grid[i] != expected[i] {
                        d[i / 64] |= 1 << (i % 64);
                    }
                }
                if d[0] & ((1 << 49) - 1) != 0 {
                    retain_minimum(&mut visible, d);
                } else if d != [0; 5] {
                    retain_minimum(&mut hidden, d);
                }
            }
            println!("[{visible:?},{hidden:?}]");
        }
    }
}

fn main() {
    family::run()
}
