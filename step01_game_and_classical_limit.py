"""STEP 1: the game and the best classical team.
    python step01_game_and_classical_limit.py --n 4 --k 3
"""
import argparse, itertools
from games import f_thr, classical_brute, classical_count

ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=4); ap.add_argument("--k", type=int, default=3)
a = ap.parse_args(); N, k = a.n, a.k

print(f"Game G_{k} with N = {N} parties.")
print(f"Each party gets a bit x_i and outputs a bit y_i. They win if  y_1 xor ... xor y_N = f(x),")
print(f"where f(x) = 1 when at least {k} of the inputs are 1, otherwise 0.\n")
print("input x   ones   f(x)")
for x in itertools.product([0, 1], repeat=N):
    print(" ", "".join(map(str, x)), "   ", sum(x), "    ", f_thr(sum(x), k))

print("\nA classical party can only answer: always 0, always 1, copy its input, or flip its input.")
print(f"So there are 4^{N} = {4 ** N} classical strategies.")
if N <= 7:
    print("Best classical win probability, trying all of them: ", round(classical_brute(N, k), 4))
print("Best classical win probability, by counting:        ", round(classical_count(N, k), 4))
print("\nAny team that wins more often than this must be using something non-classical (entanglement).")
