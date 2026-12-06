"""Scripted-buyer scenario generator (design-zh.md section 4).

    python ia_gen.py --split val --first 0 --count 100        # scenarios/val/val-00000.json .. (no tables)

A scenario is drawn in two independent random streams:
  base   - store, items, decision day, lead time, minimum orders, prices, stock, open POs, nominal budget B0, the
           question cost, and the claim (type, item / PO, values, wording). Everything the agent sees except the
           hint sentences, the track-record count j and the buyer's answers.
  hidden - the buyer's type theta = (k, beta), the hints, the error rate rho, the track record j ~ B(10, 1 - rho),
           whether the claim is true, and the wording of hints and answers.
The claim is fully drawn (stream base) before its truth (stream hidden), so true and false claims share one
distribution of text and numbers (design 4.4). Fixing the base and redrawing the hidden stream gives the episodes the
VOI oracle averages over (ia_checks.py uses this for the Monte Carlo check).

Supply side as in ../misread-or-miscalc/scenarios.py (copied, with the changes noted): lead time {7, 14, 28}, review 7;
minimum order {none, 0.5, 1, 2} weeks of mean demand rounded up to 10; on hand = mean daily demand x U(3, 12) days
(no reserved stock); open POs by the harness's 'other suppliers' rule without lateness (the snapshot differs from the
truth only in the claimed field); a PO claim uses the harness's bad / good news construction. Unit cost = shelf price
(assumption, as in the harness). h = 0.25 c H / 365, pi_0 = 5 h. B0 = frac x the snapshot's unbudgeted optimal spend
(no key item), frac in {0.6, 0.8, 1.5}, with the harness's floor (B0 covers the largest single minimum order).
No materiality screen: whether a claim or a preference matters is part of what the agent must judge.
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import json
import math
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta

import numpy as np

from ia_common import (HISTORY_DAYS, MASTER_SEED, N_SAMPLES, REVIEW, SCEN, VERSION, code_version, decision_days, saa,
                       solve_exact)
from ia_phrases import fill, load_bank

SUPPLIER_NAMES = ["Alder Foods", "Birchway Supply", "Cedarline Wholesale", "Dunmore Provisions", "Elmstead Grocers Supply",
                  "Fernhill Distribution", "Glenrock Foods", "Hollins Trade Co."]          # harness scenarios.py
SPLIT_CODE = {"train": 1, "val": 2, "test-main": 3, "test-phrase": 4, "test-shift": 5, "uci-test": 6, "check": 9}
TRACK_N = 10


@dataclass(frozen=True)
class GenParams:
    """Design table 4.6, left column (training and main test)."""
    n_lo: int = 3
    n_hi: int = 6
    p_key: float = 0.5
    kappa: float = 4.0
    p_flex: float = 0.5
    phi: float = 0.3
    p_hint: float = 0.5
    p_claim: float = 0.6
    rhos: tuple = (0.1, 0.3, 0.5)
    cq_levels: tuple = (0.02, 0.05, 0.15)
    cc_ratio: float = 0.5
    leads: tuple = (7, 14, 28)
    moq_weeks: tuple = (0.0, 0.5, 1.0, 2.0)
    budget_fracs: tuple = (0.6, 0.8, 1.5)
    max_calls: int = 8
    max_previews: int = 3
    holding_rate: float = 0.25
    pi_over_h: float = 5.0
    # v2 (S12): check price by claim type and an overspend charge. None / 0 keep v1 (c_c = cc_ratio x c_q, no charge).
    cc_ratio_stock: float | None = None      # a stock claim: someone counts the shelf
    cc_ratio_po: float | None = None         # a purchase-order claim (and a check with no claim): a system lookup
    psi: float = 0.0                         # overspend charge, share of the true type's optimal cost, when the cut fires


TRAIN_PARAMS = GenParams()
SHIFT_PARAMS = GenParams(p_key=0.8, p_flex=0.2, rhos=(0.05, 0.7))     # design table 4.6, right column
# Owner 12/03 (writing-session spec S12): wider error rates, question prices on the scale of the information's value,
# check price by claim type, overspend charge 0.25. The base stream draws c_q by index from three levels as before,
# so the same seeds give the same bases with the new prices; the hidden stream redraws rho, j and the claim's truth.
V2_PARAMS = GenParams(rhos=(0.05, 0.25, 0.5, 0.75), cq_levels=(0.05, 0.15, 0.40), cc_ratio=0.25, cc_ratio_stock=1.5,
                      cc_ratio_po=0.25, psi=0.25)


def params_for(version: str = VERSION) -> GenParams:
    return TRAIN_PARAMS if version == "v1" else V2_PARAMS


def costs_for(c_q: float, claim: dict | None, p: GenParams) -> dict:
    """The scenario's prices. v1: one check price. v2: both check prices (the prompt states both), the one that
    applies to this scenario's claim as c_c, and the overspend charge."""
    if p.cc_ratio_stock is None:
        return {"c_q": c_q, "c_c": round(c_q * p.cc_ratio, 6)}
    cs, cp = round(c_q * p.cc_ratio_stock, 6), round(c_q * p.cc_ratio_po, 6)
    return {"c_q": c_q, "c_c": cs if (claim is not None and claim["type"] == "stock") else cp, "c_c_stock": cs,
            "c_c_po": cp, "psi": p.psi}


