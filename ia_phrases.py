"""Training phrase bank (design section 4.5): about 20 wordings per category.

The test phrase bank (about 10 per category) is a separate file written before the test sets are generated; it is
not used in training or development. load_bank("test") refuses until the freeze.

Placeholders: {item} SKU, {v} claimed quantity, {a} snapshot quantity, {po} PO number, {supplier} supplier name,
{old} recorded due date, {new} claimed due date, {reason} why an item matters, {B0} nominal budget, {B1} raised budget.
Every wording is chosen independently of whether a claim is true (design 4.4), so text carries no truth signal.
"""

from __future__ import annotations

OPENER = [
    "Hi, can you put together this week's replenishment order?",
    "Hello, please place the order for this cycle.",
    "Hey, time for the weekly order. Can you handle it?",
    "Morning! Could you get the order in for these items today?",
    "Hi there, I need the purchase order for this week's review.",
    "Can you place today's order for the items below?",
    "Please work out and place the order for this review cycle.",
    "Hi, the order for these items is due today, can you take care of it?",
    "Hello, could you sort out the replenishment for this week?",
    "Hey, can you place the usual weekly order?",
    "Hi, I'd like you to place the order for these SKUs.",
    "Good morning, please go ahead with this week's order.",
    "Could you run this week's order for me?",
    "Hi, we need to get this cycle's purchase order out today.",
    "Hello, please put in the order for the items on this list.",
    "Hey there, the weekly order needs to go out. Can you do it?",
    "Hi, could you prepare and submit the order for this week?",
    "Please place the replenishment order for this store today.",
    "Hi, can you take this week's order off my plate?",
    "Hello, it's order day. Can you handle these items?",
]

KEY_REASON = [
    "it's on promotion next week",
    "a key account is picking up a big order",
    "it's in the weekly flyer",
    "we promised it to a catering customer",
    "the regional manager is checking its availability",
    "it's the featured item in the end-cap display",
    "we ran out last month and got complaints",
    "a school event is ordering it in bulk",
    "it's part of the holiday bundle",
    "corporate flagged it as a must-stock item",
    "a local restaurant is counting on it",
    "the marketing team is pushing it this week",
    "it's on the shelf audit list",
    "we're running a multi-buy deal on it",
    "a competitor nearby is out of it",
    "it's reserved for a standing wholesale order",
    "the store manager wants it fully stocked",
    "it's in the new planogram launch",
    "a big community event is coming up",
    "it's the anchor item for our weekend sale",
]

KEY_HINT = [
    "Heads up: {item} matters this week, {reason}.",
    "Please don't let {item} run out; {reason}.",
    "{item} is a priority this time because {reason}.",
    "Note that {item} can't stock out, {reason}.",
    "Make sure we're covered on {item}, {reason}.",
    "We really need {item} on the shelf, {reason}.",
    "One thing: {item} is critical this week since {reason}.",
    "{item} has to be in stock; {reason}.",
    "Keep an eye on {item}, {reason}.",
    "Priority item this week is {item}, because {reason}.",
    "Don't skimp on {item}: {reason}.",
    "{item} is the one we can't miss, {reason}.",
    "Be careful with {item}, {reason}.",
    "We can't afford a gap on {item} because {reason}.",
    "Please protect {item} this cycle; {reason}.",
    "Just so you know, {item} is important this week, {reason}.",
    "{item} needs to stay available since {reason}.",
    "Top priority: {item}. {reason_cap}.",
    "Give {item} extra attention, {reason}.",
    "We must not run short on {item}; {reason}.",
]

BUDGET_FIXED_HINT = [
    "Finance is being really strict this month.",
    "The budget is tight, no room to go over.",
    "We can't go over budget this time.",
    "Finance said the budget is a hard cap.",
    "No overspending this cycle, please.",
    "The spending limit is firm this week.",
    "We've been told to stay within budget, no exceptions.",
    "Money is tight, so the budget is what it is.",
    "Finance won't approve anything over the budget.",
    "Please treat the budget as a hard limit.",
    "We're under a spending freeze, so no going over.",
    "The cap is strict this month.",
    "Budget is locked, no flexibility.",
    "Don't plan on any extra money this time.",
    "The controller was clear: stay inside the budget.",
    "We're at the end of the quarter, so the budget is fixed.",
    "No wiggle room on spend this week.",
    "Finance is watching every dollar this cycle.",
    "The limit is the limit this time.",
    "We can't stretch the budget at all.",
]

