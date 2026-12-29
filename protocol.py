"""One full run of the key protocol on a simulator."""
import numpy as np
from qiskit import transpile
from qiskit_aer import AerSimulator
from games import f_thr
from circuits import game_circuit, key_circuit, bits, noise_model
from postprocess import postprocess

_cache = {}


def _compiled(key, make):
    """Compile each circuit only once."""
    if key not in _cache:
        _cache[key] = transpile(make(), AerSimulator(), optimization_level=0)
    return _cache[key]


def play_rounds(N, rounds, q, backend, rng, strat):
    """Simulate the rounds. Each round is a key round with probability q, otherwise a test round.
    Returns the key bits of all parties, the number of test rounds and how many were won."""
    k, alpha_deg, delta_deg = strat
    alpha, delta = np.radians(alpha_deg), np.radians(delta_deg)
    n_key = int((rng.random(rounds) < q).sum())
    n_test = rounds - n_key

    # key rounds: one circuit, n_key shots; every shot is one round
    counts = backend.run(_compiled(("key", N), lambda: key_circuit(N)), shots=n_key).result().get_counts()
    K = np.array([[int(ch) for ch in bits(s)] for s, c in counts.items() for _ in range(c)], dtype=np.int8)
    K = K[rng.permutation(len(K))]

    # test rounds: random inputs; run each distinct input pattern with as many shots as it occurred
    xs = rng.integers(0, 2, (n_test, N))
    patterns, times = np.unique(xs, axis=0, return_counts=True)
    wins = 0
    for x, c in zip(patterns, times):
        qc = _compiled(("game", N, tuple(x)), lambda: game_circuit(list(x), alpha, delta, N))
        counts = backend.run(qc, shots=int(c)).result().get_counts()
        wins += sum(v for s, v in counts.items() if s.count("1") % 2 == f_thr(int(x.sum()), k))
    return K, n_test, wins


def full_run(N, k, strat, classical, quantum, rounds, q, p, rng):
    """Rounds, then the classical post-processing. p is the noise strength (0 = no noise)."""
    backend = AerSimulator(noise_model=noise_model(p)) if p else AerSimulator()
    K, n_test, wins = play_rounds(N, rounds, q, backend, rng, strat)
    r = postprocess(K, n_test, wins, classical, quantum, rng)
    r.update(N=N, k=k, p=p, q=q, rounds=rounds, classical=classical, quantum=quantum,
             key_per_round=r["final_total"] / rounds,
             agree=float(np.mean(np.all(K == K[:, :1], axis=1))))
    return r
