"""Exact branch-and-bound for saa.py's model (same feasible set, same objective; saa.py is not changed).

saa.solve's MILP with lot = 1 and no lo / hi: choose integer q_i in {0} or [qmin_i, M_i], M_i = min(floor(B / c_i), U_i),
U_i = max(max_k D_ik - I_i, 0, qmin_i) (saa.solve's cap; larger orders only add holding cost), with
sum_i c_i q_i <= B, minimizing sum_i F_i(q_i), F_i(q) = (1/N) sum_k [h_i (I_i + q - D_ik)^+ + pi_i (D_ik - I_i - q)^+].
B = None drops the budget (then each item is minimized on its own).

Why: on budget-binding instances HiGHS finds a near-optimal order fast but can take minutes to prove optimality
(many orders tie to 1e-6). Here the costs are separable and there is one budget row, so a branch-and-bound with the
multiple-choice-knapsack LP bound (lower convex hull of each item's (spend, cost) points) is exact and fast.
  1. Per item, F_i on every integer q in {0} u [qmin_i, M_i]; keep the Pareto points (more spend must buy lower cost).
  2. Bound for items t.. with budget R: sum of their F(0) plus the cheapest hull segments that fit in R (greedy by
     slope, last segment fractional). This is the LP relaxation, a valid lower bound.
  3. A dynamic program over items keeps Pareto (spend, cost) states whose cost + bound beats the incumbent.
Ties: any optimal order is returned (saa.solve also returns one of possibly several optima).
Checked against saa.solve (HiGHS) in ia_checks.py ("exact"): objective equal whenever HiGHS proves optimality.
"""

from __future__ import annotations

import numpy as np

TOL = 1e-12


def item_costs(h, pi, I, D, q):
    """F(q) for an array of integer q (one item); D: (N,) samples."""
    pos = I + q[:, None]
    return h * np.maximum(pos - D[None, :], 0).mean(axis=1) + pi * np.maximum(D[None, :] - pos, 0).mean(axis=1)


def _pareto(s: np.ndarray, f: np.ndarray, q: np.ndarray):
    """Points sorted by spend with strictly decreasing cost (dominated points dropped)."""
    order = np.lexsort((f, s))
    s, f, q = s[order], f[order], q[order]
    keep = []
    best = np.inf
    for k in range(len(s)):
        if f[k] < best - TOL * max(1.0, abs(best) if np.isfinite(best) else 1.0):
            keep.append(k)
            best = f[k]
    keep = np.array(keep, dtype=int)
    return s[keep], f[keep], q[keep]


def _hull(s: np.ndarray, f: np.ndarray):
    """Lower convex hull of Pareto points (s increasing, f decreasing); returns indices of hull vertices."""
    hull = []
    for k in range(len(s)):
        while len(hull) >= 2:
            a, b = hull[-2], hull[-1]
            # drop b if it lies on or above segment a-k
            if (f[b] - f[a]) * (s[k] - s[a]) >= (f[k] - f[a]) * (s[b] - s[a]) - 1e-18:
                hull.pop()
            else:
                break
        hull.append(k)
    return np.array(hull, dtype=int)


