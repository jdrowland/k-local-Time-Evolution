import numpy as np
import stim
from typing import List, Tuple, Dict
from pytket.pauli import QubitPauliString, Pauli
from pytket.circuit import Circuit, Qubit, OpType
from pytket.transform import Transform
from pytket.partition import PauliPartitionStrat, measurement_reduction


def commutes(pauli1: QubitPauliString, pauli2: QubitPauliString) -> bool:
    return pauli1.commutes_with(pauli2)


def greedy_commutator_grouping(
    terms: List[Tuple[QubitPauliString, float]],
    num_restarts: int = 5,
    seed: int = None
) -> List[List[Tuple[QubitPauliString, float]]]:
    """
    Greedy commutator grouping with random restarts to avoid ordering artifacts.

    Args:
        terms: List of (QubitPauliString, coefficient) tuples
        num_restarts: Number of random restarts (default 5)
        seed: Random seed for reproducibility (default None)

    Returns:
        Best grouping found (fewest groups)
    """
    if seed is not None:
        rng = np.random.RandomState(seed)
    else:
        rng = np.random.RandomState()

    best_groups = None
    best_num_groups = float('inf')

    for restart in range(num_restarts):
        # Shuffle terms for this restart (except first restart uses original order)
        if restart == 0:
            shuffled_terms = list(terms)
        else:
            shuffled_terms = list(terms)
            rng.shuffle(shuffled_terms)

        # Run greedy grouping
        groups = []
        remaining = shuffled_terms

        while remaining:
            current_group = [remaining.pop(0)]

            i = 0
            while i < len(remaining):
                term, coeff = remaining[i]

                if all(commutes(term, group_term[0]) for group_term in current_group):
                    current_group.append(remaining.pop(i))
                else:
                    i += 1

            groups.append(current_group)

        # Keep best result
        if len(groups) < best_num_groups:
            best_num_groups = len(groups)
            best_groups = groups

    return best_groups


def pauli_string_to_stim(pauli: QubitPauliString, n_qubits: int) -> stim.PauliString:
    pauli_dict = pauli.to_dict()
    pauli_list = []

    for q in range(n_qubits):
        qubit = Qubit(q)
        if qubit in pauli_dict:
            p = pauli_dict[qubit]
            if p == Pauli.I:
                pauli_list.append(0)
            elif p == Pauli.X:
                pauli_list.append(1)
            elif p == Pauli.Y:
                pauli_list.append(2)
            elif p == Pauli.Z:
                pauli_list.append(3)
        else:
            pauli_list.append(0)

    return stim.PauliString(pauli_list)


def diagonalizing_clifford(paulis: List[QubitPauliString], n_qubits: int) -> Circuit:
    if not paulis:
        return Circuit(n_qubits)

    setup = measurement_reduction(paulis, PauliPartitionStrat.CommutingSets)

    if len(setup.measurement_circs) == 0:
        return Circuit(n_qubits)

    meas_circ = setup.measurement_circs[0]

    diag_circuit = Circuit(n_qubits)
    for cmd in meas_circ:
        if cmd.op.type != OpType.Measure:
            qubits = [q.index[0] for q in cmd.qubits]
            diag_circuit.add_gate(cmd.op.type, qubits)

    return diag_circuit


def apply_commuting_evolution(
    paulis: List[QubitPauliString],
    thetas: List[float],
    n_qubits: int
) -> Circuit:

    diag_circuit = diagonalizing_clifford(paulis, n_qubits)

    evolution_circuit = Circuit(n_qubits)

    for cmd in diag_circuit:
        qubits = [q.index[0] for q in cmd.qubits]
        evolution_circuit.add_gate(cmd.op.type, qubits)

    stim_paulis = [pauli_string_to_stim(p, n_qubits) for p in paulis]
    z_support_to_angle = {}

    for pauli, theta in zip(stim_paulis, thetas):
        tableau = stim.Tableau(n_qubits)

        for cmd in diag_circuit:
            op_type = cmd.op.type
            qubits = [q.index[0] for q in cmd.qubits]

            if op_type == OpType.H:
                tableau.append(stim.Tableau.from_named_gate("H"), qubits)
            elif op_type == OpType.S:
                tableau.append(stim.Tableau.from_named_gate("S"), qubits)
            elif op_type == OpType.Sdg:
                tableau.append(stim.Tableau.from_named_gate("S_DAG"), qubits)
            elif op_type == OpType.CX:
                tableau.append(stim.Tableau.from_named_gate("CX"), qubits)

        transformed = tableau(pauli)
        z_support = tuple(q for q in range(n_qubits) if transformed[q] == 3)

        if z_support:
            sign = 1.0 if transformed.sign == 1 else -1.0
            effective_theta = theta * sign

            if z_support in z_support_to_angle:
                z_support_to_angle[z_support] += effective_theta
            else:
                z_support_to_angle[z_support] = effective_theta

    for z_support, combined_theta in z_support_to_angle.items():
        z_support_list = list(z_support)
        pivot = z_support_list[0]

        for q in z_support_list[1:]:
            evolution_circuit.CX(q, pivot)

        angle_in_pi = 2.0 * float(np.real(combined_theta)) / np.pi
        evolution_circuit.Rz(angle_in_pi, pivot)

        for q in reversed(z_support_list[1:]):
            evolution_circuit.CX(q, pivot)

    diag_inverse = diag_circuit.dagger()
    for cmd in diag_inverse:
        qubits = [q.index[0] for q in cmd.qubits]
        evolution_circuit.add_gate(cmd.op.type, qubits)

    return evolution_circuit
