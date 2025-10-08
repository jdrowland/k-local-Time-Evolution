import numpy as np
from pytket.pauli import Pauli, QubitPauliString
from pytket.circuit import Qubit
from pytket.utils import QubitPauliOperator
from scipy.linalg import expm
import sys
sys.path.append('..')
from k_local_trotter import construct_trotter_step


def random_klocal_hamiltonian(n_qubits, k, n_terms, seed=42):
    np.random.seed(seed)

    terms = []
    pauli_symbols = [Pauli.X, Pauli.Y, Pauli.Z]

    for _ in range(n_terms):
        start_qubit = np.random.randint(0, n_qubits - k + 1)

        pauli_dict = {}
        for offset in range(k):
            qubit_idx = start_qubit + offset
            if qubit_idx < n_qubits:
                pauli_type = np.random.choice(pauli_symbols)
                pauli_dict[Qubit(qubit_idx)] = pauli_type

        coeff = np.random.uniform(-1.0, 1.0)

        qps = QubitPauliString(pauli_dict)
        terms.append((qps, coeff))

    return terms


def hamiltonian_to_matrix(terms, n_qubits):
    pauli_matrices = {
        Pauli.I: np.array([[1, 0], [0, 1]], dtype=complex),
        Pauli.X: np.array([[0, 1], [1, 0]], dtype=complex),
        Pauli.Y: np.array([[0, -1j], [1j, 0]], dtype=complex),
        Pauli.Z: np.array([[1, 0], [0, -1]], dtype=complex)
    }

    dim = 2 ** n_qubits
    H = np.zeros((dim, dim), dtype=complex)

    for pauli_string, coeff in terms:
        term_matrix = np.array([[1]], dtype=complex)

        pauli_dict = pauli_string.to_dict()

        for q in range(n_qubits):
            qubit = Qubit(q)
            if qubit in pauli_dict:
                p = pauli_dict[qubit]
            else:
                p = Pauli.I

            term_matrix = np.kron(term_matrix, pauli_matrices[p])

        H += coeff * term_matrix

    return H


def circuit_to_unitary(circuit, n_qubits):
    from pytket.extensions.qiskit import tk_to_qiskit
    from qiskit.quantum_info import Operator

    qiskit_circuit = tk_to_qiskit(circuit)
    unitary = Operator(qiskit_circuit).data

    return unitary


def test_exactness_k3_n9():
    n_qubits = 9
    k = 3
    n_terms = 20

    print(f"Testing k={k}, n_qubits={n_qubits}, n_terms={n_terms}")
    print("\nTesting multiple time steps to verify Trotter error scaling...")

    hamiltonian_terms = random_klocal_hamiltonian(n_qubits, k, n_terms)
    H_matrix = hamiltonian_to_matrix(hamiltonian_terms, n_qubits)

    times = [0.01, 0.05, 0.1]

    for time in times:
        print(f"\n{'='*60}")
        print(f"Time = {time}")
        print(f"{'='*60}")

        U_exact = expm(-1j * time * H_matrix)

        trotter_circuit = construct_trotter_step(
            hamiltonian_terms,
            n_qubits,
            k,
            time,
            enforce_connectivity=False
        )

        print(f"Circuit depth: {trotter_circuit.depth()}")
        print(f"Circuit n_gates: {trotter_circuit.n_gates}")

        U_trotter = circuit_to_unitary(trotter_circuit, n_qubits)

        fidelity = np.abs(np.trace(U_exact.conj().T @ U_trotter)) / (2 ** n_qubits)
        frobenius_error = np.linalg.norm(U_exact - U_trotter, 'fro') / np.sqrt(2 ** n_qubits)

        print(f"Fidelity: {fidelity:.10f}")
        print(f"1 - Fidelity: {1 - fidelity:.2e}")
        print(f"Frobenius error (normalized): {frobenius_error:.2e}")

    print(f"\n{'='*60}")
    print("Testing with small time step (should have high fidelity)...")
    print(f"{'='*60}")

    small_time = 0.01
    U_exact_small = expm(-1j * small_time * H_matrix)
    circuit_small = construct_trotter_step(hamiltonian_terms, n_qubits, k, small_time, enforce_connectivity=False)
    U_trotter_small = circuit_to_unitary(circuit_small, n_qubits)
    fidelity_small = np.abs(np.trace(U_exact_small.conj().T @ U_trotter_small)) / (2 ** n_qubits)

    print(f"Small time step fidelity: {fidelity_small:.10f}")
    assert fidelity_small > 0.99, f"Fidelity too low even for small time step: {fidelity_small}"
    print("\nTest PASSED!")


def test_exactness_k4_n9():
    n_qubits = 9
    k = 4
    n_terms = 20

    print(f"\n\n{'#'*60}")
    print(f"# Testing k={k}, n_qubits={n_qubits}, n_terms={n_terms}")
    print(f"{'#'*60}")
    print("\nTesting multiple time steps to verify Trotter error scaling...")

    hamiltonian_terms = random_klocal_hamiltonian(n_qubits, k, n_terms)
    H_matrix = hamiltonian_to_matrix(hamiltonian_terms, n_qubits)

    times = [0.01, 0.05, 0.1]

    for time in times:
        print(f"\n{'='*60}")
        print(f"Time = {time}")
        print(f"{'='*60}")

        U_exact = expm(-1j * time * H_matrix)

        trotter_circuit = construct_trotter_step(
            hamiltonian_terms,
            n_qubits,
            k,
            time,
            enforce_connectivity=False
        )

        print(f"Circuit depth: {trotter_circuit.depth()}")
        print(f"Circuit n_gates: {trotter_circuit.n_gates}")

        U_trotter = circuit_to_unitary(trotter_circuit, n_qubits)

        fidelity = np.abs(np.trace(U_exact.conj().T @ U_trotter)) / (2 ** n_qubits)
        frobenius_error = np.linalg.norm(U_exact - U_trotter, 'fro') / np.sqrt(2 ** n_qubits)

        print(f"Fidelity: {fidelity:.10f}")
        print(f"1 - Fidelity: {1 - fidelity:.2e}")
        print(f"Frobenius error (normalized): {frobenius_error:.2e}")

    print(f"\n{'='*60}")
    print("Testing with small time step (should have high fidelity)...")
    print(f"{'='*60}")

    small_time = 0.01
    U_exact_small = expm(-1j * small_time * H_matrix)
    circuit_small = construct_trotter_step(hamiltonian_terms, n_qubits, k, small_time, enforce_connectivity=False)
    U_trotter_small = circuit_to_unitary(circuit_small, n_qubits)
    fidelity_small = np.abs(np.trace(U_exact_small.conj().T @ U_trotter_small)) / (2 ** n_qubits)

    print(f"Small time step fidelity: {fidelity_small:.10f}")
    assert fidelity_small > 0.99, f"Fidelity too low even for small time step: {fidelity_small}"
    print("\nTest PASSED!")


if __name__ == "__main__":
    test_exactness_k3_n9()
    test_exactness_k4_n9()
