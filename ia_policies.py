"""Rule baselines and the VOI oracle (design-zh.md section 6), all run through ia_env.Episode.

Three unknown items: "key" (k in 0..n), "budget" (0 fixed, 1 flexible), "claim" (1 if the claim is true; fixed at 0
when there is no claim). A knowledge state K maps each item to a known value or None. The rule baselines and the
oracle read the opener in structured form (which item is hinted, the budget hint, whether there is a claim, j) and the
solve table, as the design specifies; the language-model agents read text.

  B2rule  the default fill (B2's rule, A5 in the harness): hints where given, the claim adopted, budget fixed,
          key none. No questions. Used for the stakes groups and as the "no questions" reference.
  B3      solver influence (after SAILOR): for each unknown item, the swing of the optimal expected cost over its
          values (others at the current minimax-regret basis), divided by that basis' optimal cost; ask the largest
          swing while it exceeds tau (tuned on training scenarios per question cost).
  B4      minimax regret (after Ask2Decide's pricing, Savage 1951): for each unknown item, min over its guessed value
          of max over its true value of r (others at the current minimax-regret basis); ask the largest while it
          exceeds that item's cost. No probabilities, no tuning.
  B5      VOI oracle: knows the generator's probabilities, computes the exact posterior from the opener, and solves the
          Bayes-optimal stop / ask / check problem by backward induction over the knowledge states (at most 72).
B3 and B4 order with the same rule: known items filled in, unknown items at the minimax-regret values.
"""

from __future__ import annotations

from functools import lru_cache
from math import comb

import numpy as np

from ia_env import Episode
from ia_gen import GenParams

ITEMS = ("key", "budget", "claim")


class Problem:
    """Structured view of one scenario + table."""

    def __init__(self, scn: dict, table: dict, params: GenParams | None = None):
        self.scn = scn
        self.bases = [tuple(b) for b in table["bases"]]
        self.idx = {b: i for i, b in enumerate(self.bases)}
        C = np.array(table["C"])
        self.opt = np.diag(C).copy()
        self.r = (C - self.opt[None, :]) / self.opt[None, :]          # r[b, v]
        psi = float(scn["costs"].get("psi", 0.0))
        if psi:                                                        # v2: overspend charge when the cut fires
            cut = np.array(table["cut"], dtype=bool)                   # cut[b, beta_true]
            self.r = self.r + psi * cut[:, [b[1] for b in self.bases]]
        self.n = len(scn["items"])
        self.has_claim = scn["claim"] is not None
        self.vals = {"key": tuple(range(self.n + 1)), "budget": (0, 1), "claim": (0, 1) if self.has_claim else (0,)}
        self.cost = {"key": scn["costs"]["c_q"], "budget": scn["costs"]["c_q"], "claim": scn["costs"]["c_c"]}
        skus = [it["sku"] for it in scn["items"]]
        hk, hb = scn["hints"]["key_item"], scn["hints"]["budget"]
        self.K0 = {"key": skus.index(hk) + 1 if hk else None,
                   "budget": None if hb is None else (1 if hb == "flexible" else 0),
                   "claim": None if self.has_claim else 0}
        self.j, self.n_track = scn["track_record_j"], scn["track_record_n"]
        p = params or GenParams(**{k: tuple(v) if isinstance(v, list) else v for k, v in scn["generator"]["params"].items()})
        self.p = p
        h = scn["hidden"]
        self.truth = {"key": h["k"], "budget": 1 if h["beta"] == "flexible" else 0,
                      "claim": (1 if h["claim_true"] else 0) if self.has_claim else 0}

    # ---- the generator's probabilities (oracle only)
    def posterior(self, item: str) -> dict:
        """P(item = w | opener), from the generator's rules (design 4.2-4.4)."""
        p = self.p
        if item == "key":
            if self.K0["key"] is not None:
                return {self.K0["key"]: 1.0}
            w0 = 1 - p.p_key
            wi = p.p_key * (1 - p.p_hint) / self.n
            z = w0 + self.n * wi
            return {0: w0 / z, **{i: wi / z for i in range(1, self.n + 1)}}
        if item == "budget":
            if self.K0["budget"] is not None:
                return {self.K0["budget"]: 1.0}
            return {0: 1 - p.p_flex, 1: p.p_flex}
        if not self.has_claim:
            return {0: 1.0}
        num = den = 0.0
        for rho in p.rhos:
            like = comb(self.n_track, self.j) * (1 - rho) ** self.j * rho ** (self.n_track - self.j)
            den += like
            num += like * (1 - rho)
        pt = num / den
        return {0: 1 - pt, 1: pt}

    # ---- helpers on knowledge states
    @staticmethod
    def key_of(K: dict) -> tuple:
        return tuple(K[i] for i in ITEMS)

    def unknown(self, K: dict) -> list[str]:
        return [i for i in ITEMS if K[i] is None]

    def consistent(self, K: dict) -> list[int]:
        """Indices of the types (and bases) whose values agree with K."""
        return [i for i, b in enumerate(self.bases) if all(K[it] is None or K[it] == b[j] for j, it in enumerate(ITEMS))]

    def type_probs(self, K: dict, post: dict | None = None) -> np.ndarray:
        post = post or {it: self.posterior(it) for it in ITEMS}
        pv = np.zeros(len(self.bases))
        for i, b in enumerate(self.bases):
            pr = 1.0
            for j, it in enumerate(ITEMS):
                if K[it] is not None:
                    pr *= 1.0 if b[j] == K[it] else 0.0
                else:
                    pr *= post[it].get(b[j], 0.0)
            pv[i] = pr
        return pv

    def minimax_basis(self, K: dict) -> int:
        cons = self.consistent(K)
        worst = self.r[np.ix_(cons, cons)].max(axis=1)
        return cons[int(np.argmin(worst))]          # ties: first in table order (key none, fixed, snapshot first)