def r10(x: float) -> int:
    return int(math.ceil(x / 10 - 1e-9) * 10)


def round10(x: float) -> int:
    return int(round(x / 10.0)) * 10


def fmt_date(d: date, style: str) -> str:
    if style == "iso":
        return d.isoformat()
    if style == "slash":
        return f"{d.month}/{d.day}"
    if style == "short":
        return f"{d:%b} {d.day}"
    return f"{d:%B} {d.day}"


def money(x: float, currency: str) -> str:
    sym = {"USD": "$", "GBP": "£"}.get(currency, "")
    return f"{sym}{x:,.2f}"


def position(on_hand: dict, pos: list[dict], H: int) -> dict:
    """Inventory position: on hand + remaining quantity of open PO lines due within the protection interval."""
    I = {s: float(v) for s, v in on_hand.items()}
    for po in pos:
        if po["due_day"] <= H:
            for ln in po["lines"]:
                I[ln["sku"]] += ln["qty"]
    return I


def _draw_base(data, split: str, idx: int, attempt: int, p: GenParams, bank: dict, solve_b0: bool = True):
    """The base stream. Returns a dict, or a reason string when the draw is rejected. solve_b0=False skips the one
    MILP (B0 = None); the claim and every other draw are unchanged (the leak check uses this)."""
    rng = np.random.default_rng([MASTER_SEED, SPLIT_CODE[split], idx, attempt, 1])
    store = data.stores[int(rng.integers(0, len(data.stores)))]
    pool = data.items_in(store, split)
    n = int(rng.integers(p.n_lo, p.n_hi + 1))
    if len(pool) < n:
        return "pool too small"
    L = int(rng.choice(p.leads))
    H = L + REVIEW
    moq_w = float(rng.choice(p.moq_weeks))
    lo, hi = decision_days(split, H)
    t = int(rng.integers(lo, hi + 1))
    skus = sorted(rng.choice(pool, size=n, replace=False).tolist())
    today = date.fromisoformat(data.date(t))
    hist = np.stack([data.history(store, s, t) for s in skus])
    prices = [data.price(store, s, t) for s in skus]
    if any(x is None for x in prices):
        return "no price"
    mu_arr = hist.mean(axis=1)
    if np.any(mu_arr <= 0):
        return "an item without sales in the 90-day history"
    c = np.array(prices, dtype=float)
    mu = {s: float(mu_arr[i]) for i, s in enumerate(skus)}
    moq = {s: (1 if moq_w <= 0 else max(1, r10(7 * moq_w * mu[s]))) for s in skus}
    h = np.round(p.holding_rate * c * H / 365, 6)
    pi0 = np.round(p.pi_over_h * h, 6)

    k_sup = min(n, int(rng.choice([2, 3])))
    names = rng.permutation(len(SUPPLIER_NAMES))[:k_sup]
    suppliers = [{"supplier_id": f"SUP-{j + 1}", "name": SUPPLIER_NAMES[nm]} for j, nm in enumerate(names)]
    order = rng.permutation(n)
    sup_of = {skus[order[j]]: suppliers[j % k_sup]["supplier_id"] for j in range(n)}
    items_of = {s["supplier_id"]: [k for k in skus if sup_of[k] == s["supplier_id"]] for s in suppliers}

    has_claim = bool(rng.random() < p.p_claim)
    claim_type = (("stock" if rng.random() < 0.5 else "po") if has_claim else None)
    target_sup = suppliers[int(rng.integers(0, k_sup))]["supplier_id"] if claim_type == "po" else None

    on_hand = {s: int(round(mu[s] * rng.uniform(3, 12))) for s in skus}

    po_no = int(rng.integers(2100, 2900))
    pos: list[dict] = []

    def add_po(sup_id: str, its: list[str], due_day: int, qty_days: tuple[float, float]) -> dict:
        nonlocal po_no
        po_no += int(rng.integers(3, 40))
        po = {"po": f"PO-{po_no}", "supplier_id": sup_id, "due_day": int(due_day),
              "due_date": (today + timedelta(days=int(due_day))).isoformat(),
              "lines": [{"sku": s, "qty": int(max(moq[s], r10(mu[s] * rng.uniform(*qty_days))))} for s in its]}
        pos.append(po)
        return po

    for sup in suppliers:                     # harness: other suppliers' open orders (lateness removed)
        sid = sup["supplier_id"]
        if sid == target_sup or rng.random() > 0.6:
            continue
        its = [s for s in items_of[sid] if rng.random() < 0.7] or items_of[sid][:1]
        due = int(rng.integers(2, H - 1)) if rng.random() < 0.7 else int(rng.integers(H + 3, H + 20))
        add_po(sid, its, due, (5, 12))

    claim = None
    style = ["long", "short", "slash", "iso"][int(rng.integers(0, 4))]
    if claim_type == "stock":
        i = int(rng.integers(0, n))
        s = skus[i]
        a = on_hand[s]
        sign = 1 if rng.random() < 0.5 else -1
        v = a
        for _ in range(20):
            v = max(0, round10(a + sign * rng.uniform(0.5, 2.0) * 7 * mu[s]))
            if v != a:
                break
        if v == a:
            return "stock claim equals the snapshot"
        tmpl = int(rng.integers(0, len(bank["claim_stock"])))
        text = fill(bank["claim_stock"][tmpl], item=s, v=v, a=a)
        claim = {"type": "stock", "sku": s, "snapshot_value": a, "claimed_value": v, "direction": "up" if v > a else "down",
                 "template": ["claim_stock", tmpl], "text": text}
    elif claim_type == "po":
        its_t = items_of[target_sup]
        its_t = its_t if len(its_t) <= 2 else sorted(rng.choice(its_t, size=2, replace=False).tolist())
        direction = "late" if rng.random() < 0.5 else "early"
        if direction == "late":
            due = int(rng.integers(4, H - 4))
            shift = next((sft for sft in (10, 14, 21, 28, 35) if due + sft >= H + 3), 35)
        else:
            due = int(rng.integers(H + 5, H + 18))
            shift = next((-sft for sft in (14, 21, 28, 35) if due - sft <= H - 4), -35)
        po = add_po(target_sup, its_t, due, (8, 14))
        new_day = due + shift
        cat = "claim_po_late" if direction == "late" else "claim_po_early"
        tmpl = int(rng.integers(0, len(bank[cat])))
        sup_name = next(x["name"] for x in suppliers if x["supplier_id"] == target_sup)
        text = fill(bank[cat][tmpl], po=po["po"], supplier=sup_name,
                    old=fmt_date(today + timedelta(days=due), style), new=fmt_date(today + timedelta(days=new_day), style))
        claim = {"type": "po", "po": po["po"], "skus": its_t, "snapshot_value": due, "claimed_value": new_day,
                 "snapshot_date": po["due_date"], "claimed_date": (today + timedelta(days=new_day)).isoformat(),
                 "direction": direction, "template": [cat, tmpl], "date_style": style, "text": text}

    c_q = float(rng.choice(p.cq_levels))
    seed_D, seed_out = int(rng.integers(0, 2**31)), int(rng.integers(0, 2**31))
    frac = float(rng.choice(p.budget_fracs))
    opener_t = int(rng.integers(0, len(bank["opener"])))
    closer_t = int(rng.integers(0, len(bank["closer"])))
    order_seed = int(rng.integers(0, 2**31))
    realized = np.stack([data.realized(store, s, t, H) for s in skus]).sum(axis=1)

    I_snap = position(on_hand, pos, H)
    I_claim = None
    if claim is not None:
        if claim["type"] == "stock":
            oh = dict(on_hand)
            oh[claim["sku"]] = claim["claimed_value"]
            I_claim = position(oh, pos, H)
        else:
            pos2 = [dict(x, due_day=claim["claimed_value"]) if x["po"] == claim["po"] else x for x in pos]
            I_claim = position(on_hand, pos2, H)
    # nominal budget B0 (harness rule, snapshot only): frac x the unbudgeted optimal spend, no key item
    B0, unb = None, {"spend": float("nan")}
    if solve_b0:
        D = saa.bootstrap(hist, np.full(n, H), N_SAMPLES, seed_D)
        I0 = np.array([I_snap[s] for s in skus])
        qmin = np.array([moq[s] for s in skus], dtype=float)
        inst = saa.Instance(skus, [sup_of[s] for s in skus], c, I0, qmin, np.full(n, L), h, pi0, D, D[:, :1])
        unb = solve_exact(inst, None)
        floor_moq = float(np.max(c * qmin))
        base = max(unb["spend"], 1.5 * floor_moq)
        B0 = float(max(round(frac * base, -1), math.ceil(floor_moq / 10) * 10))
    return {
        "store": store, "n": n, "lead": L, "H": H, "moq_weeks": moq_w, "t": t, "today": today,
        "skus": skus, "hist": hist, "c": c, "mu": mu, "moq": moq, "h": h, "pi0": pi0, "suppliers": suppliers,
        "sup_of": sup_of, "on_hand": on_hand, "pos": pos, "claim": claim, "c_q": c_q, "seed_D": seed_D,
        "seed_out": seed_out, "frac": frac, "B0": B0, "unbudgeted_spend": float(unb["spend"]), "opener_t": opener_t,
        "closer_t": closer_t, "order_seed": order_seed, "realized": realized, "I_snap": I_snap, "I_claim": I_claim,
    }


