"""
questions.py -- question model and generators.

Each generator takes an RNG and a difficulty (1=easy .. 5=hard) and returns
a Question. The engine asks the question, checks the answer, and shows the
explanation so every question teaches something.
"""

from dataclasses import dataclass, field
from typing import Callable, List, Optional, Tuple

from . import cards, pushfold, structure

# Categories the trainer covers. push_fold is the focus of this format.
CATEGORIES = ["push_fold", "pot_odds", "equity_outs", "icm", "ranges", "zones"]


@dataclass
class Question:
    category: str
    difficulty: int
    prompt: str
    answer_type: str               # 'sf' | 'yn' | 'mc' | 'num'
    explanation: str
    choices: Optional[List[Tuple[str, str]]] = None   # for 'mc'
    correct: object = None         # canonical correct answer
    tolerance: float = 0.0         # for 'num'

    def is_correct(self, raw: str) -> bool:
        raw = (raw or "").strip().lower()
        if self.answer_type == "sf":
            if raw in ("s", "shove", "push", "p", "jam", "allin", "all-in"):
                ans = "SHOVE"
            elif raw in ("f", "fold"):
                ans = "FOLD"
            else:
                return False
            return ans == self.correct
        if self.answer_type == "yn":
            if raw in ("y", "yes", "call", "c"):
                ans = "YES"
            elif raw in ("n", "no", "fold", "f"):
                ans = "NO"
            else:
                return False
            return ans == self.correct
        if self.answer_type == "mc":
            return raw == str(self.correct).lower()
        if self.answer_type == "num":
            try:
                val = float(raw.replace("%", "").strip())
            except ValueError:
                return False
            return abs(val - float(self.correct)) <= self.tolerance
        return False

    def correct_display(self) -> str:
        if self.answer_type == "mc" and self.choices:
            for key, label in self.choices:
                if key.lower() == str(self.correct).lower():
                    return f"{key}) {label}"
        if self.answer_type == "num":
            return f"{self.correct:g}"
        return str(self.correct)


# --------------------------------------------------------------------------
# push/fold
# --------------------------------------------------------------------------

# Difficulty -> acceptable |margin| band (distance from the shove threshold).
# Easy questions are clearly in/out of range; hard ones sit on the knife edge.
_MARGIN_BANDS = {
    1: (0.25, 1.00),
    2: (0.15, 0.35),
    3: (0.08, 0.20),
    4: (0.04, 0.11),
    5: (0.00, 0.05),
}
_PF_BBS = [2, 3, 4, 5, 6, 8, 10, 12, 15, 18, 20]


def gen_push_fold(rng, difficulty):
    lo, hi = _MARGIN_BANDS[difficulty]
    all_h = cards.all_hands()
    best = None
    best_gap = 999.0
    for _ in range(400):
        hand = rng.choice(all_h)
        pos = rng.choice(pushfold.POSITIONS)
        bb = rng.choice(_PF_BBS)
        info = pushfold.decide(hand, pos, bb)
        m = abs(info["margin"])
        if lo <= m <= hi:
            best = (hand, pos, bb, info)
            break
        # track closest to the band as a fallback
        gap = min(abs(m - lo), abs(m - hi))
        if gap < best_gap:
            best_gap, best = gap, (hand, pos, bb, info)
    hand, pos, bb, info = best
    prompt = (
        f"It folds to you. You are in the {pos} with {cards.with_suits(hand)} "
        f"({hand}). Effective stack is {bb:g}bb. Open-shove or fold? [s/f]"
    )
    return Question(
        category="push_fold",
        difficulty=difficulty,
        prompt=prompt,
        answer_type="sf",
        correct=info["action"],
        explanation=pushfold.explain(hand, pos, bb, info),
    )


# --------------------------------------------------------------------------
# pot odds
# --------------------------------------------------------------------------

