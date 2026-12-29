"""STEP 9: run the key round on a real IBM quantum computer.
    python step09_ibm_key_round.py --n 4 --shots 4000 --backend ibm_fez
Use the same --backend as in step 8. Add --fake for a local test. Saves ibm_key_nX.json.
"""
import argparse, json, os, time
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
from qiskit_ibm_runtime import SamplerV2
from circuits import key_circuit

ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=4); ap.add_argument("--shots", type=int, default=4000)
ap.add_argument("--backend", default="least_busy"); ap.add_argument("--fake", action="store_true"); ap.add_argument("--device_kw", type=float, default=25.0)
a = ap.parse_args(); N = a.n
if a.fake:
    from qiskit_ibm_runtime.fake_provider import FakeFez; backend = FakeFez()
else:
    from qiskit_ibm_runtime import QiskitRuntimeService
    svc = QiskitRuntimeService(channel="ibm_quantum_platform", token=os.environ["QISKIT_IBM_TOKEN"])
    backend = svc.least_busy(operational=True, simulator=False, min_num_qubits=N) if a.backend == "least_busy" else svc.backend(a.backend)
isa = generate_preset_pass_manager(backend=backend, optimization_level=3).run(key_circuit(N))
print(f"device: {backend.name}   N = {N}   {a.shots} key rounds")
t0 = time.time(); job = SamplerV2(mode=backend).run([isa], shots=a.shots); res = job.result(); wall = time.time() - t0
counts = res[0].data.c.get_counts()
try: usage = job.usage()
except Exception: usage = None
out = dict(backend=backend.name, n=N, shots=a.shots, counts=counts, wall_clock_s=wall, quantum_usage_s=usage)
json.dump(out, open(f"ibm_key_n{N}.json", "w"), indent=1)
top = sorted(counts.items(), key=lambda kv: -kv[1])[:6]
print("most frequent outcomes:", top)
print(f"all {N} bits equal in {sum(c for s, c in counts.items() if len(set(s)) == 1) / a.shots * 100:.2f}% of the rounds")
print("device time:", usage, "s   wall-clock:", round(wall, 1), "s   saved", f"ibm_key_n{N}.json")
