from collections import Counter, defaultdict
from hashlib import sha256
from math import sqrt

PARTITIONS = ("train", "validation", "test")
FRACTIONS = (.8, .1, .1)


def features(row):
    return ["records", "language:" + row["language"], "category:" + row["category"],
            *[f"label:{label}" for label in (row["labels"] or [])]]


def propose_split(rows, seed="amendlens-refined-v1"):
    """Deterministic whole-family greedy balancing with a final local improvement pass."""
    by_family = defaultdict(list)
    for row in rows:
        by_family[row["scenario_family_id"]].append(row)
    vector = {family: Counter(feature for row in members for feature in features(row))
              for family, members in by_family.items()}
    total = sum(vector.values(), Counter())
    goals = [{key: count * fraction for key, count in total.items()} for fraction in FRACTIONS]
    weights = {key: (12 if key == "records" else 1) / total[key] for key in total}
    counts = [Counter() for _ in PARTITIONS]
    assignment = {}
    def delta(bucket, change):
        return sum(weights[key] * (2 * (counts[bucket][key] - goals[bucket][key]) * amount + amount**2)
                   for key, amount in change.items())
    def priority(family):
        change = vector[family]
        rarity = sum(amount / sqrt(total[key]) for key, amount in change.items() if key != "records")
        tie = sha256(f"{seed}:{family}".encode()).hexdigest()
        return (-len(by_family[family]), -rarity, tie)
    order = sorted(by_family, key=priority)
    for family in order:
        change = vector[family]
        bucket = min(range(3), key=lambda i: (delta(i, change), i))
        counts[bucket].update(change)
        assignment[family] = bucket
    for _ in range(12):
        moved = False
        for family in order:
            original = assignment[family]
            change = vector[family]
            negative = {k: -v for k, v in change.items()}
            destination = min(range(3), key=lambda i: (delta(i, change), i))
            if destination != original and delta(original, negative) + delta(destination, change) < -1e-9:
                counts[original].update(negative)
                counts[destination].update(change)
                assignment[family] = destination
                moved = True
        if not moved:
            break
    return {partition: [row for row in rows if assignment[row["scenario_family_id"]] == i]
            for i, partition in enumerate(PARTITIONS)}
