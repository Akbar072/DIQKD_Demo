"""The N-party game, its classical limit and the best quantum angles.

Game G_k: every party gets a private bit x_i and outputs a bit y_i.
They win if  y_1 xor ... xor y_N  equals  f(x),  where f(x) = 1 exactly when
at least k of the inputs are 1.  (k = 2 and k = 3 are the games G1 and G2.)
"""
import itertools
from math import comb
import numpy as np
from scipy.optimize import minimize


def f_thr(w, k):
    """f for an input that has w ones."""
    return 1 if w >= k else 0


# ---------------------------------------------------------------- classical limit
def classical_brute(N, k):
    """Best win probability of a classical team, by trying every strategy.
    A classical party can only do one of four things: always 0, always 1,
    copy its input, or flip its input. Shared randomness cannot beat the best
    fixed strategy, so checking these 4^N strategies is enough. Fine up to N = 7."""
    rules = np.array([[0, 0], [1, 1], [0, 1], [1, 0]])   # output for x = 0 and for x = 1
    xs = np.array(list(itertools.product([0, 1], repeat=N)))
    f = np.array([f_thr(x.sum(), k) for x in xs])
    best = 0
    for strategy in itertools.product(range(4), repeat=N):
        parity = np.zeros(len(xs), int)
        for i, r in enumerate(strategy):
            parity ^= rules[r][xs[:, i]]
        best = max(best, np.mean(parity == f))
    return best


def classical_count(N, k):
    """Same number as classical_brute, but by counting (works for large N).
    Say m parties copy or flip their input and the rest answer a constant.
    Then the output parity is c + (number of ones among the m parties), where c
    is a constant we may choose as 0 or 1. We count the inputs this wins on."""
    best = 0
    for m in range(N + 1):
        for c in (0, 1):
            wins = 0
            for a in range(m + 1):              # ones among the m copy/flip parties
                for b in range(N - m + 1):      # ones among the other parties
                    if (c + a) % 2 == f_thr(a + b, k):
                        wins += comb(m, a) * comb(N - m, b)
            best = max(best, wins / 2 ** N)
    return best


# ---------------------------------------------------------------- quantum value
def sym_value(alpha, delta, N, k):
    """Win probability when every party measures at angle alpha for input 0 and
    alpha + delta for input 1. For the GHZ state the correlation of the outputs
    depends only on the sum of all angles, which is N*alpha + w*delta when w
    parties got a 1. Averaging over all inputs gives this formula."""
    total = 0.0
    for w in range(N + 1):
        total += comb(N, w) * (-1) ** f_thr(w, k) * np.cos(N * alpha + w * delta)
    return 0.5 + total / 2 ** (N + 1)


def sym_optimum(N, k):
    """Best (win probability, alpha, delta). The search starts from a 9x9 grid of
    angles and runs Nelder-Mead from each start; the best result is kept."""
    best = (-1.0, 0.0, 0.0)
    for a0 in np.linspace(0, 2 * np.pi, 9, endpoint=False):
        for d0 in np.linspace(0, 2 * np.pi, 9, endpoint=False):
            r = minimize(lambda v: -sym_value(v[0], v[1], N, k), [a0, d0],
                         method="Nelder-Mead", options={"xatol": 1e-9, "fatol": 1e-12})
            if -r.fun > best[0] + 1e-12:
                best = (-r.fun, r.x[0] % (2 * np.pi), r.x[1] % (2 * np.pi))
    return best
