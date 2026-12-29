"""STEP 10: make the final key from the real-device results of steps 8 and 9.
    python step10_ibm_final_key.py --n 4
"""
import argparse, json
import numpy as np
from postprocess import postprocess
from common import strategy

ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=4); a = ap.parse_args(); N = a.n
s = strategy(N)
test = json.load(open(f"ibm_result_n{N}.json")); key = json.load(open(f"ibm_key_n{N}.json"))
if test["backend"] != key["backend"]:
    print("note: the test game ran on", test["backend"], "but the key rounds on", key["backend"])
K = np.array([[int(c) for c in bits[::-1]] for bits, n in key["counts"].items() for _ in range(n)], dtype=np.int8)
K = K[np.random.default_rng(7).permutation(len(K))]
n_tests = (2 ** N) * test["shots_per_input"]
r = postprocess(K, n_tests, round(test["win"] * n_tests), s["classical"], s["quantum"], np.random.default_rng(11))
print(f"device: {key['backend']}   N = {N}\n")
print("1. TEST       win rate", round(r["win"], 4), f"(classical {s['classical']:.4f}, abort limit {r['tau']:.4f}), certified above classical:", r["certified"])
print("2. KEY ROUNDS", r["key_rounds"], "rounds, all parties agree in", f"{np.mean(np.all(K == K[:, :1], axis=1)) * 100:.2f}%")
print("3. ESTIMATE   QBER", f"{r['Qhat'] * 100:.2f}%", " upper bound", f"{r['Qu'] * 100:.2f}%")
print("4. CORRECT    announced", r["leak_block"], "bits for a block of", r["block"], " hash check passed:", r["reconciled"])
print("5. AMPLIFY    final key length", r["final_total"], "bits; same key at all parties:", r["identical_final_key"])
print("              key (first 12 bytes, hex):", r["key_hex"] or "-")
print("\nDECISION:", "ACCEPT" if r["accepted"] else "ABORT", "" if r["final_total"] else "(no secure key can be made from this device's noise level)")
