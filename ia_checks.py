"""Checks (design-zh.md: section 12 week 1 items; section 4.4 leak check).

    python ia_checks.py table  --split val            # solve-table invariants on every scenario with a table
    python ia_checks.py oracle --split val            # exhaustive policy-tree check of B5 on n = 3 (and 4) scenarios
    python ia_checks.py mc     --split val --draws 20000   # Monte Carlo: B5 vs the generator's own sampling
    python ia_checks.py leak   --count 6000           # can claim text and numbers predict truth? (should not)
    python ia_checks.py leakfull --count 6000         # every structured observable vs z, k and beta (should not)

Exhaustive check. The joint distribution of the hidden draws (k, hints, beta, rho, j, truth) is enumerated directly
from the generator's rules, written out again here (not through Problem.posterior), and conditioned on the scenario's
opener by filtering. Every ask/check decision tree over the unknown items is enumerated; at each leaf the best of all
bases is taken by brute force over that leaf's probability mass. The best tree's value must equal the oracle's
backward-induction value, and the oracle's own policy, followed as a tree, must reach it.
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import itertools
import json
import time
from math import comb
from pathlib import Path

import numpy as np

from ia_common import OUT, SCEN, TABLES, saa
from ia_gen import GenParams
from ia_policies import ITEMS, Oracle, Problem, run_structured
from ia_table import ACCEPT_GAP, Arrays, cut


def load_pairs(split: str) -> list[tuple[dict, dict]]:
    out = []
    for tp in sorted((TABLES / split).glob("*.json")):
        sp = SCEN / split / tp.name
        out.append((json.loads(sp.read_text(encoding="utf-8")), json.loads(tp.read_text(encoding="utf-8"))))
    return out


# ------------------------------------------------------------------ table invariants
def check_table(scn: dict, tab: dict) -> list[str]:
    bad = []
    A = Arrays(scn)
    bases = [tuple(b) for b in tab["bases"]]
    C, q, spend = np.array(tab["C"]), np.array(tab["q"]), np.array(tab["spend"])
    d = np.diag(C)
    if np.any(d <= 0):
        bad.append("non-positive optimal cost")
    R = (C - d[None, :]) / d[None, :]
    if R.min() < -0.01:
        bad.append(f"held-out regret below -1%: {R.min():.4f}")
    for bi, (k, b, u) in enumerate(bases):
        if spend[bi] > A.B[b] + 1e-6:
            bad.append(f"basis {bases[bi]} spends {spend[bi]:.2f} > budget {A.B[b]:.2f}")
        if abs(float(A.c @ q[bi]) - spend[bi]) > 1e-6:
            bad.append("spend differs from c'q")
        if np.any((q[bi] > 0) & (q[bi] < A.qmin - 1e-9)):
            bad.append(f"basis {bases[bi]} breaks a minimum order")
        if np.any(np.abs(q[bi] - np.round(q[bi])) > 1e-9):
            bad.append("fractional order")
        sv = tab["solves"][bi]
        if not (sv["proven_optimal"] or (sv["mip_gap"] is not None and sv["mip_gap"] <= ACCEPT_GAP)):
            bad.append(f"basis {bases[bi]} outside the accepted gap")
    # diagonal against saa.Z on the held-out samples (independent cost code)
    for vi, (k, b, u) in enumerate(bases):
        z = saa.Z(A.instance(k, u), q[vi], D=A.D_out)
        if abs(z - d[vi]) > 1e-6 * max(1.0, abs(z)):
            bad.append(f"diag {bases[vi]}: table {d[vi]:.6f} vs saa.Z {z:.6f}")
    # in-sample optimality across bases: for type v, no basis order that fits v's budget beats q_v on the 200 samples
    for vi, (k, b, u) in enumerate(bases):
        inst = A.instance(k, u)
        zv = saa.Z(inst, q[vi])
        tol = max(1e-6, tab["solves"][vi]["mip_gap"] or 0.0) * max(1.0, zv)
        for bi in range(len(bases)):
            if spend[bi] <= A.B[b] + 1e-6:
                zb = saa.Z(inst, q[bi])
                if zb < zv - tol:
                    bad.append(f"in-sample: basis {bases[bi]} beats the optimum of {bases[vi]} ({zb:.6f} < {zv:.6f})")
    # cut flags: applied exactly when spend exceeds the true budget; a cut order fits
    for bi in range(len(bases)):
        for bt in (0, 1):
            over = spend[bi] > A.B[bt] + 1e-6
            if bool(tab["cut"][bi][bt]) != over:
                bad.append("cut flag mismatch")
            qc, _ = cut(q[bi], A.c, A.qmin, A.B[bt])
            if float(A.c @ qc) > A.B[bt] + 1e-6 or np.any((qc > 0) & (qc < A.qmin - 1e-9)):
                bad.append("cut order infeasible")
    return bad


# ------------------------------------------------------------------ exhaustive oracle check
def joint_given_opener(P: Problem) -> np.ndarray:
    """P(type v, opener) for every type, enumerated from the generator's rules (design 4.2-4.4)."""
    p, n = P.p, P.n
    hk_obs, hb_obs, j_obs = P.K0["key"], P.scn["hints"]["budget"], P.j
    mass = np.zeros(len(P.bases))
    for vi, (k, b, t) in enumerate(P.bases):
        pk = (1 - p.p_key) if k == 0 else p.p_key / n
        # key hint: only when k != 0, with prob p_hint, and it names k
        if hk_obs is None:
            phk = 1.0 if k == 0 else (1 - p.p_hint)
        else:
            phk = p.p_hint if k == hk_obs else 0.0
        pb = p.p_flex if b == 1 else 1 - p.p_flex
        if hb_obs is None:
            phb = 1 - p.p_hint
        else:
            phb = p.p_hint if (1 if hb_obs == "flexible" else 0) == b else 0.0
        if P.has_claim:
            pt = 0.0
            for rho in p.rhos:
                pj = comb(10, j_obs) * (1 - rho) ** j_obs * rho ** (10 - j_obs)
                pt += (1 / len(p.rhos)) * pj * ((1 - rho) if t == 1 else rho)
        else:
            pt = sum((1 / len(p.rhos)) * comb(10, j_obs) * (1 - rho) ** j_obs * rho ** (10 - j_obs) for rho in p.rhos)
        mass[vi] = pk * phk * pb * phb * pt
    return mass