def gen_pot_odds(rng, difficulty):
    # Pot before villain's bet, and the bet you must call.
    pot = rng.choice([40, 60, 80, 100, 120, 150, 200, 300])
    if difficulty <= 2:
        bet = pot // 2                  # half pot -> clean number
    elif difficulty == 3:
        bet = pot                       # pot-sized
    else:
        bet = rng.choice([int(pot * 0.66), int(pot * 0.75), int(pot * 1.5)])
    breakeven = bet / (pot + 2 * bet)   # equity needed to call

    correct_pct = round(breakeven * 100)
    # distractors
    opts = {correct_pct}
    while len(opts) < 4:
        opts.add(max(5, min(70, correct_pct + rng.choice([-15, -10, -7, 7, 10, 15, 20]))))
    options = sorted(opts)
    letters = ["a", "b", "c", "d"]
    choices = [(letters[i], f"{v}% equity") for i, v in enumerate(options)]
    correct_letter = letters[options.index(correct_pct)]

    prompt = (
        f"The pot is ${pot}. Your opponent bets ${bet}, so you must call "
        f"${bet} to continue. What is the MINIMUM equity you need for the "
        f"call to be break-even?\n"
        + "\n".join(f"  {k}) {lbl}" for k, lbl in choices)
        + "\nYour answer [a/b/c/d]:"
    )
    expl = (
        f"Break-even equity = call / (pot after your call) = "
        f"{bet} / ({pot} + 2x{bet}) = {bet}/{pot + 2*bet} = "
        f"{breakeven*100:.0f}%.\n"
        f"You are risking ${bet} to win a final pot of ${pot + 2*bet}. If you "
        f"win more often than {correct_pct}% of the time, calling profits.\n"
        f"Short-stacked, remember: shoving a draw can win the pot outright "
        f"(fold equity), which a flat call never does."
    )
    return Question(
        category="pot_odds", difficulty=difficulty, prompt=prompt,
        answer_type="mc", choices=choices, correct=correct_letter,
        explanation=expl,
    )


# --------------------------------------------------------------------------
# equity / outs
# --------------------------------------------------------------------------

_DRAWS = {
    "a flush draw": 9,
    "an open-ended straight draw": 8,
    "a gutshot (inside) straight draw": 4,
    "two overcards to the board": 6,
    "a flush draw + open-ended straight draw": 15,
    "a flush draw + a gutshot": 12,
    "a pocket pair hoping to flop/hit a set": 2,
    "top pair wanting to improve to two pair or trips": 5,
}


def _equity_from_outs(outs, street):
    # Rule of 4 (flop, two cards) / rule of 2 (turn, one card), lightly
    # corrected for big out counts on the flop.
    if street == "flop":
        eq = outs * 4
        if outs > 8:
            eq -= (outs - 8)        # the classic over-count correction
    else:
        eq = outs * 2
    return min(eq, 95)


def gen_equity_outs(rng, difficulty):
    draw, outs = rng.choice(list(_DRAWS.items()))
    street = "flop" if difficulty <= 3 else rng.choice(["flop", "turn"])
    ask_outs = rng.random() < 0.5 or difficulty <= 2

    if ask_outs:
        prompt = (
            f"You have {draw} on the {street}. How many OUTS (cards that "
            f"improve you to the likely winner) do you have? Enter a number:"
        )
        expl = (
            f"{draw} = {outs} outs. Memorize the staples: flush draw 9, "
            f"open-ender 8, gutshot 4, two overcards 6, combo draw 12-15."
        )
        return Question(
            category="equity_outs", difficulty=difficulty, prompt=prompt,
            answer_type="num", correct=outs, tolerance=0,
            explanation=expl,
        )

    eq = _equity_from_outs(outs, street)
    prompt = (
        f"You have {draw} ({outs} outs) on the {street}. Roughly what is "
        f"your equity (% chance to improve)? Enter a percent (within 4%):"
    )
    rule = "outs x 4" if street == "flop" else "outs x 2"
    expl = (
        f"Use the rule of {'4' if street == 'flop' else '2'}: {rule} = "
        f"~{eq:.0f}%. ({outs} outs on the {street}.) On the flop with 9+ "
        f"outs, subtract a couple of points for the over-count."
    )
    return Question(
        category="equity_outs", difficulty=difficulty, prompt=prompt,
        answer_type="num", correct=eq, tolerance=4,
        explanation=expl,
    )


