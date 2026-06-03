"""
poker_trainer
=============

An adaptive Texas Hold'em training quiz, tuned for a specific live format:

    * 8 players, single table (8-max)
    * Winner-take-all payout (only 1st place gets paid)
    * Everyone starts with $200, with one optional re-buy
    * Blinds escalate over time, starting tiny (~$2 a hand) and reaching
      ~$100 a hand late -- so effective stacks get very SHORT.

Because stacks get short, the highest-ROI skill in this format is
push/fold (open-shove or fold) decision making. That is the core of the
trainer, supported by pot-odds, equity, ICM / winner-take-all, and
preflop range modules.

Run it with:

    python -m poker_trainer

Everything here is pure standard library so it runs anywhere Python 3.8+
is installed.
"""

__version__ = "1.0.0"