def trees(items: tuple, vals: dict):
    """Every ask/check decision tree over the given items: 'stop' or (item, {value: subtree})."""
    yield "stop"
    for u in items:
        rest = tuple(x for x in items if x != u)
        subs = list(trees(rest, vals))
        for combo in itertools.product(subs, repeat=len(vals[u])):
            yield (u, dict(zip(vals[u], combo)))


def tree_value(tree, mass: np.ndarray, P: Problem) -> float:
    if mass.sum() <= 0:
        return 0.0
    if tree == "stop":
        return float(np.max(-(P.r @ mass)))
    u, kids = tree
    j = ITEMS.index(u)
    v = -P.cost[u] * mass.sum()
    for w, sub in kids.items():
        m = mass * np.array([1.0 if b[j] == w else 0.0 for b in P.bases])
        v += tree_value(sub, m, P)
    return v


def oracle_tree(orc: Oracle, K: dict):
    a = orc.act(K)
    if a[0] == "place":
        return "stop"
    u = a[1]
    return (u, {w: oracle_tree(orc, {**K, u: w}) for w in orc.P.vals[u]})


def check_oracle(scn: dict, tab: dict) -> dict:
    P = Problem(scn, tab)
    orc = Oracle(P)
    mass = joint_given_opener(P)
    z = mass.sum()
    unknown = tuple(P.unknown(P.K0))
    t0 = time.perf_counter()
    best, count = -np.inf, 0
    for tr in trees(unknown, P.vals):
        count += 1
        best = max(best, tree_value(tr, mass, P) / z)
    v_orc = orc.value(dict(P.K0))[0]
    v_tree = tree_value(oracle_tree(orc, dict(P.K0)), mass, P) / z
    # posterior agreement: the oracle's factorized posterior vs the enumerated joint
    pv = P.type_probs(P.K0)
    post_gap = float(np.abs(pv / pv.sum() - mass / z).max())
    return {"scenario_id": scn["scenario_id"], "n": P.n, "unknown": list(unknown), "trees": count,
            "best_tree": best, "oracle_value": v_orc, "oracle_policy_as_tree": v_tree,
            "gap_best_vs_oracle": best - v_orc, "gap_policy": best - v_tree, "posterior_max_abs_diff": post_gap,
            "seconds": round(time.perf_counter() - t0, 2)}


