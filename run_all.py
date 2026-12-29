"""Runs every experiment of the project and writes results/report.html.

    python run_all.py           (about 3-6 minutes)
    python run_all.py --quick   (smaller runs, about 1 minute)

Files:  games.py  - the game, classical limit, best angles
        circuits.py - GHZ, test-round and key-round circuits, noise model
        protocol.py - one complete protocol run on the simulator
        postprocess.py - error correction, privacy amplification, finite-size bounds
        report.py - builds the report page
"""
import argparse, itertools, json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from qiskit_aer import AerSimulator

from games import f_thr, classical_brute, classical_count, sym_value, sym_optimum
from circuits import ghz, game_circuit, key_circuit, noise_model, run
from protocol import full_run
from postprocess import h2
import report

ap = argparse.ArgumentParser()
ap.add_argument("--quick", action="store_true")
ap.add_argument("--report-only", action="store_true", help="rebuild report.html from the saved results/results.json")
args = ap.parse_args()
OUT = "results"
os.makedirs(OUT, exist_ok=True)
GREEN, LGREEN, BROWN, GREY = "#2E6B12", "#54A021", "#B5651D", "#444444"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
T0 = time.time()
TIMES = {}

if args.report_only:
    data = json.load(open(f"{OUT}/results.json"))
    data["circuits"] = [(N, x, f"{OUT}/circuit_game_N{N}.png")
                        for N, x in [(3, [1, 0, 1]), (4, [1, 0, 1, 1]), (5, [1, 0, 1, 1, 0])]]
    report.build(data, OUT)
    raise SystemExit(f"Report rebuilt: {os.path.join(os.path.abspath(OUT), 'report.html')}")


def section(title):
    print(f"\n=== {title} ===", flush=True)
    return time.time()


def finish(name, t):
    TIMES[name] = time.time() - t
    print(f"   ({TIMES[name]:.1f} s)", flush=True)


R = 8000 if args.quick else 24000        # rounds per protocol run
rng = np.random.default_rng(2026)

# ------------------------------------------------------------------ 1. best angles
t = section("1. Classical limit and best measurement angles, N = 3 to 10")
KEY_GAME = {3: 2, 4: 3, 5: 3}            # threshold k used for the protocol at N = 3, 4, 5
rows = []
for N in range(3, 11):
    for k in range(2, N + 1):
        cl = classical_brute(N, k) if N <= 6 else classical_count(N, k)
        q, a, d = sym_optimum(N, k)
        rows.append(dict(N=N, k=k, classical=cl, quantum=q, gap=q - cl, alpha=np.degrees(a), delta=np.degrees(d)))
best_rows = []
for N in range(3, 11):
    # the k with the largest gap; on a tie prefer the one used earlier in the project
    r = max([r for r in rows if r["N"] == N], key=lambda r: (round(r["gap"], 9), r["k"] == KEY_GAME.get(N, 0)))
    best_rows.append(r)
    KEY_GAME.setdefault(N, r["k"])
    print(f"N={N} k={r['k']} classical={r['classical']:.4f} quantum={r['quantum']:.4f} "
          f"angles {r['alpha']:.2f} / {(r['alpha'] + r['delta']) % 360:.2f} deg")
STRAT = {}                               # N -> (k, angle0, step, quantum, classical)
for N in range(3, 11):
    r = next(r for r in rows if r["N"] == N and r["k"] == KEY_GAME[N])
    STRAT[N] = (r["k"], r["alpha"], r["delta"], r["quantum"], r["classical"])
agree_check = [(N, classical_brute(N, 3), classical_count(N, 3)) for N in (4, 5, 6)]
print("brute force and counting agree:", agree_check)
finish("angles and classical limits", t)