# --------------------------------------------------------------------------- oracle (B5)
class Oracle:
    def __init__(self, P: Problem):
        self.P = P
        self.post = {it: P.posterior(it) for it in ITEMS}
        self._memo: dict = {}

    def stop(self, K: dict) -> tuple[float, int]:
        pv = self.P.type_probs(K, self.post)
        pv = pv / pv.sum()
        exp = -(self.P.r @ pv)                      # expected reward of each basis (no question costs)
        b = int(np.argmax(exp))
        return float(exp[b]), b

    def value(self, K: dict) -> tuple[float, tuple]:
        key = self.P.key_of(K)
        if key in self._memo:
            return self._memo[key]
        best_v, best_a = self.stop(K)
        best_a = ("place", best_a)
        for u in self.P.unknown(K):
            v = -self.P.cost[u]
            pw = self._cond(K, u)
            for w, pr in pw.items():
                if pr > 0:
                    v += pr * self.value({**K, u: w})[0]
            if v > best_v + 1e-12:
                best_v, best_a = v, ("ask", u)
        self._memo[key] = (best_v, best_a)
        return self._memo[key]

    def _cond(self, K: dict, u: str) -> dict:
        """P(u = w | K): the items are independent given the opener, so this is the opener posterior."""
        return self.post[u]

    def voi1(self, K: dict, u: str) -> float:
        """One-step value of learning u now (before its cost): E_w[stop(K + u=w)] - stop(K)."""
        s0 = self.stop(K)[0]
        return sum(pr * self.stop({**K, u: w})[0] for w, pr in self._cond(K, u).items() if pr > 0) - s0

    def act(self, K: dict) -> tuple:
        return self.value(K)[1]


# --------------------------------------------------------------------------- rule baselines
class B3:
    def __init__(self, P: Problem, tau: float):
        self.P, self.tau = P, tau

    def swings(self, K: dict) -> dict:
        P = self.P
        bstar = P.bases[P.minimax_basis(K)]
        ref = P.opt[P.idx[bstar]]
        out = {}
        for u in P.unknown(K):
            j = ITEMS.index(u)
            opts = []
            for w in P.vals[u]:
                v = list(bstar)
                v[j] = w
                opts.append(P.opt[P.idx[tuple(v)]])
            out[u] = (max(opts) - min(opts)) / ref
        return out

    def act(self, K: dict) -> tuple:
        sw = self.swings(K)
        if sw:
            u = max(sw, key=sw.get)
            if sw[u] > self.tau:
                return ("ask", u)
        return ("place", self.P.minimax_basis(K))


class B4:
    def __init__(self, P: Problem):
        self.P = P

    def mmr(self, K: dict) -> dict:
        P = self.P
        bstar = P.bases[P.minimax_basis(K)]
        out = {}
        for u in P.unknown(K):
            j = ITEMS.index(u)
            rows = []
            for wg in P.vals[u]:
                b = list(bstar)
                b[j] = wg
                worst = 0.0
                for wt in P.vals[u]:
                    v = list(bstar)
                    v[j] = wt
                    worst = max(worst, P.r[P.idx[tuple(b)], P.idx[tuple(v)]])
                rows.append(worst)
            out[u] = min(rows)
        return out

    def act(self, K: dict) -> tuple:
        m = self.mmr(K)
        cands = {u: x for u, x in m.items() if x > self.P.cost[u]}
        if cands:
            return ("ask", max(cands, key=cands.get))
        return ("place", self.P.minimax_basis(K))