# --------------------------------------------------------------------------
# zones (stack depth awareness)
# --------------------------------------------------------------------------

def gen_zones(rng, difficulty):
    level, sb, bb_amt, stack, bb = structure.random_live_spot(rng)
    name, _advice = structure.zone(bb)
    zone_names = ["Deep", "Comfortable", "Shortish", "Push/Fold",
                  "Critical", "Desperation"]
    letters = ["a", "b", "c", "d", "e", "f"]
    choices = [(letters[i], zone_names[i]) for i in range(len(zone_names))]
    correct_letter = letters[zone_names.index(name)]
    prompt = (
        f"Blinds are ${sb:g}/${bb_amt:g}. You have ${stack} in chips "
        f"(= {bb:.1f}bb). Which stack zone are you in?\n"
        + "\n".join(f"  {k}) {lbl}" for k, lbl in choices)
        + "\nYour answer:"
    )
    expl = (
        f"${stack} / ${bb_amt:g} big blind = {bb:.1f}bb -> {name}. "
        f"{structure.zone(bb)[1]}"
    )
    return Question(
        category="zones", difficulty=difficulty, prompt=prompt,
        answer_type="mc", choices=choices, correct=correct_letter,
        explanation=expl,
    )


# --------------------------------------------------------------------------
# concept banks: ICM / winner-take-all and ranges / position
# --------------------------------------------------------------------------

# Each entry: (difficulty, prompt, choices[list of (letter,text)], correct, explanation)
_ICM_BANK = [
    (1,
     "Your event is WINNER-TAKE-ALL (only 1st pays). Compared with a normal "
     "tournament that pays 1st-3rd, how should that change your willingness "
     "to take marginally +chip-EV gambles?",
     [("a", "Take them MORE often -- there is no pay ladder to protect"),
      ("b", "Take them LESS often -- survival is everything"),
      ("c", "No difference at all")],
     "a",
     "With no pay ladder, finishing 2nd pays the same as last: zero. So "
     "survival has value only as a route to 1st. Play closer to pure "
     "chip-EV and take the +EV gambles others fold."),
    (2,
     "You are at 3bb, winner-take-all, and find a clearly +chip-EV shove. A "
     "tighter opponent says 'fold and ladder up.' What's correct?",
     [("a", "Fold to preserve your tournament life"),
      ("b", "Shove -- there is no ladder, and 3bb with no fold equity is "
            "nearly dead anyway")],
     "b",
     "Laddering only matters when later finishes pay. Here they don't. "
     "Sitting at 3bb you must double up to win; take the good spot."),
    (3,
     "In a multi-payout tournament, 'ICM pressure' makes you fold some "
     "+chip-EV shoves on the bubble. In winner-take-all, ICM pressure is...",
     [("a", "Stronger than normal"),
      ("b", "Essentially absent -- chip-EV and $-EV nearly coincide"),
      ("c", "Only relevant heads-up")],
     "b",
     "ICM converts chips to money via the pay ladder. With a single payout "
     "the conversion is almost linear, so chip-EV maximization is the goal."),
    (2,
     "It is folded to you on the button at 6bb. Action behind is two random "
     "blinds. Why is shoving a wide range correct here?",
     [("a", "You have lots of fold equity and only two players can wake up"),
      ("b", "Because button hands are always strong"),
      ("c", "To see a cheap flop")],
     "a",
     "Late position + short stack = maximum fold equity against few players. "
     "You win the blinds often, and even when called you have live cards."),
    (4,
     "You have one re-buy left and you are at 5bb early in the event. A "
     "slightly +EV all-in appears. Best approach?",
     [("a", "Pass -- protect your stack"),
      ("b", "Take it -- the re-buy is a safety net, and rebuilding fold "
            "equity is worth more than nursing 5bb")],
     "b",
     "While the re-buy is live, busting just means re-loading, so thin +EV "
     "gambles to build a workable stack are fine -- even encouraged."),
]

