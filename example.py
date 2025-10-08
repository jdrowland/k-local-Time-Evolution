from pytket.pauli import Pauli, QubitPauliString
from pytket.circuit import Qubit, OpType
from k_local_trotter import construct_trotter_step, construct_multi_trotter_steps


def heisenberg_example():
    n_qubits = 6
    k = 2
    time = 0.5
    n_trotter_steps = 10

    hamiltonian_terms = []
    for i in range(n_qubits - 1):
        hamiltonian_terms.append((QubitPauliString({Qubit(i): Pauli.X, Qubit(i+1): Pauli.X}), 1.0))
        hamiltonian_terms.append((QubitPauliString({Qubit(i): Pauli.Y, Qubit(i+1): Pauli.Y}), 1.0))
        hamiltonian_terms.append((QubitPauliString({Qubit(i): Pauli.Z, Qubit(i+1): Pauli.Z}), 1.0))

    circuit = construct_multi_trotter_steps(hamiltonian_terms, n_qubits, k, time, n_trotter_steps)

    print(f"Heisenberg chain ({n_qubits} qubits, k={k}):")
    print(f"  Circuit depth: {circuit.depth()}")
    print(f"  Total gates: {circuit.n_gates}")
    print(f"  CX gates: {circuit.n_gates_of_type(OpType.CX)}")

    return circuit


def transverse_ising_example():
    n_qubits = 8
    k = 3
    time = 1.0
    n_trotter_steps = 5

    J = 1.0
    h = 0.5

    hamiltonian_terms = []

    for i in range(n_qubits - 1):
        hamiltonian_terms.append((QubitPauliString({Qubit(i): Pauli.Z, Qubit(i+1): Pauli.Z}), -J))

    for i in range(n_qubits):
        hamiltonian_terms.append((QubitPauliString({Qubit(i): Pauli.X}), -h))

    circuit = construct_multi_trotter_steps(hamiltonian_terms, n_qubits, k, time, n_trotter_steps)

    print(f"\nTransverse Ising ({n_qubits} qubits, k={k}, J={J}, h={h}):")
    print(f"  Circuit depth: {circuit.depth()}")
    print(f"  Total gates: {circuit.n_gates}")
    print(f"  CX gates: {circuit.n_gates_of_type(OpType.CX)}")

    return circuit


if __name__ == "__main__":
    print("="*60)
    print("k-Local Time Evolution Examples")
    print("="*60)

    heisenberg_example()
    transverse_ising_example()

    print("\n" + "="*60)
