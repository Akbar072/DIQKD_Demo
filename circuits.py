"""Quantum circuits and the noise model."""
import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit_aer.noise import NoiseModel, depolarizing_error, ReadoutError


def ghz(qc, N):
    """GHZ state (|00..0> + |11..1>)/sqrt(2): a Hadamard and a chain of CNOTs."""
    qc.h(0)
    for i in range(N - 1):
        qc.cx(i, i + 1)


def game_circuit(x, alpha, delta, N):
    """Test round. Party i measures along the angle alpha + x_i*delta.
    A measurement along angle phi is: Rz(-phi), Hadamard, measure in Z."""
    qc = QuantumCircuit(N, N)
    ghz(qc, N)
    qc.barrier()
    for i in range(N):
        qc.rz(-(alpha + x[i] * delta), i)
        qc.h(i)
    qc.measure(range(N), range(N))
    return qc


def key_circuit(N):
    """Key round. Same state, everybody just measures in Z, so all N bits are equal."""
    qc = QuantumCircuit(N, N)
    ghz(qc, N)
    qc.barrier()
    qc.measure(range(N), range(N))
    return qc


def bits(s):
    """Qiskit prints the highest qubit first; reverse so that character i is party i."""
    return s[::-1]


def noise_model(p):
    """Depolarising noise p after every CNOT, p/10 after single-qubit gates,
    and a readout flip with probability p/2."""
    nm = NoiseModel()
    nm.add_all_qubit_quantum_error(depolarizing_error(p, 2), ["cx"])
    nm.add_all_qubit_quantum_error(depolarizing_error(p / 10, 1), ["rz", "h"])
    nm.add_all_qubit_readout_error(ReadoutError([[1 - p / 2, p / 2], [p / 2, 1 - p / 2]]))
    return nm


def run(qc, backend, shots):
    """Run a circuit and return the counts."""
    return backend.run(transpile(qc, backend, optimization_level=0), shots=shots).result().get_counts()
