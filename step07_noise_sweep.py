"""STEP 7: what noise does to the win rate, the QBER and the final key.
    python step07_noise_sweep.py --n 4
Saves step07_noise.png.
"""
import argparse
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import strategy
from protocol import full_run

ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=4); ap.add_argument("--rounds", type=int, default=24000)
a = ap.parse_args(); N = a.n
s = strategy(N); rng = np.random.default_rng(2026); ps = [0, 0.005, 0.01, 0.02, 0.03, 0.05]; rows = []
print(f"N = {N}, abort limit {(s['classical'] + s['quantum']) / 2:.4f}, classical limit {s['classical']:.4f}\n")
print("   p     win rate   QBER    final key (bits)   decision")
for p in ps:
    r = full_run(N, s["k"], (s["k"], s["alpha_deg"], s["delta_deg"]), s["classical"], s["quantum"], a.rounds, 0.5, p, rng); rows.append(r)
    print(f"{p:6.3f}   {r['win']:.4f}   {r['Qhat'] * 100:5.2f}%   {r['final_total']:>8}          {'accept' if r['accepted'] else 'abort'}")
fig, ax = plt.subplots(1, 3, figsize=(11, 3))
for a_, key, sc, yl in zip(ax, ["win", "Qhat", "final_total"], [1, 100, 1], ["win rate", "QBER (%)", "final key (bits)"]):
    a_.plot(ps, [sc * r[key] for r in rows], "o-", color="#2E6B12"); a_.set_xlabel("noise strength p"); a_.set_ylabel(yl)
ax[0].axhline(s["classical"], color="#B5651D", ls="--"); ax[0].axhline((s["classical"] + s["quantum"]) / 2, color="gray", ls=":")
plt.tight_layout(); plt.savefig("step07_noise.png", dpi=150); print("\nsaved step07_noise.png")
