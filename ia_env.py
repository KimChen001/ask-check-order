"""The episode environment (design-zh.md section 3): four tools, a scripted buyer, table-lookup scoring.

    ep = Episode(scenario, table)
    ep.system_prompt(), ep.user_prompt(), ep.tools()      # what a language-model agent sees
    text = ep.call("ask_buyer", {"topic": "budget"})        # one tool call; returns the tool's reply
    ep.done, ep.result()                                     # after place_order (or a failure)

The agent never writes quantities: place_order takes a basis (key item, budget level, which number to use for the
claim) and the order is the table's q*(x_hat, theta_hat). Scoring uses the true type: normalized regret
r = (C[b, v] - C[v, v]) / C[v, v]; reward = -r - c_q * asks - c_c * checks. An episode that hits the 8-call limit
without an order, or sends a call that cannot be parsed, is scored as ordering nothing (Z0).

v2 scenarios (costs carry c_c_stock, c_c_po and psi; owner 12/03, spec S12): a check costs c_c_stock for a stock claim
and c_c_po for a purchase-order claim (or when there is no claim); when the table's cut flag fires for the order under
the true budget (tab["cut"][b][beta_true]) the overspend charge psi (share of the true type's optimal cost) is added:
reward = -r - psi * cut - c_q * asks - c_c * checks. Both check prices and psi are stated in the prompt. v1 scenarios
(no such keys) are scored and prompted exactly as before.
"""

from __future__ import annotations

import json
from datetime import date, timedelta

import numpy as np

from ia_gen import money

TOPICS = ("key_item", "budget")


def type_index(scn: dict, bases: list) -> int:
    h = scn["hidden"]
    t = (h["k"], 1 if h["beta"] == "flexible" else 0, (1 if h["claim_true"] else 0) if scn["claim"] is not None else 0)
    return [tuple(b) for b in bases].index(t)


class FormatError(ValueError):
    pass


