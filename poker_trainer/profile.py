"""
profile.py -- persistent player profile and skill tracking.

Stores per-category stats and an adaptive skill rating (1.0 .. 5.0) in a
small JSON file under the user's home directory, so the trainer remembers
your strengths and weaknesses between sessions.
"""

import json
import os

PROFILE_DIR = os.path.expanduser("~/.poker_trainer")
PROFILE_PATH = os.path.join(PROFILE_DIR, "profile.json")

CATEGORIES = ["push_fold", "pot_odds", "equity_outs", "icm", "ranges", "zones"]


def _blank_category():
    return {"seen": 0, "correct": 0, "skill": 2.0, "streak": 0}


def default_profile():
    return {
        "version": 1,
        "total_seen": 0,
        "total_correct": 0,
        "categories": {c: _blank_category() for c in CATEGORIES},
    }


def load():
    try:
        with open(PROFILE_PATH, "r") as f:
            data = json.load(f)
    except (FileNotFoundError, ValueError):
        return default_profile()
    # Make sure every known category exists (forward compatibility).
    data.setdefault("categories", {})
    for c in CATEGORIES:
        data["categories"].setdefault(c, _blank_category())
    data.setdefault("total_seen", 0)
    data.setdefault("total_correct", 0)
    return data


def save(profile):
    os.makedirs(PROFILE_DIR, exist_ok=True)
    tmp = PROFILE_PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(profile, f, indent=2)
    os.replace(tmp, PROFILE_PATH)


def accuracy(cat_stats):
    if cat_stats["seen"] == 0:
        return 0.5            # neutral prior for unseen categories
    return cat_stats["correct"] / cat_stats["seen"]


def record(profile, category, difficulty, correct):
    """Update stats and the adaptive skill rating for one answered question."""
    cat = profile["categories"][category]
    cat["seen"] += 1
    profile["total_seen"] += 1
    if correct:
        cat["correct"] += 1
        profile["total_correct"] += 1
        cat["streak"] = max(1, cat["streak"] + 1)
        # Climb faster when you nail questions above your current level.
        cat["skill"] = min(5.0, cat["skill"] + 0.25 + 0.10 * max(0, difficulty - cat["skill"]))
    else:
        cat["streak"] = min(-1, cat["streak"] - 1)
        cat["skill"] = max(1.0, cat["skill"] - 0.5)
    return cat["skill"]
