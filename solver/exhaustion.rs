// Independent architecture exhaustion checker.
use vstd::prelude::*;

verus! {

#[derive(Clone,Copy)]
struct Node {
    x: i64,
    y: i64,
    b: i64,
}

#[derive(Clone,Copy)]
struct Arm {
    node: Node,
    gain: i64,
}

#[derive(Clone,Copy)]
struct Network {
    h: Node,
    g: Node,
    l: Arm,
    r: Arm,
    bias: i64,
}

struct Case {
    grid: Vec<i64>,
    obs: Vec<usize>,
}

spec fn bounded(x: int, b: int) -> bool {
    -b <= x <= b
}

spec fn legal_node(t: Node) -> bool {
    bounded(t.x as int, 3) && bounded(t.y as int, 3) && bounded(t.b as int, 3)
}

spec fn legal_arm(t: Arm) -> bool {
    legal_node(t.node) && bounded(t.gain as int, 3)
}

spec fn legal(w: Network) -> bool {
    legal_node(w.h) && legal_node(w.g) && legal_arm(w.l) && legal_arm(w.r) && bounded(
        w.bias as int,
        3,
    )
}

spec fn valid(c: &Case) -> bool {
    &&& c.grid.len() == 289
    &&& 1 <= c.obs.len() <= 289
    &&& forall|i: int| 0 <= i < 289 ==> bounded(c.grid[i] as int, 1857)
    &&& forall|i: int| 0 <= i < c.obs.len() ==> c.obs[i] < 289
}

spec fn relu(t: Node, x: int, y: int) -> int {
    let s = t.x * x + t.y * y + t.b;
    if s > 0 {
        s
    } else {
        0
    }
}

spec fn first(t: Node, i: int) -> int {
    relu(t, i / 17 - 8, i % 17 - 8)
}

spec fn term(h: Node, g: Node, t: Arm, i: int) -> int {
    t.gain * relu(t.node, first(h, i), first(g, i))
}

spec fn output(w: Network, i: int) -> int {
    term(w.h, w.g, w.l, i) + term(w.h, w.g, w.r, i) + w.bias
}

spec fn fits(c: &Case, w: Network) -> bool {
    forall|k: int| 0 <= k < c.obs.len() ==> output(w, c.obs[k] as int) == c.grid[c.obs[k] as int]
}

spec fn agrees(c: &Case, w: Network) -> bool {
    forall|i: int| 0 <= i < 289 ==> output(w, i) == c.grid[i]
}

spec fn counter(c: &Case, w: Network) -> bool {
    legal(w) && fits(c, w) && !agrees(c, w)
}

spec fn node_id(t: Node) -> int {
    (t.x + 3) * 49 + (t.y + 3) * 7 + t.b + 3
}

spec fn arm_id(t: Arm) -> int {
    node_id(t.node) * 7 + t.gain + 3
}

fn node(i: usize) -> (t: Node)
    requires
        i < 343,
    ensures
        legal_node(t),
        node_id(t) == i,
{
    Node { x: (i / 49) as i64 - 3, y: (i / 7 % 7) as i64 - 3, b: (i % 7) as i64 - 3 }
}

fn arm(i: usize) -> (t: Arm)
    requires
        i < 2401,
    ensures
        legal_arm(t),
        arm_id(t) == i,
{
    Arm { node: node(i / 7), gain: (i % 7) as i64 - 3 }
}

proof fn node_unique(a: Node, b: Node)
    requires
        legal_node(a),
        legal_node(b),
        node_id(a) == node_id(b),
    ensures
        a == b,
{
    assert(a.x == b.x);
    assert(a.y == b.y);
}

proof fn arm_unique(a: Arm, b: Arm)
    requires
        legal_arm(a),
        legal_arm(b),
        arm_id(a) == arm_id(b),
    ensures
        a == b,
{
    assert(node_id(a.node) == node_id(b.node));
    node_unique(a.node, b.node);
}

fn product(x: i64, y: i64, b: i64) -> (v: i64)
    requires
        bounded(x as int, 3),
        bounded(y as int, b as int),
        0 <= b <= 309,
    ensures
        v == x * y,
        bounded(v as int, 3 * b),
{
    assert(-3 * b <= x * y <= 3 * b) by (nonlinear_arith)
        requires
            -3 <= x <= 3,
            -b <= y <= b,
            0 <= b,
    ;
    x * y
}

fn activate(t: Node, x: i64, y: i64, b: i64) -> (v: i64)
    requires
        legal_node(t),
        bounded(x as int, b as int),
        bounded(y as int, b as int),
        0 <= b <= 51,
    ensures
        v == relu(t, x as int, y as int),
        0 <= v <= 6 * b + 3,
{
    let s = product(t.x, x, b) + product(t.y, y, b) + t.b;
    if s > 0 {
        s
    } else {
        0
    }
}

fn hidden(t: Node, i: usize) -> (v: i64)
    requires
        legal_node(t),
        i < 289,
    ensures
        v == first(t, i as int),
        0 <= v <= 51,
{
    activate(t, (i / 17) as i64 - 8, (i % 17) as i64 - 8, 8)
}

fn part(h: Node, g: Node, t: Arm, i: usize) -> (v: i64)
    requires
        legal_node(h),
        legal_node(g),
        legal_arm(t),
        i < 289,
    ensures
        v == term(h, g, t, i as int),
        bounded(v as int, 927),
{
    product(t.gain, activate(t.node, hidden(h, i), hidden(g, i), 51), 309)
}

spec fn target(c: &Case, h: Node, g: Node, w: Network) -> bool {
    counter(c, w) && w.h == h && w.g == g
}

proof fn arm_limit(t: Arm, x: int, y: int)
    requires
        legal_arm(t),
        0 <= x,
        0 <= y,
    ensures
        bounded(t.gain * relu(t.node, x, y), 9 * (x + y) + 9),
{
    assert(t.node.x * x <= 3 * x) by (nonlinear_arith)
        requires
            t.node.x <= 3,
            0 <= x,
    ;
    assert(t.node.y * y <= 3 * y) by (nonlinear_arith)
        requires
            t.node.y <= 3,
            0 <= y,
    ;
    let a = relu(t.node, x, y);
    assert(-9 * (x + y) - 9 <= t.gain * a <= 9 * (x + y) + 9) by (nonlinear_arith)
        requires
            -3 <= t.gain <= 3,
            0 <= a <= 3 * (x + y) + 3,
    ;
}

// Prune only on impossible magnitudes or contradictory labels at equal features.
fn viable(c: &Case, h: Node, g: Node, Ghost(w): Ghost<Network>) -> (ok: bool)
    requires
        valid(c),
        legal_node(h),
        legal_node(g),
    ensures
        target(c, h, g, w) ==> ok,
{
    let mut seen: Vec<usize> = vec![289usize;2704];
    let mut k = 0usize;
    while k < c.obs.len()
        invariant
            valid(c),
            legal_node(h),
            legal_node(g),
            seen.len() == 2704,
            k <= c.obs.len(),
            target(c, h, g, w) ==> forall|j: int|
                0 <= j < 2704 && seen[j] < 289 ==> output(w, seen[j] as int)
                    == c.grid[seen[j] as int],
        decreases c.obs.len() - k,
    {
        let i = c.obs[k];
        let x = hidden(h, i);
        let y = hidden(g, i);
        let bound = 18 * (x + y) + 21;
        if c.grid[i] < -bound || c.grid[i] > bound {
            proof {
                if target(c, h, g, w) {
                    arm_limit(w.l, x as int, y as int);
                    arm_limit(w.r, x as int, y as int);
                    assert(output(w, i as int) == c.grid[i as int]);
                }
            }
            return false;
        }
        let slot = (52 * x + y) as usize;
        let old = seen[slot];
        if old < 289 && c.grid[old] != c.grid[i] && hidden(h, old) == x && hidden(g, old) == y {
            proof {
                if target(c, h, g, w) {
                    assert(output(w, i as int) == c.grid[i as int]);
                    assert(output(w, old as int) == c.grid[old as int]);
                    assert(output(w, i as int) == output(w, old as int));
                }
            }
            return false;
        }
        proof {
            if target(c, h, g, w) {
                assert(output(w, i as int) == c.grid[i as int]);
            }
        }
        seen.set(slot, i);
        k += 1;
    }
    true
}

// A wide signed linear filter over up to six observations.
// Any collision is resolved by testing exact outputs.
spec fn at(c: &Case, k: int) -> int {
    c.obs[if k < c.obs.len() {
        k
    } else {
        0
    }] as int
}

fn index(c: &Case, k: usize) -> (i: usize)
    requires
        valid(c),
    ensures
        i == at(c, k as int),
        i < 289,
{
    c.obs[if k < c.obs.len() {
        k
    } else {
        0
    }]
}

spec fn linear(a: int, b: int, d: int, e: int, f: int, g: int) -> int {
    (b - a) + 31 * (d - a) + 961 * (e - a) + 29791 * (f - a) + 923521 * (g - a)
}

fn mix(a: i64, b: i64, d: i64, e: i64, f: i64, g: i64) -> (v: i64)
    requires
        bounded(a as int, 1857),
        bounded(b as int, 1857),
        bounded(d as int, 1857),
        bounded(e as int, 1857),
        bounded(f as int, 1857),
        bounded(g as int, 1857),
    ensures
        v == linear(a as int, b as int, d as int, e as int, f as int, g as int),
        bounded(v as int, 4000000000),
{
    (b - a) + 31 * (d - a) + 961 * (e - a) + 29791 * (f - a) + 923521 * (g - a)
}

spec fn signature(c: &Case, h: Node, g: Node, t: Arm) -> int {
    linear(
        term(h, g, t, at(c, 0)),
        term(h, g, t, at(c, 1)),
        term(h, g, t, at(c, 2)),
        term(h, g, t, at(c, 3)),
        term(h, g, t, at(c, 4)),
        term(h, g, t, at(c, 5)),
    )
}

fn key(c: &Case, h: Node, g: Node, t: Arm) -> (v: i64)
    requires
        valid(c),
        legal_node(h),
        legal_node(g),
        legal_arm(t),
    ensures
        v == signature(c, h, g, t),
        bounded(v as int, 4000000000),
{
    mix(
        part(h, g, t, index(c, 0)),
        part(h, g, t, index(c, 1)),
        part(h, g, t, index(c, 2)),
        part(h, g, t, index(c, 3)),
        part(h, g, t, index(c, 4)),
        part(h, g, t, index(c, 5)),
    )
}

proof fn fit_at(c: &Case, w: Network, k: int)
    requires
        valid(c),
        fits(c, w),
        0 <= k,
    ensures
        output(w, at(c, k)) == c.grid[at(c, k)],
{
    let j = if k < c.obs.len() {
        k
    } else {
        0
    };
    assert(output(w, c.obs[j] as int) == c.grid[c.obs[j] as int]);
}

fn required_key(c: &Case, Ghost(w): Ghost<Network>) -> (v: i64)
    requires
        valid(c),
    ensures
        bounded(v as int, 4000000000),
        counter(c, w) ==> v == signature(c, w.h, w.g, w.l) + signature(c, w.h, w.g, w.r),
{
    proof {
        if counter(c, w) {
            fit_at(c, w, 0);
            fit_at(c, w, 1);
            fit_at(c, w, 2);
            fit_at(c, w, 3);
            fit_at(c, w, 4);
            fit_at(c, w, 5);
        }
    }
    mix(
        c.grid[index(c, 0)],
        c.grid[index(c, 1)],
        c.grid[index(c, 2)],
        c.grid[index(c, 3)],
        c.grid[index(c, 4)],
        c.grid[index(c, 5)],
    )
}

fn value(h: Node, g: Node, l: Arm, r: Arm, b: i64, i: usize) -> (v: i64)
    requires
        legal_node(h),
        legal_node(g),
        legal_arm(l),
        legal_arm(r),
        bounded(b as int, 3),
        i < 289,
    ensures
        v == term(h, g, l, i as int) + term(h, g, r, i as int) + b,
{
    part(h, g, l, i) + part(h, g, r, i) + b
}

spec fn ambiguous(c: &Case) -> bool {
    exists|n: Network| counter(c, n)
}

// An exact match of both arms forces the bias at the first observation.
fn dismiss(c: &Case, h: Node, g: Node, l: Arm, r: Arm, Ghost(w): Ghost<Network>) -> (ok: bool)
    requires
        valid(c),
        legal_node(h),
        legal_node(g),
        legal_arm(l),
        legal_arm(r),
    ensures
        !ok ==> ambiguous(c),
        ok ==> !(target(c, h, g, w) && w.l == l && w.r == r),
{
    let i = c.obs[0];
    let b = c.grid[i] - part(h, g, l, i) - part(h, g, r, i);
    let ghost same = target(c, h, g, w) && w.l == l && w.r == r;
    proof {
        if same {
            assert(output(w, i as int) == c.grid[i as int]);
            assert(b == w.bias);
        }
    }
    if b < -3 || b > 3 {
        return true;
    }
    let ghost actual = Network { h, g, l, r, bias: b };
    let mut k = 0usize;
    while k < c.obs.len()
        invariant
            actual == (Network { h, g, l, r, bias: b }),
            forall|m: int|
                0 <= m < k ==> output(actual, c.obs[m] as int) == c.grid[c.obs[m] as int],
            valid(c),
            legal_node(h),
            legal_node(g),
            legal_arm(l),
            legal_arm(r),
            bounded(b as int, 3),
            k <= c.obs.len(),
            same == (target(c, h, g, w) && w.l == l && w.r == r),
            same ==> b == w.bias,
        decreases c.obs.len() - k,
    {
        let p = c.obs[k];
        if value(h, g, l, r, b, p) != c.grid[p] {
            proof {
                if same {
                    assert(output(w, p as int) == c.grid[p as int]);
                }
            }
            return true;
        }
        k += 1;
    }
    assert(fits(c, actual));
    let mut j = 0usize;
    while j < 289
        invariant
            actual == (Network { h, g, l, r, bias: b }),
            fits(c, actual),
            valid(c),
            legal_node(h),
            legal_node(g),
            legal_arm(l),
            legal_arm(r),
            bounded(b as int, 3),
            j <= 289,
            same == (target(c, h, g, w) && w.l == l && w.r == r),
            same ==> b == w.bias,
            same ==> forall|p: int| 0 <= p < j ==> output(w, p) == c.grid[p],
        decreases 289 - j,
    {
        if value(h, g, l, r, b, j) != c.grid[j] {
            proof {
                assert(output(actual, j as int) != c.grid[j as int]);
                assert(counter(c, actual));
                assert(ambiguous(c));
            }
            return false;
        }
        j += 1;
    }
    assert(same ==> agrees(c, w));
    true
}

spec fn bucket(v: int) -> int {
    (v + 8000000000) % 4093
}

fn slot(v: i64) -> (i: usize)
    requires
        bounded(v as int, 8000000000),
    ensures
        i == bucket(v as int),
        i < 4093,
{
    ((v + 8000000000) % 4093) as usize
}

spec fn stored(table: Seq<Vec<usize>>, s: int, id: int) -> bool {
    0 <= s < table.len() && exists|j: int| 0 <= j < table[s].len() && table[s][j] == id
}

spec fn ids_valid(ids: Seq<usize>) -> bool {
    forall|k: int| 0 <= k < ids.len() ==> ids[k] < 2401
}

spec fn table_valid(bins: Seq<Vec<usize>>) -> bool {
    forall|b: int| 0 <= b < bins.len() ==> ids_valid(bins[b]@)
}

fn build(c: &Case, h: Node, g: Node, Ghost(w): Ghost<Network>) -> (table: Vec<Vec<usize>>)
    requires
        valid(c),
        legal_node(h),
        legal_node(g),
    ensures
        table.len() == 4093,
        table_valid(table@),
        target(c, h, g, w) ==> stored(table@, bucket(signature(c, h, g, w.l)), arm_id(w.l)),
{
    let mut bins: Vec<Vec<usize>> = Vec::new();
    while bins.len() < 4093
        invariant
            bins.len() <= 4093,
            table_valid(bins@),
        decreases 4093 - bins.len(),
    {
        bins.push(Vec::new());
    }
    let mut i = 0usize;
    let ghost s = bucket(signature(c, h, g, w.l));
    while i < 2401
        invariant
            valid(c),
            legal_node(h),
            legal_node(g),
            bins.len() == 4093,
            i <= 2401,
            table_valid(bins@),
            s == bucket(signature(c, h, g, w.l)),
            target(c, h, g, w) && arm_id(w.l) < i ==> stored(bins@, s, arm_id(w.l)),
        decreases 2401 - i,
    {
        let a = arm(i);
        let pos = slot(key(c, h, g, a));
        let ghost old = bins@;
        let ghost j = bins@[pos as int].len();
        bins[pos].push(i);
        proof {
            if target(c, h, g, w) && arm_id(w.l) == i {
                arm_unique(a, w.l);
                assert(bins@[s][j as int] == arm_id(w.l));
            }
            if target(c, h, g, w) && arm_id(w.l) < i {
                let prior = choose|k: int| 0 <= k < old[s].len() && old[s][k] == arm_id(w.l);
                assert(bins@[s][prior] == arm_id(w.l));
            }
        }
        i += 1;
    }
    bins
}

fn scan(c: &Case, h: Node, g: Node, ids: &Vec<usize>, r: Arm, Ghost(w): Ghost<Network>) -> (ok:
    bool)
    requires
        valid(c),
        legal_node(h),
        legal_node(g),
        legal_arm(r),
        ids_valid(ids@),
    ensures
        !ok ==> ambiguous(c),
        ok && target(c, h, g, w) && w.r == r ==> forall|j: int|
            0 <= j < ids.len() ==> ids[j] != arm_id(w.l),
{
    let mut i = 0usize;
    while i < ids.len()
        invariant
            valid(c),
            legal_node(h),
            legal_node(g),
            legal_arm(r),
            i <= ids.len(),
            ids_valid(ids@),
            target(c, h, g, w) && w.r == r ==> forall|j: int| 0 <= j < i ==> ids[j] != arm_id(w.l),
        decreases ids.len() - i,
    {
        let id = ids[i];
        let l = arm(id);
        if !dismiss(c, h, g, l, r, Ghost(w)) {
            return false;
        }
        proof {
            if target(c, h, g, w) && w.r == r && id == arm_id(w.l) {
                arm_unique(l, w.l);
            }
        }
        i += 1;
    }
    true
}

fn pair(c: &Case, h: Node, g: Node, Ghost(w): Ghost<Network>) -> (ok: bool)
    requires
        valid(c),
        legal_node(h),
        legal_node(g),
    ensures
        !ok ==> ambiguous(c),
        ok ==> !target(c, h, g, w),
{
    if !viable(c, h, g, Ghost(w)) {
        return true;
    }
    let table = build(c, h, g, Ghost(w));
    let need = required_key(c, Ghost(w));
    let mut i = 0usize;
    while i < 2401
        invariant
            valid(c),
            legal_node(h),
            legal_node(g),
            table.len() == 4093,
            i <= 2401,
            table_valid(table@),
            bounded(need as int, 4000000000),
            target(c, h, g, w) ==> need == signature(c, h, g, w.l) + signature(c, h, g, w.r),
            target(c, h, g, w) ==> stored(table@, bucket(signature(c, h, g, w.l)), arm_id(w.l)),
            target(c, h, g, w) ==> arm_id(w.r) >= i,
        decreases 2401 - i,
    {
        let r = arm(i);
        let pos = slot(need - key(c, h, g, r));
        if !scan(c, h, g, &table[pos], r, Ghost(w)) {
            return false;
        }
        proof {
            if target(c, h, g, w) && arm_id(w.r) == i {
                arm_unique(r, w.r);
                assert(stored(table@, pos as int, arm_id(w.l)));
                assert(false);
            }
        }
        i += 1;
    }
    true
}

fn sweep(c: &Case, h: Node, Ghost(w): Ghost<Network>) -> (ok: bool)
    requires
        valid(c),
        legal_node(h),
    ensures
        !ok ==> ambiguous(c),
        ok && counter(c, w) ==> h != w.h,
{
    let mut j = 0usize;
    while j < 343
        invariant
            valid(c),
            legal_node(h),
            j <= 343,
            counter(c, w) && h == w.h ==> node_id(w.g) >= j,
        decreases 343 - j,
    {
        let g = node(j);
        if !pair(c, h, g, Ghost(w)) {
            return false;
        }
        proof {
            if counter(c, w) && h == w.h && j == node_id(w.g) {
                node_unique(g, w.g);
            }
        }
        j += 1;
    }
    true
}

// The hypothetical missed network is ghost-only and cannot affect execution.
fn exhausted(c: &Case) -> (ok: bool)
    requires
        valid(c),
    ensures
        !ok ==> ambiguous(c),
        ok ==> forall|n: Network| legal(n) && fits(c, n) ==> agrees(c, n),
{
    let ghost w = choose|n: Network| counter(c, n);
    let mut i = 0usize;
    while i < 343
        invariant
            valid(c),
            i <= 343,
            counter(c, w) ==> node_id(w.h) >= i,
            (exists|n: Network| counter(c, n)) ==> counter(c, w),
        decreases 343 - i,
    {
        let h = node(i);
        if !sweep(c, h, Ghost(w)) {
            return false;
        }
        proof {
            if counter(c, w) && i == node_id(w.h) {
                node_unique(h, w.h);
            }
        }
        i += 1;
    }
    assert(!counter(c, w));
    assert forall|n: Network| legal(n) && fits(c, n) implies agrees(c, n) by {
        if !agrees(c, n) {
            assert(counter(c, n));
            assert(exists|a: Network| counter(c, a));
        }
    }
    true
}

fn node_ok(t: Node) -> (yes: bool)
    ensures
        yes == legal_node(t),
{
    -3 <= t.x && t.x <= 3 && -3 <= t.y && t.y <= 3 && -3 <= t.b && t.b <= 3
}

spec fn matches_rows(c: &Case, n: Network, labels: Seq<i64>) -> bool {
    forall|k: int| 0 <= k < c.obs.len() ==> output(n, c.obs[k] as int) == labels[k]
}

spec fn equivalent(a: Network, b: Network) -> bool {
    forall|i: int| 0 <= i < 289 ==> output(a, i) == output(b, i)
}

// Bind the expected grid and projection positions to the submitted
// signed proposal and actual signed labels before checking exhaustiveness.
fn checked(c: &Case, proposal: Network, labels: &Vec<i64>) -> (ok: bool)
    ensures
        ok ==> valid(c) && legal(proposal) && labels.len() == c.obs.len(),
        ok ==> matches_rows(c, proposal, labels@),
        ok ==> forall|n: Network|
            legal(n) && matches_rows(c, n, labels@) ==> equivalent(n, proposal),
        ok ==> forall|n: Network| legal(n) && fits(c, n) ==> agrees(c, n),
{
    if !node_ok(proposal.h) || !node_ok(proposal.g) || !node_ok(proposal.l.node) || !node_ok(
        proposal.r.node,
    ) || !node_ok(Node { x: proposal.l.gain, y: proposal.r.gain, b: proposal.bias }) {
        return false;
    }
    if labels.len() != c.obs.len() || c.grid.len() != 289 || c.obs.len() == 0 || c.obs.len() > 289 {
        return false;
    }
    let mut i = 0usize;
    while i < 289
        invariant
            i <= 289,
            c.grid.len() == 289,
            legal(proposal),
            forall|j: int| 0 <= j < i ==> output(proposal, j) == c.grid[j],
            forall|j: int| 0 <= j < i ==> bounded(c.grid[j] as int, 1857),
        decreases 289 - i,
    {
        if c.grid[i] < -1857 || c.grid[i] > 1857 {
            return false;
        }
        if value(proposal.h, proposal.g, proposal.l, proposal.r, proposal.bias, i) != c.grid[i] {
            return false;
        }
        i += 1;
    }
    let mut k = 0usize;
    while k < c.obs.len()
        invariant
            k <= c.obs.len(),
            labels.len() == c.obs.len(),
            c.grid.len() == 289,
            forall|j: int| 0 <= j < k ==> labels[j] == c.grid[c.obs[j] as int],
            forall|j: int| 0 <= j < k ==> c.obs[j] < 289,
        decreases c.obs.len() - k,
    {
        if c.obs[k] >= 289 || labels[k] != c.grid[c.obs[k]] {
            return false;
        }
        k += 1;
    }
    if !exhausted(c) {
        return false;
    }
    assert forall|n: Network| legal(n) && matches_rows(c, n, labels@) implies equivalent(
        n,
        proposal,
    ) by {
        assert forall|i: int| 0 <= i < c.obs.len() implies output(n, c.obs[i] as int)
            == c.grid[c.obs[i] as int] by {
            assert(output(n, c.obs[i] as int) == labels[i]);
            assert(labels[i] == c.grid[c.obs[i] as int]);
        }
        assert(fits(c, n));
        assert(agrees(c, n));
    }
    true
}

} // verus!
// Trusted transport only. Input is 15 signed weights, 289 grid values,
// then zero-based grid index and signed label for each observation.
fn main() {
    use std::io::{self, Read};
    let mut text = String::new();
    io::stdin().read_to_string(&mut text).unwrap();
    let mut words = text.split_whitespace();
    let w: Vec<i64> = words
        .by_ref()
        .take(15)
        .map(|s| s.parse().unwrap())
        .collect();
    let triple = |i: usize| Node {
        x: w[i],
        y: w[i + 1],
        b: w[i + 2],
    };
    let proposal = Network {
        h: triple(0),
        g: triple(3),
        l: Arm {
            node: triple(6),
            gain: w[12],
        },
        r: Arm {
            node: triple(9),
            gain: w[13],
        },
        bias: w[14],
    };
    let grid = words
        .by_ref()
        .take(289)
        .map(|s| s.parse().unwrap())
        .collect();
    let mut obs = Vec::new();
    let mut labels = Vec::new();
    while let Some(index) = words.next() {
        obs.push(index.parse().unwrap());
        labels.push(words.next().unwrap().parse().unwrap());
    }
    println!("{}", checked(&Case { grid, obs }, proposal, &labels));
}
