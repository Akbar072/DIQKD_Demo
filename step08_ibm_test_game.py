"""STEP 8: run the test game on a real IBM quantum computer.
    PowerShell:   $env:QISKIT_IBM_TOKEN="your_api_key"
    python step08_ibm_test_game.py --n 4 --shots 1000 --backend ibm_fez
Add --fake to try it on a local simulator of an IBM device (no account needed).
Saves ibm_result_nX.json.
"""
import argparse, itertools, json, os, time
import numpy as np
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
from qiskit_ibm_runtime import SamplerV2
from games import f_thr
from circuits import game_circuit
from common import strategy

ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=4); ap.add_argument("--shots", type=int, default=1000)
ap.add_argument("--backend", default="least_busy"); ap.add_argument("--fake", action="store_true"); ap.add_argument("--device_kw", type=float, default=25.0)
a = ap.parse_args(); N = a.n
s = strategy(N); abort_limit = (s["classical"] + s["quantum"]) / 2
if a.fake:
    from qiskit_ibm_runtime.fake_provider import FakeFez; backend = FakeFez()
else:
    from qiskit_ibm_runtime import QiskitRuntimeService
    svc = QiskitRuntimeService(channel="ibm_quantum_platform", token=os.environ["QISKIT_IBM_TOKEN"])
    backend = svc.least_busy(operational=True, simulator=False, min_num_qubits=N) if a.backend == "least_busy" else svc.backend(a.backend)
print(f"device: {backend.name}   N = {N}   game k = {s['k']}   {2 ** N} input patterns x {a.shots} shots")
inputs = list(itertools.product([0, 1], repeat=N))
pm = generate_preset_pass_manager(backend=backend, optimization_level=3)
circuits = [pm.run(game_circuit(x, np.radians(s["alpha_deg"]), np.radians(s["delta_deg"]), N)) for x in inputs]
print("transpiled circuit depth:", max(c.depth() for c in circuits), "  two-qubit gates:", max(sum(v for g, v in c.count_ops().items() if g in ("cz", "ecr", "cx")) for c in circuits))
t0 = time.time(); job = SamplerV2(mode=backend).run(circuits, shots=a.shots); res = job.result(); wall = time.time() - t0
won = tot = 0
for x, r in zip(inputs, res):
    counts = r.data.c.get_counts()
    w = sum(c for bits, c in counts.items() if bits.count("1") % 2 == f_thr(sum(x), s["k"]))
    print(" ", "".join(map(str, x)), f"{w / a.shots:.4f}"); won += w; tot += a.shots
win = won / tot
try: usage = job.usage()
except Exception: usage = None
out = dict(backend=backend.name, n=N, shots_per_input=a.shots, win=win, classical=s["classical"], ideal_quantum=s["quantum"], abort_limit=abort_limit,
           accepted=win >= abort_limit, wall_clock_s_submit_to_result=wall, quantum_usage_s=usage, assumed_device_kw=a.device_kw,
           attributed_energy_J=(usage * a.device_kw * 1000 if isinstance(usage, (int, float)) else None))
json.dump(out, open(f"ibm_result_n{N}.json", "w"), indent=1)
print(f"\nwin rate on {backend.name}: {win:.4f}   classical limit {s['classical']:.4f}   abort limit {abort_limit:.4f}   ideal {s['quantum']:.4f}")
print("accepted:", out["accepted"], "  device time:", usage, "s   wall-clock:", round(wall, 1), "s")
print(f"saved ibm_result_n{N}.json")
