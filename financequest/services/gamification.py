"""FinanceQuest mascot progression and achievement rules."""


def average_growth(goals):
    if not goals:
        return 0

    ratios = [
        max(0, min(1, g["saved_cents"] / g["target_cents"]))
        if g["target_cents"] > 0 else 0
        for g in goals
    ]

    return int(sum(ratios) / len(ratios) * 100 + 0.5)


def growth_stage(progress):
    if progress >= 90:
        return 4
    if progress >= 55:
        return 3
    if progress >= 25:
        return 2
    return 1


def achievements(goals, xp):
    total = sum(g["saved_cents"] for g in goals)
    stage = growth_stage(average_growth(goals))

    return [
        {"name": "First steps", "unlocked": total > 0},
        {"name": "$500 saved", "unlocked": total >= 50000},
        {"name": "Budget beginner", "unlocked": xp >= 40},
        {
            "name": "Goal completed",
            "unlocked": any(
                g["saved_cents"] >= g["target_cents"]
                for g in goals
            )
        },
        {"name": "Growing strong", "unlocked": stage >= 3},
        {"name": "Savings champion", "unlocked": stage >= 4}
    ]
