"""STEP 6: the complete protocol on the simulator, with the key at the end.
    python step06_full_protocol.py --n 4 --rounds 24000 --p 0
"""
import argparse
import numpy as np
from common import strategy
from protocol import full_run

ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=4); ap.add_argument("--rounds", type=int, default=24000)
ap.add_argument("--p", type=float, default=0.0); ap.add_argument("--q", type=float, default=0.5); a = ap.parse_args(); N = a.n
s = strategy(N)
r = full_run(N, s["k"], (s["k"], s["alpha_deg"], s["delta_deg"]), s["classical"], s["quantum"], a.rounds, a.q, a.p, np.random.default_rng(2026))
print(f"N = {N}, noise p = {a.p}, {a.rounds} rounds, probability of a key round = {a.q}\n")
print("1. ROUNDS     ", r["key_rounds"], "key rounds,", r["tests"], "test rounds")
print("2. TEST       win rate", round(r["win"], 4), f"(classical limit {r['classical']:.4f}, abort limit {r['tau']:.4f})")
print("              uncertainty +/-", round(r["win_margin"], 4), "-> certified above classical:", r["certified"])
print("3. ESTIMATE   QBER", f"{r['Qhat'] * 100:.2f}%", " upper bound", f"{r['Qu'] * 100:.2f}%", f"(from {r['est_bits']} published key bits)")
print("4. CORRECT    Cascade announced", r["leak_block"], "bits for a block of", r["block"], f"({r['leak_per_bit']:.3f} per key bit); hash check passed:", r["reconciled"])
print("5. AMPLIFY    final key length", r["final_total"], "bits from", r["key_rounds"], "key rounds")
print("              same key at all parties:", r["identical_final_key"])
print("              key (first 12 bytes, hex):", r["key_hex"])
print("\nDECISION:", "ACCEPT" if r["accepted"] else "ABORT")
