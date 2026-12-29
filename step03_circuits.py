"""STEP 3: draw the circuits.
    python step03_circuits.py --n 4 --x 1011
Saves step03_test_round.png and step03_key_round.png.
"""
import argparse
import numpy as np
from circuits import game_circuit, key_circuit
from common import strategy, angles_text

ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=4); ap.add_argument("--x", default=None)
a = ap.parse_args(); N = a.n
x = [int(c) for c in (a.x or ("10" * N)[:N])]
s = strategy(N)
qc = game_circuit(x, np.radians(s["alpha_deg"]), np.radians(s["delta_deg"]), N)
print(f"TEST ROUND, N = {N}, inputs x = {x}")
print("GHZ state (H, then CNOT chain), then each party: Rz(-angle), H, measure.")
print("Angles:", angles_text(s), "\n")
print(qc.draw("text", fold=160))
qc.draw("mpl", filename="step03_test_round.png", fold=-1)
kc = key_circuit(N)
print("\nKEY ROUND: same GHZ state, everybody measures in Z, so all bits are equal.\n")
print(kc.draw("text", fold=160))
kc.draw("mpl", filename="step03_key_round.png")
print("\nsaved step03_test_round.png and step03_key_round.png")
