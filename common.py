"""Small helpers shared by the demo steps."""
import math
import numpy as np
from games import classical_brute, classical_count, sym_optimum

# threshold k of the game used for each N (for N = 4 both k = 2 and k = 3 give the same gap)
DEFAULT_K = {3: 2, 4: 3, 5: 3}


def best_k(N):
    """The threshold k with the largest gap between quantum and classical value."""
    if N in DEFAULT_K:
        return DEFAULT_K[N]
    best = None
    for k in range(2, N + 1):
        cl = classical_brute(N, k) if N <= 6 else classical_count(N, k)
        q = sym_optimum(N, k)[0]
        if best is None or q - cl > best[0] + 1e-9:
            best = (q - cl, k)
    return best[1]


def strategy(N, k=None):
    """Everything needed to play the game for N parties:
    returns dict(k, alpha_deg, delta_deg, quantum, classical)."""
    k = k or best_k(N)
    cl = classical_brute(N, k) if N <= 6 else classical_count(N, k)
    q, a, d = sym_optimum(N, k)
    return dict(N=N, k=k, alpha_deg=float(np.degrees(a)), delta_deg=float(np.degrees(d)), quantum=float(q), classical=float(cl))


def angles_text(s):
    return f"input 0 -> {s['alpha_deg'] % 360:.2f} deg,   input 1 -> {(s['alpha_deg'] + s['delta_deg']) % 360:.2f} deg"