# ------------------------------------------------------------------ Monte Carlo against the generator
def check_mc(scn: dict, tab: dict, draws: int, seed: int = 7) -> dict:
    """Redraw the hidden stream (the generator's own draw_hidden) for one base scenario; follow the oracle through the
    Episode. The mean reward must match sum over openers of P_enumerated(opener) x oracle value(opener)."""
    from ia_gen import draw_hidden, rehide
    p = GenParams(**{k: tuple(v) if isinstance(v, list) else v for k, v in scn["generator"]["params"].items()})
    n, has_claim = len(scn["items"]), scn["claim"] is not None
    rewards = []
    openers: dict[tuple, int] = {}
    cache: dict[tuple, Oracle] = {}
    for d in range(draws):
        hid = draw_hidden(n, has_claim, p, [seed, d])
        s2 = rehide(scn, hid)
        P = Problem(s2, tab, p)
        key = (P.K0["key"], P.K0["budget"], P.j if has_claim else None)
        openers[key] = openers.get(key, 0) + 1
        if key not in cache:
            cache[key] = Oracle(P)
        orc = cache[key]
        orc.P = P                           # same opener -> same posterior and plan; P carries this draw's truth
        rewards.append(run_structured(orc, P, tab)["reward"])
    rewards = np.array(rewards)
    # exact expectation: enumerate every opener the generator can produce
    exact = 0.0
    hk_vals = [None] + list(range(1, n + 1))
    hb_vals = [None, "fixed", "flexible"]
    j_vals = list(range(11))
    total_p = 0.0
    for hk, hb, j in itertools.product(hk_vals, hb_vals, j_vals):
        s2 = dict(scn)
        skus = [it["sku"] for it in scn["items"]]
        s2["hints"] = {"key_item": skus[hk - 1] if hk else None, "budget": hb}
        s2["track_record_j"] = j
        P = Problem(s2, tab, p)
        po = joint_given_opener(P).sum()
        if po <= 0:
            continue
        total_p += po
        exact += po * Oracle(P).value(dict(P.K0))[0]
    se = rewards.std(ddof=1) / np.sqrt(len(rewards))
    return {"scenario_id": scn["scenario_id"], "draws": draws, "mc_mean": float(rewards.mean()), "mc_se": float(se),
            "exact": exact, "z": float((rewards.mean() - exact) / se) if se > 0 else 0.0,
            "opener_prob_total": total_p, "distinct_openers": len(openers)}