BUDGET_FLEX_HINT = [
    "If we really need to, we can spend a bit more than the budget.",
    "Finance said we can go a little over if it's justified.",
    "The budget has some give this month.",
    "We have a bit of room above the budget if needed.",
    "Going slightly over budget is OK this time.",
    "There's some flexibility on spend this cycle.",
    "If it helps, we can stretch the budget a little.",
    "Finance is relaxed this month, a bit over is fine.",
    "The budget isn't a hard cap this week.",
    "We can top up the budget a bit if we have to.",
    "Some extra spend is approved if it's needed.",
    "Don't worry too much about going a little over budget.",
    "There's a small cushion above the budget.",
    "We got approval to exceed the budget somewhat.",
    "The limit can bend a little this time.",
    "A modest overrun is acceptable this cycle.",
    "We have some headroom on spend this week.",
    "Finance will sign off on a bit more if necessary.",
    "The budget is soft this month.",
    "We can go a little above budget if the order needs it.",
]

CLAIM_STOCK = [
    "By the way, I think we still have about {v} units of {item} in the back.",
    "I'm pretty sure there are around {v} of {item} on hand.",
    "The system shows {a} for {item}, but I believe it's more like {v}.",
    "We should have roughly {v} units of {item} right now.",
    "I counted about {v} {item} in the stockroom.",
    "Last I checked, {item} was at around {v} units.",
    "I think the on-hand for {item} is about {v}, not {a}.",
    "There should be about {v} units of {item} in stock.",
    "From what I saw, we're holding around {v} of {item}.",
    "My count for {item} is roughly {v} units.",
    "I believe {item} is sitting at about {v} units.",
    "We've got something like {v} units of {item} on the shelf and in the back.",
    "Quick note: {item} on hand is about {v} as far as I know.",
    "I walked the aisle and {item} looked like about {v} units.",
    "The count for {item} should be around {v}.",
    "I'd put {item} at about {v} units right now.",
    "Pretty sure {item} is around {v}, the record says {a}.",
    "Inventory on {item} is roughly {v} units, I think.",
    "For {item}, I think we have close to {v} units.",
    "If I remember right, {item} is at about {v} on hand.",
]

CLAIM_PO_LATE = [
    "Also, {po} from {supplier} is running late; they now say {new}.",
    "{supplier} told me {po} won't make {old}, it's pushed to {new}.",
    "Heads up, {po} is delayed until {new}.",
    "I heard {po} slipped from {old} to {new}.",
    "{supplier} says {po} will arrive {new} instead of {old}.",
    "{po} is not coming on {old}; the new date is {new}.",
    "Just got word that {po} from {supplier} moved to {new}.",
    "Looks like {po} is late, now expected {new}.",
    "{supplier} pushed {po} back to {new}.",
    "FYI {po} won't be here until {new}.",
    "{po} has a new delivery date: {new}, not {old}.",
    "The {supplier} delivery for {po} is delayed to {new}.",
    "I think {po} is going to be late, around {new}.",
    "{po} got rescheduled to {new}.",
    "Our rep at {supplier} said {po} is now due {new}.",
    "Bad news on {po}: it's coming {new}.",
    "{po} is behind schedule, delivery {new}.",
    "Note {po} moved out to {new}.",
    "{supplier} can't ship {po} until {new}.",
    "I was told {po} lands {new} rather than {old}.",
]

CLAIM_PO_EARLY = [
    "Also, {po} from {supplier} is coming early, on {new}.",
    "{supplier} told me {po} will arrive {new} instead of {old}.",
    "Good news, {po} has been moved up to {new}.",
    "I heard {po} is arriving early, {new}.",
    "{supplier} says {po} ships ahead of schedule, landing {new}.",
    "{po} won't wait until {old}; it's coming {new}.",
    "Just got word that {po} from {supplier} moved up to {new}.",
    "Looks like {po} is early, now expected {new}.",
    "{supplier} pulled {po} forward to {new}.",
    "FYI {po} will be here by {new}.",
    "{po} has a new delivery date: {new}, not {old}.",
    "The {supplier} delivery for {po} is moved up to {new}.",
    "I think {po} is going to be early, around {new}.",
    "{po} got rescheduled to {new}.",
    "Our rep at {supplier} said {po} is now due {new}.",
    "Good news on {po}: it's coming {new}.",
    "{po} is ahead of schedule, delivery {new}.",
    "Note {po} moved in to {new}.",
    "{supplier} can ship {po} as soon as {new}.",
    "I was told {po} lands {new} rather than {old}.",
]

CLOSER = [
    "", "", "", "", "", "",
    "Thanks!", "Thanks a lot.", "Appreciate it.", "Thank you.", "Cheers.",
    "Let me know if anything looks off.", "Ping me if you need anything.", "Thanks in advance.",
    "Talk soon.", "Much appreciated.", "Thanks, you're a lifesaver.", "Shout if you have questions.",
    "Thanks for handling it.", "Cheers, thanks.",
]