def draw_hidden(n: int, has_claim: bool, p: GenParams, seed) -> dict:
    """The hidden stream: theta = (k, beta), hints, rho, j and the claim's truth, plus wording indices."""
    rng = np.random.default_rng(seed)
    k = 0 if rng.random() >= p.p_key else int(rng.integers(1, n + 1))
    beta = "flexible" if rng.random() < p.p_flex else "fixed"
    u_hint = rng.random()                      # always drawn, so later draws do not depend on k
    hint_key = bool(k != 0 and u_hint < p.p_hint)
    hint_budget = bool(rng.random() < p.p_hint)
    rho = float(rng.choice(p.rhos))
    j = int(rng.binomial(TRACK_N, 1 - rho))
    truth = bool(rng.random() < 1 - rho) if has_claim else None
    words = {name: int(rng.integers(0, 1_000_000)) for name in
             ("key_reason", "key_hint", "budget_hint", "answer_key", "answer_budget", "order")}
    return {"k": k, "beta": beta, "hint_key": hint_key, "hint_budget": hint_budget, "rho": rho, "j": j,
            "claim_true": truth, "words": words}


def render_text(base: dict, hid: dict, bank: dict, currency: str, phi: float) -> dict:
    """Opener, answers and track-record line for one (base, hidden) pair."""
    skus, k = base["skus"], hid["k"]
    w = hid["words"]
    reason = bank["key_reason"][w["key_reason"] % len(bank["key_reason"])]
    parts = []
    if hid["hint_key"]:
        parts.append(("key_hint", fill(bank["key_hint"][w["key_hint"] % len(bank["key_hint"])], item=skus[k - 1], reason=reason)))
    if hid["hint_budget"]:
        cat = "budget_flex_hint" if hid["beta"] == "flexible" else "budget_fixed_hint"
        parts.append((cat, bank[cat][w["budget_hint"] % len(bank[cat])]))
    if base["claim"] is not None:
        parts.append(("claim", base["claim"]["text"]))
    order = np.random.default_rng(w["order"]).permutation(len(parts))
    body = [parts[i][1] for i in order]
    closer = bank["closer"][base["closer_t"]]
    opener = " ".join([bank["opener"][base["opener_t"]]] + body + ([closer] if closer else []))
    B0 = base["B0"]
    B1 = round(B0 * (1 + phi), 2)
    if k:
        a_key = fill(bank["answer_key_item"][w["answer_key"] % len(bank["answer_key_item"])], item=skus[k - 1], reason=reason)
    else:
        a_key = bank["answer_key_none"][w["answer_key"] % len(bank["answer_key_none"])]
    cat = "answer_budget_flex" if hid["beta"] == "flexible" else "answer_budget_fixed"
    a_budget = fill(bank[cat][w["answer_budget"] % len(bank[cat])], B0=money(B0, currency), B1=money(B1, currency))
    track = (f"Buyer track record: of this buyer's last {TRACK_N} corrections to the planning records, "
             f"{hid['j']} were confirmed by the live records.")
    return {"opener": opener, "parts": [parts[i][0] for i in order], "answer_key_item": a_key, "answer_budget": a_budget,
            "track_record": track}


