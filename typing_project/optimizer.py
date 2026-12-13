"""Gradient-descent keyboard layout optimizer.

Each key is assigned to a slot on a 3x10 grid. The discrete assignment is
relaxed to a doubly stochastic matrix P (key x slot) and optimized with
exponentiated gradient descent (mirror descent), re-projecting onto the
doubly stochastic set with Sinkhorn normalization after every step. The result
is rounded to a permutation and polished with pairwise swaps.

Cost = sum_ij W_ij * D(slot(i), slot(j)) + sum_i f_i * E(slot(i))
where W is the (symmetric) digram frequency, D is the travel/same-finger cost
between slots, f is the monogram frequency and E is the per-slot effort.
"""
import argparse
import json
from pathlib import Path

import numpy as np

ROWS, COLS = 3, 10
KEYS = list("abcdefghijklmnopqrstuvwxyz,./;")
# Relative reach effort per column (pinky edges and inner index stretch cost more).
COLUMN_EFFORT = np.array([1.0, 0.6, 0.3, 0.1, 0.5, 0.5, 0.1, 0.3, 0.6, 1.0])
ROW_EFFORT = np.array([1.0, 0.0, 1.5])
SAME_FINGER_PENALTY = 2.0
ALTERNATION_COST = 0.1
# Weight of per-key effort versus digram travel; keeps frequent keys on the home row.
MONO_WEIGHT = 3.0


def slot_positions() -> np.ndarray:
    return np.array([(r, c) for r in range(ROWS) for c in range(COLS)], dtype=float)


# Index fingers cover two columns each; the rest cover one.
FINGER_OF_COL = [0, 1, 2, 3, 3, 6, 6, 7, 8, 9]


def distance_matrix() -> np.ndarray:
    """Cost of typing two keys in succession.

    Alternating hands is nearly free (the hands move in parallel, so f then j
    is easy). Same-hand pairs cost the finger travel, plus a penalty when one
    finger must hit both keys, so r then t is expensive.
    """
    pos = slot_positions()
    n = len(pos)
    dist = np.zeros((n, n))
    for a in range(n):
        for b in range(n):
            if a == b:
                continue
            col_a, col_b = int(pos[a, 1]), int(pos[b, 1])
            if (col_a < 5) != (col_b < 5):
                dist[a, b] = ALTERNATION_COST
                continue
            dist[a, b] = np.hypot(*(pos[a] - pos[b]))
            if FINGER_OF_COL[col_a] == FINGER_OF_COL[col_b]:
                dist[a, b] += SAME_FINGER_PENALTY
    return dist


def effort_vector() -> np.ndarray:
    pos = slot_positions().astype(int)
    return np.array([ROW_EFFORT[r] + COLUMN_EFFORT[c] for r, c in pos])


def load_frequencies(path: Path) -> tuple[np.ndarray, np.ndarray]:
    data = json.loads(path.read_text(encoding="utf-8"))
    index = {k: i for i, k in enumerate(KEYS)}
    mono = np.zeros(len(KEYS))
    weights = np.zeros((len(KEYS), len(KEYS)))
    for key, count in data["monogram"].items():
        if key in index:
            mono[index[key]] += count
    for pair, count in data["digram"].items():
        if len(pair) == 2 and pair[0] in index and pair[1] in index and pair[0] != pair[1]:
            i, j = index[pair[0]], index[pair[1]]
            weights[i, j] += count
            weights[j, i] += count
    total = mono.sum()
    if total > 0:
        mono /= total
        weights /= max(weights.sum(), 1.0)
    return mono, weights


def cost(assign: np.ndarray, mono, weights, dist, effort) -> float:
    """Exact cost of a permutation (assign[key] = slot)."""
    d = dist[np.ix_(assign, assign)]
    return float((weights * d).sum() / 2 + MONO_WEIGHT * mono @ effort[assign])