_RANGES_BANK = [
    (1,
     "Folded to you at 10bb. From UNDER THE GUN (7 players behind), your "
     "open-shove range should be roughly...",
     [("a", "~top 12% (premiums and strong broadways/pairs)"),
      ("b", "~top 40% (very wide)"),
      ("c", "Any two cards")],
     "a",
     "Early position means 7 players can wake up with a hand, so you need "
     "real strength. UTG at 10bb is roughly top ~12%."),
    (1,
     "Folded to you at 10bb on the BUTTON (1 player behind). Your open-shove "
     "range is roughly...",
     [("a", "~top 12%"),
      ("b", "~top 40%"),
      ("c", "Only premium pairs")],
     "b",
     "Only the blinds remain, so fold equity is high -- the button shoves "
     "roughly top ~40% at 10bb, far wider than UTG."),
    (2,
     "Two effects widen a profitable open-shove range. They are:",
     [("a", "Later position AND a shorter stack"),
      ("b", "Earlier position AND a deeper stack"),
      ("c", "A bigger pot AND more players")],
     "a",
     "Fewer players behind (late position) and a shorter stack (less fold "
     "equity to waste) both push you toward shoving wider."),
    (2,
     "You have a comfortable 30bb and it folds to you in the cutoff. Best "
     "default with a steal-worthy hand?",
     [("a", "Min-raise / 2.2bb open to steal, keeping a fold option"),
      ("b", "Open-shove all-in"),
      ("c", "Limp")],
     "a",
     "At 30bb you are not in push/fold land. A small raise risks little, "
     "steals blinds, and lets you play post-flop in position."),
    (3,
     "You are at 8bb. A loose player opens to 2bb from the cutoff and you "
     "are on the button with a decent-but-not-premium hand. Strong option?",
     [("a", "Re-shove all-in (re-steal) -- fold equity + your equity when "
            "called"),
      ("b", "Flat call and play a 6bb pot out of the blinds"),
      ("c", "Fold everything but aces")],
     "a",
     "Re-shoving over a wide late raiser uses fold equity; you don't need a "
     "premium, you need enough fold equity plus equity when called."),
    (3,
     "Why is open-LIMPING when first-in and short usually a mistake in this "
     "format?",
     [("a", "It builds a pot with no fold equity and invites multiway flops "
            "while you're short"),
      ("b", "It is against the rules"),
      ("c", "It always loses chips")],
     "a",
     "When short you want fold equity. Limping surrenders it and bloats "
     "pots you must navigate post-flop on a small stack. Shove or fold."),
]


def _bank_gen(bank, category):
    def gen(rng, difficulty):
        # Prefer entries near the requested difficulty.
        pool = [e for e in bank if abs(e[0] - difficulty) <= 1] or bank
        d, prompt, choices, correct, expl = rng.choice(pool)
        full = (prompt + "\n" + "\n".join(f"  {k}) {t}" for k, t in choices)
                + "\nYour answer:")
        return Question(
            category=category, difficulty=d, prompt=full, answer_type="mc",
            choices=choices, correct=correct, explanation=expl,
        )
    return gen


gen_icm = _bank_gen(_ICM_BANK, "icm")
gen_ranges = _bank_gen(_RANGES_BANK, "ranges")


GENERATORS = {
    "push_fold": gen_push_fold,
    "pot_odds": gen_pot_odds,
    "equity_outs": gen_equity_outs,
    "icm": gen_icm,
    "ranges": gen_ranges,
    "zones": gen_zones,
}


def generate(category, rng, difficulty):
    return GENERATORS[category](rng, difficulty)