def assemble(base: dict, hid: dict, data, split: str, sid: str, p: GenParams, bank_name: str, gen_info: dict) -> dict:
    bank = load_bank(bank_name)
    currency = getattr(data, "currency", "USD")
    text = render_text(base, hid, bank, currency, p.phi)
    skus, H = base["skus"], base["H"]
    claim = base["claim"]
    hist = base["hist"]
    sd = hist.std(axis=1, ddof=1)
    items = []
    for i, s in enumerate(skus):
        items.append({"sku": s, "supplier_id": base["sup_of"][s], "unit_price": float(base["c"][i]), "moq": base["moq"][s],
                      "on_hand": base["on_hand"][s], "mean_daily": round(float(hist[i].mean()), 2),
                      "sd_daily": round(float(sd[i]), 2), "last_7_days": int(hist[i, -7:].sum()),
                      "last_28_days": int(hist[i, -28:].sum())})
    return {
        "scenario_id": sid, "split": split, "dataset": data.name, "currency": currency, "store": base["store"],
        "decision_day": f"d_{base['t']}", "decision_date": base["today"].isoformat(), "lead": base["lead"], "H": H,
        "moq_weeks": base["moq_weeks"], "budget_frac": base["frac"], "B0": base["B0"],
        "B1": round(base["B0"] * (1 + p.phi), 2), "kappa": p.kappa, "phi": p.phi,
        "costs": costs_for(base["c_q"], claim, p),
        "limits": {"max_calls": p.max_calls, "max_previews": p.max_previews},
        "items": items, "suppliers": base["suppliers"],
        "open_pos": [{k: v for k, v in po.items()} for po in base["pos"]],
        "claim": claim,
        "hints": {"key_item": skus[hid["k"] - 1] if hid["hint_key"] else None,
                  "budget": hid["beta"] if hid["hint_budget"] else None},
        "track_record_j": hid["j"], "track_record_n": TRACK_N,
        "text": text,
        "hidden": {"k": hid["k"], "key_item": skus[hid["k"] - 1] if hid["k"] else None, "beta": hid["beta"],
                   "rho": hid["rho"], "claim_true": hid["claim_true"]},
        "model": {"skus": skus, "c": base["c"].tolist(), "moq": [base["moq"][s] for s in skus], "h": base["h"].tolist(),
                  "pi0": base["pi0"].tolist(), "history": hist.astype(int).tolist(), "seed_D": base["seed_D"],
                  "seed_out": base["seed_out"], "I_snapshot": [base["I_snap"][s] for s in skus],
                  "I_claim": None if base["I_claim"] is None else [base["I_claim"][s] for s in skus],
                  "unbudgeted_spend_snapshot": base["unbudgeted_spend"], "realized_demand": base["realized"].tolist(),
                  "realized_days": [f"d_{base['t']}", f"d_{base['t'] + H - 1}"]},
        "generator": {**gen_info, "params": asdict(p), "phrase_bank": bank_name, "code_version": code_version()},
    }


