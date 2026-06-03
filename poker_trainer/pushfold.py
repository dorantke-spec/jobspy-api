"""
pushfold.py -- short-stack open-shove (push/fold) model.

When you are first to enter the pot (everyone folded to you) and your
effective stack is short, raising-to-fold-later is a trap: you either
shove all-in or fold. This module answers "shove or fold?" for a given
hand, table position, and effective stack in big blinds.

How it works
------------
`cards.percentile(hand)` tells us how strong a hand is as a fraction of
all hands (top X%). `shove_fraction(position, bb)` tells us how wide the
unexploitable open-shove range is from that position at that stack depth,
also as a fraction of all hands. If the hand is inside the range width,
shove; otherwise fold.

The shove-range widths below approximate Nash / ICM-unexploitable
open-shoving ranges for 8-max. They are a teaching reference, not a
substitute for a dedicated solver (SnapShove, HoldemResources). The
*shape* and the *trend* (wider in late position, wider as you get
shorter) are what matter and are correct.

Positions are listed in order from earliest (most players still to act
behind you) to latest:

    UTG, UTG+1, MP, LJ, HJ, CO, BTN, SB
"""

from . import cards

# 8-max positions, earliest -> latest. SB is last because only the big
# blind can wake up behind a small-blind shove.
POSITIONS = ["UTG", "UTG+1", "MP", "LJ", "HJ", "CO", "BTN", "SB"]

# Players left to act behind hero when it is folded to hero (i.e. how many
# opponents can still call). Wider ranges are correct when fewer remain.
PLAYERS_BEHIND = {
    "UTG": 7, "UTG+1": 6, "MP": 5, "LJ": 4,
    "HJ": 3, "CO": 2, "BTN": 1, "SB": 1,
}

# Anchor points: position -> list of (effective_bb, shove_fraction).
# shove_fraction is the share of all 169 hands that should be open-shoved.
# Values interpolate linearly between anchors and clamp outside the range.
_ANCHORS = {
    "UTG":   [(2, 0.50), (4, 0.34), (7, 0.20), (10, 0.12), (15, 0.08), (20, 0.055), (25, 0.04)],
    "UTG+1": [(2, 0.55), (4, 0.38), (7, 0.23), (10, 0.14), (15, 0.09), (20, 0.065), (25, 0.05)],
    "MP":    [(2, 0.60), (4, 0.43), (7, 0.27), (10, 0.16), (15, 0.11), (20, 0.08), (25, 0.06)],
    "LJ":    [(2, 0.66), (4, 0.48), (7, 0.31), (10, 0.19), (15, 0.13), (20, 0.095), (25, 0.07)],
    "HJ":    [(2, 0.74), (4, 0.55), (7, 0.37), (10, 0.23), (15, 0.16), (20, 0.115), (25, 0.085)],
    "CO":    [(2, 0.82), (4, 0.62), (7, 0.45), (10, 0.29), (15, 0.20), (20, 0.15), (25, 0.11)],
    "BTN":   [(2, 0.92), (4, 0.75), (7, 0.57), (10, 0.40), (15, 0.29), (20, 0.22), (25, 0.16)],
    "SB":    [(2, 0.97), (4, 0.88), (7, 0.72), (10, 0.54), (15, 0.42), (20, 0.33), (25, 0.25)],
}


def shove_fraction(position, bb):
    """Fraction (0..1) of all hands to open-shove from `position` at `bb`."""
    anchors = _ANCHORS[position]
    if bb <= anchors[0][0]:
        return anchors[0][1]
    if bb >= anchors[-1][0]:
        return anchors[-1][1]
    for (b0, f0), (b1, f1) in zip(anchors, anchors[1:]):
        if b0 <= bb <= b1:
            t = (bb - b0) / (b1 - b0)
            return f0 + t * (f1 - f0)
    return anchors[-1][1]


def decide(hand, position, bb):
    """
    Return a dict describing the open-shove decision:

        {
          "action": "SHOVE" | "FOLD",
          "hand_pct": float,     # hand strength as top-fraction
          "range_pct": float,    # shove-range width as fraction
          "margin": float,       # range_pct - hand_pct (>0 => shove, by how much)
        }
    """
    hand_pct = cards.percentile(hand)
    range_pct = shove_fraction(position, bb)
    margin = range_pct - hand_pct
    return {
        "action": "SHOVE" if margin >= 0 else "FOLD",
        "hand_pct": hand_pct,
        "range_pct": range_pct,
        "margin": margin,
    }


def explain(hand, position, bb, info=None):
    """Human-readable reasoning for a push/fold decision."""
    info = info or decide(hand, position, bb)
    behind = PLAYERS_BEHIND[position]
    verdict = info["action"]
    return (
        f"{hand} from {position} with {bb}bb effective.\n"
        f"  Hand strength : ~top {info['hand_pct']*100:.0f}% of all hands.\n"
        f"  Shove range   : ~top {info['range_pct']*100:.0f}% "
        f"(from {position}, {behind} player(s) left to act, {bb}bb).\n"
        f"  Verdict       : {verdict} "
        f"({'inside' if info['margin'] >= 0 else 'outside'} the range "
        f"by {abs(info['margin'])*100:.0f}%).\n"
        f"  Key idea      : later position + shorter stack = shove wider. "
        f"Fewer players behind means less chance someone wakes up with a "
        f"real hand, so you can risk it with weaker holdings."
    )


def example_range(position, bb, n=14):
    """Return the strongest `n` hands inside the shove range, for display."""
    frac = shove_fraction(position, bb)
    inside = [h for h in cards.ranked_hands() if cards.percentile(h) <= frac]
    return inside[:n]


def render_chart(bb_values=(20, 15, 10, 6, 4, 2)):
    """
    A reference grid: for each position and stack depth, the approximate
    % of all hands you should open-shove. Read it as 'shove this fraction
    of your strongest hands'.
    """
    header = "Open-shove % of hands (folded to you)\n"
    header += "stack:".ljust(8) + "".join(f"{b:>6}bb" for b in bb_values) + "\n"
    rows = []
    for pos in POSITIONS:
        cells = "".join(f"{shove_fraction(pos, b)*100:>6.0f}%" for b in bb_values)
        rows.append(f"{pos:<8}{cells}")
    legend = ("\nExample: BTN at 10bb ~ top 40%; UTG at 10bb ~ top 12%. "
              "Wider late, wider when shorter.")
    return header + "\n".join(rows) + "\n" + legend
