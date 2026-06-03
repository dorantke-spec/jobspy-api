# jobspy-api

## Hold'em Tournament Trainer

This repo also ships an adaptive Texas Hold'em training quiz tuned for an
8-max, winner-take-all, short-stacked tournament (escalating blinds, $200
start with a re-buy). It's a self-contained, dependency-free package:

```bash
python -m poker_trainer        # interactive menu
python -m poker_trainer drill  # push/fold rapid fire
```

See [`poker_trainer/README.md`](poker_trainer/README.md) for full details.