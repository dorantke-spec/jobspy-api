"""
Command-line entry point.

    python -m poker_trainer            # interactive menu
    python -m poker_trainer quiz       # jump straight into an adaptive quiz
    python -m poker_trainer drill      # push/fold-only rapid drill
    python -m poker_trainer lessons    # print the strategy lessons
    python -m poker_trainer chart      # print the push/fold reference chart
    python -m poker_trainer stats      # show saved progress
    python -m poker_trainer --selftest # non-interactive smoke test
"""

import sys

from . import engine, lessons, pushfold
from . import profile as profile_mod


def _ask_count(prompt, default):
    try:
        raw = input(f"{prompt} [{default}]: ").strip()
        return int(raw) if raw else default
    except (ValueError, EOFError):
        return default


def run_quiz(focus=None):
    n = _ask_count("How many questions?", 12)
    trainer = engine.Trainer(focus=focus)
    trainer.run(num_questions=n)


def run_drill():
    n = _ask_count("How many push/fold spots?", 15)
    trainer = engine.Trainer()
    trainer.forced_category = "push_fold"
    trainer.run(num_questions=n)


def show_lessons():
    print(lessons.render_all())


def show_chart():
    print(pushfold.render_chart())
    print("\nThe quiz drills you on reading spots against this model.")


def show_stats():
    trainer = engine.Trainer()
    print(trainer.summary())


def menu():
    actions = {
        "1": ("Adaptive quiz (mixed, push/fold heavy)", run_quiz),
        "2": ("Push/fold drill (rapid fire)", run_drill),
        "3": ("Read the strategy lessons", show_lessons),
        "4": ("Push/fold reference chart", show_chart),
        "5": ("View my progress / stats", show_stats),
        "6": ("Quit", None),
    }
    while True:
        print("\n" + "=" * 50)
        print("  HOLD'EM TOURNAMENT TRAINER")
        print("  8-max | winner-take-all | short stacks")
        print("=" * 50)
        for key, (label, _) in actions.items():
            print(f"  {key}. {label}")
        choice = input("Choose: ").strip()
        if choice == "6" or choice.lower() in ("q", "quit", "exit"):
            print("Good luck at the tables. Shove with conviction. ♠")
            return
        action = actions.get(choice)
        if action and action[1]:
            action[1]()
        else:
            print("Pick a number from the menu.")


def selftest():
    """Drive the engine with scripted answers -- no human input needed."""
    import random

    answers = iter([])
    rng = random.Random(7)

    def ask(_prompt):
        # Always answer 's' so we exercise the full path deterministically.
        return "s"

    out = []
    trainer = engine.Trainer(
        profile=profile_mod.default_profile(),
        rng=rng, ask_fn=ask, out_fn=lambda *a: out.append(" ".join(map(str, a))),
    )
    answered, correct = trainer.run(num_questions=25, save=False)
    assert answered == 25, answered
    # Exercise every generator directly too.
    from . import questions
    for cat in questions.CATEGORIES:
        for d in range(1, 6):
            q = questions.generate(cat, rng, d)
            assert q.prompt and q.explanation, cat
            q.is_correct("s")
    # Chart + lessons render.
    assert "Open-shove" in pushfold.render_chart()
    assert lessons.render_all()
    print(f"selftest OK: ran {answered} questions, {correct} 'shove' answers "
          f"correct; all generators and renders work.")


def main(argv):
    if "--selftest" in argv:
        selftest()
        return
    cmd = argv[1] if len(argv) > 1 else None
    dispatch = {
        "quiz": run_quiz, "drill": run_drill, "lessons": show_lessons,
        "chart": show_chart, "stats": show_stats,
    }
    if cmd in dispatch:
        dispatch[cmd]()
    else:
        menu()


if __name__ == "__main__":
    main(sys.argv)