def sinkhorn(m: np.ndarray, iters: int = 30) -> np.ndarray:
    for _ in range(iters):
        m = m / m.sum(axis=1, keepdims=True)
        m = m / m.sum(axis=0, keepdims=True)
    return m


def relaxed_cost_grad(p, mono, weights, dist, effort):
    wp = weights @ p @ dist
    value = (p * wp).sum() / 2 + MONO_WEIGHT * mono @ (p @ effort)
    grad = wp + MONO_WEIGHT * np.outer(mono, effort)
    return value, grad


def round_assignment(p: np.ndarray) -> np.ndarray:
    n = p.shape[0]
    assign = np.full(n, -1)
    taken = np.zeros(n, dtype=bool)
    order = np.dstack(np.unravel_index(np.argsort(-p, axis=None), p.shape))[0]
    for key, slot in order:
        if assign[key] < 0 and not taken[slot]:
            assign[key] = slot
            taken[slot] = True
    return assign


def polish(assign, mono, weights, dist, effort) -> np.ndarray:
    assign = assign.copy()
    best = cost(assign, mono, weights, dist, effort)
    improved = True
    while improved:
        improved = False
        for i in range(len(assign)):
            for j in range(i + 1, len(assign)):
                assign[i], assign[j] = assign[j], assign[i]
                value = cost(assign, mono, weights, dist, effort)
                if value < best - 1e-12:
                    best, improved = value, True
                else:
                    assign[i], assign[j] = assign[j], assign[i]
    return assign


def optimize(mono, weights, steps=400, restarts=10, lr=0.5, seed=0):
    """Return (assign, cost, history) for the best of several restarts."""
    rng = np.random.default_rng(seed)
    dist, effort = distance_matrix(), effort_vector()
    n = len(KEYS)
    scale = max(np.abs(relaxed_cost_grad(np.full((n, n), 1 / n), mono, weights, dist, effort)[1]).max(), 1e-12)
    best_assign, best_cost, best_history = None, np.inf, []
    for _ in range(restarts):
        p = sinkhorn(np.full((n, n), 1 / n) * np.exp(0.1 * rng.standard_normal((n, n))))
        history = []
        for step in range(steps):
            value, grad = relaxed_cost_grad(p, mono, weights, dist, effort)
            history.append(value)
            # Growing step size sharpens P toward a permutation.
            eta = lr * (1 + 20 * step / steps) / scale
            p = sinkhorn(p * np.exp(-eta * (grad - grad.mean())))
        assign = polish(round_assignment(p), mono, weights, dist, effort)
        value = cost(assign, mono, weights, dist, effort)
        if value < best_cost:
            best_assign, best_cost, best_history = assign, value, history
    return best_assign, best_cost, best_history


def format_layout(assign: np.ndarray) -> str:
    grid = [["?"] * COLS for _ in range(ROWS)]
    for key, slot in zip(KEYS, assign):
        grid[slot // COLS][slot % COLS] = key
    return "\n".join(" ".join(row[:5]) + "   " + " ".join(row[5:]) for row in grid)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    root = Path(__file__).resolve().parents[1]
    parser.add_argument("--data", type=Path, default=root / "data" / "generated" / "data.json")
    parser.add_argument("--steps", type=int, default=400)
    parser.add_argument("--restarts", type=int, default=10)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    mono, weights = load_frequencies(args.data)
    dist, effort = distance_matrix(), effort_vector()
    qwerty = np.array([
        slot for key in KEYS for slot in [
            next(i for i, k in enumerate("qwertyuiopasdfghjkl;zxcvbnm,./") if k == key)
        ]
    ])
    assign, value, _ = optimize(mono, weights, args.steps, args.restarts, seed=args.seed)
    print(f"QWERTY cost:    {cost(qwerty, mono, weights, dist, effort):.5f}")
    print(f"Optimized cost: {value:.5f}\n")
    print(format_layout(assign))


if __name__ == "__main__":
    main()