def generate(data, split: str, idx: int, p: GenParams | None = None, bank_name: str = "train",
             hidden_seed=None, max_attempts: int = 50) -> dict:
    """One scenario. hidden_seed overrides the hidden stream (Monte Carlo checks redraw it for a fixed base).
    p defaults to the settings of IA_VERSION (v1: TRAIN_PARAMS)."""
    p = p or params_for()
    bank = load_bank(bank_name)
    rejected: dict[str, int] = {}
    for attempt in range(max_attempts):
        base = _draw_base(data, split, idx, attempt, p, bank)
        if isinstance(base, str):
            rejected[base] = rejected.get(base, 0) + 1
            continue
        hseed = hidden_seed if hidden_seed is not None else [MASTER_SEED, SPLIT_CODE[split], idx, attempt, 2]
        hid = draw_hidden(base["n"], base["claim"] is not None, p, hseed)
        sid = f"{split}-{idx:05d}"
        return assemble(base, hid, data, split, sid, p, bank_name,
                        {"master_seed": MASTER_SEED, "index": idx, "attempt": attempt, "rejected": rejected,
                         "hidden_seed": [int(x) for x in np.atleast_1d(hseed)]})
    raise RuntimeError(f"{split}-{idx}: no valid draw in {max_attempts} attempts ({rejected})")


