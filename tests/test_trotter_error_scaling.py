import numpy as np
import matplotlib.pyplot as plt
from pytket.pauli import Pauli, QubitPauliString
from pytket.circuit import Qubit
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


def test_trotter_error_scaling():
    n_qubits = 9
    k = 3
    n_terms = 20

    print(f"Testing Trotter error scaling for k={k}, n_qubits={n_qubits}, n_terms={n_terms}")

    hamiltonian_terms = random_klocal_hamiltonian(n_qubits, k, n_terms)
    H_matrix = hamiltonian_to_matrix(hamiltonian_terms, n_qubits)

    time_steps = np.logspace(-3, -0.5, 20)
    infidelities = []

    for time in time_steps:
        U_exact = expm(-1j * time * H_matrix)

        trotter_circuit = construct_trotter_step(
            hamiltonian_terms,
            n_qubits,
            k,
            time,
            enforce_connectivity=False
        )

        U_trotter = circuit_to_unitary(trotter_circuit, n_qubits)

        fidelity = np.abs(np.trace(U_exact.conj().T @ U_trotter)) / (2 ** n_qubits)
        infidelity = 1 - fidelity
        infidelities.append(infidelity)

        print(f"t = {time:.4f}, infidelity = {infidelity:.6e}")

    infidelities = np.array(infidelities)

    plt.figure(figsize=(10, 6))
    plt.loglog(time_steps, infidelities, 'o-', label='Measured infidelity', markersize=6)

    valid_idx = infidelities > 1e-10
    if np.any(valid_idx):
        coeffs = np.polyfit(np.log(time_steps[valid_idx]), np.log(infidelities[valid_idx]), 1)
        slope = coeffs[0]
        fit_line = np.exp(coeffs[1]) * time_steps ** slope

        plt.loglog(time_steps, fit_line, '--',
                   label=f'Power law fit: slope = {slope:.2f}', linewidth=2)

        print(f"\nFitted slope: {slope:.3f} (should be ~2 for second-order Trotter)")

    plt.loglog(time_steps, time_steps**2 / time_steps[0]**2 * infidelities[0], ':',
               label='Reference t² scaling', linewidth=2, alpha=0.7)

    plt.xlabel('Time step t', fontsize=14)
    plt.ylabel('Infidelity (1 - F)', fontsize=14)
    plt.title(f'Trotter Error Scaling (k={k}, n={n_qubits})', fontsize=16)
    plt.legend(fontsize=12)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    plt.savefig('../plots/trotter_error_scaling.png', dpi=150, bbox_inches='tight')
    print(f"\nPlot saved to ../plots/trotter_error_scaling.png")

    plt.close()


if __name__ == "__main__":
    test_trotter_error_scaling()
