"""STEP 2: the measurement angles that give the best quantum win probability.
    python step02_best_angles.py --n 4
Saves step02_win_by_weight.png.
"""
import argparse
from math import comb
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from games import f_thr
from common import strategy, angles_text

ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=4); a = ap.parse_args(); N = a.n
s = strategy(N)
k, al, de = s["k"], np.radians(s["alpha_deg"]), np.radians(s["delta_deg"])
print(f"N = {N}, game with k = {k}")
print("Every party uses the same two angles:", angles_text(s))
print(f"Classical limit {s['classical']:.4f}   ->   quantum value {s['quantum']:.4f}   (gap {s['quantum'] - s['classical']:.4f})\n")
print("For the GHZ state the output parity is biased by cos(sum of all angles).")
print("If w parties got a 1 the angle sum is N*alpha + w*delta, and the win probability for that input is")
print("   1/2 * (1 + cos(sum))  if f = 0,    1/2 * (1 - cos(sum))  if f = 1\n")
print(" w   inputs   f   angle sum   win probability")
wins = []
for w in range(N + 1):
    total = N * al + w * de
    p = 0.5 * (1 + (-1) ** f_thr(w, k) * np.cos(total))
    wins.append(p)
    print(f" {w}   {comb(N, w):>4}     {f_thr(w, k)}   {np.degrees(total) % 360:8.2f}    {p:.4f}")
avg = sum(comb(N, w) * wins[w] for w in range(N + 1)) / 2 ** N
print(f"\nAverage over all {2 ** N} inputs: {avg:.4f}  (matches the quantum value above)")
plt.figure(figsize=(5, 3.2)); plt.bar(range(N + 1), wins, color="#54A021")
plt.axhline(s["classical"], color="#B5651D", ls="--", label="classical limit"); plt.ylim(0, 1.05)
plt.xlabel("number of parties with input 1"); plt.ylabel("win probability"); plt.legend(frameon=False)
plt.tight_layout(); plt.savefig("step02_win_by_weight.png", dpi=150); print("saved step02_win_by_weight.png")
