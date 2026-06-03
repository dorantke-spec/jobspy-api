# Hold'em Tournament Trainer

An adaptive Texas Hold'em quiz that trains you for **your** specific live
format and adjusts difficulty based on how you answer.

## Your format (what this is tuned for)

- **8 players**, single table.
- **Winner-take-all** — only 1st place gets paid.
- Everyone starts with **$200**, with **one optional re-buy**.
- Blinds **escalate over time**, from ~$2 a hand up to ~$100 a hand.

Because the blinds climb so high relative to the stacks, most of the
tournament is played **short** (25 big blinds or fewer). That makes
**push/fold** (open-shove or fold) the single highest-ROI skill, so it's
the core of the trainer — but it also covers pot odds, equity/outs,
winner-take-all ICM, stack zones, and preflop ranges.

## Run it

No dependencies — pure Python 3.8+ standard library.

```bash
# from the repo root
python -m poker_trainer            # interactive menu
python -m poker_trainer quiz       # adaptive mixed quiz (push/fold heavy)
python -m poker_trainer drill      # push/fold-only rapid drill
python -m poker_trainer lessons    # read the strategy lessons
python -m poker_trainer chart      # push/fold reference chart
python -m poker_trainer stats      # your saved progress
```

## How the adaptivity works

- Every answer updates a per-category **skill rating (1–5)** stored in
  `~/.poker_trainer/profile.json`, so it remembers you between sessions.
- The engine **picks harder questions** as your rating climbs (and easier
  ones if you slip), targeting the edge of your ability.
- It **feeds you more of your weak spots**: categories where your accuracy
  is low get asked more often, and push/fold is weighted up because it
  matters most in this format.

## What it teaches

| Module | What you drill |
|---|---|
| **push_fold** | Shove-or-fold by position and stack depth — the core skill |
| **zones** | Reading your stack in big blinds and what it lets you do |
| **icm** | Why winner-take-all means you gamble more, not less |
| **ranges** | Position-based opening / re-shoving discipline |
| **pot_odds** | Break-even equity and when a call is profitable |
| **equity_outs** | Counting outs and the rule of 2 & 4 |

## A note on accuracy

The push/fold ranges approximate Nash / ICM-unexploitable open-shoving for
8-max. The **shape and the trend** — wider in late position, wider as you
get shorter — are correct and are what you need to internalize. For
exact, solved numbers, pair this with a dedicated tool such as SnapShove
or HoldemResources. Use this trainer to build fast, correct instincts.

## Self-test

```bash
python -m poker_trainer --selftest
```

Runs the engine end-to-end with scripted answers and exercises every
question generator — handy for verifying changes.
