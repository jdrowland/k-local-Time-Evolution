import re
from typing import List, Tuple
from pytket.pauli import Pauli, QubitPauliString
from pytket.circuit import Circuit, Qubit
from algebraic_partitioning import greedy_commutator_grouping, apply_commuting_evolution


def parse_openfermion_hamiltonian(ham_string: str) -> List[Tuple[QubitPauliString, complex]]:
    """
    Parse OpenFermion Hamiltonian string format into pytket QubitPauliString terms.

    Args:
        ham_string: String representation of Hamiltonian in OpenFermion format

    Returns:
        List of (QubitPauliString, coefficient) tuples
    """
    terms = []
    lines = ham_string.strip().split('\n')

    for line in lines:
        line = line.strip()
        if not line or line.startswith('#'):
            continue

        parts = line.split('[')
        if len(parts) < 2:
            continue

        coeff_part = parts[0].strip()
        pauli_part = '[' + parts[1]

        coeff_match = re.match(r'^\(?([+-]?[\d\.e+-]+)\+([+-]?[\d\.e+-]+)j\)?', coeff_part)
        if coeff_match:
            real_part = float(coeff_match.group(1))
            imag_part = float(coeff_match.group(2))
            coeff = complex(real_part, imag_part)
        else:
            real_match = re.match(r'^([+-]?[\d\.e+-]+)', coeff_part)
            if real_match:
                coeff = float(real_match.group(1))
            else:
                continue

        pauli_dict = {}
        pauli_matches = re.findall(r'([XYZ])(\d+)', pauli_part)

        for pauli_type, qubit_idx in pauli_matches:
            qubit = Qubit(int(qubit_idx))
            if pauli_type == 'X':
                pauli_dict[qubit] = Pauli.X
            elif pauli_type == 'Y':
                pauli_dict[qubit] = Pauli.Y
            elif pauli_type == 'Z':
                pauli_dict[qubit] = Pauli.Z

        if pauli_dict:
            terms.append((QubitPauliString(pauli_dict), coeff))

    return terms


def remap_pauli_string_to_brick(pauli_string: QubitPauliString,
                                  brick_start: int,
                                  brick_end: int) -> QubitPauliString:
    """
    Remap a Pauli string to brick-local coordinates [0, k-1].

    Args:
        pauli_string: Original Pauli string
        brick_start: Starting qubit index of brick
        brick_end: Ending qubit index of brick (exclusive)

    Returns:
        Remapped Pauli string in brick-local coordinates, or None if empty
    """
    original_dict = pauli_string.to_dict()
    new_dict = {}
    for qubit, pauli in original_dict.items():
        old_idx = qubit.index[0]
        if brick_start <= old_idx < brick_end:
            new_idx = old_idx - brick_start
            new_dict[Qubit(new_idx)] = pauli
    if not new_dict:
        return None
    return QubitPauliString(new_dict)


def naive_term_by_term(hamiltonian_terms: List[Tuple[QubitPauliString, float]],
                        n_qubits: int,
                        time: float,
                        enforce_routing: bool = False) -> Circuit:
    """
    Compile Hamiltonian term-by-term with no grouping (baseline method).

    Args:
        hamiltonian_terms: List of (QubitPauliString, coefficient) tuples
        n_qubits: Total number of qubits
        time: Evolution time
        enforce_routing: Whether to apply routing pass for linear connectivity

    Returns:
        Compiled quantum circuit
    """
    circuit = Circuit(n_qubits)

    for pauli_string, coeff in hamiltonian_terms:
        evolution_circuit = apply_commuting_evolution([pauli_string], [coeff * time], n_qubits)

        for command in evolution_circuit:
            qubits = [q.index[0] for q in command.qubits]
            params = command.op.params
            if len(params) == 1:
                circuit.add_gate(command.op.type, params[0], qubits)
            elif len(params) > 1:
                circuit.add_gate(command.op.type, params, qubits)
            else:
                circuit.add_gate(command.op.type, qubits)

    if enforce_routing:
        from pytket.routing import Architecture
        from pytket.device import Device
        from pytket.passes import DefaultMappingPass
        linear_arch = Architecture([(i, i+1) for i in range(n_qubits - 1)])
        device = Device({}, {}, linear_arch)
        routing_pass = DefaultMappingPass(device)
        routing_pass.apply(circuit)

    return circuit