class B2Rule:
    def __init__(self, P: Problem):
        self.P = P

    def basis(self) -> int:
        K = self.P.K0
        return self.P.idx[(K["key"] or 0, K["budget"] or 0, 1 if self.P.has_claim else 0)]

    def act(self, K: dict) -> tuple:
        return ("place", self.basis())


class RandomLegal:
    """Cold-start trajectories (design 5.4): random asks and checks, correct format, answers filled in faithfully;
    unknown items guessed at random. previews=True (v2, review item I8): also 0..max_previews previews (uniform) at
    random points of the plan, each of a basis guessed the same way as the order. Previews draw from their own
    stream, so the asks, checks and the order are those of the v1 policy with the same seed."""

    def __init__(self, P: Problem, seed: int, previews: bool = False):
        self.P = P
        self.rng = np.random.default_rng(seed)
        self.plan = [u for u in P.unknown(P.K0) if self.rng.random() < 0.5]
        self.rng.shuffle(self.plan)
        self.preview_at: list[int] = []
        self._pr = np.random.default_rng([seed, 1])
        if previews:
            m = int(self._pr.integers(0, P.scn["limits"]["max_previews"] + 1))
            self.preview_at = sorted(int(x) for x in self._pr.integers(0, len(self.plan) + 1, size=m))
        self.steps = 0

    def guess(self, K: dict, rng) -> int:
        b = []
        for it in ITEMS:
            if K[it] is not None:
                b.append(K[it])
            else:
                vals = self.P.vals[it]
                b.append(0 if (it == "key" and rng.random() < 0.5) else int(rng.choice(vals)))
        return self.P.idx[tuple(b)]

    def act(self, K: dict) -> tuple:
        if self.preview_at and self.preview_at[0] == self.steps:   # previews before the plan's step `steps`
            self.preview_at.pop(0)
            return ("preview", self.guess(K, self._pr))
        if self.plan:
            self.steps += 1
            return ("ask", self.plan.pop(0))
        return ("place", self.guess(K, self.rng))


# --------------------------------------------------------------------------- v2 reference rows (CPU only)
class OracleNoAsk:
    """The oracle forced to stop at the opener: the Bayes-best basis under the opener posterior, no questions."""

    def __init__(self, P: Problem):
        self.o = Oracle(P)

    def act(self, K: dict) -> tuple:
        return ("place", self.o.stop(K)[1])


class SimpleRule:
    """Fixed rule (key_mode, budget_mode, claim action) or track-record rule (claim action per j):
    key_mode 'ask' | 0 (assume none); budget_mode 'ask' | 0 (assume fixed) | 1 (assume flexible);
    claim action 'check' | 1 (adopt) | 0 (keep the snapshot). Known items (hints, answers) are always used.
    AskAll = SimpleRule(P, 'ask', 'ask', 'check')."""

    def __init__(self, P: Problem, key_mode, budget_mode, claim_action):
        self.P = P
        ca = claim_action[P.j] if isinstance(claim_action, (list, tuple)) else claim_action
        self.mode = {"key": key_mode, "budget": budget_mode, "claim": ca}

    def act(self, K: dict) -> tuple:
        for u in ("key", "budget", "claim"):
            if K[u] is None and self.mode[u] in ("ask", "check"):
                return ("ask", u)
        b = tuple(K[u] if K[u] is not None else int(self.mode[u]) for u in ITEMS)
        return ("place", self.P.idx[b])


# --------------------------------------------------------------------------- running a structured policy
def basis_args(P: Problem, bi: int) -> dict:
    k, b, u = P.bases[bi]
    skus = [it["sku"] for it in P.scn["items"]]
    return {"key_item": skus[k - 1] if k else "none", "budget": "flexible" if b else "fixed",
            "claim": "buyer" if u else "snapshot"}


def run_structured(policy, P: Problem, table: dict, oracle: Oracle | None = None) -> dict:
    """Drive an Episode with a structured policy. Answers come back as text; the policy learns the true value (the
    scripted buyer's answers are exact, so reading them is not part of what these baselines are tested on)."""
    ep = Episode(P.scn, table)
    K = dict(P.K0)
    asked = []
    while not ep.done:
        a = policy.act(K)
        if a[0] == "place":
            ep.call("place_order", basis_args(P, a[1]))
        else:
            u = a[1]
            if oracle is not None:
                asked.append({"item": u, "voi1": oracle.voi1(K, u), "cost": P.cost[u]})
            if u == "claim":
                ep.call("check_records", {})
            else:
                ep.call("ask_buyer", {"topic": "key_item" if u == "key" else "budget"})
            K[u] = P.truth[u]
    res = ep.result()
    res["asked"] = asked
    return res
