import numpy as np
from pytket.pauli import Pauli, QubitPauliString
from pytket.circuit import Qubit
from scipy.linalg import expm
import sys
sys.path.append('..')

from algebraic_partitioning import apply_commuting_evolution


def pauli_to_matrix(pauli: QubitPauliString, n_qubits: int) -> np.ndarray:
    I = np.array([[1, 0], [0, 1]], dtype=complex)
    X = np.array([[0, 1], [1, 0]], dtype=complex)
    Y = np.array([[0, -1j], [1j, 0]], dtype=complex)
    Z = np.array([[1, 0], [0, -1]], dtype=complex)

    matrix = np.array([[1]], dtype=complex)

    for q in range(n_qubits - 1, -1, -1):
        qubit = Qubit(q)
        if qubit in pauli.to_dict():
            p = pauli.to_dict()[qubit]
            if p == Pauli.X:
                matrix = np.kron(matrix, X)
            elif p == Pauli.Y:
                matrix = np.kron(matrix, Y)
            elif p == Pauli.Z:
                matrix = np.kron(matrix, Z)
            else:
                matrix = np.kron(matrix, I)
        else:
            matrix = np.kron(matrix, I)

    return matrix


def circuit_to_unitary(circuit, n_qubits: int) -> np.ndarray:
    from pytket.extensions.qiskit import tk_to_qiskit
    from qiskit.quantum_info import Operator
    qiskit_circ = tk_to_qiskit(circuit)
    return Operator(qiskit_circ).data


def test_single_xx():
    xx = QubitPauliString({Qubit(0): Pauli.X, Qubit(1): Pauli.X})
    n_qubits = 2
    theta = 0.5

    evolution_circ = apply_commuting_evolution([xx], [theta], n_qubits)

    U_evol = circuit_to_unitary(evolution_circ, n_qubits)
    XX_matrix = pauli_to_matrix(xx, n_qubits)
    U_exact = expm(-1j * theta * XX_matrix)

    phase_diff = np.abs(U_evol - U_exact * np.exp(1j * np.angle(U_evol[0,0] / U_exact[0,0]))).max()

    assert phase_diff < 1e-10, f"Test failed: phase_diff = {phase_diff}"
    print("✓ Test 1: Single XX")


def test_xx_yy():
    xx = QubitPauliString({Qubit(0): Pauli.X, Qubit(1): Pauli.X})
    yy = QubitPauliString({Qubit(0): Pauli.Y, Qubit(1): Pauli.Y})
    n_qubits = 2

    theta1 = 0.3
    theta2 = 0.7
    evolution_circ = apply_commuting_evolution([xx, yy], [theta1, theta2], n_qubits)

    U_evol = circuit_to_unitary(evolution_circ, n_qubits)
    XX_matrix = pauli_to_matrix(xx, n_qubits)
    YY_matrix = pauli_to_matrix(yy, n_qubits)
    U_exact = expm(-1j * (theta1 * XX_matrix + theta2 * YY_matrix))

    phase_diff = np.abs(U_evol - U_exact * np.exp(1j * np.angle(U_evol[0,0] / U_exact[0,0]))).max()

    assert phase_diff < 1e-10, f"Test failed: phase_diff = {phase_diff}"
    print("✓ Test 2: XX and YY")


def test_overlapping_xx():
    xx_01 = QubitPauliString({Qubit(0): Pauli.X, Qubit(1): Pauli.X})
    xx_12 = QubitPauliString({Qubit(1): Pauli.X, Qubit(2): Pauli.X})
    n_qubits = 3

    theta1 = 0.4
    theta2 = 0.6
    evolution_circ = apply_commuting_evolution([xx_01, xx_12], [theta1, theta2], n_qubits)

    U_evol = circuit_to_unitary(evolution_circ, n_qubits)
    XX01_matrix = pauli_to_matrix(xx_01, n_qubits)
    XX12_matrix = pauli_to_matrix(xx_12, n_qubits)
    U_exact = expm(-1j * (theta1 * XX01_matrix + theta2 * XX12_matrix))

    phase_diff = np.abs(U_evol - U_exact * np.exp(1j * np.angle(U_evol[0,0] / U_exact[0,0]))).max()

    assert phase_diff < 1e-10, f"Test failed: phase_diff = {phase_diff}"
    print("✓ Test 3: Overlapping XX terms")


if __name__ == "__main__":
    print("="*60)
    print("Testing Clifford Diagonalization")
    print("="*60)
    test_single_xx()
    test_xx_yy()
    test_overlapping_xx()
    print("\nAll tests passed!")
