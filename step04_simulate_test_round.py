"""STEP 4: run the test circuit on the Qiskit Aer simulator and compare with the formula.
    python step04_simulate_test_round.py --n 4 --shots 4000
"""
import argparse, itertools
import numpy as np
from qiskit_aer import AerSimulator
from games import f_thr
from circuits import game_circuit, run
from common import strategy

ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=4); ap.add_argument("--shots", type=int, default=4000)
a = ap.parse_args(); N = a.n
s = strategy(N); sim = AerSimulator()
print(f"N = {N}, game k = {s['k']}, {a.shots} shots per input, simulator: Qiskit Aer (no noise)\n")
print(" input   win rate")
won = tot = 0
for x in itertools.product([0, 1], repeat=N):
    counts = run(game_circuit(x, np.radians(s["alpha_deg"]), np.radians(s["delta_deg"]), N), sim, a.shots)
    w = sum(c for bits, c in counts.items() if bits.count("1") % 2 == f_thr(sum(x), s["k"]))
    print(" ", "".join(map(str, x)), "  ", f"{w / a.shots:.4f}")
    won += w; tot += a.shots
print(f"\nAverage win rate (circuit):  {won / tot:.4f}")
print(f"Formula:                     {s['quantum']:.4f}")
print(f"Best classical team:         {s['classical']:.4f}")