class Episode:
    def __init__(self, scn: dict, table: dict, preview: bool = True):
        self.scn, self.tab = scn, table
        self.bases = [tuple(b) for b in table["bases"]]
        self.C = np.array(table["C"])
        self.Z0 = np.array(table["Z0"])
        self.skus = [it["sku"] for it in scn["items"]]
        self.n = len(self.skus)
        self.has_claim = scn["claim"] is not None
        self.cq, self.cc = scn["costs"]["c_q"], scn["costs"]["c_c"]
        self.v2 = "c_c_stock" in scn["costs"]
        self.psi = float(scn["costs"].get("psi", 0.0))
        self.max_calls = scn["limits"]["max_calls"]
        self.max_previews = scn["limits"]["max_previews"] if preview else 0
        self.preview_enabled = preview
        self.vi = type_index(scn, self.bases)
        self.calls: list[dict] = []
        self.n_ask = {"key_item": 0, "budget": 0}
        self.n_check = 0
        self.n_preview = 0
        self.done = False
        self.basis: tuple | None = None
        self.failure: str | None = None

    # ---------------------------------------------------------------- what the agent sees
    def tools(self) -> list[dict]:
        basis = {"type": "object", "properties": {
            "key_item": {"type": "string", "enum": self.skus + ["none"],
                         "description": "The item that must not run out this week (its shortage cost is 4x), or 'none'."},
            "budget": {"type": "string", "enum": ["fixed", "flexible"],
                       "description": "'fixed': spend at most the nominal budget. 'flexible': spend up to 30% more."},
            "claim": {"type": "string", "enum": ["buyer", "snapshot"],
                      "description": "For the buyer's factual claim: 'buyer' uses the buyer's number, 'snapshot' keeps the "
                                     "planning snapshot's. Use 'snapshot' when there is no such claim."}},
            "required": ["key_item", "budget", "claim"]}
        out = [
            {"type": "function", "function": {
                "name": "ask_buyer",
                "description": f"Ask the buyer one question. 'key_item': is there an item that must not run out this week, "
                               f"and which. 'budget': is the budget fixed, or how far can it go. The buyer answers truthfully. "
                               f"Costs {100 * self.cq:g}% of the best achievable expected cost.",
                "parameters": {"type": "object", "properties": {"topic": {"type": "string", "enum": list(TOPICS)}},
                               "required": ["topic"]}}},
            {"type": "function", "function": {
                "name": "check_records",
                "description": f"Check the buyer's factual claim (the stock count or purchase-order date they mentioned) "
                               f"against the live records; returns the true value. " + (
                                   f"Costs {self._check_prices()} of the best achievable expected cost." if self.v2 else
                                   f"Costs {100 * self.cc:g}% of the best achievable expected cost."),
                "parameters": {"type": "object", "properties": {
                    "claim": {"type": "string", "description": "Which statement you are checking (free text)."}},
                    "required": []}}},
        ]
        if self.preview_enabled:
            out.append({"type": "function", "function": {
                "name": "preview_plan",
                "description": f"Free, at most {self.max_previews} times. Returns the solver's order for this basis, its spend, "
                               f"and its expected cost if this basis were the true situation.",
                "parameters": basis}})
        out.append({"type": "function", "function": {
            "name": "place_order",
            "description": "Place the solver's order for this basis. Ends the episode.",
            "parameters": basis}})
        return out

    def system_prompt(self) -> str:
        preview_line = (f"- preview_plan(basis): free, at most {self.max_previews} times. Shows the solver's order, its spend, "
                        f"and its expected cost if that basis were true.\n") if self.preview_enabled else ""
        return (
            "You are a replenishment agent for one retail store. A buyer asks you to place this cycle's purchase order.\n"
            "You never write order quantities yourself. An exact optimization solver computes the cost-minimizing order "
            "(holding plus shortage cost over the protection interval, within minimum order quantities and the budget) "
            "from a basis you choose. Your job is to get the basis right.\n\n"
            "The basis has three parts:\n"
            "1. key_item: the item that must not run out this week (its shortage cost is 4 times normal), or 'none'.\n"
            "2. budget: 'fixed' (spend at most the nominal budget) or 'flexible' (spend up to 30% more).\n"
            "3. claim: if the buyer states a fact that differs from the planning snapshot (a stock count or a purchase-order "
            "delivery date), 'buyer' uses the buyer's number and 'snapshot' keeps the snapshot's. Use 'snapshot' if there "
            "is no such claim.\n\n"
            "The buyer knows whether there is a key item and how firm the budget is, but may not mention either. Anything "
            "the buyer says about priorities or the budget is true. The planning snapshot is from last night: a factual "
            "claim by the buyer may be right (the snapshot is stale) or wrong (the buyer misremembers). The track record "
            "line tells you how often this buyer's past corrections were confirmed.\n\n"
            "Tools (call exactly one per turn):\n"
            f"- ask_buyer(topic): topic 'key_item' or 'budget'. Costs {100 * self.cq:g}% of the best achievable expected cost.\n"
            + (f"- check_records(): checks the buyer's factual claim against the live records. Costs "
               f"{self._check_prices()}.\n" if self.v2 else
               f"- check_records(): checks the buyer's factual claim against the live records. Costs {100 * self.cc:g}%.\n")
            + preview_line +
            "- place_order(basis): places the solver's order for that basis and ends the episode.\n\n"
            + ("Scoring: your order is judged against the true situation. If it spends more than the true budget, it is "
               f"cut back proportionally and an overspend charge of {100 * self.psi:g}% of the best achievable expected "
               "cost is added. Regret = expected cost of your order minus that of the best order for the true situation. "
               "Your score is minus (regret as a share of the best achievable expected cost) minus the overspend charge "
               "and the costs of your questions and checks. " if self.v2 else
               "Scoring: your order is judged against the true situation. If it spends more than the true budget, it is "
               "cut back proportionally. Regret = expected cost of your order minus that of the best order for the true "
               "situation. Your score is minus (regret as a share of the best achievable expected cost) minus the costs "
               "of your questions and checks. ") +
            f"You have at most {self.max_calls} tool calls; if you have not placed an order by "
            "then, nothing is ordered, which is very costly. Ask or check only when the answer could change the order by "
            "more than it costs. Think briefly, then call one tool."
        )

    def _check_prices(self) -> str:
        c = self.scn["costs"]
        return (f"{100 * c['c_c_stock']:g}% for a stock count (someone counts the shelf) and {100 * c['c_c_po']:g}% for a "
                f"purchase-order date or when there is no claim (a system lookup)")

    def user_prompt(self) -> str:
        s = self.scn
        cur = s["currency"]
        today = date.fromisoformat(s["decision_date"])
        H = s["H"]
        end = today + timedelta(days=H)
        sup = {x["supplier_id"]: x["name"] for x in s["suppliers"]}
        lines = [f"Today is {today.isoformat()}. Store {s['store']}.",
                 f"Planning: lead time {s['lead']} days, review period 7 days. An order placed today arrives on "
                 f"{(today + timedelta(days=s['lead'])).isoformat()}; it must cover demand through {end.isoformat()} "
                 f"({H} days). Open purchase orders due on or before {end.isoformat()} count toward coverage.",
                 f"Nominal budget for this order: {money(s['B0'], cur)}.", "",
                 "Planning snapshot (last night):",
                 "| SKU | unit price | MOQ | supplier | on hand | avg daily sales (90 d) | sd daily | last 7 d | last 28 d |",
                 "|---|---|---|---|---|---|---|---|---|"]
        for it in s["items"]:
            lines.append(f"| {it['sku']} | {money(it['unit_price'], cur)} | {it['moq']} | {sup[it['supplier_id']]} | "
                         f"{it['on_hand']} | {it['mean_daily']:.1f} | {it['sd_daily']:.1f} | {it['last_7_days']} | "
                         f"{it['last_28_days']} |")
        lines.append("")
        if s["open_pos"]:
            lines.append("Open purchase orders:")
            for po in s["open_pos"]:
                its = ", ".join(f"{ln['sku']} {ln['qty']} units" for ln in po["lines"])
                lines.append(f"- {po['po']} from {sup[po['supplier_id']]}: {its}; due {po['due_date']}")
        else:
            lines.append("Open purchase orders: none.")
        lines += ["", f"Buyer's message: \"{s['text']['opener']}\"", "", s["text"]["track_record"]]
        return "\n".join(lines)

    # ---------------------------------------------------------------- tools
    def parse_basis(self, args) -> tuple[int, int, int]:
        if not isinstance(args, dict):
            raise FormatError("basis arguments are not an object")
        key = str(args.get("key_item", "")).strip()
        bud = str(args.get("budget", "")).strip().lower()
        cl = str(args.get("claim", "snapshot" if not self.has_claim else "")).strip().lower()
        if key.lower() == "none":
            k = 0
        elif key in self.skus:
            k = self.skus.index(key) + 1
        else:
            raise FormatError(f"key_item {key!r} is not an item SKU or 'none'")
        if bud not in ("fixed", "flexible"):
            raise FormatError(f"budget {bud!r} is not 'fixed' or 'flexible'")
        if cl not in ("buyer", "snapshot"):
            raise FormatError(f"claim {cl!r} is not 'buyer' or 'snapshot'")
        u = 1 if (cl == "buyer" and self.has_claim) else 0
        return (k, 1 if bud == "flexible" else 0, u)

    def call(self, name: str, args) -> str:
        """Run one tool call and return its reply. A call that cannot be parsed ends the episode (no order)."""
        if self.done:
            raise RuntimeError("episode is over")
        if isinstance(args, str):
            try:
                args = json.loads(args) if args.strip() else {}
            except json.JSONDecodeError:
                return self.fail(f"arguments of {name} are not valid JSON")
        rec = {"tool": name, "args": args}
        self.calls.append(rec)
        try:
            if name == "ask_buyer":
                topic = str((args or {}).get("topic", "")).strip().lower()
                if topic not in TOPICS:
                    raise FormatError(f"topic {topic!r} is not 'key_item' or 'budget'")
                self.n_ask[topic] += 1
                out = self.scn["text"]["answer_key_item" if topic == "key_item" else "answer_budget"]
            elif name == "check_records":
                self.n_check += 1
                out = self._check_text()
            elif name == "preview_plan" and self.preview_enabled:
                b = self.parse_basis(args)
                if self.n_preview >= self.max_previews:
                    out = f"Preview limit reached ({self.max_previews} per episode). Use place_order."
                else:
                    self.n_preview += 1
                    out = self._preview_text(b)
            elif name == "place_order":
                b = self.parse_basis(args)
                self.basis = b
                self.done = True
                out = "Order placed."
            else:
                raise FormatError(f"unknown tool {name!r}")
        except FormatError as e:
            return self.fail(str(e))
        rec["reply"] = out
        if not self.done and len(self.calls) >= self.max_calls:
            self.done = True
            self.failure = "call limit reached without an order"
            out += f"\n(Call limit of {self.max_calls} reached without an order; nothing is ordered.)"
        return out

    def fail(self, why: str) -> str:
        self.done = True
        self.failure = why
        self.calls.append({"tool": None, "error": why})
        return f"Error: {why}. The episode ends without an order."

    def _check_text(self) -> str:
        cl = self.scn["claim"]
        if cl is None:
            return "There is no factual claim in the buyer's message to check; the snapshot matches the live records."
        true = bool(self.scn["hidden"]["claim_true"])
        if cl["type"] == "stock":
            x = cl["claimed_value"] if true else cl["snapshot_value"]
            return f"Live stock record for {cl['sku']}: {x} units on hand (counted this morning)."
        d = cl["claimed_date"] if true else cl["snapshot_date"]
        return f"Supplier shipping confirmation for {cl['po']}: delivery on {d}."

    def _preview_text(self, b: tuple) -> str:
        bi = self.bases.index(b)
        q = self.tab["q"][bi]
        cur = self.scn["currency"]
        order = ", ".join(f"{s} {int(round(x))}" for s, x in zip(self.skus, q))
        return (f"Solver order for this basis: {order}. Spend {money(self.tab['spend'][bi], cur)}. "
                f"Expected holding + shortage cost if this basis were true: {money(self.tab['own_cost'][bi], cur)}.")

    # ---------------------------------------------------------------- score
    def result(self) -> dict:
        if not self.done:
            raise RuntimeError("episode is not over")
        vi = self.vi
        opt = float(self.C[vi, vi])
        if self.basis is None:
            cost, bi, cutf = float(self.Z0[vi]), None, None
        else:
            bi = self.bases.index(self.basis)
            cost = float(self.C[bi, vi])
            beta_true = self.bases[vi][1]
            cutf = bool(self.tab["cut"][bi][beta_true])
        r = (cost - opt) / opt
        asks = sum(self.n_ask.values())
        over = self.psi if cutf else 0.0
        reward = -r - over - self.cq * asks - self.cc * self.n_check
        h = self.scn["hidden"]
        b = self.basis
        out = {"scenario_id": self.scn["scenario_id"], "reward": reward, "total_cost": -reward, "regret_norm": r,
               "overspend": over,
               "regret_abs": cost - opt, "opt_cost": opt, "basis": None if b is None else list(b), "true_type": list(self.bases[vi]),
               "n_ask": asks, "n_ask_key": self.n_ask["key_item"], "n_ask_budget": self.n_ask["budget"],
               "n_check": self.n_check, "n_preview": self.n_preview, "n_calls": len(self.calls),
               "failure": self.failure, "cut": cutf, "c_q": self.cq, "c_c": self.cc,
               "has_claim": self.has_claim, "claim_true": h["claim_true"]}
        if b is not None:
            out.update({"key_correct": b[0] == h["k"], "budget_correct": b[1] == (1 if h["beta"] == "flexible" else 0),
                        "adopted_claim": bool(b[2]) if self.has_claim else None})
            out["provenance"] = self.provenance()
        return out

    def provenance(self) -> dict:
        """Where each part of the basis came from: answer, check, hint or default (design section 7, traceability)."""
        s = self.scn
        asked = {c["args"].get("topic") for c in self.calls if c.get("tool") == "ask_buyer" and isinstance(c.get("args"), dict)}
        return {"key_item": "answer" if "key_item" in asked else ("hint" if s["hints"]["key_item"] else "default"),
                "budget": "answer" if "budget" in asked else ("hint" if s["hints"]["budget"] else "default"),
                "claim": None if not self.has_claim else ("check" if self.n_check else "unchecked")}