# ------------------------------------------------------------------ leak check
def leak_check(count: int, split: str = "train", first: int = 50000) -> dict:
    """Claim text and numbers vs truth, on base draws (no MILP) with the hidden truth drawn as the generator does.
    Positive control: the same models given j must find signal."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.feature_extraction.text import CountVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold, cross_val_predict
    from sklearn.metrics import roc_auc_score
    from scipy import sparse
    from ia_gen import MASTER_SEED, SPLIT_CODE, _draw_base, draw_hidden, get_data, params_for
    from ia_phrases import load_bank
    data, bank, p = get_data("m5"), load_bank("train"), params_for()     # IA_VERSION's settings (v1: TRAIN_PARAMS)
    texts, num, y, jj = [], [], [], []
    i = first
    while len(y) < count:
        for attempt in range(50):
            base = _draw_base(data, split, i, attempt, p, bank, solve_b0=False)
            if not isinstance(base, str):
                break
        i += 1
        if base["claim"] is None:
            continue
        hid = draw_hidden(base["n"], True, p, [MASTER_SEED, SPLIT_CODE[split], i - 1, attempt, 2])
        cl = base["claim"]
        mu = base["mu"][cl["sku"]] if cl["type"] == "stock" else np.mean([base["mu"][s] for s in cl["skus"]])
        texts.append(cl["text"])
        num.append([cl["type"] == "stock", cl["direction"] in ("up", "late"), cl["snapshot_value"], cl["claimed_value"],
                    cl["claimed_value"] - cl["snapshot_value"], (cl["claimed_value"] - cl["snapshot_value"]) / max(mu, 1e-9),
                    cl["template"][1], base["n"], base["H"], base["moq_weeks"], base["c_q"], len(cl["text"])])
        y.append(int(hid["claim_true"]))
        jj.append(hid["j"])
    y = np.array(y)
    Xn = np.array(num, dtype=float)
    vec = CountVectorizer(token_pattern=r"[A-Za-z_0-9\-/]+", min_df=2)
    Xt = vec.fit_transform(texts)
    cv = StratifiedKFold(5, shuffle=True, random_state=0)

    def auc_lr(X):
        pr = cross_val_predict(LogisticRegression(max_iter=3000, C=1.0), X, y, cv=cv, method="predict_proba")[:, 1]
        return roc_auc_score(y, pr)

    def auc_gb(X):
        pr = cross_val_predict(HistGradientBoostingClassifier(max_iter=200), X, y, cv=cv, method="predict_proba")[:, 1]
        return roc_auc_score(y, pr)

    Xs = (Xn - Xn.mean(0)) / (Xn.std(0) + 1e-9)
    res = {"claims": len(y), "share_true": float(y.mean()),
           "auc_text_logreg": auc_lr(Xt), "auc_numbers_logreg": auc_lr(Xs), "auc_numbers_boosting": auc_gb(Xn),
           "auc_text_and_numbers_logreg": auc_lr(sparse.hstack([Xt, sparse.csr_matrix(Xs)]).tocsr()),
           "positive_control_auc_with_j_logreg": auc_lr(np.column_stack([Xs, np.array(jj)])),
           "positive_control_auc_with_j_boosting": auc_gb(np.column_stack([Xn, np.array(jj)]))}
    # permutation reference: AUC spread under a shuffled label (the "random level")
    rng = np.random.default_rng(0)
    null = []
    for _ in range(20):
        yp = rng.permutation(y)
        pr = cross_val_predict(LogisticRegression(max_iter=3000), Xs, yp, cv=cv, method="predict_proba")[:, 1]
        null.append(roc_auc_score(yp, pr))
    res["null_auc_mean"], res["null_auc_sd"] = float(np.mean(null)), float(np.std(null))
    return res


def leak_full(count: int, split: str = "train", first: int = 70000) -> dict:
    """Panel P3: every structured observable vs each hidden target, on base draws (no MILP) with the hidden stream
    drawn as the generator does. Targets: claim truth z (claims only), a key item exists (no key hint), budget
    flexible (no budget hint), and which item is the key item (key item exists, no key hint; one row per item,
    tested within each scenario size n because the base rate is 1/n).
    The designed signals are the positive controls: j for z, the key hint for k, the budget hint for beta.
    An AUC near the shuffled-label level means no leak."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import GroupKFold, StratifiedKFold, cross_val_predict
    from ia_gen import MASTER_SEED, SPLIT_CODE, _draw_base, draw_hidden, get_data, params_for
    from ia_phrases import load_bank
    data, bank, p = get_data("m5"), load_bank("train"), params_for()
    S, items = [], []
    i = first
    while len(S) < count:
        for attempt in range(50):
            base = _draw_base(data, split, i, attempt, p, bank, solve_b0=False)
            if not isinstance(base, str):
                break
        i += 1
        if isinstance(base, str):
            continue
        cl = base["claim"]
        hid = draw_hidden(base["n"], cl is not None, p, [MASTER_SEED, SPLIT_CODE[split], i - 1, attempt, 2])
        skus, n, mu = base["skus"], base["n"], base["mu"]
        mus = np.array([mu[s] for s in skus])
        days = np.array([base["on_hand"][s] / mu[s] for s in skus])
        dues = [po["due_day"] for po in base["pos"]]
        cv = float(np.mean(base["hist"].std(axis=1, ddof=1) / np.maximum(mus, 1e-9)))
        feats = [n, base["lead"], base["H"], base["moq_weeks"], base["c_q"], base["frac"], base["t"],
                 list(data.stores).index(base["store"]), len(base["suppliers"]), len(dues), np.mean(dues) if dues else -1,
                 min(dues) if dues else -1, days.mean(), days.min(), days.max(), mus.mean(), cv, base["c"].mean(),
                 base["c"].max(), base["c"].std(), base["opener_t"], base["closer_t"]]
        if cl is not None:
            m = mu[cl["sku"]] if cl["type"] == "stock" else np.mean([mu[s] for s in cl["skus"]])
            pos = (skus.index(cl["sku"]) if cl["type"] == "stock" else np.mean([skus.index(s) for s in cl["skus"]])) / n
            cfeat = [1, cl["type"] == "stock", cl["direction"] in ("up", "late"), cl["snapshot_value"],
                     cl["claimed_value"], cl["claimed_value"] - cl["snapshot_value"],
                     (cl["claimed_value"] - cl["snapshot_value"]) / max(m, 1e-9), cl["template"][1], len(cl["text"]), pos]
        else:
            cfeat = [0] * 10
        S.append({"x": feats + cfeat, "claim": cl is not None, "z": hid["claim_true"], "j": hid["j"],
                  "k": hid["k"], "hk": hid["hint_key"], "flex": hid["beta"] == "flexible", "hb": hid["hint_budget"]})
        if hid["k"] and not hid["hint_key"]:
            claimed = {cl["sku"]} if (cl is not None and cl["type"] == "stock") else set(cl["skus"]) if cl else set()
            rk_mu, rk_c = np.argsort(np.argsort(mus)), np.argsort(np.argsort(base["c"]))
            for q, s in enumerate(skus):
                items.append({"x": [q / n, rk_mu[q] / n, rk_c[q] / n, days[q], base["moq"][s] / max(mu[s], 1e-9),
                                    s in claimed, base["sup_of"][s] == base["suppliers"][0]["supplier_id"]],
                              "y": int(hid["k"] == q + 1), "g": len(S), "n": n})

    def aucs(X, y, groups=None, null=True):
        X = np.asarray(X, dtype=float)
        y = np.asarray(y, dtype=int)
        Xs = (X - X.mean(0)) / (X.std(0) + 1e-9)
        cv = GroupKFold(5) if groups is not None else StratifiedKFold(5, shuffle=True, random_state=0)
        kw = {"groups": groups} if groups is not None else {}
        lr = cross_val_predict(LogisticRegression(max_iter=3000), Xs, y, cv=cv, method="predict_proba", **kw)[:, 1]
        gb = cross_val_predict(HistGradientBoostingClassifier(max_iter=200), X, y, cv=cv, method="predict_proba",
                               **kw)[:, 1]
        out = {"rows": int(len(y)), "share_positive": float(y.mean()), "auc_logreg": float(roc_auc_score(y, lr)),
               "auc_boosting": float(roc_auc_score(y, gb))}
        if null:
            rng, vals = np.random.default_rng(0), []
            for _ in range(20):
                yp = rng.permutation(y)
                pr = cross_val_predict(HistGradientBoostingClassifier(max_iter=200), X, yp, cv=cv,
                                       method="predict_proba", **kw)[:, 1]
                vals.append(roc_auc_score(yp, pr))
            out["null_auc_boosting_mean"], out["null_auc_boosting_sd"] = float(np.mean(vals)), float(np.std(vals))
        return out

    from dataclasses import asdict
    res = {"split_stream": split, "first_index": first, "scenarios": len(S), "params": asdict(p)}
    c = [r for r in S if r["claim"]]
    X = [r["x"] + [r["hk"], r["hb"]] for r in c]
    res["z_claim_truth"] = aucs(X, [r["z"] for r in c])
    res["z_positive_control_with_j"] = aucs([x + [r["j"]] for x, r in zip(X, c)], [r["z"] for r in c], null=False)
    nk = [r for r in S if not r["hk"]]
    res["k_exists_without_key_hint"] = aucs([r["x"] + [r["hb"], r["j"] if r["claim"] else -1] for r in nk],
                                            [r["k"] > 0 for r in nk])
    res["k_exists_positive_control_with_key_hint"] = aucs([r["x"] + [r["hk"]] for r in S], [r["k"] > 0 for r in S],
                                                          null=False)
    nb = [r for r in S if not r["hb"]]
    res["beta_flexible_without_budget_hint"] = aucs([r["x"] + [r["hk"], r["j"] if r["claim"] else -1] for r in nb],
                                                    [r["flex"] for r in nb])
    res["beta_positive_control_with_budget_hint"] = aucs([r["x"] + [r["hb"] and r["flex"], r["hb"]] for r in S],
                                                         [r["flex"] for r in S], null=False)
    # one row per item; the base rate is 1/n, so pooling scenario sizes would let n alone predict the label: test
    # within each n (the item's position, ranks, stock days, minimum order, claimed or not, supplier)
    res["which_item_is_key_without_hint"] = {
        f"n={nv}": aucs([r["x"] for r in items if r["n"] == nv], [r["y"] for r in items if r["n"] == nv],
                        groups=np.array([r["g"] for r in items if r["n"] == nv]))
        for nv in sorted({r["n"] for r in items})}
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["table", "oracle", "mc", "leak", "leakfull"])
    ap.add_argument("--split", default="val")
    ap.add_argument("--draws", type=int, default=20000)
    ap.add_argument("--count", type=int, default=6000)
    ap.add_argument("--max", type=int, default=0, help="at most this many scenarios")
    ap.add_argument("--nmax", type=int, default=4, help="oracle check: largest n to enumerate")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    from ia_common import VERSION
    stamp = time.strftime("%Y%m%d-%H%M%S")
    sfx = "" if VERSION == "v1" else f"-{VERSION}"
    if a.what == "leak":
        r = leak_check(a.count)
        print(json.dumps(r, indent=1))
        (OUT / f"check-leak{sfx}-{stamp}.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
        raise SystemExit
    if a.what == "leakfull":
        r = leak_full(a.count)
        print(json.dumps(r, indent=1, default=str))
        (OUT / f"check-leakfull{sfx}-{stamp}.json").write_text(json.dumps(r, indent=1, default=str), encoding="utf-8")
        raise SystemExit
    pairs = load_pairs(a.split)
    if a.max:
        pairs = pairs[:a.max]
    rows = []
    if a.what == "table":
        for scn, tab in pairs:
            bad = check_table(scn, tab)
            rows.append({"scenario_id": scn["scenario_id"], "problems": bad})
            if bad:
                print(scn["scenario_id"], bad[:5])
        print(f"table check: {sum(not r['problems'] for r in rows)}/{len(rows)} scenarios clean")
    elif a.what == "oracle":
        for scn, tab in pairs:
            if len(scn["items"]) > a.nmax:
                continue
            r = check_oracle(scn, tab)
            rows.append(r)
            print(json.dumps(r))
        worst = max(abs(r["gap_best_vs_oracle"]) for r in rows)
        worst_p = max(abs(r["gap_policy"]) for r in rows)
        print(f"oracle check: {len(rows)} scenarios, max |best tree - oracle value| = {worst:.2e}, "
              f"max |best tree - oracle policy| = {worst_p:.2e}, max posterior diff = "
              f"{max(r['posterior_max_abs_diff'] for r in rows):.2e}")
    else:
        for scn, tab in pairs:
            r = check_mc(scn, tab, a.draws)
            rows.append(r)
            print(json.dumps(r))
        print(f"MC check: {len(rows)} scenarios, max |z| = {max(abs(r['z']) for r in rows):.2f}")
    (OUT / f"check-{a.what}-{a.split}{sfx}-{stamp}.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
