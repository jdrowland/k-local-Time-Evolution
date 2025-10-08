import pytest
import sys
sys.path.append('..')

from pytket.pauli import Pauli, QubitPauliString
from pytket.circuit import Qubit

from geometric_partitioning import get_term_support, create_brick_layers, assign_terms_to_bricks
from algebraic_partitioning import commutes, greedy_commutator_grouping
from k_local_trotter import construct_trotter_step, construct_multi_trotter_steps


def test_get_term_support():
    pauli_string = QubitPauliString({
        Qubit(0): Pauli.X,
        Qubit(2): Pauli.Z,
        Qubit(5): Pauli.Y
    })
    support = get_term_support(pauli_string)
    assert support == {0, 2, 5}


def test_create_brick_layers():
    n_qubits = 10
    k = 3

    layers = create_brick_layers(n_qubits, k)

    assert len(layers) == k
    assert layers[0] == [(0, 3), (3, 6), (6, 9), (9, 10)]
    assert layers[1] == [(1, 4), (4, 7), (7, 10)]
    assert layers[2] == [(2, 5), (5, 8), (8, 10)]


def test_assign_terms_to_bricks():
    n_qubits = 6
    k = 3

    term1 = QubitPauliString({Qubit(0): Pauli.X, Qubit(1): Pauli.Z})
    term2 = QubitPauliString({Qubit(3): Pauli.Y, Qubit(4): Pauli.X})
    term3 = QubitPauliString({Qubit(1): Pauli.Z, Qubit(2): Pauli.X})

    hamiltonian_terms = [(term1, 0.5), (term2, 0.3), (term3, 0.7)]

    brick_layers = create_brick_layers(n_qubits, k)
    brick_terms = assign_terms_to_bricks(hamiltonian_terms, brick_layers)

    assert (term1, 0.5) in brick_terms[(0, (0, 3))]
    assert (term2, 0.3) in brick_terms[(0, (3, 6))]
    assert (term3, 0.7) in brick_terms[(0, (0, 3))]


def test_commutes():
    term1 = QubitPauliString({Qubit(0): Pauli.X})
    term2 = QubitPauliString({Qubit(0): Pauli.X})
    assert commutes(term1, term2) == True

    term3 = QubitPauliString({Qubit(0): Pauli.X})
    term4 = QubitPauliString({Qubit(1): Pauli.Y})
    assert commutes(term3, term4) == True

    term5 = QubitPauliString({Qubit(0): Pauli.X})
    term6 = QubitPauliString({Qubit(0): Pauli.Z})
    assert commutes(term5, term6) == False


def test_greedy_commutator_grouping():
    term1 = QubitPauliString({Qubit(0): Pauli.Z})
    term2 = QubitPauliString({Qubit(1): Pauli.Z})
    term3 = QubitPauliString({Qubit(0): Pauli.X})
    term4 = QubitPauliString({Qubit(1): Pauli.X})

    terms = [(term1, 1.0), (term2, 1.0), (term3, 1.0), (term4, 1.0)]

    groups = greedy_commutator_grouping(terms)

    assert len(groups) > 0

    for group in groups:
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                assert commutes(group[i][0], group[j][0])


def test_construct_trotter_step():
    n_qubits = 4
    k = 2
    time = 0.1

    term1 = QubitPauliString({Qubit(0): Pauli.Z, Qubit(1): Pauli.Z})
    term2 = QubitPauliString({Qubit(2): Pauli.Z, Qubit(3): Pauli.Z})

    hamiltonian_terms = [(term1, 1.0), (term2, 1.0)]

    circuit = construct_trotter_step(hamiltonian_terms, n_qubits, k, time, enforce_connectivity=False)

    assert circuit.n_qubits == n_qubits
    assert circuit.n_gates > 0


def test_heisenberg_hamiltonian():
    n_qubits = 6
    k = 2

    hamiltonian_terms = []
    for i in range(n_qubits - 1):
        hamiltonian_terms.append((QubitPauliString({Qubit(i): Pauli.X, Qubit(i+1): Pauli.X}), 1.0))
        hamiltonian_terms.append((QubitPauliString({Qubit(i): Pauli.Y, Qubit(i+1): Pauli.Y}), 1.0))
        hamiltonian_terms.append((QubitPauliString({Qubit(i): Pauli.Z, Qubit(i+1): Pauli.Z}), 1.0))

    circuit = construct_trotter_step(hamiltonian_terms, n_qubits, k, 0.1, enforce_connectivity=False)

    assert circuit.n_qubits == n_qubits
    assert circuit.n_gates > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
