"""
lessons.py -- the teaching content.

Short, focused lessons written specifically for an 8-max, winner-take-all
single table where stacks get short. Read in order, or jump around. The
quiz reinforces all of this.
"""

import textwrap

LESSONS = [
    (
        "1. Why this format is all about short stacks",
        """
        Your game has three features that, together, make SHORT-STACK play
        the single most important skill:

          * Blinds climb from ~$2 to ~$100 a hand while stacks start at
            only $200. Late on, a full starting stack is just ~2 big
            blinds. Most of the tournament is played 25bb-deep or less.
          * Winner-take-all: only first place is paid. There is no prize
            for limping into the money, so survival has value ONLY as a
            path to winning everything.
          * 8 players at one table: hands fold to you often, giving you
            many "first in" steal/shove opportunities.

        Conclusion: the player who has the cleanest push/fold game and who
        steals blinds relentlessly when short will win this format far more
        than the player with fancy post-flop moves.
        """,
    ),
    (
        "2. Think in big blinds, not dollars",
        """
        Chips only matter relative to the blinds. $200 is a mountain at
        $1/$2 (100bb) and a pebble at $50/$100 (2bb). Before every
        decision, divide your stack by the big blind:

            effective bb = your stack / big blind

        Memorize the zones:

            40bb+    Deep        -> normal poker, avoid flips
            25-40bb  Comfortable -> raise/fold, pick spots
            15-25bb  Shortish    -> open-shoving enters the mix
            8-15bb   Push/Fold   -> shove or fold when first in
            4-8bb    Critical    -> shove any reasonable hand first-in
            <4bb     Desperation -> any-two from late position

        "Effective" stack = the SMALLER of your stack and your opponent's,
        because that is the most that can actually go in.
        """,
    ),
    (
        "3. The push/fold engine",
        """
        When it folds to you and you are short, do NOT min-raise and then
        fold to a re-shove -- that bleeds chips. Choose: shove all-in, or
        fold. Open-shoving wins the pot uncontested a lot, and when called
        you often still have decent equity.

        Two levers widen or narrow your shoving range:

          * POSITION: the later you are (fewer players left to act), the
            wider you shove. From the button or small blind you can shove
            an enormous range; from under-the-gun you need a real hand.
          * STACK DEPTH: the shorter you are, the wider you shove, because
            (a) the blinds are worth more relative to your stack and (b)
            you have less fold equity to waste by waiting.

        The trainer's push/fold drill makes this automatic. Aim to "feel"
        the threshold: e.g. at 10bb the button open-shoves ~top 40% of
        hands, UTG only ~top 12%.
        """,
    ),
    (
        "4. Winner-take-all changes the math (ICM)",
        """
        In most tournaments, laddering up the pay scale means survival has
        real cash value, so you fold some chip-EV-positive spots to avoid
        busting (this is "ICM pressure"). YOUR format is winner-take-all,
        so:

          * There is NO ladder. Second place pays the same as eighth:
            nothing. So you should play much closer to maximizing chip-EV
            -- take the marginally profitable gambles others fold.
          * Do not fold a clearly +chip-EV shove just to "stay alive."
            Staying alive at 3bb with no fold equity is barely better than
            busting; doubling up is everything.
          * The flip side: don't punt. +chip-EV means the math favors you.
            A coin flip for a huge pot when you could wait for a better
            spot is still often a pass while you have fold equity.

        Bottom line: be the player willing to get it in good and gamble for
        the chip lead, because only the chip leader's seat pays.
        """,
    ),
    (
        "5. Using the re-buy correctly",
        """
        You get one optional re-buy. That changes early strategy:

          * While the re-buy is available, you have a safety net, so you
            can take slightly thinner +EV gambles early to build a stack --
            busting just means re-loading.
          * Always take the re-buy if it is +EV to be in the tournament at
            all and you are short; a fresh $200 of fold equity is worth
            more than the same chips deep, because you can pressure people.
          * Once the re-buy period ends, the safety net is gone. Tighten
            up slightly: now busting means you are OUT, and out means a
            zero finish in a winner-take-all event.
        """,
    ),
    (
        "6. Stealing and re-stealing blinds",
        """
        With 8 players and escalating blinds, blind theft is free money.

          * When folded to you in late position with a comfortable stack,
            raise to ~2-2.3bb to steal. You don't need a hand; you need
            fold equity.
          * When YOU are short and someone opens, look for re-shove spots.
            A re-shove over a wide late-position raiser doesn't need a
            premium -- it needs enough fold equity plus equity-when-called.
          * Defend your big blind selectively: getting a price to call is
            nice, but out of position with a short stack, flatting is
            often worse than shoving or folding.

        Stealing keeps your stack ahead of the blinds so you never get
        ground into the desperation zone.
        """,
    ),
    (
        "7. Pot odds and equity, fast",
        """
        When facing a bet you are not all-in on, ask: what equity do I need
        to call profitably?

            break-even equity = call_amount / (pot_after_my_call)
                              = B / (P + 2B)
            where P = pot before opponent's bet, B = the bet you must call.

        Estimate your equity with the rule of 2 and 4:

            * On the FLOP (two cards to come): equity% ~ outs x 4
            * On the TURN (one card to come):  equity% ~ outs x 2

        Common outs: flush draw = 9, open-ended straight = 8, gutshot = 4,
        two overcards = 6, flush + open-ender = 15.

        If your equity beats the break-even number, the call is profitable.
        Short-stacked, though, prefer shoving your draws (fold equity)
        rather than calling and missing.
        """,
    ),
]


def render_lesson(index):
    title, body = LESSONS[index]
    line = "=" * len(title)
    return f"\n{title}\n{line}\n{textwrap.dedent(body).strip()}\n"


def render_all():
    return "\n".join(render_lesson(i) for i in range(len(LESSONS)))
