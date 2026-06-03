"""
cards.py -- starting-hand model and strength ranking.

We work with the 169 distinct Texas Hold'em starting hands in the usual
shorthand:

    "AA", "AKs", "AKo", "T9s", "72o", ...

    * Pairs:    "AA" .. "22"            (6 combos each)
    * Suited:   "AKs" .. "32s"          (4 combos each)
    * Offsuit:  "AKo" .. "32o"          (12 combos each)

To rank hands we use an approximation of each hand's all-in equity versus
a single random hand. That number is itself a useful teaching value
("how often does this hand win at showdown against a random holding?"),
and ranking the 169 hands by it gives us a percentile we can compare
against push/fold range widths.

NOTE: the equity figures are a fast closed-form approximation, not an
exact solver output. They are accurate enough to order hands sensibly for
training. For exact numbers, tools like Equilab / PokerStove are the
reference.
"""

from functools import lru_cache

# Card ranks, high to low. 'T' = ten.
RANK_CHARS = "AKQJT98765432"
# Numeric value of each rank (A high = 14).
RANK_VALUE = {c: v for c, v in zip(RANK_CHARS, range(14, 1, -1))}
SUITS = "shdc"  # spades, hearts, diamonds, clubs


def all_hands():
    """Return all 169 canonical starting-hand strings."""
    hands = []
    ranks = list(RANK_CHARS)
    for i, r1 in enumerate(ranks):
        for j, r2 in enumerate(ranks):
            if i == j:
                hands.append(r1 + r2)          # pair
            elif i < j:
                hands.append(r1 + r2 + "s")    # suited (higher rank first)
            else:
                hands.append(r2 + r1 + "o")    # offsuit (higher rank first)
    # De-duplicate while preserving order (offsuit pairs generated twice).
    seen, out = set(), []
    for h in hands:
        if h not in seen:
            seen.add(h)
            out.append(h)
    return out


def parse(hand):
    """Return (high_value, low_value, suited_bool, is_pair_bool)."""
    r1, r2 = hand[0], hand[1]
    v1, v2 = RANK_VALUE[r1], RANK_VALUE[r2]
    hi, lo = max(v1, v2), min(v1, v2)
    is_pair = v1 == v2
    suited = hand.endswith("s")
    return hi, lo, suited, is_pair


def combos(hand):
    """Number of card combinations this starting hand represents."""
    _, _, suited, is_pair = parse(hand)
    if is_pair:
        return 6
    return 4 if suited else 12


def equity_vs_random(hand):
    """
    Approximate equity (0..1) of `hand` all-in preflop vs one random hand.

    Closed-form heuristic, tuned so the resulting ordering of the 169
    hands matches the conventional "top X% of hands" charts reasonably
    well. Good enough for training; not an exact solver.
    """
    hi, lo, suited, is_pair = parse(hand)

    if is_pair:
        # 22 ~ 0.50, AA ~ 0.85. Linear in rank.
        return 0.52 + (hi - 2) * 0.0275

    eq = 0.33 + 0.018 * (hi - 2) + 0.011 * (lo - 2)
    if suited:
        eq += 0.03
    gap = hi - lo
    if gap == 1:          # connectors (e.g. JT, 98)
        eq += 0.015
    elif gap == 2:        # one-gappers
        eq += 0.008
    # Broadway interaction: two big cards make strong top pairs.
    if lo >= 10:
        eq += 0.01
    return eq


# Target percentile (top-fraction) for each pocket pair, matching the
# conventional preflop hand-strength ordering used for opening/shoving
# ranges. Pairs rank far higher here than their raw equity-vs-random would
# suggest, because as made hands they dominate or race when called -- which
# is exactly why small pairs are strong open-shoves.
PAIR_PERCENTILES = {
    "AA": 0.004, "KK": 0.012, "QQ": 0.020, "JJ": 0.030, "TT": 0.040,
    "99": 0.055, "88": 0.075, "77": 0.100, "66": 0.140, "55": 0.190,
    "44": 0.250, "33": 0.310, "22": 0.340,
}


def _nonpair_strength(hand):
    """Heuristic strength for a non-pair, used to order non-pairs."""
    hi, lo, suited, _ = parse(hand)
    s = 2.0 * hi + 1.2 * lo + (3.0 if suited else 0.0)
    gap = hi - lo
    s += 3.0 if gap == 1 else 1.5 if gap == 2 else 0.5 if gap == 3 else 0.0
    if suited and gap <= 2:
        s += 1.5                      # suited-connector playability
    if lo >= 10:
        s += 2.0                      # two broadway cards
    if hi == 14:
        s += 1.5                      # ace high card
    return s


@lru_cache(maxsize=1)
def ranked_hands():
    """
    All 169 hands ordered strongest -> weakest. Non-pairs are ordered by a
    strength heuristic; pairs are then inserted at their conventional
    percentile positions (see PAIR_PERCENTILES).
    """
    nonpairs = sorted(
        (h for h in all_hands() if not parse(h)[3]),
        key=_nonpair_strength, reverse=True,
    )
    ranked = list(nonpairs)
    total = 169
    for pair in sorted(PAIR_PERCENTILES, key=PAIR_PERCENTILES.get):
        idx = min(int(PAIR_PERCENTILES[pair] * total), len(ranked))
        ranked.insert(idx, pair)
    return ranked


@lru_cache(maxsize=1)
def _rank_index():
    return {h: i for i, h in enumerate(ranked_hands())}


def percentile(hand):
    """
    Fraction of all hands this hand is *at least as strong as*, expressed
    as a top-of-range figure. The best hand (AA) returns ~0.006 (top
    0.6%); the worst returns ~1.0. Compare against a shove-range width:
    if percentile(hand) <= range_width, the hand is inside the range.
    """
    idx = _rank_index()[hand]
    return (idx + 1) / len(ranked_hands())


def top_percent_label(hand):
    """Human label like 'top 4%'."""
    return f"top {percentile(hand) * 100:.0f}%"


def with_suits(hand):
    """
    Render a concrete two-card example with suit symbols, e.g. 'AKs' ->
    'A♠ K♠'. Purely for flavour in prompts.
    """
    glyph = {"s": "♠", "h": "♥", "d": "♦", "c": "♣"}
    r1, r2 = hand[0], hand[1]
    _, _, suited, is_pair = parse(hand)
    if is_pair:
        return f"{r1}{glyph['s']} {r2}{glyph['h']}"
    if suited:
        return f"{r1}{glyph['s']} {r2}{glyph['s']}"
    return f"{r1}{glyph['s']} {r2}{glyph['h']}"