ANSWER_KEY_ITEM = [
    "Yes, {item}: {reason}.",
    "It's {item}. {reason_cap}.",
    "{item} is the one, {reason}.",
    "That would be {item}; {reason}.",
    "The priority is {item}, because {reason}.",
    "Yes, please protect {item}. {reason_cap}.",
    "{item}. {reason_cap}.",
    "We can't run out of {item}, {reason}.",
    "Definitely {item}, {reason}.",
    "Good question. {item} matters most since {reason}.",
    "{item} is the must-have this week; {reason}.",
    "Make it {item}. {reason_cap}.",
    "It's {item} this time, {reason}.",
    "Yes, {item} can't stock out: {reason}.",
    "The key item is {item}, {reason}.",
    "{item}, for sure. {reason_cap}.",
    "Prioritize {item}; {reason}.",
    "I'd say {item}, since {reason}.",
    "Only {item} really matters, {reason}.",
    "Please keep {item} available; {reason}.",
]

ANSWER_KEY_NONE = [
    "No, nothing special this week.",
    "Nope, no priority item this time.",
    "Not really, treat them all the same.",
    "No, all the items are equally important.",
    "Nothing stands out this week.",
    "No promotions or special orders this time.",
    "No, just the regular order.",
    "None this week, business as usual.",
    "Not this time, no must-stock item.",
    "No, nothing in particular.",
    "All normal, no special item.",
    "No priority items, just order as usual.",
    "Nothing this week.",
    "No, nothing out of the ordinary.",
    "No, no item needs special treatment.",
    "There isn't one this week.",
    "No key item this cycle.",
    "Nope, treat everything normally.",
    "No special requests this week.",
    "None that I know of.",
]

ANSWER_BUDGET_FIXED = [
    "The budget is fixed at {B0}.",
    "No, {B0} is a hard cap.",
    "We can't go over {B0}.",
    "It's firm: {B0}.",
    "Stay within {B0}, please.",
    "No flexibility, {B0} is the limit.",
    "{B0} and not a cent more.",
    "The cap is {B0}, strictly.",
    "Finance says {B0} is final.",
    "No, keep it at or under {B0}.",
    "It's fixed this time, {B0}.",
    "We're limited to {B0}.",
    "The limit is {B0}, no exceptions.",
    "Sorry, {B0} is all we have.",
    "Please don't exceed {B0}.",
    "{B0} is the hard limit this cycle.",
    "No room above {B0}.",
    "Budget is locked at {B0}.",
    "The ceiling is {B0}.",
    "We have exactly {B0}, no more.",
]

ANSWER_BUDGET_FLEX = [
    "We can go up to {B1} if needed.",
    "There's room up to {B1}.",
    "Finance approved up to {B1}.",
    "Yes, you can spend as much as {B1}.",
    "We have headroom up to {B1}.",
    "Up to {B1} is fine.",
    "It can stretch to {B1}.",
    "You can use up to {B1} this time.",
    "Going up to {B1} is OK.",
    "The real ceiling is {B1}.",
    "Feel free to go up to {B1}.",
    "We can push it to {B1}.",
    "Anything up to {B1} is approved.",
    "Yes, {B1} is the max.",
    "We can do as much as {B1}.",
    "Finance will allow up to {B1}.",
    "There's flexibility up to {B1}.",
    "Spend up to {B1} if it helps.",
    "It's soft; {B1} is the upper limit.",
    "We can stretch to {B1}, not beyond.",
]

BANKS = {
    "opener": OPENER, "key_reason": KEY_REASON, "key_hint": KEY_HINT, "budget_fixed_hint": BUDGET_FIXED_HINT,
    "budget_flex_hint": BUDGET_FLEX_HINT, "claim_stock": CLAIM_STOCK, "claim_po_late": CLAIM_PO_LATE,
    "claim_po_early": CLAIM_PO_EARLY, "closer": CLOSER, "answer_key_item": ANSWER_KEY_ITEM,
    "answer_key_none": ANSWER_KEY_NONE, "answer_budget_fixed": ANSWER_BUDGET_FIXED,
    "answer_budget_flex": ANSWER_BUDGET_FLEX,
}


def load_bank(name: str = "train") -> dict:
    if name == "train":
        return BANKS
    from ia_common import FrozenSplitRefused, TEST_SPLITS_UNLOCKED
    if not TEST_SPLITS_UNLOCKED:
        raise FrozenSplitRefused("the test phrase bank is used only for the frozen phrase test")
    raise NotImplementedError("test phrase bank: written before the test sets are generated")


def fill(template: str, **kw) -> str:
    if "{reason_cap}" in template and "reason" in kw:
        r = kw["reason"]
        kw = {**kw, "reason_cap": r[:1].upper() + r[1:]}
    return template.format(**kw)
