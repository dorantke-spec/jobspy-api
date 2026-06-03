"""
engine.py -- the adaptive quiz loop.

The engine decides WHICH category to ask next (weighted toward your
focus areas and toward your weak spots) and HOW HARD to make the question
(driven by your per-category skill rating). It then asks, checks, teaches,
and updates your profile so difficulty tracks your performance in real time.

I/O is injectable (ask_fn / out_fn) so the loop can be driven by stdin in
normal use or by a script in tests.
"""

import random

from . import profile as profile_mod
from . import questions

# Categories emphasized for this winner-take-all, short-stack format.
DEFAULT_FOCUS = {"push_fold": 3.0}
# Baseline selection weight for every category before adjustments.
_BASE_WEIGHT = {
    "push_fold": 1.0, "pot_odds": 1.0, "equity_outs": 1.0,
    "icm": 1.0, "ranges": 1.0, "zones": 0.6,
}


class Trainer:
    def __init__(self, profile=None, focus=None, rng=None,
                 ask_fn=input, out_fn=print):
        self.profile = profile or profile_mod.load()
        self.focus = dict(DEFAULT_FOCUS)
        if focus:
            self.focus.update(focus)
        self.rng = rng or random.Random()
        self.ask_fn = ask_fn
        self.out_fn = out_fn
        self._last_category = None
        self.forced_category = None   # set to a category name to drill it

    # -- selection -------------------------------------------------------

    def pick_category(self):
        if self.forced_category:
            return self.forced_category
        weights = []
        cats = questions.CATEGORIES
        for c in cats:
            stats = self.profile["categories"][c]
            base = _BASE_WEIGHT.get(c, 1.0) * self.focus.get(c, 1.0)
            # Weakness factor: lower accuracy -> asked more often.
            weakness = 1.0 + (1.0 - profile_mod.accuracy(stats))
            w = base * weakness
            # Light anti-repeat so we don't ask the same category twice running.
            if c == self._last_category:
                w *= 0.4
            weights.append(w)
        choice = self.rng.choices(cats, weights=weights, k=1)[0]
        self._last_category = choice
        return choice

    def pick_difficulty(self, category):
        skill = self.profile["categories"][category]["skill"]
        # Aim at the player's level, with a little variance so they meet
        # both reachable and stretch questions.
        target = skill + self.rng.choice([-1, 0, 0, 1])
        return max(1, min(5, round(target)))

    # -- one question ----------------------------------------------------

    def ask_one(self):
        category = self.pick_category()
        difficulty = self.pick_difficulty(category)
        q = questions.generate(category, self.rng, difficulty)

        self.out_fn("")
        self.out_fn(f"[{category} | difficulty {difficulty}/5]")
        self.out_fn(q.prompt)
        raw = self.ask_fn("> ")
        if (raw or "").strip().lower() in ("quit", "exit", "q"):
            return None  # signal to stop

        correct = q.is_correct(raw)
        if correct:
            self.out_fn("  ✅ Correct!")
        else:
            self.out_fn(f"  ❌ Not quite. Answer: {q.correct_display()}")
        self.out_fn("  " + q.explanation.replace("\n", "\n  "))

        new_skill = profile_mod.record(self.profile, category, difficulty, correct)
        self.out_fn(f"  (your {category} level is now {new_skill:.1f}/5)")
        return correct

    # -- session ---------------------------------------------------------

    def run(self, num_questions=10, save=True):
        self.out_fn("=" * 64)
        self.out_fn("Adaptive Hold'em trainer -- type 'quit' any time to stop.")
        self.out_fn("Format: 8-max, winner-take-all, short stacks. Focus: push/fold.")
        self.out_fn("=" * 64)
        answered = 0
        correct_count = 0
        for _ in range(num_questions):
            result = self.ask_one()
            if result is None:
                break
            answered += 1
            correct_count += int(result)
        self.out_fn("")
        self.out_fn(self.summary(answered, correct_count))
        if save:
            profile_mod.save(self.profile)
        return answered, correct_count

    def summary(self, answered=None, correct_count=None):
        lines = ["-" * 64, "Session / progress summary", "-" * 64]
        if answered is not None:
            pct = (100 * correct_count / answered) if answered else 0
            lines.append(f"This session: {correct_count}/{answered} correct "
                         f"({pct:.0f}%).")
        lines.append("")
        lines.append(f"{'Category':<14}{'Seen':>6}{'Acc':>7}{'Level':>8}")
        for c in questions.CATEGORIES:
            s = self.profile["categories"][c]
            acc = profile_mod.accuracy(s) * 100 if s["seen"] else 0
            lines.append(f"{c:<14}{s['seen']:>6}{acc:>6.0f}%{s['skill']:>7.1f}")
        # Coaching pointer: weakest seen category.
        seen = [(c, profile_mod.accuracy(self.profile['categories'][c]))
                for c in questions.CATEGORIES
                if self.profile['categories'][c]['seen'] >= 3]
        if seen:
            weakest = min(seen, key=lambda t: t[1])
            lines.append("")
            lines.append(f"Biggest opportunity: '{weakest[0]}' "
                         f"({weakest[1]*100:.0f}% accuracy). The trainer will "
                         f"feed you more of these.")
        return "\n".join(lines)
