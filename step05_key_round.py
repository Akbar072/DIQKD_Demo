"""STEP 5: key rounds. All parties measure in Z and should get the same bit.
    python step05_key_round.py --n 4 --rounds 2000 --p 0
p is the noise strength of the simulated devices (0 = ideal).
"""
import argparse
import numpy as np
from qiskit_aer import AerSimulator
from circuits import key_circuit, bits, noise_model, run

ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=4); ap.add_argument("--rounds", type=int, default=2000)
ap.add_argument("--p", type=float, default=0.0); a = ap.parse_args(); N = a.n
be = AerSimulator(noise_model=noise_model(a.p)) if a.p else AerSimulator()
counts = run(key_circuit(N), be, a.rounds)
K = np.array([[int(c) for c in bits(s)] for s, n in counts.items() for _ in range(n)])
K = K[np.random.default_rng(1).permutation(len(K))]
print(f"N = {N}, noise p = {a.p}, {a.rounds} key rounds\n")
print("first 10 rounds (one column per party):")
print("round  " + "  ".join(f"P{i + 1}" for i in range(N)))
for r in range(10):
    print(f"{r + 1:>5}  " + "  ".join(f" {b}" for b in K[r]))
print(f"\nrounds where all {N} parties agree: {np.mean(np.all(K == K[:, :1], axis=1)) * 100:.2f}%")
print("fraction of ones in party 1's bits:  ", round(K[:, 0].mean(), 3), "(should be about 0.5)")
print("QBER (average mismatch with party 1):", f"{np.mean(K[:, 1:] != K[:, :1]) * 100:.2f}%")