def solve(c, h, pi, I, qmin, D, B):
    """Exact optimum. Returns dict(q, Z, spend, nodes)."""
    c, h, pi, I, qmin = (np.asarray(x, dtype=float) for x in (c, h, pi, I, qmin))
    n = len(c)
    items = []
    for i in range(n):
        U = max(float(np.max(D[i]) - I[i]), 0.0, float(qmin[i]))
        U = float(np.ceil(U - 1e-9))
        M = U if B is None else min(float(np.floor(B / c[i])), U)        # saa.solve's cap, same rounding
        qs = np.array([0.0] + (list(np.arange(qmin[i], M + 1.0)) if M >= qmin[i] else []))
        f = item_costs(h[i], pi[i], I[i], D[i], qs)
        s = c[i] * qs
        s, f, qs = _pareto(s, f, qs)
        items.append((s, f, qs))
    if B is None:
        q = np.array([it[2][np.argmin(it[1])] for it in items])
        Z = float(sum(it[1][np.argmin(it[1])] for it in items))
        return {"q": q, "Z": Z, "spend": float(c @ q), "nodes": 0}
    # order items: fewest options first; the item with the most options is last and is set by a direct lookup
    # (any order is exact)
    order = sorted(range(n), key=lambda i: len(items[i][0]))
    its = [items[i] for i in order]
    # suffix LP bounds: merged hull segments of items t..n-1
    suffix = []
    for t in range(n + 1):
        base = sum(float(it[1][0]) for it in its[t:])          # every item's first Pareto point is q = 0 (spend 0)
        ds, df = [], []
        for it in its[t:]:
            hv = _hull(it[0], it[1])
            ds += list(np.diff(it[0][hv]))
            df += list(np.diff(it[1][hv]))
        ds, df = np.array(ds), np.array(df)
        if len(ds):
            o = np.argsort(df / ds)                             # most negative slope first
            cs = np.concatenate([[0.0], np.cumsum(ds[o])])
            cf = np.concatenate([[0.0], np.cumsum(df[o])])
        else:
            cs, cf = np.array([0.0]), np.array([0.0])
        suffix.append((base, cs, cf))

    def lb(t, R):
        base, cs, cf = suffix[t]
        return base + np.interp(R, cs, cf)                     # clamps beyond the last segment

    # incumbent: greedy rounding of the LP (take whole hull segments while they fit)
    best = {"Z": np.inf, "q": None}
    spent, qinc, Zinc = 0.0, np.zeros(n), 0.0
    for t, it in enumerate(its):
        qinc[t], Zinc = 0.0, Zinc + it[1][0]
    segs = []
    for t, it in enumerate(its):
        hv = _hull(it[0], it[1])
        for a, b in zip(hv[:-1], hv[1:]):
            segs.append(((it[1][b] - it[1][a]) / (it[0][b] - it[0][a]), t, a, b))
    segs.sort()
    cur = [0] * n
    for slope, t, a, b in segs:
        if cur[t] != a:
            continue
        add = its[t][0][b] - its[t][0][a]
        if spent + add <= B + 1e-9:
            spent += add
            Zinc += its[t][1][b] - its[t][1][a]
            cur[t] = b
    # improve the incumbent: give each item, in turn, its best option within the budget the others leave
    # (along Pareto points cost falls as spend rises, so that is the last option that fits); repeat until stable
    for _ in range(20):
        moved = False
        for t, it in enumerate(its):
            left = B - (spent - it[0][cur[t]])
            k = int(np.searchsorted(it[0], left + 1e-9, side="right") - 1)
            if k != cur[t] and it[1][k] < it[1][cur[t]] - TOL * max(1.0, abs(Zinc)):
                spent += it[0][k] - it[0][cur[t]]
                Zinc += it[1][k] - it[1][cur[t]]
                cur[t] = k
                moved = True
        if not moved:
            break
    best_Z = Zinc
    best_choice = [int(cur[t]) for t in range(n)]

    # Dynamic program over items with Pareto states (spend, cost of items 0..t-1). A state survives only if
    # (i) no other state has lower-or-equal spend and lower-or-equal cost (Pareto), and (ii) its cost plus the LP
    # bound of the remaining items in the remaining budget is below the incumbent. Both rules keep every state that
    # can lead to an order strictly better than the incumbent, so the result is exact.
    # The last item is not enumerated: along its Pareto points cost falls as spend rises, so for a state with
    # remaining budget R its best option is the last one with spend <= R (a binary search).
    sL, fL = its[n - 1][0], its[n - 1][1]
    backs: list = []

    def tol():
        return TOL * max(1.0, abs(best_Z))

    def pareto(S2, F2, P2, O2):
        o = np.lexsort((F2, S2))                    # by spend, then cost
        S2, F2, P2, O2 = S2[o], F2[o], P2[o], O2[o]
        prev_min = np.concatenate([[np.inf], np.minimum.accumulate(F2)[:-1]])
        keep = F2 < prev_min - TOL * np.maximum(1.0, np.abs(F2))
        return S2[keep], F2[keep], P2[keep], O2[keep]

    def finish(S, F, t):
        """Best completion of states fixing items 0..t: items t+1..n-2 at q = 0, the last item at its best fit."""
        mid0 = sum(float(it[1][0]) for it in its[t + 1:n - 1])
        k = np.searchsorted(sL, B - S + 1e-9, side="right") - 1
        return F + mid0 + fL[k], k

    def trace(j, t, k_last):
        ch, k = [0] * n, j
        for tt in range(t, -1, -1):
            p, oo = backs[tt]
            ch[tt] = int(oo[k])
            k = int(p[k])
        ch[n - 1] = int(k_last)
        return ch

    S = np.array([0.0])
    F = np.array([0.0])
    states = 1
    tot, kl = finish(S, F, -1)
    if tot[0] < best_Z - tol():
        best_Z, best_choice = float(tot[0]), trace(0, -1, kl[0])
    for t in range(n - 1):
        s_opt, f_opt, _ = its[t]
        m = len(s_opt)
        parts = []
        chunk = max(1, int(2_000_000 // m))
        for a in range(0, len(S), chunk):
            S2 = S[a:a + chunk, None] + s_opt[None, :]
            F2 = F[a:a + chunk, None] + f_opt[None, :]
            ok = S2 <= B + 1e-9
            rem = np.where(ok, B - S2, 0.0)
            ok &= (F2 + lb(t + 1, rem)) < best_Z - tol()
            idx = np.flatnonzero(ok)
            if len(idx):
                parts.append(pareto(S2.ravel()[idx], F2.ravel()[idx], a + idx // m, idx % m))
        if not parts:
            break                                   # nothing can beat the incumbent
        S, F, P2, O2 = pareto(*(np.concatenate([p[i] for p in parts]) for i in range(4)))
        backs.append((P2, O2))
        states = max(states, len(S))
        tot, kl = finish(S, F, t)                   # feasible completions tighten the incumbent;
        j = int(np.argmin(tot))                     # at t = n - 2 this is the exact best over all survivors
        if tot[j] < best_Z - tol():
            best_Z, best_choice = float(tot[j]), trace(j, t, kl[j])
    q = np.zeros(n)
    for t, i in enumerate(order):
        q[i] = its[t][2][best_choice[t]]
    Z = float(sum(its[t][1][best_choice[t]] for t in range(n)))
    return {"q": q, "Z": Z, "spend": float(c @ q), "nodes": states}