# ------------------------------------------------------------------ 2. larger N
t = section("2. Larger N (formula and counting only)")
big = []
for N in [3, 4, 5, 6, 8, 12, 16, 20, 24, 32]:
    best = None
    for k in sorted({2, 3, max(2, N // 2 - 1), max(2, N // 2), N // 2 + 1}):
        if k > N:
            continue
        cl = classical_count(N, k)
        q, a, d = sym_optimum(N, k)
        if best is None or q - cl > best["gap"] + 1e-9 or (abs(q - cl - best["gap"]) <= 1e-9 and k == KEY_GAME.get(N)):
            best = dict(N=N, k=k, classical=cl, quantum=q, gap=q - cl)
    big.append(best)
    print(best)
plt.figure(figsize=(6.4, 3.6))
plt.plot([b["N"] for b in big], [b["classical"] for b in big], "o-", color=BROWN, label="best classical team")
plt.plot([b["N"] for b in big], [b["quantum"] for b in big], "s-", color=GREEN, label="entangled team")
plt.xlabel("number of parties N"); plt.ylabel("winning probability"); plt.legend(frameon=False)
plt.title("Classical limit and quantum value")
plt.tight_layout(); plt.savefig(f"{OUT}/fig_bigN.png", dpi=170); plt.close()
finish("larger N", t)

# ------------------------------------------------------------------ 3. circuit drawings
t = section("3. Circuit diagrams")
circuits = []
for N, x in [(3, [1, 0, 1]), (4, [1, 0, 1, 1]), (5, [1, 0, 1, 1, 0])]:
    k, a, d, _, _ = STRAT[N]
    qc = game_circuit(x, np.radians(a), np.radians(d), N)
    fn = f"{OUT}/circuit_game_N{N}.png"
    qc.draw("mpl", filename=fn, fold=-1)
    circuits.append((N, x, fn))
key_circuit(4).draw("mpl", filename=f"{OUT}/circuit_key_N4.png")
finish("circuits", t)

# ------------------------------------------------------------------ 4. formula against circuit
t = section("4. Does the circuit win as often as the formula says?")
sim = AerSimulator()
shots = 1500 if args.quick else 4000
check = []
for N in (3, 4, 5):
    k, a, d, qv, cl = STRAT[N]
    wins = tot = 0
    by_w = {}
    for x in itertools.product([0, 1], repeat=N):
        counts = run(game_circuit(x, np.radians(a), np.radians(d), N), sim, shots)
        w = sum(x)
        won = sum(c for s, c in counts.items() if s.count("1") % 2 == f_thr(w, k))
        by_w.setdefault(w, [0, 0]); by_w[w][0] += won; by_w[w][1] += shots
        wins += won; tot += shots
    check.append(dict(N=N, k=k, formula=qv, simulated=wins / tot, classical=cl,
                      by_w={w: a_ / b_ for w, (a_, b_) in by_w.items()}))
    print(f"N={N}: formula {qv:.4f}, circuit {wins / tot:.4f}, classical {cl:.4f}")
fig, ax = plt.subplots(1, 3, figsize=(11, 3))
for a_, c in zip(ax, check):
    ws = sorted(c["by_w"])
    a_.bar(ws, [c["by_w"][w] for w in ws], color=LGREEN)
    a_.axhline(c["classical"], color=BROWN, ls="--", label="classical limit")
    a_.set_ylim(0, 1.05); a_.set_title(f"N={c['N']}  (k={c['k']})")
    a_.set_xlabel("number of parties with input 1"); a_.legend(frameon=False, loc="lower right")
ax[0].set_ylabel("win probability")
plt.tight_layout(); plt.savefig(f"{OUT}/fig_win_by_weight.png", dpi=170); plt.close()
finish("circuit check", t)

# ------------------------------------------------------------------ 5. MPPT
t = section("5. MPPT (pseudo-telepathy) game")
mppt = []
for N in range(3, 7):
    xs = [x for x in itertools.product([0, 1], repeat=N) if sum(x) % 2 == 0]   # promise: even number of ones
    quantum = []
    for x in xs:
        qc = QuantumCircuit(N)
        ghz(qc, N)
        for i in range(N):
            if x[i]:
                qc.rz(np.pi / 2, i)
            qc.h(i)
        target = (sum(x) // 2) % 2
        probs = Statevector(qc).probabilities_dict()
        quantum.append(sum(p for s, p in probs.items() if s.count("1") % 2 == target))
    rules = np.array([[0, 0], [1, 1], [0, 1], [1, 0]])
    arr = np.array(xs); target = np.array([(sum(x) // 2) % 2 for x in xs]); best = 0
    for st in itertools.product(range(4), repeat=N):
        par = np.zeros(len(xs), int)
        for i, r in enumerate(st):
            par ^= rules[r][arr[:, i]]
        best = max(best, np.mean(par == target))
    mppt.append(dict(N=N, quantum=float(np.mean(quantum)), classical=float(best)))
    print(mppt[-1])
finish("MPPT", t)

# ------------------------------------------------------------------ 6. protocol without noise
t = section("6. Full protocol without noise, N = 3 to 10")
clean = []
for N in range(3, 11):
    k, a, d, qv, cl = STRAT[N]
    r = full_run(N, k, (k, a, d), cl, qv, R, 0.5, 0, rng)
    clean.append(r)
    print(f"N={N}: agree {r['agree'] * 100:.2f}%  win {r['win']:.4f}  final key {r['final_total']} bits  "
          f"same key everywhere: {r['identical_final_key']}", flush=True)
finish("protocol, no noise", t)

# ------------------------------------------------------------------ 7. protocol with noise
t = section("7. Full protocol with noise")
ps = [0, 0.005, 0.01, 0.02, 0.03, 0.05]
noise_N = (3, 4, 5, 6, 8)
noise = []
for N in noise_N:
    k, a, d, qv, cl = STRAT[N]
    for p in ps:
        r = full_run(N, k, (k, a, d), cl, qv, R if N < 8 else R // 2, 0.5, p, rng)
        noise.append(r)
        print(f"N={N} p={p}: win {r['win']:.4f}  QBER {r['Qhat'] * 100:.2f}%  final key {r['final_total']}  "
              f"{'accept' if r['accepted'] else 'abort'}", flush=True)
colors = {3: GREEN, 4: LGREEN, 5: BROWN, 6: "#6A5ACD", 8: GREY}
fig, ax = plt.subplots(1, 3, figsize=(13, 3.5))
for N in noise_N:
    s = [r for r in noise if r["N"] == N]
    for a_, key in zip(ax, ["win", "Qhat", "key_per_round"]):
        scale = 100 if key == "Qhat" else 1
        a_.plot([r["p"] for r in s], [scale * r[key] for r in s], "o-", color=colors[N], label=f"N={N}")
for a_, yl, ti in zip(ax, ["test win rate", "QBER (%)", "final key bits per round"], ["Win rate", "Key disagreement", "Final key rate"]):
    a_.set_xlabel("noise strength p"); a_.set_ylabel(yl); a_.set_title(ti); a_.legend(frameon=False, fontsize=8)
plt.tight_layout(); plt.savefig(f"{OUT}/fig_noise.png", dpi=170); plt.close()
finish("protocol, noise", t)

# ------------------------------------------------------------------ 8. share of key rounds
t = section("8. Share of key rounds (N = 4, p = 0.005)")
k, a, d, qv, cl = STRAT[4]
qsweep = [full_run(4, k, (k, a, d), cl, qv, R, q, 0.005, rng) for q in [0.2, 0.35, 0.5, 0.65, 0.8]]
for r in qsweep:
    print(f"q={r['q']}: tests {r['tests']}, final key {r['final_total']}")
finish("key-round share", t)

# ------------------------------------------------------------------ 9. MPPT against the threshold game under noise
t = section("9. MPPT and the threshold game under noise (N = 4)")
mppt_noise = []
for p in [0, 0.01, 0.02, 0.03, 0.05]:
    be = AerSimulator(noise_model=noise_model(p)) if p else AerSimulator()
    wins = tot = 0
    for x in [x for x in itertools.product([0, 1], repeat=4) if sum(x) % 2 == 0]:
        qc = QuantumCircuit(4, 4)
        ghz(qc, 4)
        for i in range(4):
            if x[i]:
                qc.rz(np.pi / 2, i)
            qc.h(i)
        qc.measure(range(4), range(4))
        counts = run(qc, be, 3000)
        wins += sum(c for s, c in counts.items() if s.count("1") % 2 == (sum(x) // 2) % 2)
        tot += 3000
    w = wins / tot
    th = next(r for r in noise if r["N"] == 4 and r["p"] == p)
    mppt_noise.append(dict(p=p, mppt=w, mppt_adv=(w - 0.75) / 0.25, thr=th["win"],
                           thr_adv=(th["win"] - th["classical"]) / (th["quantum"] - th["classical"])))
finish("MPPT under noise", t)

# ------------------------------------------------------------------ 10. two-party reference
t = section("10. Two-party reference (CHSH) with the known key-rate formula")
q2, a2, d2 = sym_optimum(2, 2)
base = []
for p in [0, 0.005, 0.01, 0.02, 0.03, 0.05]:
    be = AerSimulator(noise_model=noise_model(p)) if p else AerSimulator()
    wins = tot = 0
    for x in itertools.product([0, 1], repeat=2):
        counts = run(game_circuit(x, a2, d2, 2), be, 20000)
        wins += sum(c for s, c in counts.items() if s.count("1") % 2 == int(sum(x) >= 2))
        tot += 20000
    w = wins / tot
    S = min(8 * w - 4, 2 * np.sqrt(2))                     # CHSH value from the win rate (sampling noise can push it above 2*sqrt(2); capped)
    kc = run(key_circuit(2), be, 40000)
    Q = sum(c for s, c in kc.items() if s[0] != s[1]) / 40000
    gamma = 0.5 + 0.5 * np.sqrt(max((S / 2) ** 2 - 1, 0)) if S > 2 else 0.5
    base.append(dict(p=p, win=w, S=S, Q=Q, rate=max(0.0, 1 - h2(Q) - h2(gamma))))
finish("two-party reference", t)

# ------------------------------------------------------------------ 11. real IBM runs (if the json files are here)
ibm_tests, ibm_keys = [], []
for N in (3, 4, 5):
    if os.path.exists(f"ibm_result_n{N}.json"):
        ibm_tests.append(json.load(open(f"ibm_result_n{N}.json")))
    if os.path.exists(f"ibm_key_n{N}.json") and os.path.exists(f"ibm_result_n{N}.json"):
        from postprocess import postprocess
        kj = json.load(open(f"ibm_key_n{N}.json"))
        res = json.load(open(f"ibm_result_n{N}.json"))
        K = np.array([[int(ch) for ch in s[::-1]] for s, c in kj["counts"].items() for _ in range(c)], dtype=np.int8)
        K = K[np.random.default_rng(7).permutation(len(K))]
        n_test = (2 ** N) * res["shots_per_input"]
        r = postprocess(K, n_test, round(res["win"] * n_test), STRAT[N][4], STRAT[N][3], np.random.default_rng(11))
        r.update(N=N, backend=kj["backend"], shots=kj["shots"], agree=float(np.mean(np.all(K == K[:, :1], axis=1))))
        ibm_keys.append(r)

# ------------------------------------------------------------------ report
t = section("Writing the report")
data = dict(best_rows=best_rows, big=big, check=check, mppt=mppt, clean=clean, noise=noise, qsweep=qsweep,
            mppt_noise=mppt_noise, base=base, ibm_tests=ibm_tests, ibm_keys=ibm_keys, circuits=circuits,
            times=TIMES, rounds=R, total_seconds=time.time() - T0)
json.dump({k: v for k, v in data.items() if k != "circuits"}, open(f"{OUT}/results.json", "w"), indent=1, default=float)
report.build(data, OUT)
finish("report", t)
print(f"\nDone in {time.time() - T0:.0f} s. Open {os.path.join(os.path.abspath(OUT), 'report.html')}")
