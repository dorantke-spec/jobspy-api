"""
structure.py -- the specific tournament format this trainer is tuned for.

    * 8 players, single table, winner-take-all.
    * Starting stack: $200 in chips.
    * One optional re-buy (another $200) available early.
    * Blinds start tiny (~$2 a hand) and climb to ~$100 a hand.

The dollar amounts are treated as chip values. What actually drives every
decision is your stack measured in BIG BLINDS (bb), because that is what
determines whether you are in push/fold territory.

A representative escalating blind schedule (small blind / big blind). The
"cost per orbit" roughly equals SB+BB plus antes; we keep it simple and
use SB+BB to approximate "a hand costs ~$X".
"""

START_STACK = 200
PLAYERS = 8
REBUY_STACK = 200

# (level, small_blind, big_blind). Tuned so a "hand" costs ~$2 early and
# climbs past ~$100 late, matching the described live game.
BLIND_SCHEDULE = [
    (1, 0.5, 1),     # ~$1.5 a hand
    (2, 1, 2),       # ~$3
    (3, 2, 4),
    (4, 3, 6),
    (5, 5, 10),
    (6, 8, 16),
    (7, 12, 25),
    (8, 20, 40),
    (9, 30, 60),
    (10, 50, 100),   # ~$150 a hand -- a $200 stack is now ~2bb!
]


def big_blinds(stack, big_blind):
    """Effective stack measured in big blinds (rounded sensibly)."""
    if big_blind <= 0:
        return stack
    return stack / big_blind


def zone(bb):
    """
    Harrington-style stack 'zone' based on big blinds. A coarse but useful
    map of how much freedom you have.
    """
    if bb >= 40:
        return ("Deep", "Play normal poker: position, post-flop skill, "
                        "pot control. Avoid coin-flips for your stack.")
    if bb >= 25:
        return ("Comfortable", "Standard raise/fold poker; start picking "
                               "good spots, no need to gamble.")
    if bb >= 15:
        return ("Shortish", "Open-shoving becomes a real option, especially "
                            "in late position. Avoid bloating pots out of "
                            "position.")
    if bb >= 8:
        return ("Push/Fold", "Mostly shove-or-fold when first in. Stop "
                            "min-raising and folding -- commit or pass.")
    if bb >= 4:
        return ("Critical", "Pure push/fold. Find any reasonable spot to be "
                          "first in and shove; do not blind down.")
    return ("Desperation", "Any-two-cards territory from late position. "
                          "Shove the first non-trash hand; folding into "
                          "the blinds is the real mistake.")


def random_live_spot(rng):
    """
    Return a plausible (position, stack, small_blind, big_blind, bb) spot
    drawn from this structure, for use in generated questions.
    """
    level, sb, bb_amt = rng.choice(BLIND_SCHEDULE)
    # A live stack somewhere between desperate and comfortable.
    stack = rng.choice([100, 150, 200, 250, 300, 400, 500, 800, 1200])
    bb = big_blinds(stack, bb_amt)
    return level, sb, bb_amt, stack, bb