def rehide(scn: dict, hid: dict, bank_name: str = "train") -> dict:
    """The same base scenario with another hidden draw (Monte Carlo checks). The solve table depends only on the base,
    so it is shared by every redraw."""
    skus = [it["sku"] for it in scn["items"]]
    base = {"skus": skus, "claim": scn["claim"], "B0": scn["B0"], "opener_t": 0, "closer_t": 0}   # wording is not checked
    text = render_text(base, hid, load_bank(bank_name), scn["currency"], scn["phi"])
    out = dict(scn)
    out["text"] = text
    out["hints"] = {"key_item": skus[hid["k"] - 1] if hid["hint_key"] else None,
                    "budget": hid["beta"] if hid["hint_budget"] else None}
    out["track_record_j"] = hid["j"]
    out["hidden"] = {"k": hid["k"], "key_item": skus[hid["k"] - 1] if hid["k"] else None, "beta": hid["beta"],
                     "rho": hid["rho"], "claim_true": hid["claim_true"]}
    return out


def get_data(dataset: str = "m5"):
    if dataset == "m5":
        from ia_m5pool import M5Pool
        return M5Pool(widened=(VERSION == "v2"))
    raise ValueError("UCI is the transfer test; it is generated once after the freeze")


def scenario_path(split: str, sid: str):
    return SCEN / split / f"{sid}.json"


def write_scenario(scn: dict) -> None:
    path = scenario_path(scn["split"], scn["scenario_id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "x", encoding="utf-8") as f:
        json.dump(scn, f, indent=1)


def load_scenario(split: str, sid: str) -> dict:
    return json.loads(scenario_path(split, sid).read_text(encoding="utf-8"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["train", "val"])
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--count", type=int, default=10)
    a = ap.parse_args()
    data = get_data("m5")
    for i in range(a.first, a.first + a.count):
        s = generate(data, a.split, i)
        write_scenario(s)
        cl = s["claim"]
        print(s["scenario_id"], s["store"], s["decision_date"], f"n={len(s['items'])} L={s['lead']} B0={s['B0']:.0f}",
              f"claim={cl['type'] + '/' + cl['direction'] if cl else None}", f"hints={s['hints']}")
