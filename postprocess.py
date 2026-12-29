"""Classical post-processing of the key bits.

Steps (function postprocess at the bottom does all of them):
  1. check the test rounds: is the win rate really above the classical limit?
  2. estimate the error rate on a random 10% of the key bits (these bits are thrown away)
  3. error correction: every party corrects its bits to match party 1 (Cascade)
  4. check with a hash that the corrected bits are really equal
  5. privacy amplification: shorten the key with a random Toeplitz hash
"""
import numpy as np
from math import log2, log, sqrt, floor
from scipy.linalg import toeplitz
from scipy.stats import beta


def h2(x):
    """Binary entropy."""
    x = min(max(x, 1e-12), 1 - 1e-12)
    return -x * log2(x) - (1 - x) * log2(1 - x)


# ---------------------------------------------------------------- error correction
def cascade(a, b, qber, rng, passes=4):
    """Make b equal to a by announcing block parities (the Cascade method).
    Returns the corrected b and the number of bits that were announced in public."""
    n = len(a)
    b = b.copy()
    announced = [0]
    q = max(qber, 0.002)
    first_block = int(min(n, max(4, 0.73 / q)))      # block size of pass 1, chosen from the error rate
    blocks_of_pass, block_id = [], []                # for every pass: its blocks, and which block each bit is in

    def parity(x, idx):
        return int(x[idx].sum() & 1)

    def find_error(idx):
        """Binary search inside a block whose parities differ; returns the wrong position."""
        while len(idx) > 1:
            left = idx[: len(idx) // 2]
            announced[0] += 1                        # parity of the left half is announced
            idx = left if parity(a, left) != parity(b, left) else idx[len(idx) // 2:]
        return idx[0]

    def correct_block(p, block):
        announced[0] += 1                            # parity of the block is announced
        if parity(a, block) == parity(b, block):
            return
        pos = find_error(block)
        b[pos] ^= 1
        for earlier in range(p):                     # the flipped bit also sits in blocks of earlier passes
            recheck(earlier, pos)

    def recheck(p, pos):
        block = blocks_of_pass[p][block_id[p][pos]]
        announced[0] += 1
        if parity(a, block) == parity(b, block):
            return
        pos2 = find_error(block)
        b[pos2] ^= 1
        for earlier in range(p):
            recheck(earlier, pos2)

    for p in range(passes):
        size = first_block * 2 ** p                  # blocks double in size every pass
        order = np.arange(n) if p == 0 else rng.permutation(n)
        blocks = [order[i:i + size] for i in range(0, n, size)]
        ids = np.empty(n, int)
        for j, blk in enumerate(blocks):
            ids[blk] = j
        blocks_of_pass.append(blocks)
        block_id.append(ids)
        for blk in blocks:
            correct_block(p, blk)
        if size >= n:
            break
    return b, announced[0]


# ---------------------------------------------------------------- privacy amplification
def toeplitz_hash(x, out_len, seed):
    """Multiply the bit vector x by a random Toeplitz matrix (mod 2). The seed is public."""
    first_col = seed[:out_len]
    first_row = seed[out_len - 1: out_len - 1 + len(x)]
    T = toeplitz(first_col, first_row).astype(np.float32)
    return (T @ x.astype(np.float32)).astype(np.int64) % 2


def to_hex(bit_array, n_bytes=12):
    b = np.array(bit_array[: n_bytes * 8], dtype=np.uint8)
    b = np.pad(b, (0, (-len(b)) % 8))
    return np.packbits(b).tobytes().hex()


# ---------------------------------------------------------------- everything together
def postprocess(K, n_tests, n_wins, omega_c, omega_q, rng, eps=1e-6, est_frac=0.1, block=4000, hash_bits=40):
    """K has one row per key round and one column per party (0/1 bits).
    n_tests, n_wins: test rounds played and won. omega_c, omega_q: classical limit, quantum value.
    Returns a dict with the statistics, the decision and the final key length."""
    n_key, N = K.shape
    out = dict(N=N, key_rounds=n_key, tests=n_tests)

    # 1. test rounds
    win = n_wins / max(n_tests, 1)
    margin = sqrt(log(1 / eps) / (2 * max(n_tests, 1)))        # Hoeffding bound
    tau = (omega_c + omega_q) / 2                              # abort limit: midpoint of classical and quantum value
    out.update(win=win, win_margin=margin, tau=tau,
               certified=bool(win - margin > omega_c), above_tau=bool(win >= tau))

    # 2. error rate from a random 10% of the key bits
    order = rng.permutation(n_key)
    m = max(100, int(est_frac * n_key))
    est, rest = order[:m], order[m:]
    errors = [int(np.sum(K[est, j] != K[est, 0])) for j in range(1, N)]
    Qhat = max(e / m for e in errors)
    # exact binomial upper bound for each party; eps is split over the N-1 parties
    Qu = max(float(beta.ppf(1 - eps / (N - 1), e + 1, m - e)) if e < m else 1.0 for e in errors)
    Qu = min(Qu, 0.5)
    out.update(Qhat=Qhat, Qu=Qu, dq=Qu - Qhat, est_bits=m)

    # 3 and 4. error correction on one block of up to 4000 bits, then the hash check
    nb = min(len(rest), block)
    B = K[rest[:nb]]
    ref = B[:, 0].astype(np.int64)
    corrected = [ref]
    announced = 0
    reconciled = True
    for j in range(1, N):
        c, used = cascade(ref, B[:, j].astype(np.int64), max(errors[j - 1] / m, 0.002), rng)
        announced += used + hash_bits
        # the hash check: if it fails, a few errors are left. Run Cascade again on the
        # partly corrected bits (new random blocks), up to 5 more times; all announced bits are counted.
        for attempt in range(6):
            seed = rng.integers(0, 2, nb + hash_bits)
            if np.array_equal(toeplitz_hash(ref, hash_bits, seed), toeplitz_hash(c, hash_bits, seed)):
                break
            if attempt == 5:
                reconciled = False
                break
            c, used = cascade(ref, c, 0.002, rng)
            announced += used + hash_bits
        corrected.append(c)
    out.update(block=nb, leak_block=announced, leak_per_bit=announced / max(nb, 1), reconciled=reconciled)

    # key length = n (1 - h(Qu)) - announced bits - 2 log2(1/eps)
    cost = 2 * log2(1 / eps)
    len_block = floor(nb * (1 - h2(Qu)) - announced - cost) if reconciled else 0
    n_rest = len(rest)
    len_all = floor(n_rest * (1 - h2(Qu)) - announced * n_rest / max(nb, 1) - cost) if reconciled else 0
    len_block, len_all = max(len_block, 0), max(len_all, 0)
    out.update(final_block=len_block, final_total=len_all, key_per_round=len_all / max(n_key, 1))

    # 5. privacy amplification, the same public seed at every party
    out["identical_final_key"] = None
    out["key_hex"] = ""
    if len_block > 0:
        seed = rng.integers(0, 2, nb + len_block)
        keys = [toeplitz_hash(c, len_block, seed) for c in corrected]
        out["identical_final_key"] = bool(all(np.array_equal(keys[0], k) for k in keys))
        out["key_hex"] = to_hex(keys[0])

    out["accepted"] = bool(out["certified"] and out["above_tau"] and reconciled)
    return out