def global_greedy_grouping(hamiltonian_terms: List[Tuple[QubitPauliString, float]],
                            n_qubits: int,
                            time: float,
                            enforce_routing: bool = False) -> Circuit:
    """
    Compile Hamiltonian with global greedy commutator grouping.

    Args:
        hamiltonian_terms: List of (QubitPauliString, coefficient) tuples
        n_qubits: Total number of qubits
        time: Evolution time
        enforce_routing: Whether to apply routing pass for linear connectivity

    Returns:
        Compiled quantum circuit
    """
    groups = greedy_commutator_grouping(hamiltonian_terms)

    circuit = Circuit(n_qubits)

    for group in groups:
        pauli_strings = [term[0] for term in group]
        thetas = [term[1] * time for term in group]

        evolution_circuit = apply_commuting_evolution(pauli_strings, thetas, n_qubits)

        for command in evolution_circuit:
            qubits = [q.index[0] for q in command.qubits]
            params = command.op.params
            if len(params) == 1:
                circuit.add_gate(command.op.type, params[0], qubits)
            elif len(params) > 1:
                circuit.add_gate(command.op.type, params, qubits)
            else:
                circuit.add_gate(command.op.type, qubits)

    if enforce_routing:
        from pytket.routing import Architecture
        from pytket.device import Device
        from pytket.passes import DefaultMappingPass
        linear_arch = Architecture([(i, i+1) for i in range(n_qubits - 1)])
        device = Device({}, {}, linear_arch)
        routing_pass = DefaultMappingPass(device)
        routing_pass.apply(circuit)

    return circuit


def same_qubit_grouping(hamiltonian_terms: List[Tuple[QubitPauliString, float]],
                         n_qubits: int,
                         time: float,
                         enforce_routing: bool = False) -> Circuit:
    """
    Compile Hamiltonian by grouping terms with identical qubit support.

    Args:
        hamiltonian_terms: List of (QubitPauliString, coefficient) tuples
        n_qubits: Total number of qubits
        time: Evolution time
        enforce_routing: Whether to apply routing pass for linear connectivity

    Returns:
        Compiled quantum circuit
    """
    support_groups = {}

    for pauli_string, coeff in hamiltonian_terms:
        support = frozenset(q.index[0] for q in pauli_string.to_dict().keys())

        if support not in support_groups:
            support_groups[support] = []
        support_groups[support].append((pauli_string, coeff))

    circuit = Circuit(n_qubits)

    for support, group_terms in support_groups.items():
        pauli_strings = [term[0] for term in group_terms]
        thetas = [term[1] * time for term in group_terms]

        evolution_circuit = apply_commuting_evolution(pauli_strings, thetas, n_qubits)

        for command in evolution_circuit:
            qubits = [q.index[0] for q in command.qubits]
            params = command.op.params
            if len(params) == 1:
                circuit.add_gate(command.op.type, params[0], qubits)
            elif len(params) > 1:
                circuit.add_gate(command.op.type, params, qubits)
            else:
                circuit.add_gate(command.op.type, qubits)

    if enforce_routing:
        from pytket.routing import Architecture
        from pytket.device import Device
        from pytket.passes import DefaultMappingPass
        linear_arch = Architecture([(i, i+1) for i in range(n_qubits - 1)])
        device = Device({}, {}, linear_arch)
        routing_pass = DefaultMappingPass(device)
        routing_pass.apply(circuit)

    return circuit
